"""Read-only Kotak Neo REST session, NSE F&O master, quotes and candles."""
from __future__ import annotations

import os
import time
from getpass import getpass
from pathlib import Path

import requests


BASE_URL = "https://mis.kotaksecurities.com"


class KotakRESTError(RuntimeError):
    pass


def _normalize_mobile(value: str) -> str:
    """Kotak Neo expects the registered Indian mobile number with +91."""
    raw = (value or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 10:
        return "+91" + digits
    if len(digits) == 12 and digits.startswith("91"):
        return "+" + digits
    if raw.startswith("+") and len(digits) >= 10:
        return "+" + digits
    raise KotakRESTError(
        "Mobile number format is invalid. Enter the registered 10-digit "
        "Indian mobile number; the client adds +91 automatically."
    )


def _api_error(response, step: str) -> str:
    """Return a useful API error without printing request credentials."""
    try:
        body = response.json()
    except ValueError:
        body = {}
    message = ""
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, list) and error and isinstance(error[0], dict):
            message = str(error[0].get("message") or error[0].get("description") or "")
        elif isinstance(error, dict):
            message = str(error.get("message") or error.get("description") or "")
        message = message or str(
            body.get("message") or body.get("emsg") or body.get("description") or ""
        )
        fault = body.get("fault")
        if not message and isinstance(fault, dict):
            message = str(fault.get("message") or "")
        data = body.get("data")
        if not message and isinstance(data, dict):
            message = str(data.get("message") or data.get("emsg") or "")
    suffix = f" — {message[:240]}" if message else ""
    return f"{step} failed; HTTP {response.status_code}{suffix}"


class KotakREST:
    """Read-only REST client. No order endpoints are implemented."""

    HISTORICAL_INTERVALS = {"1min": 30, "3min": 30, "5min": 30,
                             "10min": 60, "15min": 60, "30min": 90,
                             "60min": 90, "D": 180, "W": 180}

    def __init__(self, consumer_key: str, mobile: str, ucc: str):
        self.consumer_key = consumer_key.strip()
        self.mobile = _normalize_mobile(mobile)
        self.ucc = ucc.strip().upper()
        self.base_url = None
        self.session = requests.Session()
        self._last_historical_request = 0.0
        self.headers = {
            "Authorization": self.consumer_key,
            "neo-fin-key": "neotradeapi",
            "Content-Type": "application/json",
        }

    @classmethod
    def from_environment(cls):
        names = ("NEO_CONSUMER_KEY", "NEO_MOBILE_NUMBER", "NEO_UCC")
        values = {name: os.getenv(name) for name in names}
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise KotakRESTError("Missing environment variables: " + ", ".join(missing))
        return cls(values[names[0]], values[names[1]], values[names[2]])

    def login(self):
        totp = getpass("Enter current 6-digit TOTP: ").strip()
        if len(totp) != 6 or not totp.isdigit():
            raise KotakRESTError("Invalid TOTP format.")
        first = self.session.post(
            BASE_URL + "/login/1.0/tradeApiLogin",
            headers=self.headers,
            json={"mobileNumber": self.mobile, "ucc": self.ucc, "totp": totp},
            timeout=20,
        )
        try:
            first_body = first.json()
        except ValueError as exc:
            raise KotakRESTError("TOTP login returned invalid JSON.") from exc
        data = first_body.get("data", {}) if isinstance(first_body, dict) else {}
        if first.status_code not in (200, 201) or data.get("status") != "success":
            raise KotakRESTError(_api_error(first, "TOTP login"))

        mpin = getpass("Enter your 6-digit MPIN: ").strip()
        if len(mpin) != 6 or not mpin.isdigit():
            raise KotakRESTError("Invalid MPIN format.")
        validate_headers = dict(self.headers)
        validate_headers["sid"] = data["sid"]
        validate_headers["Auth"] = data["token"]
        second = self.session.post(
            BASE_URL + "/login/1.0/tradeApiValidate",
            headers=validate_headers,
            json={"mpin": mpin},
            timeout=20,
        )
        try:
            second_body = second.json()
        except ValueError as exc:
            raise KotakRESTError("MPIN validation returned invalid JSON.") from exc
        validated = second_body.get("data", {}) if isinstance(second_body, dict) else {}
        if second.status_code not in (200, 201) or validated.get("status") != "success":
            raise KotakRESTError(_api_error(second, "MPIN validation"))
        self.base_url = validated.get("baseUrl")
        if not self.base_url:
            raise KotakRESTError("Trading base URL missing in session response.")
        print("Kotak Neo read-only session ready.")

    def download_nse_fo_master(self, destination="nse_fo_master.csv"):
        if not self.base_url:
            raise KotakRESTError("Login first.")
        response = self.session.get(
            self.base_url.rstrip("/") + "/script-details/1.0/masterscrip/file-paths",
            headers={"Authorization": self.consumer_key},
            timeout=20,
        )
        response.raise_for_status()
        paths = response.json().get("data", {}).get("filesPaths", [])
        csv_url = next(
            (item for item in paths if "/nse_fo" in item.lower() and item.lower().endswith(".csv")),
            None,
        )
        if not csv_url:
            raise KotakRESTError("NSE F&O master CSV not found.")
        file_response = self.session.get(csv_url, timeout=30)
        file_response.raise_for_status()
        path = Path(destination)
        path.write_bytes(file_response.content)
        return path

    def quote(self, token):
        if not self.base_url:
            raise KotakRESTError("Login first.")
        url = (
            self.base_url.rstrip("/")
            + "/script-details/1.0/quotes/neosymbol/nse_fo|"
            + str(token)
            + "/ltp"
        )
        response = self.session.get(
            url,
            headers={"Authorization": self.consumer_key, "Content-Type": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, list) and payload and isinstance(payload[0], dict):
            return payload[0]
        if isinstance(payload, dict):
            raise KotakRESTError(str(payload.get("emsg") or payload.get("message") or "Quote data missing."))
        raise KotakRESTError("Unexpected quote response format.")

    def historical_candles(self, token, from_date: str, to_date: str,
                           interval: str = "5min", exchange: str = "nse_fo"):
        """Fetch read-only OHLCV candles with pacing and bounded 429 retries."""
        if not self.base_url:
            raise KotakRESTError("Login first.")
        if interval not in self.HISTORICAL_INTERVALS:
            raise ValueError("Unsupported historical interval.")
        from datetime import date
        try:
            start, end = date.fromisoformat(from_date), date.fromisoformat(to_date)
        except ValueError as exc:
            raise ValueError("Dates must use YYYY-MM-DD.") from exc
        if end < start:
            raise ValueError("to_date cannot be earlier than from_date.")
        if (end - start).days > self.HISTORICAL_INTERVALS[interval]:
            raise ValueError("Date range exceeds Kotak's documented limit for this interval.")
        if exchange not in {"nse_cm", "nse_fo", "bse_cm", "bse_fo"}:
            raise ValueError("Unsupported historical exchange segment.")

        # Space historical-data requests to reduce the chance of broker throttling.
        wait_for_slot = 3.0 - (time.monotonic() - self._last_historical_request)
        if wait_for_slot > 0:
            time.sleep(wait_for_slot)

        url = self.base_url.rstrip("/") + "/market-data/1.0/historical/details"
        params = {
            "neosymbol": f"{exchange}|{token}",
            "fromdate": from_date,
            "todate": to_date,
            "interval": interval,
        }
        for attempt in range(4):
            self._last_historical_request = time.monotonic()
            response = self.session.get(
                url,
                headers={"Authorization": self.consumer_key, "Content-Type": "application/json"},
                params=params,
                timeout=30,
            )
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After", "")
                try:
                    delay = max(5.0, min(float(retry_after), 60.0))
                except (TypeError, ValueError):
                    delay = 5.0 * (2 ** attempt)
                time.sleep(delay)
                continue
            if not response.ok:
                raise KotakRESTError(_api_error(response, "Historical candle request"))
            break

        try:
            payload = response.json()
        except ValueError as exc:
            raise KotakRESTError("Historical API returned invalid JSON.") from exc
        if not isinstance(payload, dict) or str(payload.get("status", "")).lower() != "success":
            fault = payload.get("fault", {}) if isinstance(payload, dict) else {}
            message = fault.get("message") if isinstance(fault, dict) else None
            raise KotakRESTError("Historical candle request failed" + (f": {message}" if message else "."))
        data = payload.get("data") or {}
        candles = data.get("candles") if isinstance(data, dict) else None
        if not isinstance(candles, list):
            raise KotakRESTError("Historical response has no candle array.")
        return candles
