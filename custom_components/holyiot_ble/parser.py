"""Parser for the Holyiot 0x5242 service data frame (no HA imports)."""

from __future__ import annotations

from dataclasses import dataclass

MIN_LENGTH = 12


@dataclass(frozen=True, slots=True)
class HolyiotFrame:
    """One decoded advertisement payload."""

    raw: bytes
    battery: int | None  # byte 1, percent
    event: int  # byte 10, event type (0x04 = vibration on stock firmware)
    state: int  # byte 11, event/button state


def parse(data: bytes | None) -> HolyiotFrame | None:
    """Decode a payload, or return None if it is too short to be ours."""
    if not data or len(data) < MIN_LENGTH:
        return None
    battery = data[1] if data[1] <= 100 else None
    return HolyiotFrame(raw=bytes(data), battery=battery, event=data[10], state=data[11])
