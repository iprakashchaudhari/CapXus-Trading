""""Read-only Kotak Neo REST session, NSE F&O master and quote client."""
from __future__ import annotations

import os
from getpass import getpass
from pathlib import Path

import requests


BASE_URL = "https://mis.kotaksecurities.com"


class KotakRESTError(RuntimeError):
    pass


class KotakREST:
    def __init__(self, consumer_key: str, mobile: str, ucc: str):
        self.consumer_key = consumer_key
        self.mobile = mobile
        self.ucc = ucc
        self.base_url = None
        self.session = requests.Session()
        self.headers = {
            "Authorization": consumer_key,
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
            data = first.json().get("data", {})
        except ValueError as exc:
            raise KotakRESTError("TOTP login returned invalid JSON.") from exc
        if first.status_code != 200 or data.get("status") != "success":
            raise KotakRESTError("TOTP login failed; HTTP " + str(first.status_code))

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
            validated = second.json().get("data", {})
        except ValueError as exc:
            raise KotakRESTError("MPIN validation returned invalid JSON.") from exc
        if second.status_code != 200 or validated.get("status") != "success":
            raise KotakRESTError("MPIN validation failed; HTTP " + str(second.status_code))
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
