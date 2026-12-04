"""Job (every 6 h): record a full hour of a cohort of new launches, re-check older cohorts, rebuild the summary.

  python scripts/run.py            # hourly run (GitHub Actions)
  python scripts/run.py --backfill # seed 1, 3 and 7-day cohorts from megafilter right now
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from survival.api import LAUNCHPADS, Client  # noqa: E402
from survival.study import status, summarise  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
AGES = [24, 72, 168]        # hours after launch
PAGES = 60                  # every launch in the hour (a busy Pump.fun hour is ~750)
GRACE_H = 3            # a missed run may catch up within this many hours


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def stamp(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H%M")


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")


def collect(c: Client, hour_min: int, hour_max: int) -> list[dict]:
    rows = []
    for dex in LAUNCHPADS:
        rows += c.launches(dex, hour_min, hour_max, PAGES)
    return rows


def check(c: Client, cohort: dict, age: int, at: dt.datetime) -> dict:
    stats = c.token_stats([t["mint"] for t in cohort["tokens"]])
    out = []
    for t in cohort["tokens"]:
        s = stats[t["mint"]]
        out.append({"mint": t["mint"], "dex": t["dex"], "name": t["name"], **s, "status": status(s)})
    return {"cohort": cohort["id"], "source": cohort["source"], "age_h": age, "checked_at": at.isoformat(),
            "tokens": out}


def hourly(c: Client) -> None:
    t = now_utc()
    cid = stamp(t)
    save(DATA / "cohorts" / f"{cid}.json",
         {"id": cid, "source": "tracked", "recorded_at": t.isoformat(), "tokens": collect(c, 1, 2)})
    for f in sorted((DATA / "cohorts").glob("*.json")):
        cohort = json.loads(f.read_text(encoding="utf-8"))
        if cohort["source"] != "tracked":
            continue
        rec = dt.datetime.fromisoformat(cohort["recorded_at"])
        elapsed = (t - rec).total_seconds() / 3600
        for age in AGES:
            out = DATA / "checks" / f"{cohort['id']}_{age}h.json"
            if age <= elapsed <= age + GRACE_H and not out.exists():
                save(out, check(c, cohort, age, t))


def backfill(c: Client) -> None:
    t = now_utc()
    for age in AGES:
        cid = f"{stamp(t)}-bf{age}"
        cohort = {"id": cid, "source": "backfill", "recorded_at": t.isoformat(), "tokens": collect(c, age, age + 1)}
        save(DATA / "cohorts" / f"{cid}.json", cohort)
        save(DATA / "checks" / f"{cid}_{age}h.json", check(c, cohort, age, t))


def rebuild() -> None:
    rows, cohorts, survivors = [], {}, []
    for f in sorted((DATA / "checks").glob("*.json")):
        ch = json.loads(f.read_text(encoding="utf-8"))
        for tok in ch["tokens"]:
            tok["status"] = status(tok)  # recompute so a definition change applies to old checks
            rows.append({**tok, "age_h": ch["age_h"]})
            if tok["status"] == "alive":
                survivors.append({**{k: tok[k] for k in ("mint", "dex", "name", "symbol", "image", "mcap_usd",
                                                         "liquidity_usd", "volume_24h_usd")},
                                  "age_h": ch["age_h"], "cohort": ch["cohort"]})
        by = cohorts.setdefault(ch["cohort"], {"cohort": ch["cohort"], "source": ch["source"], "checks": {}})
        by["checks"][str(ch["age_h"])] = summarise([{**x, "age_h": ch["age_h"]} for x in ch["tokens"]])
    survivors.sort(key=lambda s: -s["mcap_usd"])
    save(DATA / "summary.json", {
        "updated_at": now_utc().isoformat(), "launchpads": LAUNCHPADS, "ages_h": AGES,
        "definitions": {"alive": "≥ $5k liquidity across all pools and ≥ $1k traded in the last 24 h",
                        "dead": "under $100 traded in the last 24 h", "fading": "in between"},
        "overall": summarise(rows), "cohorts": list(cohorts.values())[-400:], "survivors": survivors[:60],
        "tokens_checked": len(rows)})


if __name__ == "__main__":
    client = Client()
    backfill(client) if "--backfill" in sys.argv else hourly(client)
    rebuild()
    print("calls", client.calls)
