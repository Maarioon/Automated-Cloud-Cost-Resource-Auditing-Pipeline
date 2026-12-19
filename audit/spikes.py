"""Detect daily cost spikes against a trailing median."""
from __future__ import annotations

import statistics


def spikes(daily: list[float], window: int = 7, factor: float = 1.5, min_abs: float = 50.0) -> list[int]:
    out = []
    for i in range(window, len(daily)):
        base = statistics.median(daily[i - window:i])
        if daily[i] > base * factor and daily[i] - base >= min_abs:
            out.append(i)
    return out
