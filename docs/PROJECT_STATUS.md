# WHITE KNIGHT CAPITAL — GROW MORE project status

Last reviewed: 2026-12-16

## Implemented in the repository
- Android dashboard with ₹ capital/risk calculator and paper-only safety labels.
- Android import of offline historical backtest JSON.
- Android import of the Termux paper-trading journal JSON (simulated open/closed positions, P&L snapshot and daily-loss-lock state).
- Kotak Neo read-only market-data adapter and stock F&O scanner code.
- SMC/ICT research building blocks: swing structure, BOS/CHOCH proxy, liquidity-sweep checks, FVG and confirmation filters.
- Offline underlying-candle backtest, all-symbol backtest, history validation and chronological holdout evaluation scripts.
- Paper options ledger using periodic read-only option premium snapshots.
- Automated Python tests and GitHub Actions Android debug APK build.

## Verified in CI as of the restored baseline
- Python test workflow passed on commit `8deb48db908c288eba6fe757ea4e4823e5e1427d`.
- Android debug APK workflow passed on the same baseline commit.
- The Android APK and Python workflows must be rerun for subsequent commits; a prior green build does not certify later changes.

## Not yet verified / remaining work
- Confirm the user's newly created Kotak Neo application credentials work with a real read-only API login. Credentials, TOTP and MPIN must only be entered locally in Termux.
- Run a successful fresh all-stock scan and verify quote freshness, symbol coverage, contract/lot-size mapping and option quote validity.
- Run the updated Android build and install/test the APK on the user's Android device, including importing a real paper journal.
- Run longer history with realistic brokerage, taxes, spread and slippage assumptions; perform repeated out-of-sample / walk-forward tests.
- Observe multiple market sessions in paper mode and reconcile entries/exits against actual option quotes.
- Android does not directly connect to Kotak Neo or run the Python scanner. The app currently imports report/journal JSON exported by the Termux workflow.
- No continuous background scanner, guaranteed fills, historical option-premium backtest, or live order execution is implemented.

## Safety and interpretation
- PAPER / READ-ONLY ONLY. No broker order placement is implemented or authorized.
- A research candidate is not a trade recommendation. No 90% win rate or profit is promised.
- Current SMC/ICT rules are simplified mechanical proxies and require independent validation.
- Existing underlying-futures backtests are not option-premium returns, rupee P&L, or evidence of profitability.
- The paper ledger uses periodic snapshots, a configurable assumed premium stop (default 20%) and 2R target. It cannot model tick-by-tick execution, intrabar path, slippage, spread, fees or guaranteed fills.
- Keep broker credentials, TOTP, MPIN, session tokens and private account identifiers out of GitHub, source files, reports and chat.
