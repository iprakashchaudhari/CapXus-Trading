"""Read-only Kotak Neo market-data adapter.

The client is injected so authentication/session setup stays outside this module.
This adapter never places, modifies, or cancels orders.
"""
from __future__ import annotations

import json
from typing import Any


class MarketDataError(RuntimeError):
    pass


def _as_dict(payload: Any) -> dict:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise MarketDataError("Kotak Neo returned non-JSON data") from exc
    if not isinstance(payload, dict):
        raise MarketDataError("Unexpected Kotak Neo response format")
    if str(payload.get("stat", "")).lower() == "not_ok":
        raise MarketDataError(str(payload.get("emsg", "Kotak Neo API request failed")))
    if str(payload.get("status", "")).lower() == "error":
        raise MarketDataError(str(payload.get("message", "Kotak Neo API request failed")))
    return payload


class KotakNeoMarketData:
    """Thin wrapper around the official kotak-neo-python SDK client."""

    ALLOWED_EXCHANGES = {"nse_fo", "bse_fo", "mcx_fo"}

    def __init__(self, client: Any):
        self._client = client

    def expiries(self, underlying: str, exchange: str = "nse_fo") -> list[str]:
        self._validate(underlying, exchange)
        data = _as_dict(self._client.expiries(exchange=exchange, underlying=underlying))
        values = data.get("expiries")
        if not isinstance(values, list):
            raise MarketDataError("Expiry list missing in Kotak Neo response")
        return [str(value) for value in values]

    def option_chain(
        self,
        underlying: str,
        exchange: str = "nse_fo",
        expiry: str | None = None,
        count: int = 40,
    ) -> dict:
        self._validate(underlying, exchange)
        if count < 10 or count % 10:
            raise ValueError("count must be a positive multiple of 10")
        payload = self._client.option_chain(
            exchange=exchange,
            underlying=underlying,
            expiry=expiry,
            instrument_type="option",
            count=count,
        )
        data = _as_dict(payload)
        if "data" not in data or not isinstance(data["data"], dict):
            raise MarketDataError("Option-chain data missing in Kotak Neo response")
        return data["data"]

    @staticmethod
    def _validate(underlying: str, exchange: str) -> None:
        if not underlying or not underlying.strip():
            raise ValueError("underlying is required")
        if exchange not in KotakNeoMarketData.ALLOWED_EXCHANGES:
            raise ValueError("Unsupported F&O exchange segment")
