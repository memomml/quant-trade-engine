"""CLI runner to backtest real historical XAUUSD (Gold) & BTC-USD across 1D Swing and 1H Intraday."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    configs = [
        ("XAUUSD 1D Swing", "xauusd_daily.csv", 20, 50, 2.2, 1.55),
        ("BTC-USD 1D Swing", "btc_usd_daily.csv", 20, 50, 2.2, 1.55),
        ("XAUUSD 1H Intraday", "xauusd_1h.csv", 20, 50, 3.0, 1.55),
    ]
    for label, filename, fast, slow, sl_m, rr in configs:
        candles = load_ohlcv_csv(data_dir / filename)
        stats, _ = run_trend_momentum_bot(
            candles,
            symbol=label,
            fast_ema_period=fast,
            slow_ema_period=slow,
            sl_atr_mult=sl_m,
            rr_target=rr,
        )
        print(f"=== BACKTEST REPORT: {label} ===")
        print(json.dumps(asdict(stats), indent=2))


if __name__ == "__main__":
    main()
