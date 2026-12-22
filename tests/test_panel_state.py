"""What the entities report when Visonic's data is old or the panel is offline."""

from types import SimpleNamespace

import pytest
from homeassistant.components.alarm_control_panel import AlarmControlPanelState

from custom_components.visonic_cloud.alarm_control_panel import VisonicAlarmControlPanel
from custom_components.visonic_cloud.binary_sensor import VisonicZoneBinarySensor
from custom_components.visonic_cloud.sensor import (
    VisonicBrightnessSensor,
    VisonicLastEventSensor,
    VisonicTemperatureSensor,
)

ZONE = {"id": 7, "device_number": 2, "device_type": "ZONE", "subtype": "MC303_VANISH"}


def coordinator(connected=True, alarms=(), state="DISARM", warnings=(), ok=True):
    status = {"partitions": [{"id": -1, "state": state, "ready": True}]}
    if connected is not None:
        status["connected"] = connected
    return SimpleNamespace(
        last_update_success=ok,
        data={
            "status": status,
            "devices": [{**ZONE, "warnings": list(warnings)}],
            "alarms": list(alarms),
        },
    )


def panel(coord, partition=-1):
    return VisonicAlarmControlPanel(coord, "SERIAL", "Home", partition)


def zone(coord):
    return VisonicZoneBinarySensor(coord, "SERIAL", ZONE)


@pytest.mark.parametrize("kind", ["ALARM_IN_MEMORY", "TAMPER_MEMORY"])
def test_an_event_kept_in_memory_is_not_an_alarm(kind):
    coord = coordinator(alarms=[{"alarm_type": kind, "zone": 2, "partitions": [-1]}])
    assert panel(coord).alarm_state == AlarmControlPanelState.DISARMED
    assert zone(coord).is_on is False


@pytest.mark.parametrize("kind", ["ALARM_IN_MEMORY", "TAMPER_MEMORY"])
def test_a_zone_warning_kept_in_memory_does_not_open_the_zone(kind):
    assert zone(coordinator(warnings=[{"type": kind}])).is_on is False


@pytest.mark.parametrize("kind", ["BURGLER", "TAMPER", "PANIC"])
def test_a_live_alarm_still_triggers(kind):
    coord = coordinator(alarms=[{"alarm_type": kind, "zone": 2}], state="AWAY")
    assert panel(coord).alarm_state == AlarmControlPanelState.TRIGGERED
    assert zone(coord).is_on is True


def test_an_alarm_without_a_type_still_triggers():
    coord = coordinator(alarms=[{"alarm_type": None}])
    assert panel(coord).alarm_state == AlarmControlPanelState.TRIGGERED


def test_an_open_zone_is_still_open():
    assert zone(coordinator(warnings=[{"type": "OPENED"}])).is_on is True


def live_entities(coord):
    return [
        panel(coord),
        zone(coord),
        VisonicTemperatureSensor(coord, "SERIAL", 7, "Hall", ""),
        VisonicBrightnessSensor(coord, "SERIAL", 7, "Hall", ""),
    ]


def test_an_offline_panel_makes_its_live_entities_unavailable():
    assert [e.available for e in live_entities(coordinator(connected=False))] == [False] * 4


@pytest.mark.parametrize("connected", [True, None])
def test_a_connected_or_unreported_panel_stays_available(connected):
    assert all(e.available for e in live_entities(coordinator(connected=connected)))


def test_a_live_alarm_is_never_hidden_by_a_lost_connection():
    coord = coordinator(connected=False, alarms=[{"alarm_type": "BURGLER"}])
    entity = panel(coord)
    assert entity.available is True
    assert entity.alarm_state == AlarmControlPanelState.TRIGGERED


def test_an_old_memory_event_does_not_keep_an_offline_panel_available():
    coord = coordinator(connected=False, alarms=[{"alarm_type": "TAMPER_MEMORY"}])
    assert panel(coord).available is False


def test_a_failed_update_is_unavailable_as_before():
    assert not any(e.available for e in live_entities(coordinator(ok=False)))


def test_the_last_event_is_history_and_stays_visible():
    coord = coordinator(connected=False, alarms=[{"alarm_type": "TAMPER_MEMORY"}])
    assert VisonicLastEventSensor(coord, "SERIAL", "Home").available is True
