import pytest
from quant.engine import backtest_sma_crossover, ema, rsi, sma


def test_sma_and_ema():
    prices = [10.0, 12.0, 14.0, 16.0]
    assert sma(prices, 2) == [None, 11.0, 13.0, 15.0]
    ema_vals = ema(prices, 2)
    assert ema_vals[0] is None and ema_vals[1] == 11.0


def test_rsi_range():
    prices = [100 + i for i in range(20)]
    vals = rsi(prices, period=14)
    assert vals[-1] == 100.0


def test_backtest_sma_crossover():
    prices = [100, 98, 96, 95, 97, 100, 105, 110, 115, 112, 108, 104]
    res = backtest_sma_crossover(prices, fast=2, slow=4, initial_capital=10_000.0)
    assert res.initial_capital == 10_000.0
    assert res.trades >= 1
    assert res.final_equity > 0
