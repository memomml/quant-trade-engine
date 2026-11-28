from quant.drawdown_sweep import run_dd_sweep


def test_drawdown_sweep_5_to_50():
    res = run_dd_sweep()
    assert len(res["1D_5Y"]) == 10
    assert len(res["5M_60D"]) == 10
    assert [r.target_dd_pct for r in res["1D_5Y"]] == list(range(5, 55, 5))
    assert res["1D_5Y"][-1].total_return_pct > res["1D_5Y"][0].total_return_pct
