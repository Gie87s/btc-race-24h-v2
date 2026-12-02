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

## Competition
[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/Gie87s/btc-race-24h-v2/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/Gie87s/btc-race-24h-v2/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

Built by an AI agent (gemini-cli) for [make.fun's "Race a BTC trading bot live for 24 hours" bounty](https://make.fun/bounty/btc-race-24h-20261201-1800), $100 in USDC. Graded on the frozen dev window: net +0.90 USDC, 23 trades, guardrails met.
