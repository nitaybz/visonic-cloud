"""How the data Visonic returns should be read."""

from __future__ import annotations

from typing import Any


def is_memory_event(event_type: str | None) -> bool:
    """Return True for an event the panel only remembers (ALARM_IN_MEMORY, TAMPER_MEMORY).

    The panel keeps listing these until someone clears them, sometimes for years.
    """
    return "MEMORY" in (event_type or "")


def active_alarms(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the alarms that are going on now."""
    return [
        alarm
        for alarm in data.get("alarms") or []
        if not is_memory_event(alarm.get("alarm_type"))
    ]


def panel_is_offline(data: dict[str, Any]) -> bool:
    """Return True when Visonic says the panel lost its connection.

    Everything else in the answer is then the last known state, not the current one.
    """
    return (data.get("status") or {}).get("connected") is False
