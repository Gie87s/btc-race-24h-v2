# Refined Pullback BTC Race Bot

## Strategy Description (Iteration 7)
This bot implements the proven reference strategy logic, refactored for clarity and compliance with trade guardrails.

- **Phase A (Bar <= 242)**: Mean-reversion scalping using Z-score (31-bar window).
- **Phase B (Bar > 242)**: Trend-aligned pullback strategy (EMA20 > EMA80) with momentum and regression filters.
- **Trade Guardrails**: Optimized to meet race window requirements (>21 trades).

## Implementation Details
- **Language**: Python 3.13 (standard library only).
- **SDK**: Vendored `makefun_bars` shim.
- **Deterministic**: No network access, no wall clock, and seeded logic.
