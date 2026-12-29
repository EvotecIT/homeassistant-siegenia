from __future__ import annotations

import platform
import time
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SERIAL,
    CONF_USERNAME,
    STATE_TO_LOWER,
)
from .models import SiegeniaConfigEntry

TO_REDACT = {
    CONF_USERNAME,
    CONF_PASSWORD,
    CONF_HOST,
    CONF_SERIAL,
    "serialnr",
    "devicename",
    "devicelocation",
    "devicefloor",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SiegeniaConfigEntry
) -> dict[str, Any]:
    integration = await async_get_integration(hass, "siegenia")
    report: dict[str, Any] = {
        "diagnostic_schema_version": 1,
        "environment": {
            "home_assistant_version": HA_VERSION,
            "integration_version": integration.version,
            "python_version": platform.python_version(),
        },
        "entry_state": entry.state.value,
    }
    if getattr(entry, "runtime_data", None) is None:
        return {
            **report,
            "communication": {"has_snapshot": False, "last_update_success": None},
        }
    coordinator = entry.runtime_data
    health = coordinator.protocol
    now = time.monotonic()
    push = coordinator._last_push_monotonic
    interval = coordinator.update_interval
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    params = (coordinator.data or {}).get("data") or {}
    states = params.get("states") or {}
    device = (coordinator.device_info or {}).get("data") or {}
    if not isinstance(device, dict):
        device = {}
    return async_redact_data(
        {
            **report,
            "communication": {
                "has_snapshot": coordinator.data is not None,
                "connected": coordinator.client.connected,
                "last_update_success": coordinator.last_update_success,
                "push_active": push is not None
                and now - push < coordinator._push_idle_timeout,
                "seconds_since_push": int(now - push) if push is not None else None,
                "seconds_since_poll": int(now - health.last_poll)
                if health.last_poll is not None
                else None,
                "interval_seconds": interval.total_seconds() if interval else None,
                "consecutive_failed_polls": health.failed_polls,
            },
            "entities": {
                "total": len(entries),
                "disabled": sum(e.disabled for e in entries),
            },
            "protocol": {
                "counts": dict(health.counts),
                "unrecognized_polls": health.bad_polls,
                "sash_count": len(states),
            },
            "recent_events": [dict(event) for event in health.events],
            "entry": {
                "data": {
                    k: v
                    for k, v in entry.data.items()
                    if k in TO_REDACT or isinstance(v, (int, float))
                },
                "options": {
                    k: v
                    for k, v in entry.options.items()
                    if isinstance(v, (int, float))
                },
            },
            "device_info": {
                "data": {
                    k: v
                    for k, v in device.items()
                    if k in TO_REDACT
                    or (
                        k in ("type", "softwareversion", "hardwareversion")
                        and isinstance(v, (int, str))
                    )
                }
            },
            "last_params": {
                "data": {
                    "states": {
                        k: v if v in STATE_TO_LOWER else "unknown"
                        for k, v in states.items()
                    },
                }
            },
        },
        TO_REDACT,
    )
