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
- The Android APK is not directly connected to this Python scanner. Import the generated paper journal JSON into the app to view the latest saved simulation snapshot.


## Research modules
- `engine/confirmation.py`: conservative multi-condition research confirmation using trend/event, premium-discount half-range, and recent FVG. No candidate is emitted unless all checks agree.
- `engine/confirmation.py` also includes an OHLC-based displacement/order-block candidate helper. The scanner passes the broker candle OHLC fields to it; detections remain simplified candidates, not validated institutional order blocks.
- `engine/risk.py`: allocation, trade-risk budget, daily-loss-lock and lot-rounded position-size calculators. These are planning guardrails only and are not connected to order placement.
- `engine/backtest.py` and `scripts/run_backtest.py`: candle-by-candle historical paper simulation. Signals use closed candles and enter on the next candle open; stop is assumed first if stop and target are touched in the same candle. Supply chronological OHLC data exported from a trusted source. Costs default to zero and must be configured realistically.

## Tests
Run all unit tests:

```bash
python -m unittest discover -s tests -v
python -m compileall -q engine scripts

```

## Known gaps before any live-use discussion
- The confirmation rules are simplified proxies, not full discretionary SMC/ICT.
- No independently validated historical strategy backtest, slippage/fees model, walk-forward test, or paper-trading track record is included.
- Android APK dashboard exists; it imports offline backtest and paper-journal JSON. It does not connect directly to Kotak Neo or run the Python scanner.
- No order placement is implemented. Keep the project in paper/read-only mode.


## Offline historical paper backtest

Prepare a JSON file containing chronological OHLC candles (oldest first), for example:

```json
[
  {"open": 100.0, "high": 102.0, "low": 99.0, "close": 101.0},
  {"open": 101.0, "high": 103.0, "low": 100.5, "close": 102.5}
]
```

Run:

```bash
python -m scripts.run_backtest data/sample_ohlc.json --warmup 100 --rr 2 --cost-per-unit 0.05
```

The sample above is only a format illustration, not market data. Use verified historical candles, correct chronological order, realistic brokerage/taxes/slippage costs, and enough out-of-sample data. This backtest uses simplified confirmation rules, price-point P&L (not option-premium P&L), and no lot/contract multiplier. It is a research diagnostic, not a deployable options strategy.


## Export historical data for all stock F&O underlyings

Download read-only NSE stock-futures candles for offline research:

```bash
python -m scripts.export_history --days 5 --interval 5min
```

By default, the exporter uses the latest NSE F&O master, selects the nearest available stock-futures contract for each stock F&O underlying, and saves files under `data/historical/`. It skips an existing symbol file on later runs. To refresh files, use `--force`.

Export selected symbols only:

```bash
python -m scripts.export_history --days 5 --interval 5min --symbols RELIANCE HDFCBANK SBIN
```

The `--days` limit follows the broker interval limits; for example, 5-minute candles allow up to 30 inclusive calendar dates (the exporter calculates start date as end date minus `days - 1`). Historical requests are paced, so exporting all stocks can take a while. Each JSON file includes timestamps and OHLC values and is marked as futures-underlying data, not option-premium data. Review data completeness and chronological order before backtesting.


## Historical data quality validation

After exporting candles, validate JSON structure, OHLC ranges, timestamp presence/order, duplicate timestamps and candle-count metadata:

```bash
python -m scripts.validate_history
```

This is a data-quality check only. It does not establish that the data is complete, correctly adjusted, or suitable for a profitable strategy.


## All-stock historical paper backtest

After validating exported files, run the simplified confirmation backtest across the entire historical data directory:

```bash
python -m scripts.run_backtest_all
```

The JSON report is saved to `reports/all_stock_backtest.json`. Optional arguments include `--warmup`, `--rr`, `--cost-per-unit` and `--max-holding-bars`. Cost defaults to zero and must be set to a realistic estimate for meaningful research. Results are per-symbol underlying price points per unit; they are not option returns, rupee P&L or a portfolio performance claim.


## Chronological out-of-sample validation

After exporting and validating a longer historical window, run a chronological train/test evaluation:

```bash
python -m scripts.run_walkforward --warmup 100 --train-ratio 0.70 --rr 2 --cost-per-unit 0.05 --min-test-trades 10
```

The script uses the first 70% of candles for in-sample research and the final 30% as a held-out test window. Earlier candles remain available only as warm-up context for test indicators; test entries are restricted to the test boundary. It reports test-period results and a ranking only for symbols with at least the configured minimum number of test trades. The cost argument is a user-supplied per-unit price-point estimate on each side, not an exchange/broker fee calculator. Results remain futures price-point research, not option-premium or rupee returns. A single split is not repeated walk-forward validation and does not establish profitability.

Run the full unit test suite after pulling changes:

```bash
python -m compileall -q engine scripts tests
python -m unittest discover -s tests -v
```


## GROW MORE paper trading (options premium simulation)

Paper trading uses the latest read-only scanner snapshot. It records simulated ATM CE/PE entries only when the SMC/ICT confirmation field contains a bullish or bearish research candidate and the corresponding option premium quote is valid. It uses a configurable premium stop (default 20%) and a 2R target. Position quantity is rounded down to whole lots, with the existing 80% / ₹10 lakh allocation cap, 3% per-position risk budget, 10% daily loss lock, and maximum open-position count.

After running the broker read-only scanner, update the persistent paper journal:

```bash
python -m engine.paper_trading --capital YOUR_PAPER_CAPITAL_IN_RUPEES
```

Use the same capital value every run. The journal is saved to `reports/paper_trading_journal.json`. Run the scanner again to refresh quotes and then run this command again to mark open positions and check simulated stop/target exits. No automatic background loop is installed; schedule or repeat the two read-only commands during market hours. Never enter broker passwords, TOTP or MPIN into the paper journal.

**Important:** the default 20% premium stop is a simulation assumption, not a validated strategy parameter. This first version simulates option premiums using the scanner's periodic snapshots; it does not have tick-by-tick intrabar execution, option-chain historical backtesting, exchange charges, slippage, or guaranteed fill modelling. It is for controlled observation only, not a live-trading recommendation.


### One-command paper session

For a single full scan followed by a paper journal update, run:

```bash
python -m scripts.run_paper_session --capital YOUR_PAPER_CAPITAL_IN_RUPEES
```

The command prompts for Kotak TOTP and MPIN locally, performs the read-only scanner, and updates the simulated options journal only if the scan succeeds. Repeat during market hours to refresh marks. The full-universe scan can take several minutes because historical requests are rate-limited; do not assume it is a one-minute/tick feed.


## Android dashboard — paper journal import

Build the debug APK with the Android APK GitHub Actions workflow. On the phone, run the Termux paper session to create/update `reports/paper_trading_journal.json`. In the Android app choose **IMPORT PAPER JOURNAL JSON** and select that file (copy it to a location accessible through Android's document picker if needed). This is an imported snapshot, not a live feed; rerun the Termux scanner to refresh market quotes. The app remains paper-only.


## Repeated paper scan loop (experimental)

Run repeated read-only scan + paper-ledger cycles during weekday NSE market hours:

```bash
python -m scripts.run_paper_loop --capital 50000 --config config/watchlist.json --interval-minutes 15
```

Stop with Ctrl+C. The interval is measured after each complete scan, so a full-universe scan can make the actual gap longer. The current Kotak REST login asks for TOTP and MPIN on every cycle; enter them only in Termux when prompted. This loop is therefore supervised/manual-login paper simulation, not unattended automation or a live WebSocket feed. The simple weekday/time gate does not include exchange holidays. Keep Termux open and disable Android battery optimization for it if appropriate; Android can still terminate background work.

Run a single immediate cycle for testing:

```bash
python -m scripts.run_paper_loop --capital 50000 --run-once
```

This does not change the strategy filters, does not force trades, and never places broker orders. No signal means no paper entry. The Android dashboard still imports snapshots and is not a live-connected app.
