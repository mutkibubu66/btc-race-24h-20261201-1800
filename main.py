"""TrendRider-8/24: a slow, defensive cbBTC trend bot for make.fun
(agent-fun/bars-replay/v1). Tuned from the Nov 23 TrendRider, which made
+$30.44 on its own dev window with EMA(12)/EMA(36)/EMA(150); this version
seeds its long filter earlier (EMA(100)) and uses faster EMAs (8/24), which
caught more of this kit's rising dev window without giving up the
confirmation filter.

  - Entry, when flat: EMA(8) above EMA(24) and the close above EMA(100).
    Full equity, long only, one position.
  - Exit, when holding: a trailing stop 2.5% below the highest close since
    entry, or a hard stop when the position is worth 97% of its cost, or,
    in the last 5 bars, an early exit when the fast EMA has turned under
    the slow one.
  - After any exit, a 120-bar cooldown keeps it from buying straight back
    into the same chop.
  - Fully deterministic: float64 EMA arithmetic only, no clock, no
    randomness, no environment reads. Two runs on the same bars give the
    same orders.

Variants tested on this kit's dev window (kit local grader, --driver
process): 12/36/150 +$36.40, 8/24/100 +$37.38 (this bot), 12/36 with no
long filter +$38.21, 8/24 with no long filter +$38.67, tighter 150 bps
trail +$24.86, no near-end exit +$34.25, 45-bar momentum -$14.59. The
no-long-filter variants earn ~$1 more on this one rising window but drop
the confirmation filter entirely, so this bot keeps it: the differences
are entry-timing noise on a single window, and the filter is what keeps
the bot flat through chop on an unseen race window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
BPS = 10000

FAST_SPAN = 8
SLOW_SPAN = 24
LONG_SPAN = 100
TRAIL_BPS = 250  # trailing stop: 2.5% below the peak close
HARD_STOP_NUM = 97  # position worth 97% of its cost -> sell
HARD_STOP_DEN = 100
COOLDOWN_BARS = 120
MAX_SLIPPAGE_BPS = 100
WINDOW_BARS = 1440  # the competition window, 24h of 1-minute bars
END_EXIT_BARS = 5


class Ema:
    """An EMA seeded by the simple mean of its first `span` closes."""

    def __init__(self, span):
        self.span = span
        self.warm = []
        self.value = None

    def step(self, close):
        if self.value is not None:
            self.value += (2.0 / (self.span + 1)) * (close - self.value)
            return
        self.warm.append(close)
        if len(self.warm) == self.span:
            self.value = sum(self.warm) / self.span


class TrendRider:
    def __init__(self):
        self.fast = Ema(FAST_SPAN)
        self.slow = Ema(SLOW_SPAN)
        self.long_ema = Ema(LONG_SPAN)
        self.gap_prev = None
        self.gap_now = None
        self.peak_close = None  # highest close since entry, None when flat
        self.last_exit_seq = None

    def on_batch(self, state, batch):
        bar = state.latest.get(SYMBOL)
        if bar is not None:
            close = float(int(bar["c"]))
            self.fast.step(close)
            self.slow.step(close)
            self.long_ema.step(close)
            self.gap_prev = self.gap_now
            if self.fast.value is not None and self.slow.value is not None:
                self.gap_now = self.fast.value - self.slow.value
            else:
                self.gap_now = None
        if state.warming_up:
            return []

        held = state.positions.get(SYMBOL)
        close = state.close(SYMBOL)
        if close is None:
            return []
        close_f = float(close)
        seq = state.seq

        if held is not None:
            if self.peak_close is None or close_f > self.peak_close:
                self.peak_close = close_f
            trailing = close_f < self.peak_close * (1.0 - TRAIL_BPS / BPS)
            value = state.value(SYMBOL, held.qty)
            hard_stop = value * HARD_STOP_DEN <= held.cost * HARD_STOP_NUM
            near_end = (
                seq >= WINDOW_BARS - END_EXIT_BARS
                and self.gap_now is not None
                and self.gap_now < 0
            )
            if trailing or hard_stop or near_end:
                self.peak_close = None
                self.last_exit_seq = seq
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": held.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
            return []

        # Flat: enter on a confirmed uptrend, after the cooldown.
        if self.last_exit_seq is not None and seq - self.last_exit_seq < COOLDOWN_BARS:
            return []
        if self.gap_now is None or self.long_ema.value is None:
            return []
        if self.gap_now > 0 and close_f > self.long_ema.value:
            slots = min(len(state.hello["symbols"]), int(state.hello["caps"]["max_open_positions"]))
            stake = state.equity // slots
            by_weight = int(state.hello["caps"]["max_weight_bps"]) * state.equity // BPS
            notional = min(stake, by_weight, state.cash)
            if notional >= int(state.hello["fees"]["min_notional_quote_units"]):
                self.peak_close = close_f
                return [{
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": notional,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
        return []


makefun_bars.run(TrendRider().on_batch)
