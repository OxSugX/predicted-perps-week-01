# Steady Perp Dispersion — predicted-perps-week-01

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/OxSugX/predicted-perps-week-01/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/OxSugX/predicted-perps-week-01/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

Paper-only crypto perpetuals bot for predicted.gg (make.fun bounty
`predicted-perps-week-01`, $100/25 places, MPPM gamma=10 on UTC daily splits).

Strategy: cross-sectional 12h momentum across BTC/ETH/SOL/XRP/HYPE/NEAR/UNI/ZEC (the venue perp list),
long top-2 / short bottom-2 only when trend sign agrees, volatility-targeted to
~1.2% daily equity vol (tournament sizing: cutoff is high, steady-small cannot reach it), gross cap 150%, per-asset cap 60%, rebalance 12h,
$250 dust band. Gamma=10 penalises variance and negative days heavily, so the
bot sizes for steady small gains, not lottery swings.

- `main.py` — grader entrypoint, copies `PREDICTED.json` to `/output/`.
- `bot.py` — live paper runner, dry-run by default; `--live` needs
  `PREDICTED_API_KEY` + `COMMIT8` env, orders tagged `mf1.<commit8>.<n>`.
- `backtest.py` — reproducible backtest (Coinbase hourly proxy, 7bps turnover).
- No API keys or secrets in this repo. Paper only, no deposits.

MIT License.
