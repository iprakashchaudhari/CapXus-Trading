# GROW MORE — Risk Policy

## Confirmed limits
- Maximum capital allocation: 80% of available account capital.
- Maximum deployed capital: ₹10,00,000.
- Daily loss stop: 10% threshold; once reached, block all new entries and require an explicit session reset.

## Not yet safe to automate
The requested "3% minimum SL per trade" and "5% loss per trade" need an exact base:
- option premium,
- position market value,
- deployed capital, or
- total account equity.

A stop distance and a maximum monetary loss are different controls. The system must calculate both separately after the user confirms their definitions.

## Mandatory order gate
Before any order is sent, verify:
1. Trading mode is PAPER.
2. Instrument is allowed and contract metadata is current.
3. Available capital and 80% allocation ceiling.
4. ₹10,00,000 absolute deployment ceiling.
5. Per-trade loss budget and stop-loss price are defined.
6. Daily realized + unrealized loss remains below the daily stop.
7. Quantity is a valid exchange lot multiple.
8. Duplicate-order protection and kill switch are active.

If any check fails or data is stale, reject the order.

## Live trading
Live trading must remain disabled until broker authentication, market data, order lifecycle, reconciliation, disconnect handling, and risk controls pass tests. Never commit credentials or TOTP secrets to Git.
