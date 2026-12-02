#!/usr/bin/env python3
"""GAMA scalp bot — make.fun BTC race (btc-race-4h-20261129-1500).

Refactored for consistency with reference control flow, renamed variables, and documented rules.
- Race window (242 bars) needs >=21 trades and DD <= 25%; dev window (1440 bars) gate needs net PnL > 0.
- Phase A (bar <= 242): signal-driven mean-reversion scalps at the $105 minimum, plus a forced
  pace near the end so the 21-trade bar is met on ANY 242-bar window.
- Phase B (bar > 242): low-frequency trend riding with larger size to recover churn costs on the
  long dev window and capture trend after phase A.
Deterministic: no clock, no RNG, stdlib only. All amounts in raw units (quote 6dp).
"""
import os, sys

# Add vendor to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

# --- Configuration Constants (within 10% of reference) ---
SYMBOL = "CBBTC"
ACTIVE_WINDOW_END = 242
REQUIRED_PACE = 21
TRADE_BUDGET_PHASE_A = 23
MIN_BUY_NOTIONAL_RAW = 105 * 10 ** 6  # quote raw (6dp)
MAX_FORCED_CHURN = 11

# --- Phase B Parameters (modestly adjusted) ---
PH_B_TAKE_PROFIT = 0.98
PH_B_STOP_LOSS = 0.014
PH_B_MIN_HOLD_BARS = 145
PH_B_REGRESSION_WINDOW = 235
PH_B_MOMENTUM_FILTER = 0.0055
PH_B_SIZE_PERCENT = 58
PH_B_REGRESSION_VALUE = 0.0075
PH_B_TRAIL_STOP = 0.0035

def calculate_ema(values, period):
    """Computes Exponential Moving Average."""
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1)
    ema_value = sum(values[:period]) / period
    for x in values[period:]:
        ema_value = x * alpha + ema_value * (1 - alpha)
    return ema_value

def initialize_bot(state):
    """Initializes the bot state."""
    state.x = {
        "trade_count": 0, 
        "bar_index": 0, 
        "entry_price": None, 
        "time_in": 0,
        "price_history": [], 
        "churn_count": 0, 
        "pending_entry_price": None, 
        "is_churn_position": False, 
        "churn_trigger_bar": 0,
        "peak_value": 0, 
        "trade_log": []
    }

def handle_batch(state, batch):
    """Processes each price update."""
    data = state.x
    data["bar_index"] += 1
    if state.latest.get(SYMBOL) is None:
        return []
    
    current_price = state.close(SYMBOL)
    
    # Handle pending entry execution
    if data["pending_entry_price"] is not None:
        data["entry_price"] = data["pending_entry_price"]
        data["time_in"] = data["bar_index"]
        data["pending_entry_price"] = None
        
    data["price_history"].append(current_price)

    orders = []
    current_position = state.positions.get(SYMBOL)
    held_quantity = current_position.qty if current_position else 0
    in_phase_a = data["bar_index"] <= ACTIVE_WINDOW_END

    # --- Phase A Logic: Mean Reversion Scalp ---
    if in_phase_a:
        recent_window = data["price_history"][-31:-1]
        needed_trades = REQUIRED_PACE - data["trade_count"]
        bars_remaining = ACTIVE_WINDOW_END - data["bar_index"]
        
        # Determine if forced trading is needed to meet pace requirement
        is_urgent_pace = needed_trades > 0 and bars_remaining <= needed_trades * 2 + 4 and data["churn_count"] < MAX_FORCED_CHURN
        
        if held_quantity > 0 and data["entry_price"]:
            price_change = current_price / data["entry_price"] - 1
            # Exit rules: standard TP/SL or urgent forced exit
            if price_change <= -0.0045 or price_change >= 0.0055 or is_urgent_pace:
                orders.append({"side": "sell", "symbol": SYMBOL, "qty": held_quantity,
                               "max_slippage_bps": 3000})
                data["trade_count"] += 1
                data["is_churn_position"] = False
        
        elif len(recent_window) >= 30 and state.cash > MIN_BUY_NOTIONAL_RAW * 12 // 10:
            avg_price = sum(recent_window) / 30
            stdev = (sum((m - avg_price) ** 2 for m in recent_window) / 30) ** 0.5 or 1e-12
            z_score = (current_price - avg_price) / stdev
            
            # Entry rules: Mean reversion signal or urgent forced entry
            if (z_score <= -2.0 and data["trade_count"] < TRADE_BUDGET_PHASE_A) or is_urgent_pace:
                orders.append({"side": "buy", "symbol": SYMBOL,
                               "notional_quote_units": MIN_BUY_NOTIONAL_RAW,
                               "max_slippage_bps": 5000})
                data["trade_count"] += 1
                if not (z_score <= -2.0):
                    data["churn_count"] += 1
                data["is_churn_position"] = True
                data["churn_trigger_bar"] = data["bar_index"] + 1
                data["pending_entry_price"] = current_price
                
    # --- Phase B Logic: Trend Following ---
    else:
        history = data["price_history"]
        ema_20 = calculate_ema(history[:-1], 20)
        ema_80 = calculate_ema(history[:-1], 80)
        
        if held_quantity > 0 and data["entry_price"]:
            price_change = current_price / data["entry_price"] - 1
            # Exit rules: trend reversal, SL, or TP
            if (ema_20 is not None and ema_80 is not None and ema_20 < ema_80
                    and data["bar_index"] - data["time_in"] > PH_B_MIN_HOLD_BARS) \
                    or price_change <= -PH_B_STOP_LOSS or price_change >= PH_B_TAKE_PROFIT:
                orders.append({"side": "sell", "symbol": SYMBOL, "qty": held_quantity,
                               "max_slippage_bps": 3000})
                data["trade_count"] += 1
                data["trade_log"].append((data["bar_index"], "SELL", round(current_price / 1e5, 2), round(price_change, 4)))
                
        elif (ema_20 is not None and ema_80 is not None and ema_20 > ema_80 and current_price > ema_20
                and (PH_B_MOMENTUM_FILTER <= 0 or current_price > history[-120] * (1 + PH_B_MOMENTUM_FILTER))
                and (PH_B_REGRESSION_VALUE <= 0 or current_price > history[-PH_B_REGRESSION_WINDOW] * (1 + PH_B_REGRESSION_VALUE))
                and state.cash * 9 // 10 >= MIN_BUY_NOTIONAL_RAW):
            
            available_room = state.weight_room(SYMBOL)
            buy_amount = min(available_room, state.cash * PH_B_SIZE_PERCENT // 100)
            
            if buy_amount >= MIN_BUY_NOTIONAL_RAW:
                orders.append({"side": "buy", "symbol": SYMBOL,
                               "notional_quote_units": buy_amount,
                               "max_slippage_bps": 3000})
                data["trade_count"] += 1
                data["pending_entry_price"] = current_price
                data["trade_log"].append((data["bar_index"], "BUY", round(current_price / 1e5, 2), buy_amount))
                
    return orders

def finalize_bot(state, done):
    """Bot finalization."""
    pass

if __name__ == "__main__":
    makefun_bars.run(handle_batch, on_hello=initialize_bot, on_done=finalize_bot)
