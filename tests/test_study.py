from survival.study import status, summarise


def s(liq, vol, mcap=0):
    return {"liquidity_usd": liq, "volume_24h_usd": vol, "mcap_usd": mcap}


def test_status():
    assert status(s(5_000, 1_000)) == "alive"
    assert status(s(4_999, 50_000)) == "fading"     # dumped: volume but no liquidity left
    assert status(s(4_500, 20)) == "dead"           # untouched bonding curve keeps virtual reserve
    assert status(s(0, 0)) == "dead"


def test_summarise():
    rows = [{"dex": "pump-fun", "age_h": 24, "status": st, "mcap_usd": m}
            for st, m in [("alive", 100), ("alive", 300), ("dead", 0), ("fading", 0)]]
    out = summarise(rows)["pump-fun"]["24"]
    assert out == {"n": 4, "alive_pct": 50.0, "dead_pct": 25.0, "fading_pct": 25.0, "median_alive_mcap_usd": 200}
