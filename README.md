# WHITE KNIGHT CAPITAL — GROW MORE

Android-first Indian stock-options research scanner using Kotak Neo REST market-data endpoints.

## Safety status
- Read-only market data; no place/modify/cancel order endpoint exists in this build.
- PAPER / WATCH ONLY. Scanner output is not a CALL/PUT recommendation.
- Do not store credentials, TOTP, MPIN, SID or session tokens in GitHub or source files.

## Risk policy
- Maximum trading allocation: 80% of available account capital, capped at ₹10,00,000.
- Maximum stop-loss per trade: 3% of the capital deployed in that trade.
- Daily loss lock: 10% of the permitted trading allocation.
- These are configured guardrails, not evidence of strategy profitability. Live trading remains disabled.

## Termux setup
Install runtime dependencies (use the active Termux Python environment):

```bash
pkg update
pkg install python python-requests -y
cd ~/CapXus-Trading
python -m pip install requests
```

Set the three Kotak values in the Termux shell. Do not share them in chat or commit them:

```bash
export NEO_CONSUMER_KEY='YOUR_CONSUMER_KEY'
export NEO_MOBILE_NUMBER='YOUR_REGISTERED_MOBILE'
export NEO_UCC='YOUR_UCC'
```

Copy and edit the example watchlist:

```bash
cp config/watchlist.example.json config/watchlist.json
```

Run the read-only scanner:

```bash
python -m scripts.run_scanner config/watchlist.json
```

The program securely prompts for the current TOTP and MPIN using hidden input. It downloads the latest NSE F&O master and, by default, discovers every unique underlying that has both stock futures and stock options. It then selects the nearest common expiry, uses the stock future LTP as an approximate ATM reference, and requests the ATM CE and PE quotes for each underlying. Set `\"scan_all_fno\": false` in the config to use only the configured `symbols` watchlist.

## Important limitations
- A stock-future LTP is used as an approximate ATM reference; it is not a cash-market spot quote.
- Only the nearest ATM CE/PE contracts are quoted per underlying to limit API requests. All-stock scans can take several minutes because historical-candle requests are paced to reduce broker throttling. This is not a full option-chain analytics engine.
- Market data, contract metadata, expiry conversion, lot sizes and quote freshness must be independently validated before any paper-strategy evaluation.
- The Android APK is not yet connected to this Python scanner.
