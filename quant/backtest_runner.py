"""CLI runner to backtest real historical XAUUSD (Gold) and BTC-USD market data."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    for symbol, filename in [("XAUUSD (Gold)", "xauusd_daily.csv"), ("BTC-USD", "btc_usd_daily.csv")]:
        candles = load_ohlcv_csv(data_dir / filename)
        stats, trades = run_trend_momentum_bot(candles, symbol=symbol)
        print(f"=== BACKTEST REPORT: {symbol} ===")
        print(json.dumps(asdict(stats), indent=2))
        print(f"Last 2 trades: {[asdict(t) for t in trades[-2:]]}\n")


if __name__ == "__main__":
    main()
