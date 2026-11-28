from pathlib import Path

from quant.bot import load_ohlcv_csv
from quant.stress_test import run_random_windows_5m, run_year_by_year_5y


def test_year_by_year_and_random_windows():
    data_dir = Path(__file__).resolve().parent.parent / "data"
    c5y = load_ohlcv_csv(data_dir / "xauusd_5y_daily.csv")
    c5m = load_ohlcv_csv(data_dir / "xauusd_5m.csv")

    yearly = run_year_by_year_5y(c5y)
    assert len(yearly) == 5
    assert all(item.max_drawdown_pct < 5.0 for item in yearly)

    rand_wins = run_random_windows_5m(c5m, window_bars=2500, samples=10, seed=42)
    assert len(rand_wins) == 10
    assert all(item.bars == 2500 for item in rand_wins)
