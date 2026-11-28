"""Year-by-year, market-regime, and random-window stress tester for XAUUSD strategies."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

from quant.bot import Candle, load_ohlcv_csv, run_trend_momentum_bot
from quant.scalper import run_bollinger_session_scalper


@dataclass(frozen=True)
class StressSummary:
    label: str
    bars: int
    trades: int
    win_rate_pct: float
    profit_factor: float
    total_return_pct: float
    max_drawdown_pct: float


def run_year_by_year_5y(candles: Sequence[Candle]) -> list[StressSummary]:
    """Run TrendMomentumBot year-by-year from 2022 to 2026."""
    results: list[StressSummary] = []
    for yr in ("2022", "2023", "2024", "2025", "2026"):
        sub = [c for c in candles if c.date.startswith(yr)]
        if len(sub) < 60:
            continue
        s, _ = run_trend_momentum_bot(
            sub,
            symbol=f"XAUUSD_{yr}",
            fast_ema_period=20,
            slow_ema_period=50,
            sl_atr_mult=2.2,
            rr_target=1.8,
            risk_per_trade_pct=1.0,
        )
        results.append(
            StressSummary(
                label=yr,
                bars=s.total_bars,
                trades=s.total_trades,
                win_rate_pct=s.win_rate_pct,
                profit_factor=s.profit_factor,
                total_return_pct=s.total_return_pct,
                max_drawdown_pct=s.max_drawdown_pct,
            )
        )
    return results


def run_random_windows_5m(
    candles: Sequence[Candle],
    window_bars: int = 2500,
    samples: int = 10,
    seed: int = 42,
) -> list[StressSummary]:
    """Sample random multi-day windows on 5M XAUUSD and evaluate the Bollinger Session Scalper."""
    if len(candles) <= window_bars:
        return []
    rng = random.Random(seed)
    results: list[StressSummary] = []
    max_start = len(candles) - window_bars
    for idx in range(samples):
        start = rng.randint(0, max_start)
        sub = candles[start : start + window_bars]
        s, _ = run_bollinger_session_scalper(
            sub,
            symbol=f"5M_Win_{idx + 1}",
            bb_std=2.0,
            sl_atr_mult=1.5,
            rr_target=1.6,
        )
        results.append(
            StressSummary(
                label=f"RandomWin#{idx + 1} ({sub[0].date[:10]}..{sub[-1].date[:10]})",
                bars=s.total_bars,
                trades=s.total_trades,
                win_rate_pct=s.win_rate_pct,
                profit_factor=s.profit_factor,
                total_return_pct=s.total_return_pct,
                max_drawdown_pct=s.max_drawdown_pct,
            )
        )
    return results


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    c5y = load_ohlcv_csv(data_dir / "xauusd_5y_daily.csv")
    c5m = load_ohlcv_csv(data_dir / "xauusd_5m.csv")

    print("=== YEAR-BY-YEAR STRESS TEST (XAUUSD 1D, 1% Risk) ===")
    for item in run_year_by_year_5y(c5y):
        print(json.dumps(asdict(item)))

    print("\n=== RANDOM MULTI-DAY WINDOWS (XAUUSD 5M Scalper) ===")
    wins = run_random_windows_5m(c5m, window_bars=2500, samples=10, seed=42)
    for item in wins:
        print(json.dumps(asdict(item)))


if __name__ == "__main__":
    main()
