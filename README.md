# ETF Momentum Backtesting Engine

A comprehensive Python backtesting framework for India-focused ETF momentum strategies. Supports multiple configurable parameters, realistic trading costs, and detailed performance analytics.

## 📚 Documentation

- **[STRATEGY_GUIDE.md](STRATEGY_GUIDE.md)** - Complete guide to understanding the momentum strategy, how rebalancing works, interpreting results, and important caveats

## Features

- **Multiple Momentum Lookback Windows**: Test 3, 6, 9, 12-month momentum strategies
- **Configurable ETF Universe**: Default Indian ETFs (Nifty 50, Bank, Next 50, Midcap 150, Gold, NASDAQ 100)
- **Real Data from Yahoo Finance**: No fabricated data, handles missing data gracefully
- **Realistic Trading Costs**: Configurable transaction costs and cash returns
- **Absolute Momentum Filter**: Optional filter to hold cash when momentum is negative
- **Comprehensive Performance Metrics**: CAGR, Sharpe, Calmar, Max Drawdown, Win Rate, etc.
- **Benchmark Comparison**: Compare against Nifty 50 ETF
- **Rich Visualizations**: Equity curves, drawdown charts, heatmaps, distributions

## Installation

```bash
# Clone or navigate to the project directory
cd etf-momentum

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

Run a backtest with default parameters:

```bash
python run_backtest.py
```

This will:
1. Fetch ETF data from Yahoo Finance
2. Run backtests for 3, 6, 9, and 12-month momentum strategies
3. Generate performance metrics and charts
4. Save results to the `results/` directory

## Usage Examples

### Custom Lookback Windows

```bash
python run_backtest.py --lookback 6 12
```

### Select Top-N ETFs

```bash
python run_backtest.py --top-n 2
```

### Quarterly Rebalancing

```bash
python run_backtest.py --rebalance quarterly
```

### Custom Date Range

```bash
python run_backtest.py --start-date 2018-01-01 --end-date 2023-12-31
```

### Disable Absolute Momentum Filter

```bash
python run_backtest.py --no-abs-filter
```

### Custom Transaction Costs

```bash
python run_backtest.py --transaction-cost 20  # 20 basis points
```

### Combined Options

```bash
python run_backtest.py --lookback 3 6 --top-n 3 --rebalance monthly --transaction-cost 15 --cash-rate 5.0
```

## Configuration

Default configuration is embedded in `backtest_engine.py` (`BacktestConfig` class):

```python
# ETF Universe
etf_universe = [
    'NIFTYBEES.NS',      # Nifty 50
    'BANKBEES.NS',       # Nifty Bank
    'JUNIORBEES.NS',     # Nifty Next 50
    'MID150BEES.NS',     # Nifty Midcap 150
    'GOLDBEES.NS',       # Gold
    'MON100.NS'          # NASDAQ 100
]

# Strategy Parameters
momentum_lookback_windows = [3, 6, 9, 12]  # months
top_n_etfs = 3
rebalance_frequency = 'monthly'
absolute_momentum_filter = True

# Cost Parameters
cash_return_rate = 4.0  # %
transaction_cost_bps = 10.0
risk_free_rate = 6.5  # %

# Backtest Period
start_date = '2015-01-01'
end_date = '2024-12-31'
benchmark_ticker = 'NIFTYBEES.NS'
```

## Output

After running a backtest, you'll find in the `results/` directory:

### Charts (PNG files)
- `equity_curve_3m.png`, `equity_curve_6m.png`, etc. - Portfolio value vs benchmark
- `drawdown_curve.png` - Underwater equity chart
- `annual_returns_heatmap.png` - Year-by-year returns for each lookback window
- `lookback_comparison.png` - All strategies on one chart
- `monthly_returns_dist_3m.png`, etc. - Return distributions

### Data (CSV files)
- `backtest_results_YYYYMMDD_HHMMSS.csv` - Summary metrics
- `backtest_results_YYYYMMDD_HHMMSS_portfolio_values.csv` - Daily portfolio values

### Console Output
Comprehensive summary table with all performance metrics.

## Performance Metrics

The engine calculates:

- **CAGR**: Compound Annual Growth Rate
- **Volatility**: Annualized standard deviation of returns
- **Sharpe Ratio**: Risk-adjusted returns (excess return / volatility)
- **Max Drawdown**: Largest peak-to-trough decline
- **Calmar Ratio**: CAGR / Max Drawdown
- **Monthly Win Rate**: Percentage of positive months
- **Best/Worst 12M Returns**: Rolling 12-month extremes
- **Turnover per Year**: Average annual portfolio turnover
- **Total Trades**: Number of rebalancing trades
- **Final Value**: Ending portfolio value (starting from ₹1,00,000)
- **Total Return**: Cumulative return over backtest period

## Strategy Logic

1. **Momentum Calculation**: For each ETF, calculate trailing return over lookback period
2. **Ranking**: Rank all ETFs by momentum (highest to lowest)
3. **Absolute Filter** (optional): Remove ETFs with negative momentum
4. **Selection**: Select top-N ETFs
5. **Weighting**: Equal-weight selected ETFs
6. **Cash Allocation**: Remaining allocation earns cash return
7. **Rebalancing**: Monthly or quarterly rebalancing
8. **Transaction Costs**: Deduct costs based on turnover

## Data Handling

- **Source**: Yahoo Finance via `yfinance` library
- **No Fabrication**: All data is real; missing data is reported
- **Survivorship Bias**: ETFs only included after their inception date
- **Missing Data**: Forward-filled for holidays and gaps
- **Data Validation**: Checks for anomalies and reports issues

## Limitations & Assumptions

1. **Data Availability**: Some ETFs (e.g., MON100) have limited history
2. **Slippage**: Not modeled separately (included in transaction costs)
3. **Market Impact**: Assumes no price impact from trades
4. **Dividends**: Uses adjusted close prices (dividends reinvested)
5. **Tax**: Does not account for capital gains tax
6. **Liquidity**: Assumes all ETFs are liquid enough for rebalancing

## Interpreting Results

### Good Sharpe Ratio
- \> 1.0: Good risk-adjusted returns
- \> 1.5: Very good
- \> 2.0: Excellent

### Calmar Ratio
- Higher is better (reward per unit of drawdown risk)
- \> 0.5: Reasonable
- \> 1.0: Good

### Max Drawdown
- Lower is better
- < 20%: Low risk
- 20-40%: Moderate risk
- \> 40%: High risk

### Win Rate
- \> 60%: Consistent strategy
- 50-60%: Average
- < 50%: Inconsistent (but can still be profitable if wins are large)

## Troubleshooting

### "No data available for ticker"
- Check if ticker symbol is correct (should end with `.NS` for NSE)
- Verify ETF is listed and has historical data on Yahoo Finance
- Try a more recent start date

### "Not enough data for momentum calculation"
- Increase start date or reduce lookback window
- Some ETFs launched recently and don't have long history

### Charts not generating
- Ensure `results/` directory exists (created automatically)
- Check matplotlib backend if running on server

## Project Structure

```
etf-momentum/
├── backtest_engine.py      # Core backtesting classes
├── visualization.py        # Charting functions
├── run_backtest.py         # Main execution script
├── utils.py                # Helper functions
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── results/               # Output directory (created automatically)
```

## Contributing

To modify the ETF universe, edit the `etf_universe` list in `BacktestConfig` class in `backtest_engine.py`.

To add new performance metrics, extend the `PerformanceAnalyzer` class.

To create new visualizations, add methods to `BacktestVisualizer` class in `visualization.py`.

## License

This project is for educational and research purposes only. Not financial advice.

## Disclaimer

Past performance does not guarantee future results. This backtesting engine is for research and educational purposes only. Always conduct your own due diligence before making investment decisions.
