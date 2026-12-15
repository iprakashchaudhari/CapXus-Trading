# Project Status

## Completed
- GitHub repository and project scaffold.
- Android dashboard with capital calculator and paper-only status.
- SMC/ICT research building blocks for structure break and fair value gaps.
- Risk engine calculates allocation as 80% of account capital, capped at ₹10,00,000.
- Per-trade stop-loss budget: 3% of actual deployed trade capital.
- Hard maximum loss per trade: 5% of actual deployed trade capital.
- Daily loss lock: 10% of permitted trading allocation.
- Automated tests for risk calculations and basic strategy building blocks.

## In progress
- Android APK build and automated test workflows.
- Kotak Neo market-data adapter design.
- Backtesting and paper-trading execution simulator.
- Complete SMC/ICT rule definitions and signal validation.

## Current safety state
PAPER TRADING ONLY. Live order placement is not authorized or enabled. Market data is not connected; scanner outputs must not be treated as live trade signals.


## Latest market-data work
- Added read-only Kotak Neo SDK adapter for expiries and option-chain endpoints.
- Added a configurable stock F&O watchlist scanner; results are liquidity-sorted and explicitly marked WATCH ONLY.
- Added mocked tests for the API adapter and scanner.
- Added Termux setup instructions and environment-variable handling.
- Still awaiting the user's Kotak Neo API application/token and first successful API response.
- Scanner currently runs in Termux; Android APK is not yet connected to this Python service.
