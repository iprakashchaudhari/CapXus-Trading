# GROW MORE — Risk Policy

## Confirmed calculation bases
All percentage controls below use the trading allocation / deployed trade capital, not total account equity.

- Trading allocation: 80% of total account capital, capped at ₹10,00,000.
- Per-trade stop-loss budget: 3% of the actual capital deployed in that trade.
- Hard maximum loss per trade: 5% of the actual capital deployed in that trade.
- Daily loss lock: 10% of the permitted trading allocation (the 80% fund, subject to the ₹10,00,000 cap). Block all new entries when reached.

## Example
For a ₹5,00,000 account:
- Permitted trading allocation = ₹4,00,000.
- Daily loss lock = ₹40,000.
- If ₹50,000 is deployed in one trade: 3% stop-loss budget = ₹1,500; 5% hard per-trade loss cap = ₹2,500.

The 3% stop-loss budget is the tighter entry-level threshold; the 5% figure is the absolute per-trade loss ceiling. Actual option quantity, lot size, premium, slippage and charges must be considered before approving a trade.

## Mandatory order gate
Before any order is sent, verify:
1. Trading mode is PAPER.
2. Instrument is allowed and contract metadata is current.
3. Available capital and 80% allocation ceiling.
4. ₹10,00,000 absolute deployment ceiling.
5. Proposed stop-loss amount is positive and within the 3% budget and 5% hard cap.
6. Daily loss so far is below 10% of permitted trading allocation.
7. Quantity is a valid exchange lot multiple.
8. Duplicate-order protection and kill switch are active.

If any check fails or data is stale, reject the order.

## Live trading
Live trading must remain disabled until broker authentication, market data, order lifecycle, reconciliation, disconnect handling, slippage/charges and risk controls pass tests. Never commit credentials or TOTP secrets to Git.
