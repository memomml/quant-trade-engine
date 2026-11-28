//+------------------------------------------------------------------+
//|                                          ScalpingMomentumEA.mq5  |
//|                                  Copyright 2026, Memo Fx (CDTI)  |
//|                                   https://github.com/memomml     |
//+------------------------------------------------------------------+
#property copyright "Copyright 2026, Memo Fx (@memomml)"
#property link      "https://github.com/memomml/quant-trade-engine"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

input group "=== Scalping Parameters (M1 / M5) ==="
input int    InpEmaFast       = 9;       // Fast EMA Period
input int    InpEmaMid        = 21;      // Mid EMA Period
input int    InpEmaTrend      = 200;     // Trend Filter EMA Period
input int    InpRsiPeriod     = 7;       // Fast RSI Period
input double InpRsiMin        = 45.0;    // RSI Entry Min
input double InpRsiMax        = 65.0;    // RSI Entry Max

input group "=== Risk & Spread Filter ==="
input int    InpAtrPeriod     = 14;      // ATR Period
input double InpSlAtrMult     = 1.2;     // Stop Loss ATR Multiplier
input double InpRrTarget      = 1.5;     // Risk:Reward Target Multiplier
input double InpRiskPercent   = 0.5;     // Risk Per Trade (% of Equity)
input int    InpMaxSpreadPts  = 35;      // Max Allowed Spread (Points)
input ulong  InpMagicNumber   = 202612;  // EA Magic Number

CTrade   trade;
int      hEmaFast, hEmaMid, hEmaTrend, hRsi, hAtr;
datetime lastBarTime = 0;

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagicNumber);
   hEmaFast  = iMA(_Symbol, _Period, InpEmaFast,  0, MODE_EMA, PRICE_CLOSE);
   hEmaMid   = iMA(_Symbol, _Period, InpEmaMid,   0, MODE_EMA, PRICE_CLOSE);
   hEmaTrend = iMA(_Symbol, _Period, InpEmaTrend, 0, MODE_EMA, PRICE_CLOSE);
   hRsi      = iRSI(_Symbol, _Period, InpRsiPeriod, PRICE_CLOSE);
   hAtr      = iATR(_Symbol, _Period, InpAtrPeriod);

   if(hEmaFast == INVALID_HANDLE || hEmaMid == INVALID_HANDLE ||
      hEmaTrend == INVALID_HANDLE || hRsi == INVALID_HANDLE || hAtr == INVALID_HANDLE)
      return(INIT_FAILED);

   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   IndicatorRelease(hEmaFast);
   IndicatorRelease(hEmaMid);
   IndicatorRelease(hEmaTrend);
   IndicatorRelease(hRsi);
   IndicatorRelease(hAtr);
}

bool HasOpenPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(PositionSelectByTicket(ticket))
      {
         if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
            PositionGetInteger(POSITION_MAGIC) == InpMagicNumber)
            return true;
      }
   }
   return false;
}

double CalculateLotSize(double slDistance)
{
   double equity     = AccountInfoDouble(ACCOUNT_EQUITY);
   double riskMoney  = equity * (InpRiskPercent / 100.0);
   double tickValue  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double minLot     = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot     = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lotStep    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);

   if(slDistance <= 0 || tickValue <= 0 || tickSize <= 0)
      return minLot;

   double lossPerLot = (slDistance / tickSize) * tickValue;
   if(lossPerLot <= 0)
      return minLot;

   double lots = MathFloor((riskMoney / lossPerLot) / lotStep) * lotStep;
   lots = MathMax(minLot, MathMin(maxLot, lots));
   return NormalizeDouble(lots, 2);
}

void OnTick()
{
   datetime currentBar = iTime(_Symbol, _Period, 0);
   if(currentBar == lastBarTime)
      return;
   lastBarTime = currentBar;

   long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(spread > InpMaxSpreadPts)
      return;

   if(HasOpenPosition())
      return;

   double fVal[2], mVal[2], tVal[2], rVal[2], aVal[2];
   if(CopyBuffer(hEmaFast,  0, 1, 2, fVal) < 2) return;
   if(CopyBuffer(hEmaMid,   0, 1, 2, mVal) < 2) return;
   if(CopyBuffer(hEmaTrend, 0, 1, 2, tVal) < 2) return;
   if(CopyBuffer(hRsi,      0, 1, 2, rVal) < 2) return;
   if(CopyBuffer(hAtr,      0, 1, 2, aVal) < 2) return;

   if(aVal[1] <= 0)
      return;

   if(fVal[1] > mVal[1] && mVal[1] > tVal[1] &&
      rVal[1] >= InpRsiMin && rVal[1] <= InpRsiMax)
   {
      double ask    = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      int    digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
      double slDist = InpSlAtrMult * aVal[1];
      double sl     = NormalizeDouble(ask - slDist, digits);
      double tp     = NormalizeDouble(ask + slDist * InpRrTarget, digits);
      double lots   = CalculateLotSize(slDist);

      trade.Buy(lots, _Symbol, ask, sl, tp, "ScalpingMomentumEA");
   }
}
//+------------------------------------------------------------------+
