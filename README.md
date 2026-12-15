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


## Kotak Neo read-only option scanner

The first market-data integration uses the official Kotak Neo Python SDK (`kotakneoapi`). It reads option-chain data only; it does not place or manage orders.

### Install on Android / Termux

```bash
pkg update
pkg install python
cd ~/CapXus-Trading
python -m pip install -r requirements.txt
```

Create an API application in the Kotak Neo API Dashboard and set the API token in the Termux session without committing it to Git:

```bash
export KOTAK_CONSUMER_KEY='PASTE_YOUR_API_TOKEN_HERE'
export KOTAK_ENVIRONMENT='prod'
```

Copy the example watchlist before editing:

```bash
cp config/watchlist.example.json config/watchlist.json
```

Run the read-only scanner:

```bash
python -m scripts.run_scanner config/watchlist.json
```

The watchlist contains example F&O underlyings. Kotak Neo validates each symbol against its current contracts; remove any symbol that is not available in your account/API universe. The scanner sorts returned CE/PE contracts by traded volume and open interest and labels them WATCH ONLY. It does not create a CALL/PUT recommendation or send an order.

### Security and limitations

- Never paste API token, MPIN, TOTP seed, session token or SID into GitHub files, screenshots, or chat.
- Keep API token only in the local Termux environment; unset it after use with `unset KOTAK_CONSUMER_KEY`.
- API key / application creation and a successful read-only API response are still required before market data can be considered connected.
- The Android APK is not yet wired to this Python scanner. This scanner currently runs in Termux; Android-to-backend integration is a later step.
- Paper trading only. Live order placement remains disabled.
