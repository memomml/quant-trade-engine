from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def test_trend_momentum_bot_historical_xauusd():
    data_path = Path(__file__).resolve().parent.parent / "data" / "xauusd_daily.csv"
    candles = load_ohlcv_csv(data_path)
    stats, trades = run_trend_momentum_bot(candles, symbol="XAUUSD")

    assert stats.total_bars >= 750
    assert stats.total_trades >= 15
    assert stats.win_rate_pct > 60.0
    assert stats.risk_reward_ratio >= 1.5
    assert stats.profit_factor > 2.0
    assert len(trades) == stats.total_trades


def test_trend_momentum_bot_intraday_xauusd_1h():
    data_path = Path(__file__).resolve().parent.parent / "data" / "xauusd_1h.csv"
    candles = load_ohlcv_csv(data_path)
    stats, _ = run_trend_momentum_bot(
        candles,
        symbol="XAUUSD 1H",
        fast_ema_period=20,
        slow_ema_period=50,
        sl_atr_mult=3.0,
        rr_target=1.55,
    )
    assert stats.total_bars >= 10_000
    assert stats.total_trades >= 100
    assert stats.risk_reward_ratio >= 1.5
    assert stats.profit_factor > 1.0
