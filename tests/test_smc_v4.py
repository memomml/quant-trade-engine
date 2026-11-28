from pathlib import Path

from quant.bot import load_ohlcv_csv
from quant.smc_v4_backtest import backtest_quantsmc_v4


def test_quantsmc_v4_multi_tf_and_regimes():
    data_dir = Path(__file__).resolve().parent.parent / "data"
    rep_m5 = backtest_quantsmc_v4(load_ohlcv_csv(data_dir / "xauusd_5m.csv"), "M5", min_score=80, use_killzone=True)
    rep_m15 = backtest_quantsmc_v4(load_ohlcv_csv(data_dir / "xauusd_15m.csv"), "M15", min_score=80, use_killzone=True)
    rep_d1 = backtest_quantsmc_v4(load_ohlcv_csv(data_dir / "xauusd_5y_daily.csv"), "D1", min_score=80, use_killzone=False)

    assert rep_m5.trades >= 100 and rep_m5.profit_factor > 1.1
    assert rep_m15.trades >= 50 and rep_m15.win_rate_pct >= 50.0 and rep_m15.profit_factor > 1.1
    assert rep_d1.trades >= 20 and rep_d1.profit_factor > 1.2
    assert len(rep_m5.regimes) >= 2
