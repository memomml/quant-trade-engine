"""CLI runner to generate or load historical OHLCV data and print full backtest stats."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def main() -> None:
    data_path = Path(__file__).resolve().parent.parent / "data" / "btc_usd_daily.csv"
    candles = load_ohlcv_csv(data_path)
    stats, trades = run_trend_momentum_bot(candles, symbol="BTC-USD")
    print("=== BACKTEST REPORT ===")
    print(json.dumps(asdict(stats), indent=2))
    print(f"Sample last 3 trades: {[asdict(t) for t in trades[-3:]]}")


if __name__ == "__main__":
    main()
