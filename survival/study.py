"""Pure functions: classify a token and summarise cohorts. Unit-tested, no network."""
from __future__ import annotations

from statistics import median

LIQ_ALIVE = 5_000    # USD of liquidity across all pools
VOL_ALIVE = 1_000    # USD traded in the last 24 h
VOL_DEAD = 100      # USD traded in the last 24 h


def status(s: dict) -> str:
    """alive: real liquidity and still trading. dead: almost nobody trades it. Otherwise fading.

    Liquidity alone cannot mark a token dead: an untouched bonding curve still reports a few
    thousand dollars of virtual reserve. Volume is what shows whether anyone still cares.
    """
    if s["liquidity_usd"] >= LIQ_ALIVE and s["volume_24h_usd"] >= VOL_ALIVE:
        return "alive"
    if s["volume_24h_usd"] < VOL_DEAD:
        return "dead"
    return "fading"


def summarise(checks: list[dict]) -> dict:
    """checks: [{dex, age_h, status, mcap_usd, ...}] -> {dex: {age_h: stats}}"""
    groups: dict = {}
    for c in checks:
        groups.setdefault(c["dex"], {}).setdefault(c["age_h"], []).append(c)
    out: dict = {}
    for dex, ages in groups.items():
        for age, rows in ages.items():
            n = len(rows)
            alive = [r for r in rows if r["status"] == "alive"]
            dead = sum(r["status"] == "dead" for r in rows)
            out.setdefault(dex, {})[str(age)] = {
                "n": n,
                "alive_pct": round(100 * len(alive) / n, 1) if n else None,
                "dead_pct": round(100 * dead / n, 1) if n else None,
                "fading_pct": round(100 * (n - len(alive) - dead) / n, 1) if n else None,
                "median_alive_mcap_usd": round(median(r["mcap_usd"] for r in alive)) if alive else None,
            }
    return out
