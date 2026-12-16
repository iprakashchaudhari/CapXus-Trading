"""Validate exported historical OHLC JSON files without broker access."""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime
from pathlib import Path


def _time_key(value):
    text = str(value).strip()
    try:
        return (0, float(text))
    except ValueError:
        pass
    try:
        return (1, datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def validate_file(path: Path) -> dict:
    issues = []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"file": path.name, "status": "INVALID", "candles": 0,
                "issues": [f"JSON read error: {exc}"]}

    candles = payload.get("candles") if isinstance(payload, dict) else None
    if not isinstance(candles, list):
        return {"file": path.name, "status": "INVALID", "candles": 0,
                "issues": ["Missing candles list"]}

    if payload.get("candles_count") != len(candles):
        issues.append("candles_count metadata does not match list length")

    previous_key = None
    seen = set()
    for index, candle in enumerate(candles):
        if not isinstance(candle, dict):
            issues.append(f"candle {index}: not an object")
            continue
        try:
            values = {key: float(candle[key]) for key in ("open", "high", "low", "close")}
            if not all(math.isfinite(value) for value in values.values()):
                raise ValueError("non-finite OHLC value")
            o, h, low, close = (values[k] for k in ("open", "high", "low", "close"))
            if h < max(o, low, close) or low > min(o, h, close):
                issues.append(f"candle {index}: invalid OHLC range")
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            issues.append(f"candle {index}: invalid OHLC ({exc})")

        timestamp = candle.get("timestamp")
        if timestamp is None or str(timestamp).strip() == "":
            issues.append(f"candle {index}: missing timestamp")
        else:
            key = _time_key(timestamp)
            if key is None:
                issues.append(f"candle {index}: unrecognized timestamp format")
            else:
                if key in seen:
                    issues.append(f"candle {index}: duplicate timestamp")
                if previous_key is not None and key < previous_key:
                    issues.append(f"candle {index}: timestamps not chronological")
                seen.add(key)
                previous_key = key

    return {"file": path.name, "status": "OK" if not issues else "INVALID",
            "candles": len(candles), "issues": issues}


def validate_directory(directory: Path, pattern: str = "*_5min.json") -> dict:
    files = sorted(directory.glob(pattern))
    results = [validate_file(path) for path in files]
    invalid = sum(item["status"] != "OK" for item in results)
    return {
        "files_checked": len(files),
        "valid_files": len(files) - invalid,
        "invalid_files": invalid,
        "total_candles": sum(item["candles"] for item in results),
        "results": [item for item in results if item["status"] != "OK"],
        "label": "DATA QUALITY CHECK ONLY — NOT A TRADE SIGNAL",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate exported historical OHLC files")
    parser.add_argument("--directory", default="data/historical")
    parser.add_argument("--pattern", default="*_5min.json")
    args = parser.parse_args()
    report = validate_directory(Path(args.directory), args.pattern)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("PAPER / READ-ONLY — NO ORDERS PLACED")
    return 1 if report["invalid_files"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
