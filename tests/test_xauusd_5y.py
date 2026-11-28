from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def test_trend_momentum_bot_5_year_xauusd_low_drawdown():
    data_path = Path(__file__).resolve().parent.parent / "data" / "xauusd_5y_daily.csv"
    candles = load_ohlcv_csv(data_path)
    stats, trades = run_trend_momentum_bot(
        candles,
        symbol="XAUUSD 5Y",
        fast_ema_period=20,
        slow_ema_period=50,
        sl_atr_mult=2.2,
        rr_target=1.8,
        risk_per_trade_pct=1.0,
    )

    assert stats.total_bars >= 1200
    assert stats.total_trades >= 25
    assert stats.win_rate_pct > 60.0
    assert stats.risk_reward_ratio > 1.5
    assert stats.max_drawdown_pct < 5.0
    assert stats.profit_factor > 3.0
    assert len(trades) == stats.total_trades
