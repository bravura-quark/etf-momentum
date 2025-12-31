"""
Main Execution Script for ETF Momentum Backtesting

Run backtests with configurable parameters and generate comprehensive reports.
"""

import argparse
from datetime import datetime
from typing import Dict
import pandas as pd
import numpy as np

from backtest_engine import (
    BacktestConfig, DataLoader, MomentumSignalGenerator,
    PortfolioManager, PerformanceAnalyzer, BenchmarkComparator
)
from visualization import BacktestVisualizer
from utils import format_percentage, format_currency, save_results_to_csv


class MomentumBacktester:
    """Main backtesting orchestrator."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.config.validate()
        
        self.data_loader = DataLoader(config)
        self.signal_generator = MomentumSignalGenerator(config)
        self.visualizer = BacktestVisualizer()
        
    def run_backtest(self, lookback_window: int) -> Dict:
        """
        Run backtest for a specific lookback window.
        
        Args:
            lookback_window: Momentum lookback window in months
            
        Returns:
            Dictionary with results
        """
        print(f"\n{'='*80}")
        print(f"Running backtest: {lookback_window}-Month Momentum Strategy")
        print(f"{'='*80}\n")
        
        # Load data
        print("Loading ETF data...")
        prices_df = self.data_loader.load_all_etfs()
        
        # Validate data quality
        print("\nValidating data quality...")
        validation_report = self.data_loader.validate_data_quality(prices_df)
        
        # Initialize portfolio manager
        portfolio_manager = PortfolioManager(self.config)
        
        # Get rebalance dates
        rebalance_dates = portfolio_manager.get_rebalance_dates(prices_df)
        print(f"\nRebalance frequency: {self.config.rebalance_frequency}")
        print(f"Total rebalance dates: {len(rebalance_dates)}")
        
        # Initialize portfolio tracking
        initial_value = 100000.0  # Starting with ₹1 lakh
        portfolio_values = pd.Series(index=prices_df.index, dtype=float)
        portfolio_values.iloc[0] = initial_value
        
        # Track holdings (units) and cash
        current_holdings = {ticker: 0.0 for ticker in prices_df.columns}
        current_cash = initial_value
        
        # Track daily portfolio value
        current_value = initial_value
        
        print("\nRunning backtest simulation...")
        
        for i, date in enumerate(prices_df.index):
            # Check if it's a rebalance date
            if date in rebalance_dates:
                print(f"  Rebalancing on {date.date()}...")
                
                # Generate signals
                signals = self.signal_generator.generate_signals(
                    prices_df, date, lookback_window
                )
                
                # Get current portfolio value for rebalancing
                # Value = Cash + Sum(Units * Price)
                current_total_value = current_cash
                current_weights_from_holdings = {}
                
                for ticker in current_holdings:
                    units = current_holdings[ticker]
                    if units > 0:
                        pos_value = units * prices_df[ticker].iloc[i]
                        current_total_value += pos_value
                        current_weights_from_holdings[ticker] = pos_value
                
                # Normalize weights
                if current_total_value > 0:
                    current_weights_from_holdings = {
                        k: v / current_total_value for k, v in current_weights_from_holdings.items()
                    }
                
                # Calculate target weights (using existing logic)
                new_weights, _ = portfolio_manager.rebalance_portfolio(
                    date, signals, current_weights_from_holdings, list(prices_df.columns)
                )
                
                # Calculate Turnover Cost
                # We need to manually calculate turnover based on value changes
                # But to keep it simple and clean, allow the manager to give us target weights
                # And we assume the cost estimate from manager is approx correct or we recalculate it?
                # Better: Recalculate cost based on value traded.
                
                # Determine target value for each ETF
                target_values = {t: current_total_value * w for t, w in new_weights.items()}
                
                # Calculate trades and actual cost
                total_traded_value = 0.0
                new_holdings = current_holdings.copy()
                
                for ticker in prices_df.columns:
                    price = prices_df[ticker].iloc[i]
                    if pd.isna(price) or price <= 0:
                        continue
                        
                    current_pos_value = current_holdings[ticker] * price
                    target_pos_value = target_values.get(ticker, 0.0)
                    
                    trade_value = abs(target_pos_value - current_pos_value)
                    total_traded_value += trade_value
                    
                    # Update holdings (units)
                    new_holdings[ticker] = target_pos_value / price
                
                # Apply transaction cost
                cost = total_traded_value * (self.config.transaction_cost_bps / 10000.0)
                
                # Update cash (Cash = Total Value - Invested Value - Cost)
                invested_value = sum(new_holdings[t] * prices_df[t].iloc[i] for t in new_holdings if new_holdings[t] > 0 and not pd.isna(prices_df[t].iloc[i]))
                current_cash = current_total_value - invested_value - cost
                
                current_holdings = new_holdings
            
            # Update Portfolio Value for the day
            # Value = Cash + Sum(Holdings * Price)
            daily_invested_value = 0.0
            for ticker, units in current_holdings.items():
                price = prices_df[ticker].iloc[i]
                if units > 0:
                    if pd.isna(price): 
                        continue 
                    daily_invested_value += units * price
            
            # Accrue interest on cash (daily)
            if current_cash > 0:
                daily_interest = current_cash * ((self.config.cash_return_rate / 100.0) / 252.0)
                current_cash += daily_interest
                
            current_value = current_cash + daily_invested_value
            portfolio_values.iloc[i] = current_value
        
        print(f"\nBacktest complete!")
        print(f"Final portfolio value: ₹{current_value:,.2f}")
        
        # Calculate performance metrics
        print("\nCalculating performance metrics...")
        analyzer = PerformanceAnalyzer(self.config)
        metrics = analyzer.generate_metrics_dict(portfolio_values, portfolio_manager)
        
        # Store results
        results = {
            'lookback_window': lookback_window,
            'portfolio_values': portfolio_values,
            'metrics': metrics,
            'rebalance_history': portfolio_manager.rebalance_history,
            'validation_report': validation_report
        }
        
        return results
    
    def run_all_lookbacks(self) -> Dict[int, Dict]:
        """
        Run backtests for all lookback windows.
        
        Returns:
            Dictionary of {lookback_window: results}
        """
        all_results = {}
        
        for lookback in self.config.momentum_lookback_windows:
            results = self.run_backtest(lookback)
            all_results[lookback] = results
        
        return all_results
    
    def generate_benchmark_comparison(self, prices_df: pd.DataFrame) -> Dict:
        """Generate benchmark results."""
        print(f"\n{'='*80}")
        print("Calculating Benchmark Performance")
        print(f"{'='*80}\n")
        
        comparator = BenchmarkComparator(self.config)
        benchmark_data = comparator.load_benchmark(prices_df)
        
        if benchmark_data is None:
            print("WARNING: Could not load benchmark data")
            return {}
        
        # Calculate benchmark metrics
        benchmark_metrics = comparator.calculate_benchmark_metrics()
        
        # Create benchmark portfolio values
        initial_value = 100000
        benchmark_values = benchmark_data / benchmark_data.iloc[0] * initial_value
        
        return {
            'benchmark_values': benchmark_values,
            'metrics': benchmark_metrics
        }
    
    def print_summary_report(self, all_results: Dict[int, Dict], 
                            benchmark_results: Dict) -> None:
        """Print comprehensive summary report."""
        print(f"\n{'='*80}")
        print("BACKTEST SUMMARY REPORT")
        print(f"{'='*80}\n")
        
        # Strategy inputs
        print("STRATEGY CONFIGURATION")
        print("-" * 80)
        print(f"ETF Universe: {', '.join(self.config.etf_universe)}")
        print(f"Lookback Windows: {self.config.momentum_lookback_windows} months")
        print(f"Top-N Selection: {self.config.top_n_etfs} ETFs")
        print(f"Rebalance Frequency: {self.config.rebalance_frequency}")
        print(f"Absolute Momentum Filter: {self.config.absolute_momentum_filter}")
        print(f"Transaction Cost: {self.config.transaction_cost_bps} bps")
        print(f"Cash Return Rate: {self.config.cash_return_rate}%")
        print(f"Backtest Period: {self.config.start_date} to {self.config.end_date}")
        
        # Performance comparison table
        print(f"\n{'='*80}")
        print("PERFORMANCE METRICS COMPARISON")
        print(f"{'='*80}\n")
        
        # Create comparison table
        headers = ['Metric', 'Benchmark'] + [f'{lw}M' for lw in sorted(all_results.keys())]
        
        metrics_to_show = [
            ('CAGR', 'cagr', lambda x: f"{x*100:.2f}%"),
            ('Volatility', 'volatility', lambda x: f"{x*100:.2f}%"),
            ('Sharpe Ratio', 'sharpe_ratio', lambda x: f"{x:.2f}"),
            ('Max Drawdown', 'max_drawdown', lambda x: f"{x*100:.2f}%"),
            ('Calmar Ratio', 'calmar_ratio', lambda x: f"{x:.2f}"),
            ('Monthly Win Rate', 'monthly_win_rate', lambda x: f"{x*100:.1f}%"),
            ('Best 12M Return', 'best_12m_return', lambda x: f"{x*100:.2f}%"),
            ('Worst 12M Return', 'worst_12m_return', lambda x: f"{x*100:.2f}%"),
            ('Turnover/Year', 'turnover_per_year', lambda x: f"{x*100:.1f}%"),
            ('Total Trades', 'total_trades', lambda x: f"{int(x)}"),
            ('Final Value', 'final_value', lambda x: f"₹{x:,.0f}"),
            ('Total Return', 'total_return', lambda x: f"{x*100:.2f}%"),
        ]
        
        # Print header
        print(f"{'Metric':<20}", end='')
        print(f"{'Benchmark':>15}", end='')
        for lw in sorted(all_results.keys()):
            print(f"{f'{lw}M':>15}", end='')
        print()
        print("-" * (20 + 15 * (len(all_results) + 1)))
        
        # Print each metric
        for metric_name, metric_key, formatter in metrics_to_show:
            print(f"{metric_name:<20}", end='')
            
            # Benchmark value
            if benchmark_results and 'metrics' in benchmark_results:
                bench_val = benchmark_results['metrics'].get(metric_key, 0)
                print(f"{formatter(bench_val):>15}", end='')
            else:
                print(f"{'N/A':>15}", end='')
            
            # Strategy values
            for lw in sorted(all_results.keys()):
                val = all_results[lw]['metrics'][metric_key]
                print(f"{formatter(val):>15}", end='')
            
            print()
        
        print("\n" + "="*80)
        
        # Key insights
        print("\nKEY INSIGHTS")
        print("-" * 80)
        
        # Find best performing lookback
        best_sharpe_lw = max(all_results.keys(), 
                            key=lambda x: all_results[x]['metrics']['sharpe_ratio'])
        best_cagr_lw = max(all_results.keys(),
                          key=lambda x: all_results[x]['metrics']['cagr'])
        best_calmar_lw = max(all_results.keys(),
                            key=lambda x: all_results[x]['metrics']['calmar_ratio'])
        
        print(f"• Best Sharpe Ratio: {best_sharpe_lw}M "
              f"({all_results[best_sharpe_lw]['metrics']['sharpe_ratio']:.2f})")
        print(f"• Best CAGR: {best_cagr_lw}M "
              f"({all_results[best_cagr_lw]['metrics']['cagr']*100:.2f}%)")
        print(f"• Best Calmar Ratio: {best_calmar_lw}M "
              f"({all_results[best_calmar_lw]['metrics']['calmar_ratio']:.2f})")
        
        # Compare to benchmark
        if benchmark_results and 'metrics' in benchmark_results:
            bench_cagr = benchmark_results['metrics']['cagr']
            bench_sharpe = benchmark_results['metrics']['sharpe_ratio']
            
            print(f"\n• Benchmark CAGR: {bench_cagr*100:.2f}%")
            print(f"• Benchmark Sharpe: {bench_sharpe:.2f}")
            
            for lw in sorted(all_results.keys()):
                strat_cagr = all_results[lw]['metrics']['cagr']
                outperformance = (strat_cagr - bench_cagr) * 100
                print(f"• {lw}M Strategy vs Benchmark: {outperformance:+.2f}% CAGR")
        
        print("\n" + "="*80 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='ETF Momentum Backtesting Engine',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--lookback', type=int, nargs='+',
                       help='Momentum lookback windows in months (e.g., 3 6 12)')
    parser.add_argument('--top-n', type=int,
                       help='Number of top ETFs to select')
    parser.add_argument('--start-date', type=str,
                       help='Backtest start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str,
                       help='Backtest end date (YYYY-MM-DD)')
    parser.add_argument('--rebalance', type=str, choices=['monthly', 'quarterly'],
                       help='Rebalance frequency')
    parser.add_argument('--no-abs-filter', action='store_true',
                       help='Disable absolute momentum filter')
    parser.add_argument('--transaction-cost', type=float,
                       help='Transaction cost in basis points')
    parser.add_argument('--cash-rate', type=float,
                       help='Cash return rate (annualized %%)')
    
    args = parser.parse_args()
    
    # Create configuration
    config = BacktestConfig()
    
    # Override with command-line arguments
    if args.lookback:
        config.momentum_lookback_windows = args.lookback
    if args.top_n:
        config.top_n_etfs = args.top_n
    if args.start_date:
        config.start_date = args.start_date
    if args.end_date:
        config.end_date = args.end_date
    if args.rebalance:
        config.rebalance_frequency = args.rebalance
    if args.no_abs_filter:
        config.absolute_momentum_filter = False
    if args.transaction_cost:
        config.transaction_cost_bps = args.transaction_cost
    if args.cash_rate:
        config.cash_return_rate = args.cash_rate
    
    # Run backtest
    backtester = MomentumBacktester(config)
    
    # Run all lookback windows
    all_results = backtester.run_all_lookbacks()
    
    # Load benchmark
    data_loader = DataLoader(config)
    prices_df = data_loader.load_all_etfs()
    benchmark_results = backtester.generate_benchmark_comparison(prices_df)
    
    # Generate visualizations
    print(f"\n{'='*80}")
    print("Generating Visualizations")
    print(f"{'='*80}\n")
    
    visualizer = BacktestVisualizer()
    
    # Equity curves for each lookback
    for lookback, results in all_results.items():
        visualizer.plot_equity_curve(
            results['portfolio_values'],
            benchmark_results['benchmark_values'],
            lookback
        )
    
    # Drawdown curve (use first lookback)
    first_lookback = sorted(all_results.keys())[0]
    visualizer.plot_drawdown_curve(
        all_results[first_lookback]['portfolio_values'],
        benchmark_results['benchmark_values']
    )
    
    # Annual returns heatmap
    visualizer.plot_annual_returns_heatmap(all_results)
    
    # Lookback comparison
    visualizer.plot_lookback_comparison(all_results)
    
    # Monthly returns distribution for each lookback
    for lookback, results in all_results.items():
        returns = results['portfolio_values'].pct_change().fillna(0)
        visualizer.plot_monthly_returns_distribution(returns, lookback)
    
    # Print summary report
    backtester.print_summary_report(all_results, benchmark_results)
    
    # Save results to CSV
    print("Saving results to CSV...")
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    save_results_to_csv(all_results, benchmark_results, f'results/backtest_results_{timestamp}.csv')
    
    print("\nBacktest complete! Check the 'results' directory for charts and data.")


if __name__ == '__main__':
    main()
