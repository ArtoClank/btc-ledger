# STRATEGY.md — BTC Ledger bot

## What the bot does

A slow trend-following bot for ETH, SOL and RAY quoted in BTC, on 15-minute
candles. For each asset it keeps the closes and compares a **24-candle simple
moving average (6 hours)** with a **96-candle simple moving average
(24 hours)**:

- **Buy 30%** of total holdings when the fast average crosses **above** the
  slow average and the bot holds none of that asset.
- **Sell 100%** of the position when the fast average crosses **below** the
  slow average and the bot holds that asset.
- **Otherwise hold.** No other signal, no trailing stop, no margin filter,
  no breadth filter, no pyramiding, no leverage, no shorting.

## Why this shape

- A 15-minute candle is mostly noise. Per-candle volatility is ~0.3–0.5%
  and the lag-1 return autocorrelation is slightly negative (an up candle
  tends to be followed by a down candle), so a 1-candle signal reverses
  more often than it continues. A 24-hour slow average filters that noise.
- The score is **final BTC x (1 - worst drawdown)**, so drawdown control
  matters as much as return. Buying 30% per asset caps total exposure near
  90% and keeps the worst drawdown shallow; a concentrated 100% position in
  one asset raises the final BTC but raises the drawdown more, and the
  product (the score) comes out lower.
- Trading rarely is the main edge over the house momentum baseline, which
  buys 20% on every up candle and sells 100% on every down candle: 440
  trades on the practice window, 0.232 BTC paid in fees, and a 21.2% worst
  drawdown. This bot trades 9 times on the same window and pays 0.011 BTC
  in fees.
- The extras I tested and rejected, because on this data they cost more
  than they save: a trailing stop (exits on normal rally pullbacks and
  gives up the rest of the move), a margin/confirmation filter (blocks real
  rally entries as well as false ones), a breadth/synchronisation filter
  (too trigger-happy), and a faster average such as 12/48 (whipsaws: 23–35
  trades, score below 1.0).

## How it tracks positions

An order decided on an asset's line fills at the open of that asset's next
candle. So when the asset's next line closes at exactly `t + 15 minutes`
the order filled: a buy leaves the bot holding, a sell of 100% leaves it
holding none. When the next line is later (the asset had no candle at the
next step) the order was rejected and nothing changed. An order on the last
step never fills. The bot keeps this per asset, exactly as the house
momentum baseline does.

## Determinism

Only candle data is used. No wall clock, no randomness, and every
comparison is exact integer arithmetic (Python integers are arbitrary
precision: the average comparison is `fast_sum * 96 > slow_sum * 24`, no
floats, no division). Two runs on the same candles give identical
decisions.

## Practice-window results (Dec 1 00:15Z – Dec 4 00:00Z, 288 steps)

| entry | score (pBTC) | final BTC | worst drawdown | trades |
|---|---|---|---|---|
| house momentum | 620,892,344,722 | 0.7880 | 21.20% | 440 |
| house hold (no trades, no prize) | 1,000,000,000,000 | 1.0000 | 0% | 0 |
| **this bot** | **1,023,967,892,789** | **1.0454** | **2.05%** | **9** |

Robustness on 144-step sub-windows of the same data: flat/down windows
score 0.987–0.988 (it loses only ~1.2% when there is no trend); the rally
window (steps 144–288) scores 1.0115. The final window is unseen future
data, so the bot is built to generalise — a slow, confirmed trend with a
small, diversified allocation — rather than to fit one period.
