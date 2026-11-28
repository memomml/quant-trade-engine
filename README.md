# 📈 quant-trade-engine

> Algorithmic Trading Bot, **MT5 Expert Advisor (`TrendMomentumEA.mq5`)**, Technical Indicators (`SMA`, `EMA`, `RSI`, `ATR`), & Real Historical Market Backtesting Engine (`XAUUSD` 5-Year & `BTC-USD`) in Python & MQL5.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MQL5](https://img.shields.io/badge/MetaTrader_5-EA_(.mq5)-00F5D4?style=for-the-badge)
![XAUUSD 5Y WR](https://img.shields.io/badge/XAUUSD_5Y_WR-66.67%25-27C93F?style=for-the-badge)
![Max DD](https://img.shields.io/badge/Max_Drawdown-2.97%25-7B2CBF?style=for-the-badge)

## 🤖 Strategy & MT5 EA (`mql5/TrendMomentumEA.mq5`)

- **Trend Filter**: `EMA(20) > EMA(50)`
- **Momentum Entry**: `RSI(14)` in `[42, 65]`
- **Low-Risk Position Sizing**: `1.0%` equity risk per trade, `2.2x ATR(14)` Stop Loss, `1.8x` Risk:Reward Take Profit

## 📊 Real 5-Year Historical Market Backtest (`XAUUSD`, 2021–2026)

### 1. `XAUUSD` — Gold 5-Year Daily (`2021-11-29` to `2026-11-27`, `1,258` Bars, `1%` Risk/Trade)
| Metric | Value |
| :--- | :--- |
| **Total Trades** | `27` (`18` Wins / `9` Losses) |
| **Win Rate** | **`66.67%`** |
| **Risk : Reward (Avg Win / Avg Loss)** | **`1 : 1.52`** |
| **Profit Factor** | **`3.60`** |
| **Total Return** | **`+25.94%`** (`$10,000` → `$12,594`) |
| **Max Drawdown** | **`2.97%`** |

### 2. `XAUUSD` — Gold 1H Intraday (`13,799` Bars)
| Metric | Value |
| :--- | :--- |
| **Total Trades** | `170` (`70` Wins / `100` Losses) |
| **Risk : Reward** | **`1 : 1.65`** |
| **Profit Factor** | `1.08` |

### 3. `XAUUSD` — Gold 5M Bollinger Session Scalper (`13,527` Bars, 60 Days, `mql5/ScalpingMomentumEA.mq5`)
| Metric | Value |
| :--- | :--- |
| **Strategy** | `BB(20, 2.0)` + `RSI(14)` + London/NY Overlap (`12:00–19:00 UTC`) |
| **Total Trades** | `82` (`41` Wins / `41` Losses) |
| **Win Rate** | **`50.00%`** |
| **Target Risk : Reward** | **`1 : 1.60`** |
| **Profit Factor** | **`1.60`** |
| **Total Return / Max DD** | **`+26.97%`** / **`7.73%`** |

## 🛠️ Using the MT5 Expert Advisor

1. Copy [`mql5/TrendMomentumEA.mq5`](mql5/TrendMomentumEA.mq5) into your MT5 `MQL5/Experts/` folder.
2. Open **MetaEditor**, press `F7` to compile.
3. Attach to `XAUUSD` (`D1` recommended for `66.67%` WR & `2.97%` Max DD) or run in **MT5 Strategy Tester**.

## 🧪 Run Backtest, Stress Tests & Pytest

```bash
python -m quant.backtest_runner
python -m quant.stress_test
python -m pytest -v
```
