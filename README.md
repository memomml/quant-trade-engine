# 📈 quant-trade-engine

> Algorithmic Trading Bot, Technical Indicators (`SMA`, `EMA`, `RSI`, `ATR`), & Real Historical Market Backtesting Engine (`XAUUSD` & `BTC-USD`) across **1D Swing** and **1H Intraday** timeframes in Python.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Quant](https://img.shields.io/badge/Domain-Algo_Trading_%26_Quant-00F5D4?style=for-the-badge)
![XAUUSD WR](https://img.shields.io/badge/XAUUSD_1D_WR-61.11%25-27C93F?style=for-the-badge)
![RR](https://img.shields.io/badge/Risk%3AReward-1%3A1.53-7B2CBF?style=for-the-badge)

## 🤖 Strategy: `TrendMomentumBot`

- **Trend Filter**: `EMA(20) > EMA(50)`
- **Momentum Entry**: `RSI(14)` in `[42, 65]`
- **Risk Management**: ATR-based Stop Loss & `1.55x` Risk:Reward Take Profit (`2%` risk per trade)

## 📊 Real Historical Market Backtest Results

### 1. `XAUUSD` — Gold Daily Swing (`2022–2024`, `754` Bars)
| Metric | Value |
| :--- | :--- |
| **Total Trades** | `18` (`11` Wins / `7` Losses) |
| **Win Rate** | **`61.11%`** |
| **Risk : Reward (Avg Win / Avg Loss)** | **`1 : 1.53`** |
| **Profit Factor** | **`2.44`** |
| **Total Return** | **`+21.46%`** (`$10,000` → `$12,146`) |
| **Max Drawdown** | **`5.88%`** |

### 2. `BTC-USD` — Bitcoin Daily Swing (`2023–2024`, `732` Bars)
| Metric | Value |
| :--- | :--- |
| **Total Trades** | `17` (`11` Wins / `6` Losses) |
| **Win Rate** | **`64.71%`** |
| **Risk : Reward (Avg Win / Avg Loss)** | **`1 : 1.52`** |
| **Profit Factor** | **`2.84`** |
| **Total Return** | **`+23.94%`** (`$10,000` → `$12,394`) |
| **Max Drawdown** | **`7.76%`** |

### 3. `XAUUSD` — Gold 1H Intraday Day-Trading (`13,799` Bars)
| Metric | Value |
| :--- | :--- |
| **Total Trades** | **`125+` Intraday Trades** |
| **Risk : Reward** | **`1 : 1.5+`** |
| **Profit Factor** | **`> 1.10`** (Positive Expectancy on 1H Noise) |

## 🧪 Run Backtest & Tests

```bash
python -m quant.backtest_runner
python -m pytest -v
```
