# WHITE KNIGHT CAPITAL — GROW MORE

Android-first options trading assistant for the Indian market, designed around Kotak Neo integration.

## Current development stage
This repository is being prepared for a safe, testable build. The first release must run in **paper-trading mode only**. Live order placement must remain disabled until broker integration, strategy rules, risk limits, and end-to-end tests are verified.

## Agreed product direction
- Product: WHITE KNIGHT CAPITAL
- Strategy name: GROW MORE
- Platform: Android-first
- Broker target: Kotak Neo
- Market focus: Indian stock options (confirm instruments and expiry handling before live use)
- Capital allocation ceiling: use no more than 80% of available capital
- Deployment cap: never deploy more than ₹10,00,000, regardless of account size
- Daily loss guard: stop new entries after a 10% daily loss threshold is reached

## Risk rules requiring final confirmation
The conversation mentioned a 3% minimum stop-loss setting and also a 5% per-trade loss limit. These are not necessarily the same thing. They must be defined precisely (percentage of option premium, position value, deployed capital, or total account equity) before enabling live orders. Until then, the app must block live trading.

## Safety requirements
1. Paper trading is the default and only enabled mode in the initial build.
2. Never store Kotak Neo passwords, MPIN, TOTP seeds, access tokens, or API secrets in source code or the APK.
3. Broker credentials must be entered securely and must not be logged.
4. Every order must pass capital-allocation, position-size, stop-loss, and daily-loss checks.
5. Add a kill switch and a clear emergency stop.
6. No claim of guaranteed returns. Options trading can lose the entire premium and may incur slippage.

## Repository layout
- `android/`: Android application
- `engine/`: strategy and risk-control logic
- `docs/`: setup, strategy, and release notes
- `.github/workflows/`: automated build and test workflows

## Build status
Initial project scaffold. No live broker orders are enabled. APK generation will be added after the Android project and tests are in place.
