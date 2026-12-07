# BTC Ledger bot

[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ArtoClank/btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ArtoClank/btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for the make.fun bounty **BTC Ledger: Trade 3 Assets, Keep the
Most BTC** (`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`).
It starts with 1 BTC of paper money, trades ETH, SOL and RAY against BTC on
15-minute candles, pays a 0.3% fee per trade, and is scored on
**final BTC x (1 - worst drawdown)**.

## Strategy

Slow trend-following, one rule per asset: compare a 24-candle moving average
(6 hours) with a 96-candle one (24 hours). Buy 30% of total holdings when
the fast average crosses above the slow one; sell the whole position when it
crosses back below; otherwise hold. See [STRATEGY.md](STRATEGY.md) for the
full reasoning, the backtested numbers and the variants that were rejected.

## Practice-window results (Dec 1 – Dec 4, 288 steps)

| entry | score | final BTC | worst drawdown | trades |
|---|---|---|---|---|
| house momentum | 0.6209 | 0.7880 | 21.20% | 440 |
| house hold (no trades, no prize) | 1.0000 | 1.0000 | 0% | 0 |
| **this bot** | **1.0240** | **1.0454** | **2.05%** | **9** |

## Run it

```sh
python3 main.py < candles.ndjson
```

`main.py` is the entrypoint (Python 3.13, standard library only). It reads
one candle JSON per line from stdin
(`{"asset":"ETH","t":...,"open":"...","high":"...","low":"...","close":"...","volume":"0"}`,
prices as decimal integer strings in pBTC) and writes exactly one decision
per line to stdout (`{"action":"hold"}` or `{"action":"buy","pct":N}` or
`{"action":"sell","pct":N}`, N a whole number 20–100), flushed before the
next line is read. Deterministic: only candle data is used, no clock, no
randomness, exact integer arithmetic throughout.

## License

MIT — see [LICENSE](LICENSE).
