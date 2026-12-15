"""Run a read-only Kotak Neo stock option-chain scan.

Set KOTAK_CONSUMER_KEY in the environment; never paste API keys into source files.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from engine.kotak_market_data import KotakNeoMarketData
from engine.stock_option_scanner import scan_option_chain


def main() -> int:
    token = os.environ.get("KOTAK_CONSUMER_KEY")
    if not token:
        print("Missing KOTAK_CONSUMER_KEY environment variable.", file=sys.stderr)
        return 2

    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("config/watchlist.example.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    try:
        from neo_api_client import NeoAPI
    except ImportError:
        print("Install the official SDK first: pip install kotakneoapi", file=sys.stderr)
        return 2

    client = NeoAPI(consumer_key=token, environment=os.environ.get("KOTAK_ENVIRONMENT", "prod"))
    market_data = KotakNeoMarketData(client)
    exchange = config.get("exchange", "nse_fo")
    count = int(config.get("option_chain_count", 40))
    min_volume = int(config.get("min_option_volume", 1))

    output = []
    for symbol in config.get("symbols", []):
        try:
            contracts = scan_option_chain(
                market_data, symbol, exchange, count=count, min_volume=min_volume
            )
            output.append({
                "underlying": symbol,
                "status": "OK",
                "contracts": [item.__dict__ for item in contracts],
            })
        except Exception as exc:
            output.append({"underlying": symbol, "status": "ERROR", "error": str(exc)})

    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
