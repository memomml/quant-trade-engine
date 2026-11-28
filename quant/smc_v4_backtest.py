"""Exact Python simulation of QuantSMC v4.0 Institutional 3-Tier Scaling Engine across Timeframes & Regimes."""

from __future__ import annotations

import csv
import json
import math
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from quant.bot import Candle, atr, load_ohlcv_csv
from quant.engine import ema, rsi


@dataclass(frozen=True)
class RegimeBreakdown:
    regime: str
    trades: int
    wins: int
    losses: int
    win_rate_pct: float
    avg_rr: float
    profit_factor: float
    net_return_r: float


@dataclass(frozen=True)
class MultiTFReport:
    timeframe: str
    date_range: str
    bars: int
    trades: int
    wins: int
    losses: int
    win_rate_pct: float
    avg_win_r: float
    avg_loss_r: float
    payoff_rr: float
    profit_factor: float
    total_return_pct: float
    max_drawdown_pct: float
    regimes: list[RegimeBreakdown]


def compute_adx(candles: Sequence[Candle], period: int = 14) -> tuple[list[float | None], list[float | None], list[float | None]]:
    """Compute Wilder ADX, +DI, -DI."""
    n = len(candles)
    adx_out: list[float | None] = [None] * n
    pdi_out: list[float | None] = [None] * n
    mdi_out: list[float | None] = [None] * n
    if n <= period * 2:
        return adx_out, pdi_out, mdi_out

    tr_list: list[float] = [0.0]
    pdm_list: list[float] = [0.0]
    mdm_list: list[float] = [0.0]
    for i in range(1, n):
        up = candles[i].high - candles[i - 1].high
        dn = candles[i - 1].low - candles[i].low
        pdm = up if (up > dn and up > 0) else 0.0
        mdm = dn if (dn > up and dn > 0) else 0.0
        tr = max(
            candles[i].high - candles[i].low,
            abs(candles[i].high - candles[i - 1].close),
            abs(candles[i].low - candles[i - 1].close),
        )
        tr_list.append(tr)
        pdm_list.append(pdm)
        mdm_list.append(mdm)

    sm_tr = sum(tr_list[1 : period + 1])
    sm_pdm = sum(pdm_list[1 : period + 1])
    sm_mdm = sum(mdm_list[1 : period + 1])
    dx_vals: list[float] = []

    for i in range(period, n):
        if i > period:
            sm_tr = sm_tr - (sm_tr / period) + tr_list[i]
            sm_pdm = sm_pdm - (sm_pdm / period) + pdm_list[i]
            sm_mdm = sm_mdm - (sm_mdm / period) + mdm_list[i]
        pdi = (100.0 * sm_pdm / sm_tr) if sm_tr > 0 else 0.0
        mdi = (100.0 * sm_mdm / sm_tr) if sm_tr > 0 else 0.0
        pdi_out[i] = pdi
        mdi_out[i] = mdi
        denom = pdi + mdi
        dx = (100.0 * abs(pdi - mdi) / denom) if denom > 0 else 0.0
        dx_vals.append(dx)
        if len(dx_vals) == period:
            adx_out[i] = sum(dx_vals) / period
        elif len(dx_vals) > period and adx_out[i - 1] is not None:
            adx_out[i] = ((adx_out[i - 1] * (period - 1)) + dx) / period

    return adx_out, pdi_out, mdi_out


def fetch_15m_if_missing(csv_path: Path) -> None:
    if csv_path.exists():
        return
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=60d&interval=15m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())
    res = data["chart"]["result"][0]
    ts = res["timestamp"]
    q = res["indicators"]["quote"][0]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume"])
        for t, o, h, l, c, v in zip(ts, q["open"], q["high"], q["low"], q["close"], q["volume"]):
            if None in (o, h, l, c):
                continue
            dt = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
            w.writerow([dt, round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v or 0)])


def backtest_quantsmc_v4(
    candles: Sequence[Candle],
    timeframe: str,
    min_score: int = 80,
    risk_pct: float = 1.0,
    use_killzone: bool = True,
) -> MultiTFReport:
    """
    Simulate QuantSMC v4.0 with 3-Tier Partial Profit Scaling:
    - TP1 (1.2R): close 40%, move SL to BE + 0.05R
    - TP2 (2.5R): close 40%, lock SL at +1.2R
    - TP3 (4.0R): trail remaining 20% via 1.0x ATR Chandelier once >= 1.8R
    - Stagnation exit at 35 bars if < +0.5R
    """
    n = len(candles)
    closes = [c.close for c in candles]
    e200 = ema(closes, 200)
    e21 = ema(closes, 21)
    e55 = ema(closes, 55)
    r14 = rsi(closes, 14)
    a14 = atr(candles, 14)
    adx_vals, pdi_vals, mdi_vals = compute_adx(candles, 14)

    equity = 1000.0
    peak_eq = 1000.0
    max_dd = 0.0

    trade_records: list[tuple[str, float]] = []  # (regime, realized_R)

    in_pos = 0
    entry = sl = risk_dist = 0.0
    rem_weight = 1.0
    realized_r = 0.0
    tp1_hit = tp2_hit = stag_done = False
    open_idx = 0
    entry_regime = "RANGING_CHOP"

    for i in range(205, n):
        c = candles[i]
        cur_atr = a14[i] or 0.0

        # 1. Manage open 3-tier position
        if in_pos != 0:
            bars_held = i - open_idx
            tp1_px = entry + in_pos * risk_dist * 1.2
            tp2_px = entry + in_pos * risk_dist * 2.5
            tp3_px = entry + in_pos * risk_dist * 4.0

            hit_sl = (c.low <= sl) if in_pos == 1 else (c.high >= sl)
            if hit_sl:
                stop_r = ((sl - entry) / risk_dist) * in_pos
                realized_r += rem_weight * stop_r
                equity *= 1.0 + (realized_r * risk_pct / 100.0)
                peak_eq = max(peak_eq, equity)
                max_dd = max(max_dd, (peak_eq - equity) / peak_eq * 100.0)
                trade_records.append((entry_regime, realized_r))
                in_pos = 0
                continue

            # Check TP1 (40% @ +1.2R -> SL to BE + 0.05R)
            if not tp1_hit:
                reached_tp1 = (c.high >= tp1_px) if in_pos == 1 else (c.low <= tp1_px)
                if reached_tp1:
                    realized_r += 0.40 * 1.2
                    rem_weight -= 0.40
                    tp1_hit = True
                    sl = entry + in_pos * (0.05 * risk_dist)

            # Check TP2 (40% @ +2.5R -> SL locked at +1.2R)
            if tp1_hit and not tp2_hit:
                reached_tp2 = (c.high >= tp2_px) if in_pos == 1 else (c.low <= tp2_px)
                if reached_tp2:
                    realized_r += 0.40 * 2.5
                    rem_weight -= 0.40
                    tp2_hit = True
                    sl = entry + in_pos * (1.2 * risk_dist)

            # Check TP3 (20% @ +4.0R)
            if tp2_hit:
                reached_tp3 = (c.high >= tp3_px) if in_pos == 1 else (c.low <= tp3_px)
                if reached_tp3:
                    realized_r += rem_weight * 4.0
                    equity *= 1.0 + (realized_r * risk_pct / 100.0)
                    peak_eq = max(peak_eq, equity)
                    max_dd = max(max_dd, (peak_eq - equity) / peak_eq * 100.0)
                    trade_records.append((entry_regime, realized_r))
                    in_pos = 0
                    continue

            # Chandelier trail once >= 1.8R
            best_fav = ((c.high - entry) / risk_dist) if in_pos == 1 else ((entry - c.low) / risk_dist)
            if best_fav >= 1.8 and cur_atr > 0:
                if in_pos == 1:
                    trail = max(c.high, candles[i - 1].high) - 1.0 * cur_atr
                    if trail > sl:
                        sl = trail
                else:
                    trail = min(c.low, candles[i - 1].low) + 1.0 * cur_atr
                    if trail < sl:
                        sl = trail

            # Stagnation exit at 35 bars if < +0.5R
            cur_r = ((c.close - entry) / risk_dist) * in_pos
            if not tp1_hit and not stag_done and bars_held >= 35 and cur_r < 0.5:
                realized_r += (rem_weight * 0.5) * cur_r
                rem_weight *= 0.5
                sl = entry - in_pos * (0.40 * risk_dist)
                stag_done = True
            continue

        # 2. Classify market regime
        if None in (e200[i], e21[i], e55[i], r14[i], a14[i], adx_vals[i], pdi_vals[i], mdi_vals[i]) or cur_atr <= 0:
            continue

        if use_killzone and " " in c.date:
            hr = int(c.date.split(" ")[1].split(":")[0])
            if not ((7 <= hr <= 11) or (13 <= hr <= 16)):
                continue

        prev_range = candles[i - 1].high - candles[i - 1].low
        if prev_range >= 3.0 * cur_atr:
            regime = "HIGH_VOL_SPIKE"
        elif adx_vals[i] >= 22.0 and c.close > e200[i] and e21[i] >= e55[i]:
            regime = "TRENDING_BULL"
        elif adx_vals[i] >= 22.0 and c.close < e200[i] and e21[i] <= e55[i]:
            regime = "TRENDING_BEAR"
        else:
            regime = "RANGING_CHOP"

        if regime == "HIGH_VOL_SPIKE":
            continue

        # 3. SMC Confluence Scoring (Sweep + FVG/OB + MSS + 50% Equilibrium + Momentum)
        prior_low = min(x.low for x in candles[i - 15 : i - 2])
        prior_high = max(x.high for x in candles[i - 15 : i - 2])
        eq_mid = 0.5 * (prior_high + prior_low)

        bull_sweep = (candles[i - 1].low <= prior_low or candles[i - 2].low <= prior_low) and c.close > prior_low
        bear_sweep = (candles[i - 1].high >= prior_high or candles[i - 2].high >= prior_high) and c.close < prior_high

        bull_fvg = any((candles[k].low - candles[k - 2].high) >= 0.25 * cur_atr for k in range(i - 6, i + 1))
        bear_fvg = any((candles[k - 2].low - candles[k].high) >= 0.25 * cur_atr for k in range(i - 6, i + 1))

        avg_vol = sum(x.volume for x in candles[i - 20 : i]) / 20.0
        vol_boost = avg_vol > 0 and c.volume >= 1.2 * avg_vol

        micro_hi = max(candles[i - 1].high, candles[i - 2].high)
        micro_lo = min(candles[i - 1].low, candles[i - 2].low)
        bull_mss = c.close > micro_hi and (c.close - c.open) >= 0.25 * cur_atr
        bear_mss = c.close < micro_lo and (c.open - c.close) >= 0.25 * cur_atr

        htf_bull = c.close > e200[i] and e21[i] >= e55[i]
        htf_bear = c.close < e200[i] and e21[i] <= e55[i]

        long_score = (
            (25 if htf_bull else 0)
            + (25 if bull_sweep else 0)
            + (20 if (bull_fvg or vol_boost) else 0)
            + (15 if bull_mss else 0)
            + (10 if c.close <= eq_mid + 0.35 * cur_atr else 0)
            + (10 if 40.0 <= r14[i] <= 64.0 else 0)
        )
        short_score = (
            (25 if htf_bear else 0)
            + (25 if bear_sweep else 0)
            + (20 if (bear_fvg or vol_boost) else 0)
            + (15 if bear_mss else 0)
            + (10 if c.close >= eq_mid - 0.35 * cur_atr else 0)
            + (10 if 36.0 <= r14[i] <= 60.0 else 0)
        )

        if long_score >= min_score and long_score >= short_score and (bull_mss or bull_sweep):
            struct_lo = min(c.low, candles[i - 1].low) - 0.25 * cur_atr
            dist = max(0.40 * cur_atr, min(2.5 * cur_atr, c.close - struct_lo))
            in_pos = 1
            entry = c.close
            risk_dist = dist
            sl = entry - dist
            rem_weight = 1.0
            realized_r = 0.0
            tp1_hit = tp2_hit = stag_done = False
            open_idx = i
            entry_regime = regime
        elif short_score >= min_score and short_score > long_score and (bear_mss or bear_sweep):
            struct_hi = max(c.high, candles[i - 1].high) + 0.25 * cur_atr
            dist = max(0.40 * cur_atr, min(2.5 * cur_atr, struct_hi - c.close))
            in_pos = -1
            entry = c.close
            risk_dist = dist
            sl = entry + dist
            rem_weight = 1.0
            realized_r = 0.0
            tp1_hit = tp2_hit = stag_done = False
            open_idx = i
            entry_regime = regime

    wins = [r for _, r in trade_records if r > 0]
    losses = [r for _, r in trade_records if r <= 0]
    total = len(trade_records)
    wr = (len(wins) / total * 100.0) if total else 0.0
    avg_w = (sum(wins) / len(wins)) if wins else 0.0
    avg_l = abs(sum(losses) / len(losses)) if losses else 0.0
    payoff = (avg_w / avg_l) if avg_l > 0 else 0.0
    pf = (sum(wins) / abs(sum(losses))) if sum(losses) < 0 else (99.0 if wins else 0.0)
    ret_pct = (equity - 1000.0) / 10.0

    reg_list: list[RegimeBreakdown] = []
    for reg_name in ("TRENDING_BULL", "TRENDING_BEAR", "RANGING_CHOP"):
        sub = [r for rg, r in trade_records if rg == reg_name]
        if not sub:
            continue
        rw = [x for x in sub if x > 0]
        rl = [x for x in sub if x <= 0]
        r_pf = (sum(rw) / abs(sum(rl))) if sum(rl) < 0 else (99.0 if rw else 0.0)
        reg_list.append(
            RegimeBreakdown(
                regime=reg_name,
                trades=len(sub),
                wins=len(rw),
                losses=len(rl),
                win_rate_pct=round(len(rw) / len(sub) * 100.0, 2),
                avg_rr=round(sum(sub) / len(sub), 2),
                profit_factor=round(r_pf, 2),
                net_return_r=round(sum(sub), 2),
            )
        )

    return MultiTFReport(
        timeframe=timeframe,
        date_range=f"{candles[0].date} -> {candles[-1].date}",
        bars=n,
        trades=total,
        wins=len(wins),
        losses=len(losses),
        win_rate_pct=round(wr, 2),
        avg_win_r=round(avg_w, 2),
        avg_loss_r=round(avg_l, 2),
        payoff_rr=round(payoff, 2),
        profit_factor=round(pf, 2),
        total_return_pct=round(ret_pct, 2),
        max_drawdown_pct=round(max_dd, 2),
        regimes=reg_list,
    )


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    fetch_15m_if_missing(data_dir / "xauusd_15m.csv")

    datasets = [
        ("M5 (60 Days)",  data_dir / "xauusd_5m.csv",       True),
        ("M15 (60 Days)", data_dir / "xauusd_15m.csv",      True),
        ("H1 (2 Years)",  data_dir / "xauusd_1h.csv",       True),
        ("D1 (5 Years)",  data_dir / "xauusd_5y_daily.csv", False),
    ]
    for tf_label, path, kz in datasets:
        candles = load_ohlcv_csv(path)
        rep = backtest_quantsmc_v4(candles, timeframe=tf_label, min_score=80, risk_pct=1.0, use_killzone=kz)
        print(f"=== {tf_label} ===")
        print(json.dumps(asdict(rep), indent=2))


if __name__ == "__main__":
    main()
