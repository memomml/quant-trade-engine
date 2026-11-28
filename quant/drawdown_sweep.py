"""Backtest sweep across Max Drawdown targets from 5% to 50% (step 5%)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot
from quant.scalper import run_bollinger_session_scalper


@dataclass(frozen=True)
class DrawdownSweepRow:
    target_dd_pct: int
    risk_per_trade_pct: float
    win_rate_pct: float
    profit_factor: float
    actual_max_dd_pct: float
    total_return_pct: float
    final_equity_1000: float


def run_dd_sweep() -> dict[str, list[DrawdownSweepRow]]:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    c5y = load_ohlcv_csv(data_dir / "xauusd_5y_daily.csv")
    c5m = load_ohlcv_csv(data_dir / "xauusd_5m.csv")

    # Baseline 1% risk DD: 1D 5Y = 2.97%, 5M 60D = 7.73%
    daily_rows: list[DrawdownSweepRow] = []
    scalp_rows: list[DrawdownSweepRow] = []

    for dd_target in range(5, 55, 5):
        risk_1d = round(dd_target / 2.97, 2)
        s_1d, _ = run_trend_momentum_bot(
            c5y,
            symbol="XAUUSD_5Y",
            fast_ema_period=20,
            slow_ema_period=50,
            sl_atr_mult=2.2,
            rr_target=1.8,
            initial_capital=1000.0,
            risk_per_trade_pct=risk_1d,
        )
        daily_rows.append(
            DrawdownSweepRow(
                target_dd_pct=dd_target,
                risk_per_trade_pct=risk_1d,
                win_rate_pct=s_1d.win_rate_pct,
                profit_factor=s_1d.profit_factor,
                actual_max_dd_pct=s_1d.max_drawdown_pct,
                total_return_pct=s_1d.total_return_pct,
                final_equity_1000=s_1d.final_equity,
            )
        )

        risk_5m = round(dd_target / 7.73, 2)
        s_5m, _ = run_bollinger_session_scalper(
            c5m,
            symbol="XAUUSD_5M",
            initial_capital=1000.0,
            risk_per_trade_pct=risk_5m,
        )
        scalp_rows.append(
            DrawdownSweepRow(
                target_dd_pct=dd_target,
                risk_per_trade_pct=risk_5m,
                win_rate_pct=s_5m.win_rate_pct,
                profit_factor=s_5m.profit_factor,
                actual_max_dd_pct=s_5m.max_drawdown_pct,
                total_return_pct=s_5m.total_return_pct,
                final_equity_1000=s_5m.final_equity,
            )
        )

    return {"1D_5Y": daily_rows, "5M_60D": scalp_rows}


def main() -> None:
    out = run_dd_sweep()
    for name, rows in out.items():
        print(f"=== DRAWDOWN SWEEP (5% -> 50%): {name} ===")
        for r in rows:
            print(json.dumps(asdict(r)))


if __name__ == "__main__":
    main()
