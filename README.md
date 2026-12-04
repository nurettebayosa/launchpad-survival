# Launchpad Survival

**How many new Solana tokens are still alive a week later?**

Live: https://launchpad-survival.vercel.app

Every 6 hours this study records every token that Solana launchpads (Pump.fun, Raydium LaunchLab,
LetsBonk.fun, Meteora DBC, Bags, Moonit) created in the last hour, then checks each of them again
1, 3 and 7 days later.

First result (seed cohorts, 5 Dec 2026): of 1,195 tokens Pump.fun created in one hour three days
earlier, **none** still had $5k of liquidity and $1k of daily volume.

## Definitions

| State | Rule |
|---|---|
| alive | ≥ $5k liquidity across all the token's pools and ≥ $1k traded in the last 24 h |
| fading | anything between alive and dead (often a token that pumped and was drained) |
| dead | under $100 traded in the last 24 h |

Liquidity is summed over all pools, so a token that graduated from its bonding curve to a DEX still
counts. Liquidity alone cannot call a token dead: an untouched bonding curve still reports a few
thousand dollars of virtual reserve, so "dead" is decided by volume.

## Data

All from the CoinGecko onchain API (Analyst plan):

- `GET /onchain/pools/megafilter?networks=solana&dexes={launchpad}&pool_created_hour_min&pool_created_hour_max`
  lists every pool a launchpad created in an hour (paged to the end, up to 60 pages).
- `GET /onchain/networks/solana/tokens/multi/{mints}` gives each token's total liquidity across
  pools, 24 h volume and market cap, 30 tokens per call.

**Seed** cohorts were read back from megafilter history on day one; they are as complete as that
history, which thins out for older hours and smaller launchpads. **Tracked** cohorts are recorded
while the hour is fresh, so they are complete.

## How it runs

- `scripts/run.py` (GitHub Actions, every 6 h): record a cohort, re-check cohorts that turned
  1, 3 or 7 days old, rebuild `data/summary.json`.
- `scripts/run.py --backfill`: seed 1, 3 and 7-day cohorts from history.
- `public/index.html`: static page that reads `data/summary.json` from this repository.
- Every raw check is committed under `data/checks/`, so any number on the page can be traced to the
  tokens behind it.

```bash
pip install -r requirements.txt
export COINGECKO_PRO_API_KEY=...   # megafilter needs an Analyst key
python scripts/run.py --backfill
python -m pytest
```

Not financial advice.

## License

MIT
