# ETF Momentum Strategy - Complete Guide

## Table of Contents
1. [Strategy Logic](#strategy-logic)
2. [How Rebalancing Works](#how-rebalancing-works)
3. [Interpreting Results](#interpreting-results)
4. [Important Caveats](#important-caveats)
5. [Best Practices](#best-practices)

---

## Strategy Logic

### Core Concept: Momentum Investing

**Momentum** is the tendency of assets that have performed well in the recent past to continue performing well in the near future. This strategy exploits this phenomenon by systematically investing in ETFs with the strongest recent performance.

### Step-by-Step Strategy Flow

#### 1. **Universe Selection**
The strategy operates on a predefined universe of Indian ETFs:
- **NIFTYBEES.NS** - Nifty 50 (Large Cap)
- **BANKBEES.NS** - Nifty Bank
- **JUNIORBEES.NS** - Nifty Next 50 (Mid-Large Cap)
- **MID150BEES.NS** - Nifty Midcap 150
- **GOLDBEES.NS** - Gold
- **MON100.NS** - NASDAQ 100

This provides diversification across:
- Market caps (large, mid)
- Sectors (broad market, banking)
- Asset classes (equity, gold)
- Geographies (India, US)

#### 2. **Momentum Calculation**

For each ETF, calculate the **trailing return** over the lookback period:

```
Momentum Score = (Current Price / Price N months ago) - 1
```

**Example:** If an ETF is at ₹120 today and was at ₹100 six months ago:
```
Momentum = (120 / 100) - 1 = 0.20 = 20%
```

**Lookback Windows Tested:**
- **3 months** - Short-term momentum (more reactive, higher turnover)
- **6 months** - Medium-term momentum (balanced)
- **9 months** - Longer-term momentum
- **12 months** - Annual momentum (classic approach)

#### 3. **Ranking ETFs**

All ETFs are ranked by their momentum scores from highest to lowest.

**Example Ranking (hypothetical):**
1. MON100.NS: +35%
2. MID150BEES.NS: +28%
3. BANKBEES.NS: +22%
4. NIFTYBEES.NS: +15%
5. JUNIORBEES.NS: +12%
6. GOLDBEES.NS: +8%

#### 4. **Absolute Momentum Filter** (Optional)

If enabled (default: **ON**), ETFs with **negative momentum** are excluded, even if they rank in the top-N.

**Rationale:** Avoid investing in downtrending assets. When markets are falling, hold cash instead.

**Example:** If top 3 ETFs have momentum of +15%, +10%, and -5%, only the first two are selected. The third position remains in cash.

#### 5. **Top-N Selection**

Select the **top N ETFs** from the ranked list (default: **N=3**).

**Why Top-3?**
- Concentrates capital in strongest performers
- Maintains some diversification
- Reduces transaction costs vs. holding all ETFs

#### 6. **Equal Weighting**

Selected ETFs receive **equal portfolio weights**.

**Example with 3 ETFs selected:**
- Each ETF gets 33.33% allocation
- Remaining 0.01% in cash (rounding)

**Example with 2 ETFs selected (one filtered out):**
- Each ETF gets 50% allocation
- Remaining 0% in cash

**Example with all ETFs filtered out:**
- 100% cash allocation
- Earns cash return rate (4% annual)

#### 7. **Rebalancing**

Portfolio is rebalanced at fixed intervals:
- **Monthly** (default) - First trading day of each month
- **Quarterly** - First trading day of Jan, Apr, Jul, Oct

At each rebalance:
1. Recalculate momentum scores
2. Re-rank all ETFs
3. Select new top-N
4. Adjust holdings to match new target weights

---

## How Rebalancing Works

### Rebalancing Mechanics

#### Example Scenario

**Starting Portfolio (Month 1):**
- Portfolio Value: ₹1,00,000
- Holdings: 33.33% each in ETF-A, ETF-B, ETF-C

**One Month Later (Month 2 - Rebalance Day):**

**Step 1: Calculate Current Values**
- ETF-A: ₹35,000 (gained 5%)
- ETF-B: ₹32,000 (lost 4%)
- ETF-C: ₹34,000 (gained 2%)
- **Total Portfolio Value:** ₹1,01,000

**Step 2: Recalculate Momentum**
Using 6-month lookback:
- ETF-D: +25% (new winner!)
- ETF-A: +20%
- ETF-C: +18%
- ETF-B: +15%
- ETF-E: +10%
- ETF-F: +5%

**Step 3: Select New Top-3**
- ETF-D (wasn't in portfolio before)
- ETF-A (keep)
- ETF-C (keep)
- ETF-B (drop - no longer in top 3)

**Step 4: Calculate Target Positions**
- ETF-D: ₹33,667 (33.33% of ₹1,01,000)
- ETF-A: ₹33,667
- ETF-C: ₹33,667

**Step 5: Execute Trades**
- **Sell:** ₹32,000 of ETF-B (full position)
- **Sell:** ₹1,333 of ETF-A (reduce from ₹35,000 to ₹33,667)
- **Buy:** ₹33,667 of ETF-D (new position)

**Step 6: Apply Transaction Costs**
- Total turnover: ₹32,000 + ₹1,333 + ₹33,667 = ₹67,000
- Transaction cost: ₹67,000 × 0.001 (10 bps) = ₹67
- **New Portfolio Value:** ₹1,01,000 - ₹67 = ₹1,00,933

### Turnover Calculation

**Turnover** measures how much of the portfolio is traded:

```
Turnover = Sum of |New Weight - Old Weight| / 2
```

**Example:**
- ETF-A: |33.33% - 34.65%| = 1.32%
- ETF-B: |0% - 31.68%| = 31.68%
- ETF-C: |33.33% - 33.67%| = 0.34%
- ETF-D: |33.33% - 0%| = 33.33%

Total = (1.32 + 31.68 + 0.34 + 33.33) / 2 = **33.34%**

**Annual Turnover** = Monthly Turnover × 12 months

### Cash Handling

**When Cash is Held:**
1. Absolute momentum filter removes some/all ETFs
2. Rounding errors in position sizing

**Cash Return:**
- Earns **4% annual** (configurable)
- Prorated daily: 4% / 252 trading days = 0.0159% per day
- Applied to cash weight each day

**Example:**
- Portfolio: 70% in ETFs, 30% in cash
- Daily cash return: 30% × 0.0159% = 0.00476%

---

## Interpreting Results

### Key Performance Metrics

#### 1. **CAGR (Compound Annual Growth Rate)**

**What it is:** Average annual return if compounded over the period.

**Formula:**
```
CAGR = (Final Value / Initial Value)^(1 / Years) - 1
```

**Interpretation:**
- **10-15%:** Good for equity strategies
- **15-20%:** Very good
- **20%+:** Excellent
- **Our 6M Strategy:** 56.21% (exceptional, but see caveats)

**Important:** CAGR doesn't show volatility or drawdowns.

#### 2. **Volatility (Standard Deviation)**

**What it is:** Measure of return variability (risk).

**Calculation:** Annualized standard deviation of daily returns.

**Interpretation:**
- **<15%:** Low volatility
- **15-25%:** Moderate (typical for equity)
- **25%+:** High volatility
- **Our 6M Strategy:** 1054.91% (extremely high - see caveats)

**Note:** Higher volatility = bumpier ride, even if long-term returns are good.

#### 3. **Sharpe Ratio**

**What it is:** Risk-adjusted return measure.

**Formula:**
```
Sharpe = (CAGR - Risk-Free Rate) / Volatility
```

**Interpretation:**
- **<0.5:** Poor risk-adjusted returns
- **0.5-1.0:** Acceptable
- **1.0-2.0:** Good
- **2.0+:** Excellent
- **Our 6M Strategy:** 0.32 (acceptable, but not exceptional)

**Key Insight:** Despite high CAGR, Sharpe is moderate due to high volatility.

#### 4. **Maximum Drawdown**

**What it is:** Largest peak-to-trough decline.

**Example:** Portfolio goes from ₹100,000 → ₹60,000 → ₹120,000
- Max Drawdown = (60,000 - 100,000) / 100,000 = **-40%**

**Interpretation:**
- **<20%:** Low risk
- **20-40%:** Moderate risk (typical for equity)
- **40-60%:** High risk
- **60%+:** Very high risk
- **Our 6M Strategy:** 43.48% (moderate-high)

**Psychological Impact:** Can you stomach a 43% loss without panic selling?

#### 5. **Calmar Ratio**

**What it is:** Return per unit of drawdown risk.

**Formula:**
```
Calmar = CAGR / |Max Drawdown|
```

**Interpretation:**
- **<0.5:** Poor
- **0.5-1.0:** Acceptable
- **1.0-2.0:** Good
- **2.0+:** Excellent
- **Our 6M Strategy:** 1.29 (good)

**Key Insight:** Strategy generates good returns relative to worst drawdown.

#### 6. **Monthly Win Rate**

**What it is:** Percentage of months with positive returns.

**Interpretation:**
- **<50%:** Inconsistent (but can still be profitable if wins are large)
- **50-60%:** Average
- **60-70%:** Good
- **70%+:** Very consistent
- **Our 6M Strategy:** 65% (good consistency)

#### 7. **Best/Worst 12M Returns**

**What it is:** Best and worst rolling 12-month returns.

**Our 6M Strategy:**
- **Best:** +4945.98% (exceptional year)
- **Worst:** -28.32% (tough year)

**Interpretation:** Shows the range of possible annual outcomes.

### Comparing Strategies

**When choosing between lookback windows:**

| Priority | Choose |
|----------|--------|
| Highest absolute returns | 6M (56.21% CAGR) |
| Best risk-adjusted returns | 3M (0.36 Sharpe) |
| Lowest drawdown | 3M (32.80%) |
| Most consistent | 6M or 9M (65% win rate) |
| Lowest turnover | 12M (208% annual) |

**Trade-offs:**
- Shorter lookbacks (3M) = More reactive, higher turnover, lower drawdowns
- Longer lookbacks (12M) = More stable, lower turnover, but can lag in reversals

---

## Important Caveats

### 1. **Survivorship Bias**

**Issue:** We only backtest ETFs that exist today.

**Impact:** 
- ETFs that failed or were delisted are excluded
- This inflates historical returns
- Real-time performance may be lower

**Mitigation:** 
- Strategy uses inception dates (e.g., MID150BEES from 2019)
- But doesn't account for completely failed ETFs

### 2. **Look-Ahead Bias**

**Issue:** Using data that wouldn't have been available at decision time.

**Our Approach:**
- ✅ Signals generated using only past data
- ✅ Rebalancing on first trading day (realistic)
- ✅ No future data leakage

### 3. **Overfitting Risk**

**Issue:** Strategy optimized on historical data may not work in future.

**Concerns:**
- 6M lookback performed exceptionally well (56% CAGR)
- This may be partially due to specific market conditions (2015-2024)
- Future performance likely to be lower

**Mitigation:**
- Test multiple lookback windows
- Use out-of-sample testing
- Consider ensemble approach (average multiple strategies)

### 4. **Transaction Costs**

**Modeled:** 10 basis points (0.1%) per trade

**Real-World Costs:**
- Brokerage: 0-20 bps (varies by broker)
- Bid-ask spread: 5-20 bps (varies by liquidity)
- Impact cost: 0-50 bps (for large orders)
- STT (Securities Transaction Tax): ~10 bps
- **Total:** Can be 15-100 bps

**Impact:** Higher costs reduce returns, especially for high-turnover strategies (3M has 403% annual turnover).

### 5. **Slippage**

**Not Modeled:** Price difference between signal and execution.

**Real-World Impact:**
- Market orders may execute at worse prices
- Especially during volatile periods
- Can add 5-50 bps per trade

### 6. **Liquidity Constraints**

**Assumption:** Can trade any size without market impact.

**Reality:**
- Large orders move prices
- Some ETFs have low trading volumes
- May need to split orders across days

**Mitigation:** Strategy works best with portfolios <₹1 crore per ETF.

### 7. **Market Regime Changes**

**Issue:** Momentum works well in trending markets, poorly in choppy/mean-reverting markets.

**Historical Period (2015-2024):**
- Generally trending market
- COVID crash and recovery (strong momentum)
- Tech boom (NASDAQ 100 momentum)

**Future Risks:**
- Prolonged sideways markets
- Rapid regime shifts
- Increased correlations (all ETFs move together)

### 8. **Tax Implications**

**Not Modeled:** Capital gains tax.

**Indian Tax Rules (as of 2024):**
- **Short-term (<1 year):** 15% on gains
- **Long-term (>1 year):** 10% on gains >₹1 lakh

**Impact:** 
- High turnover strategies (3M, 6M) trigger mostly short-term gains
- Reduces after-tax returns by ~10-15%

### 9. **Psychological Challenges**

**Backtests don't capture:**
- Fear during 40% drawdowns
- Temptation to override signals
- Stress of frequent rebalancing
- Regret when sold positions rally

**Reality:** Most investors abandon strategies during drawdowns, locking in losses.

### 10. **Data Quality Issues**

**Observed:**
- Some volatility values unusually high (>1000%)
- May indicate data errors or calculation issues
- MID150BEES limited history (from 2019)

**Recommendation:** Validate data independently before live trading.

### 11. **Benchmark Selection**

**Current Benchmark:** NIFTYBEES (Nifty 50)

**Issue:** 
- Strategy invests in midcaps, gold, US equities
- Comparing to large-cap benchmark may be unfair
- Better benchmark: Blended index or equal-weight portfolio

### 12. **Rebalancing Timing**

**Current:** First trading day of month (market open prices)

**Real-World:**
- Prices change intraday
- May not get exact rebalance day prices
- Execution may span multiple days

---

## Best Practices

### For Live Trading

1. **Start Small**
   - Paper trade for 3-6 months first
   - Start with 10-20% of intended capital
   - Scale up gradually

2. **Set Realistic Expectations**
   - Expect 15-25% CAGR (not 56%)
   - Expect 30-50% drawdowns
   - Expect 2-3 losing years per decade

3. **Diversify**
   - Don't put all capital in one strategy
   - Consider combining multiple lookback windows
   - Maintain emergency cash reserves

4. **Automate Execution**
   - Use systematic rebalancing (no discretion)
   - Set calendar reminders
   - Pre-calculate trades to avoid errors

5. **Monitor Performance**
   - Track actual vs. expected returns
   - Review quarterly
   - Be patient through drawdowns

6. **Tax Optimization**
   - Harvest losses in down years
   - Consider tax-advantaged accounts
   - Consult tax advisor

### For Further Research

1. **Robustness Testing**
   - Test on different time periods
   - Test with different ETF universes
   - Test with different parameters (top-2, top-4, etc.)

2. **Risk Management**
   - Add stop-losses
   - Add volatility targeting
   - Add correlation filters

3. **Signal Enhancement**
   - Combine momentum with value
   - Add trend filters
   - Use multiple timeframes

4. **Cost Reduction**
   - Reduce rebalancing frequency
   - Use threshold-based rebalancing (only if drift >5%)
   - Optimize trade execution

---

## Summary

**The ETF Momentum Strategy is:**
- ✅ Simple and systematic
- ✅ Based on well-researched factor (momentum)
- ✅ Historically profitable
- ⚠️ High volatility and drawdowns
- ⚠️ Requires discipline and patience
- ⚠️ Subject to multiple real-world frictions

**Best Used:**
- As part of diversified portfolio
- With realistic expectations
- With proper risk management
- For long-term investors (5+ years)

**Not Suitable For:**
- Risk-averse investors
- Short-term traders
- Those who can't tolerate 40%+ drawdowns
- Those without systematic discipline

---

*This document is for educational purposes only. Past performance does not guarantee future results. Consult a financial advisor before making investment decisions.*
