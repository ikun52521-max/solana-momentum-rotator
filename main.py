"""Cross-sectional momentum rotator for agent-fun/bars-replay/v1.

Every 6 hourly bars, rank the universe by volatility-adjusted momentum
over the trailing 18 bars (or as much history as exists), hold the top
four whose raw momentum is positive at up to 24% of equity each, and
sell anything that falls out of the target set. A position that drops
7% below its highest close since entry is exited at the next bar.
Deterministic: no clock, no environment, no randomness.
"""
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 18
TOP_N = 4
REBALANCE_EVERY = 6
TARGET_WEIGHT = 0.24
TRAIL_STOP = 0.07
SLIPPAGE_BPS = 150

history = {}
peak_close = {}
orders_sent = 0


def momentum_score(closes, look):
    raw = closes[-1] / closes[-1 - look] - 1.0
    rets = [math.log(closes[j] / closes[j - 1]) for j in range(len(closes) - look, len(closes))]
    vol = statistics.pstdev(rets) if len(rets) > 1 else 0.0
    if vol <= 0:
        return raw, raw * 100.0
    return raw, raw / (vol * math.sqrt(look))


def on_batch(state, batch):
    global orders_sent
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []
    orders = []
    # Trailing stop first: checked every bar, not only on rebalance bars.
    stopped = set()
    for symbol, holding in list(state.positions.items()):
        closes = history.get(symbol, [])
        if not closes:
            continue
        peak_close[symbol] = max(peak_close.get(symbol, closes[-1]), closes[-1])
        if closes[-1] < peak_close[symbol] * (1.0 - TRAIL_STOP):
            orders.append({"side": "sell", "symbol": symbol, "qty": holding.qty,
                           "max_slippage_bps": SLIPPAGE_BPS})
            stopped.add(symbol)
    seq = state.seq - state.warmup_bars
    if seq % REBALANCE_EVERY != 0 or seq >= 66:
        # Late in the 72-bar window a fresh buy mostly pays fees and
        # impact for a few bars of exposure before the forced flatten.
        orders_sent += len(orders)
        return orders
    symbols = [s for s in state.symbols if len(history.get(s, [])) >= 7]
    if not symbols:
        orders_sent += len(orders)
        return orders
    look = min(LOOKBACK, min(len(history[s]) for s in symbols) - 1)
    scored = []
    for symbol in symbols:
        raw, score = momentum_score(history[symbol], look)
        scored.append((score, raw, symbol))
    scored.sort(reverse=True)
    target = [symbol for score, raw, symbol in scored[:TOP_N] if raw > 0 and symbol not in stopped]
    for symbol, holding in list(state.positions.items()):
        if symbol not in target and symbol not in stopped:
            orders.append({"side": "sell", "symbol": symbol, "qty": holding.qty,
                           "max_slippage_bps": SLIPPAGE_BPS})
            peak_close.pop(symbol, None)
    if target:
        want_each = int(state.equity * min(TARGET_WEIGHT, 0.92 / len(target)))
        cash_left = state.cash
        for symbol in target:
            held = state.positions.get(symbol)
            current = state.value(symbol, held.qty) if held else 0
            diff = want_each - current
            if diff > state.equity * 0.03:
                spend = min(diff, cash_left * 98 // 100, state.weight_room(symbol))
                if spend >= 1_000_000:
                    orders.append({"side": "buy", "symbol": symbol,
                                   "notional_quote_units": spend,
                                   "max_slippage_bps": SLIPPAGE_BPS})
                    cash_left -= spend
                    peak_close[symbol] = history[symbol][-1]
            elif diff < -state.equity * 0.06 and held:
                price = state.close(symbol)
                if price:
                    qty = min(held.qty, state.value(symbol, held.qty) and
                              int(-diff * 10 ** (state.symbols[symbol]["qty_scale"] +
                                                 state.symbols[symbol]["price_scale"]) /
                                  (price * 10 ** state.hello["capital"]["quote_scale"])))
                    if qty > 0:
                        orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                                       "max_slippage_bps": SLIPPAGE_BPS})
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
