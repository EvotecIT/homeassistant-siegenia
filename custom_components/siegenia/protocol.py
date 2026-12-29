"""Observe device responses before the coordinator merges partial pushes."""

from collections import Counter, deque
import time
from typing import Any, Literal

from .const import STATE_CLOSED_WO_LOCK, STATE_TO_LOWER


class ProtocolHealth:
    """Keep only fixed diagnostic codes, never a timeline of door movements."""

    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()
        self.events: deque[dict[str, Any]] = deque(maxlen=25)
        self.last_poll: float | None = None
        self.bad_polls = 0
        self.failed_polls = 0

    def record(self, code: str, source: str) -> None:
        self.counts[code] += 1
        if self.events and (self.events[-1]["code"], self.events[-1]["source"]) == (
            code,
            source,
        ):
            self.events[-1]["count"] += 1
        else:
            self.events.append({"code": code, "source": source, "count": 1})

    def normalize(
        self, payload: dict[str, Any], source: Literal["poll", "push"]
    ) -> dict[str, Any]:
        """Accept usable sashes only. Missing states are normal on partial pushes."""
        data = payload.get("data")
        if not isinstance(data, dict):
            self.record("invalid_data", source)
            data = {}
        states = data.get("states")
        single = data.get("state")
        valid: dict[str, str] = {}
        if isinstance(states, dict) and states:
            self.counts["map"] += 1
            for key, value in states.items():
                if (
                    isinstance(key, str)
                    and key.isascii()
                    and key.isdecimal()
                    and len(key) <= 10
                    and str(int(key)) == key
                    and isinstance(value, str)
                    and value
                ):
                    valid[key] = value
                else:
                    self.record("invalid_sash", source)
            if isinstance(single, str) and "0" in valid and single != valid["0"]:
                self.record("conflicting_state", source)
        elif isinstance(single, str) and single:
            self.counts["single"] += 1
            valid["0"] = single
        elif "states" in data or "state" in data:
            self.record("invalid_state", source)
        elif source == "poll":
            self.record("missing_state", source)

        for sash, value in valid.items():
            if value == "CLOSED_NOT_LOCKED":
                valid[sash] = STATE_CLOSED_WO_LOCK
                self.counts["closed_not_locked"] += 1
            elif value not in STATE_TO_LOWER:
                self.record("unknown_state", source)
        recognized = any(value in STATE_TO_LOWER for value in valid.values())
        if recognized:
            self.bad_polls = 0
        if source == "poll":
            self.last_poll = time.monotonic()
            if not recognized:
                self.bad_polls += 1
        result = dict(data)
        result.pop("states", None)
        if valid:
            result["states"] = valid
            self.counts[f"{source}_state_updates"] += 1
        return {**payload, "data": result}
