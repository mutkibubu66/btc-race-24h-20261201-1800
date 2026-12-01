# btc-race-24h-20261201-1800

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/mutkibubu66/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/mutkibubu66/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

TrendRider-8/24 is a trading bot for make.fun's "Race a BTC trading bot live for 24 hours" bounty. It trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, in a replay of on-chain prices, starting with 1,000 USDC of paper money. It is a slow, defensive trend rider: it waits flat for a confirmed medium-term uptrend, buys with full equity, and protects the trade with a wide trailing stop and a hard stop. On 1-minute bars a typical minute moves ~8 bps while a full round trip costs ~26 bps in fees, slippage and impact, so fast signals whipsaw themselves to death — this bot trades rarely (one round trip on the dev window) and only with the trend.

## Strategy

- **Entry, when flat:** EMA(8) above EMA(24) and the close above EMA(100); full equity, long only, one position. Tuned from the Nov 23 TrendRider (EMA 12/36/150, +$30.44 on its dev window); the faster EMAs and earlier-seeding long filter caught more of this kit's rising dev window without dropping the confirmation filter.
- **Exit, when holding:** a trailing stop 2.5% below the highest close since entry, or a hard stop when the position is worth 97% of its cost, or, in the last 5 bars, an early exit when the fast EMA has turned under the slow one.
- **Cooldown:** 120 bars after any exit before it buys again.
- Everything is float64 EMA arithmetic and fully deterministic: no clock, no network, no randomness, no files outside `/bot`. Two runs on the same bars give the same orders.

## Run it

```sh
python3 -P -s main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout (newline-delimited JSON): the harness sends `hello`, one `batch` per minute, then `done`, and the bot answers every batch with exactly one reply echoing its `seq`.

## Local dev grade

```sh
node cli/makefun.mjs grade-local --kit . --bot <this repo> --driver process
```

Dev window (1,440 one-minute bars, Nov 30 18:00 – Dec 1 18:00 UTC): **net PnL +$37.38 USDC (+3.74%), 2 trades, max drawdown 1.94%** — above zero with margin, so the entry passes the dev gate; at 2x fees it is still +$36.55. Two local executions reproduced the same action log byte for byte (deterministic).

Variants tested on the same window: 12/36/150 +$36.40, 12/36 with no long filter +$38.21, 8/24 with no long filter +$38.67, tighter 150 bps trail +$24.86, no near-end exit +$34.25, 45-bar momentum -$14.59, GrindPace (core + pace scalp) +$3.06. The no-long-filter variants earn ~$1 more on this one rising window but drop the confirmation filter entirely; the differences are entry-timing noise on a single window, so this bot keeps the filter.

## Layout

- `main.py` — the bot (Python 3.13, stdlib only), speaking `agent-fun/bars-replay/v1` on stdin/stdout.
- `vendor/makefun_bars.py` — the kit's protocol shim, vendored byte-for-byte.
- `.makefun/owner.json` — the claim file naming the payout wallet.
- `LICENSE` — MIT.

## License

MIT — see [LICENSE](LICENSE).

---

<sub>Entered on [make.fun](https://make.fun/?ref=ct1m5zev&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
