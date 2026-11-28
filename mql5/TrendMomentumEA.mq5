//+------------------------------------------------------------------+
//|                                              TrendMomentumEA.mq5 |
//|                                  Copyright 2026, Memo Fx (CDTI)  |
//|                                   https://github.com/memomml     |
//+------------------------------------------------------------------+
#property copyright "Copyright 2026, Memo Fx (@memomml)"
#property link      "https://github.com/memomml/quant-trade-engine"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

enum ENUM_DD_LIMIT
{
   DD_5  = 5,   // 5% Max Drawdown
   DD_10 = 10,  // 10% Max Drawdown
   DD_15 = 15,  // 15% Max Drawdown
   DD_20 = 20,  // 20% Max Drawdown
   DD_25 = 25,  // 25% Max Drawdown
   DD_30 = 30,  // 30% Max Drawdown
   DD_35 = 35,  // 35% Max Drawdown
   DD_40 = 40,  // 40% Max Drawdown
   DD_45 = 45,  // 45% Max Drawdown
   DD_50 = 50   // 50% Max Drawdown
};

input group "=== Strategy Parameters ==="
input int    InpFastEmaPeriod = 20;      // Fast EMA Period
input int    InpSlowEmaPeriod = 50;      // Slow EMA Period
input int    InpRsiPeriod     = 14;      // RSI Period
input double InpRsiMin        = 42.0;    // RSI Entry Min
input double InpRsiMax        = 65.0;    // RSI Entry Max

input group "=== Risk Management ==="
input int    InpAtrPeriod     = 14;      // ATR Period
input double InpSlAtrMult     = 2.2;     // Stop Loss ATR Multiplier
input double InpRrTarget      = 1.8;     // Risk:Reward Target Multiplier
input double        InpRiskPercent   = 1.0;     // Risk Per Trade (% of Equity)
input ENUM_DD_LIMIT InpMaxDrawdown   = DD_10;   // Max Drawdown Limit (5%-50%)
input ulong         InpMagicNumber   = 202611;  // EA Magic Number

CTrade   trade;
int      hFastEma, hSlowEma, hRsi, hAtr;
datetime lastBarTime = 0;
double   peakEquity  = 0.0;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagicNumber);

   hFastEma = iMA(_Symbol, _Period, InpFastEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   hSlowEma = iMA(_Symbol, _Period, InpSlowEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   hRsi     = iRSI(_Symbol, _Period, InpRsiPeriod, PRICE_CLOSE);
   hAtr     = iATR(_Symbol, _Period, InpAtrPeriod);

   if(hFastEma == INVALID_HANDLE || hSlowEma == INVALID_HANDLE ||
      hRsi == INVALID_HANDLE || hAtr == INVALID_HANDLE)
   {
      Print("Failed to create indicator handles.");
      return(INIT_FAILED);
   }
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   IndicatorRelease(hFastEma);
   IndicatorRelease(hSlowEma);
   IndicatorRelease(hRsi);
   IndicatorRelease(hAtr);
}

//+------------------------------------------------------------------+
//| Check if this EA already has an open position on _Symbol         |
//+------------------------------------------------------------------+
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

//+------------------------------------------------------------------+
//| Calculate position lot size from account equity & SL distance    |
//+------------------------------------------------------------------+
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

   double rawLots = riskMoney / lossPerLot;
   double lots    = MathFloor(rawLots / lotStep) * lotStep;
   lots = MathMax(minLot, MathMin(maxLot, lots));
   return NormalizeDouble(lots, 2);
}

//+------------------------------------------------------------------+
//| Expert tick function (runs on new bar close)                     |
//+------------------------------------------------------------------+
void OnTick()
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > peakEquity) peakEquity = eq;
   double curDD = (peakEquity > 0) ? ((peakEquity - eq) / peakEquity * 100.0) : 0.0;
   if(curDD >= (double)InpMaxDrawdown)
      return;

   datetime currentBar = iTime(_Symbol, _Period, 0);
   if(currentBar == lastBarTime)
      return;
   lastBarTime = currentBar;

   if(HasOpenPosition())
      return;

   double fastVal[2], slowVal[2], rsiVal[2], atrVal[2];
   if(CopyBuffer(hFastEma, 0, 1, 2, fastVal) < 2) return;
   if(CopyBuffer(hSlowEma, 0, 1, 2, slowVal) < 2) return;
   if(CopyBuffer(hRsi,     0, 1, 2, rsiVal)  < 2) return;
   if(CopyBuffer(hAtr,     0, 1, 2, atrVal)  < 2) return;

   double fastEma = fastVal[1];
   double slowEma = slowVal[1];
   double rsiNow  = rsiVal[1];
   double atrNow  = atrVal[1];

   if(atrNow <= 0)
      return;

   if(fastEma > slowEma && rsiNow >= InpRsiMin && rsiNow <= InpRsiMax)
   {
      double ask      = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      int    digits   = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
      double slDist   = InpSlAtrMult * atrNow;
      double sl       = NormalizeDouble(ask - slDist, digits);
      double tp       = NormalizeDouble(ask + slDist * InpRrTarget, digits);
      double lots     = CalculateLotSize(slDist);

      if(!trade.Buy(lots, _Symbol, ask, sl, tp, "TrendMomentumEA"))
      {
         Print("Buy order failed: ", trade.ResultRetcodeDescription());
      }
   }
}
//+------------------------------------------------------------------+
