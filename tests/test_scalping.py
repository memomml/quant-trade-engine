from pathlib import Path

from quant.bot import load_ohlcv_csv, run_trend_momentum_bot


def test_xauusd_5m_scalping_backtest():
    data_path = Path(__file__).resolve().parent.parent / "data" / "xauusd_5m.csv"
    candles = load_ohlcv_csv(data_path)
    stats, trades = run_trend_momentum_bot(
        candles,
        symbol="XAUUSD 5M",
        fast_ema_period=9,
        slow_ema_period=21,
        rsi_period=7,
        sl_atr_mult=1.2,
        rr_target=1.5,
        risk_per_trade_pct=0.5,
    )
    assert stats.total_bars >= 10_000
    assert stats.total_trades >= 400
    assert stats.risk_reward_ratio >= 1.4
    assert len(trades) == stats.total_trades
