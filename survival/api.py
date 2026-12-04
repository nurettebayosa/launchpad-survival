"""CoinGecko onchain API calls used by the study."""
from __future__ import annotations

import os
import time

import httpx

LAUNCHPADS = {
    "pump-fun": "Pump.fun",
    "raydium-launchlab": "Raydium LaunchLab",
    "letsbonk-fun": "LetsBonk.fun",
    "meteora-dbc": "Meteora DBC",
    "bags-fm": "Bags",
    "moonit": "Moonit",
}


def _key() -> str:
    return (os.environ.get("COINGECKO_PRO_API_KEY") or "").replace(chr(0xFEFF), "").strip()


class Client:
    BASE = "https://pro-api.coingecko.com/api/v3/onchain"

    def __init__(self):
        if not _key():
            raise SystemExit("COINGECKO_PRO_API_KEY is not set (megafilter needs an Analyst key)")
        self.http = httpx.Client(timeout=30, headers={"x-cg-pro-api-key": _key(), "accept": "application/json"})
        self.calls = 0

    def get(self, path: str, params: dict | None = None) -> dict:
        for attempt in range(5):
            self.calls += 1
            r = self.http.get(self.BASE + path, params=params)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 + attempt * 3)
                continue
            r.raise_for_status()
            return r.json()
        r.raise_for_status()
        return {}

    def launches(self, dex: str, hour_min: int, hour_max: int, pages: int = 5) -> list[dict]:
        """Pools a launchpad created between hour_min and hour_max hours ago, newest first."""
        out, seen = [], set()
        for page in range(1, pages + 1):
            d = self.get("/pools/megafilter", {
                "networks": "solana", "dexes": dex, "sort": "pool_created_at_desc", "page": page,
                "pool_created_hour_min": hour_min, "pool_created_hour_max": hour_max})
            rows = d.get("data") or []
            for p in rows:
                mint = p["relationships"]["base_token"]["data"]["id"].split("_", 1)[1]
                if mint in seen or mint == "So11111111111111111111111111111111111111112":
                    continue
                seen.add(mint)
                a = p["attributes"]
                out.append({"mint": mint, "dex": dex, "pool": a["address"], "name": a["name"],
                            "created_at": a["pool_created_at"]})
            if len(rows) < 20:
                break
        return out

    def token_stats(self, mints: list[str]) -> dict:
        """Liquidity across all of a token's pools, 24h volume and market cap, 30 tokens per call."""
        out = {}
        for i in range(0, len(mints), 30):
            batch = mints[i:i + 30]
            d = self.get(f"/networks/solana/tokens/multi/{','.join(batch)}")
            for t in d.get("data") or []:
                a = t["attributes"]
                out[a["address"]] = {
                    "liquidity_usd": float(a.get("total_reserve_in_usd") or 0),
                    "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0),
                    "mcap_usd": float(a.get("market_cap_usd") or a.get("fdv_usd") or 0),
                    "symbol": a.get("symbol"), "image": a.get("image_url"),
                }
            for m in batch:
                out.setdefault(m, {"liquidity_usd": 0.0, "volume_24h_usd": 0.0, "mcap_usd": 0.0,
                                   "symbol": None, "image": None, "missing": True})
        return out
