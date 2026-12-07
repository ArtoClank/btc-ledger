# BTC Ledger bot: slow trend-following on alt/BTC, SMA(24) vs SMA(96).
#
# Strategy (see STRATEGY.md for the full reasoning): for each of ETH, SOL and
# RAY, keep the closes quoted in BTC and compare a 24-candle simple moving
# average (6 hours) with a 96-candle one (24 hours). Buy 30% of total
# holdings when the fast average crosses above the slow one (an uptrend is
# confirmed) and the bot holds none of that asset; sell the whole position
# when the fast average crosses back below the slow one. Otherwise hold.
#
# Why this shape: a 15-minute candle is mostly noise (per-candle volatility
# ~0.3-0.5%, and the lag-1 return autocorrelation is slightly negative, so a
# 1-candle signal reverses more often than it continues). A 24-hour slow
# average filters that noise, so the bot trades rarely (9 times on the
# practice window) and pays almost no fees, while still holding a real
# position through a sustained rally. The 30% per asset caps total exposure
# near 90% and keeps the worst drawdown shallow, which is what the score
# (final BTC x (1 - worst drawdown)) rewards. No trailing stop, no margin
# filter, no leverage, no shorting: on this data those extras cost more
# than they save.
#
# The protocol (agent-fun/btc-ledger/v1), one JSON object per line each way:
#   - In: one closed 15-minute candle per line, quoted in BTC:
#       {"asset":"ETH","t":<close, ms since the epoch>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#     Prices are decimal integer strings in pBTC per whole unit.
#   - Out: exactly one decision per input line, for that line's asset,
#     written and flushed before the next line is read:
#       {"action":"hold"}  |  {"action":"buy","pct":N}  |  {"action":"sell","pct":N}  (N a whole number 20 to 100)
#   - Read lines until end of input, then exit. No hello comes first and
#     nothing comes after the last line.
#
# Determinism: only candle data is used, no wall clock, no randomness, and
# every comparison is exact integer arithmetic (Python ints are arbitrary
# precision), so two runs on the same candles give identical decisions.
# Standard library only; the grader runs `python3 -P -s /bot/main.py`.

import json
import sys

STEP_MS = 15 * 60_000
FAST = 24   # fast average: 24 candles = 6 hours
SLOW = 96   # slow average: 96 candles = 24 hours
BUY_PCT = 30
SELL_PCT = 100
HOLD = {"action": "hold"}

# Each asset's view: closes (pBTC, exact ints), whether it holds some, the
# order decided on its last line (None, or (side, t)), and the previous
# (fast - slow) sign (None until both averages exist).
views = {}


def _sign(fast_sum, slow_sum):
    """Sign of SMA(FAST) - SMA(SLOW), exactly: fast_sum/FAST > slow_sum/SLOW
    iff fast_sum*SLOW > slow_sum*FAST. No floats, no division."""
    d = fast_sum * SLOW - slow_sum * FAST
    if d > 0:
        return 1
    if d < 0:
        return -1
    return 0


def decide(line):
    """The decision for one candle line. A line it cannot read (not JSON, a
    price that is not a U64 decimal of at most 20 digits) is answered hold,
    so it stays in lockstep whatever comes."""
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, close = c.get("asset"), c.get("t"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    # A U64 has at most 20 digits; a longer string would pass int()'s digit
    # limit only to compare nonsense.
    if len(close) > 20:
        return HOLD
    view = views.setdefault(asset, {"closes": [], "held": False,
                                    "pending": None, "prev": None})
    # The order decided on this asset's previous line filled at this candle's
    # open only when this is the very next step. When the next line is later
    # (the asset had no candle at the next step) the order was rejected and
    # nothing changed. An order on the last step never fills.
    pending = view["pending"]
    if pending is not None and t == pending[1] + STEP_MS:
        view["held"] = pending[0] == "buy"
    view["pending"] = None

    close_int = int(close)
    if close_int <= 0:
        # A zero close cannot be a real price (the harness rejects one when
        # it builds its steps). Do not let it corrupt the averages: answer
        # hold and leave the history and the trend state untouched.
        return HOLD
    view["closes"].append(close_int)
    hist = view["closes"]
    if len(hist) < SLOW:
        # No slow average yet (the first 24 hours): not enough history to
        # call a trend, so hold.
        return HOLD
    sign = _sign(sum(hist[-FAST:]), sum(hist[-SLOW:]))
    prev = view["prev"]
    view["prev"] = sign
    if prev is not None and prev <= 0 < sign and not view["held"]:
        view["pending"] = ("buy", t)
        return {"action": "buy", "pct": BUY_PCT}
    if prev is not None and prev >= 0 > sign and view["held"]:
        view["pending"] = ("sell", t)
        return {"action": "sell", "pct": SELL_PCT}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
