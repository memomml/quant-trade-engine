"""CLI runner to backtest real historical XAUUSD & BTC-USD across 1D Swing, 1H Intraday, and 5M Scalping."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot
from quant.scalper import run_bollinger_session_scalper


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    configs = [
        ("XAUUSD 5Y Low-Risk (1% Risk)", "xauusd_5y_daily.csv", 20, 50, 14, 2.2, 1.8, 1.0),
        ("XAUUSD 1D Swing", "xauusd_daily.csv", 20, 50, 14, 2.2, 1.55, 2.0),
        ("BTC-USD 1D Swing", "btc_usd_daily.csv", 20, 50, 14, 2.2, 1.55, 2.0),
    ]
    for label, filename, fast, slow, rsi_p, sl_m, rr, risk_pct in configs:
        candles = load_ohlcv_csv(data_dir / filename)
        stats, _ = run_trend_momentum_bot(
            candles,
            symbol=label,
            fast_ema_period=fast,
            slow_ema_period=slow,
            rsi_period=rsi_p,
            sl_atr_mult=sl_m,
            rr_target=rr,
            risk_per_trade_pct=risk_pct,
        )
        print(f"=== BACKTEST REPORT: {label} ===")
        print(json.dumps(asdict(stats), indent=2))

    scalp_candles = load_ohlcv_csv(data_dir / "xauusd_5m.csv")
    scalp_stats, _ = run_bollinger_session_scalper(scalp_candles, symbol="XAUUSD 5M Bollinger Scalper")
    print("=== BACKTEST REPORT: XAUUSD 5M Bollinger Session Scalper ===")
    print(json.dumps(asdict(scalp_stats), indent=2))


if __name__ == "__main__":
    main()
