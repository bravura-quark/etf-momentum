"""
Utility Functions for ETF Momentum Backtesting

Helper functions for formatting, data export, and reporting.
"""

import pandas as pd
from typing import Dict
from pathlib import Path


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format a decimal value as percentage.
    
    Args:
        value: Decimal value (e.g., 0.15 for 15%)
        decimals: Number of decimal places
        
    Returns:
        Formatted string (e.g., "15.00%")
    """
    return f"{value * 100:.{decimals}f}%"


def format_currency(value: float, currency: str = '₹') -> str:
    """
    Format a value as currency.
    
    Args:
        value: Numeric value
        currency: Currency symbol
        
    Returns:
        Formatted string (e.g., "₹1,00,000")
    """
    return f"{currency}{value:,.2f}"


def save_results_to_csv(all_results: Dict[int, Dict], 
                        benchmark_results: Dict,
                        filename: str) -> None:
    """
    Save backtest results to CSV file.
    
    Args:
        all_results: Dictionary of {lookback_window: results}
        benchmark_results: Benchmark results dictionary
        filename: Output filename
    """
    # Create output directory
    output_path = Path(filename)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Prepare data for CSV
    rows = []
    
    # Add benchmark row
    if benchmark_results and 'metrics' in benchmark_results:
        bench_metrics = benchmark_results['metrics']
        rows.append({
            'Strategy': 'Benchmark',
            'Lookback_Window': 'N/A',
            'CAGR': bench_metrics['cagr'],
            'Volatility': bench_metrics['volatility'],
            'Sharpe_Ratio': bench_metrics['sharpe_ratio'],
            'Max_Drawdown': bench_metrics['max_drawdown'],
            'Calmar_Ratio': bench_metrics['calmar_ratio'],
            'Monthly_Win_Rate': bench_metrics['monthly_win_rate'],
            'Best_12M_Return': bench_metrics['best_12m_return'],
            'Worst_12M_Return': bench_metrics['worst_12m_return'],
            'Turnover_Per_Year': bench_metrics['turnover_per_year'],
            'Total_Trades': bench_metrics['total_trades'],
            'Final_Value': bench_metrics['final_value'],
            'Total_Return': bench_metrics['total_return']
        })
    
    # Add strategy rows
    for lookback, results in sorted(all_results.items()):
        metrics = results['metrics']
        rows.append({
            'Strategy': 'Momentum',
            'Lookback_Window': f'{lookback}M',
            'CAGR': metrics['cagr'],
            'Volatility': metrics['volatility'],
            'Sharpe_Ratio': metrics['sharpe_ratio'],
            'Max_Drawdown': metrics['max_drawdown'],
            'Calmar_Ratio': metrics['calmar_ratio'],
            'Monthly_Win_Rate': metrics['monthly_win_rate'],
            'Best_12M_Return': metrics['best_12m_return'],
            'Worst_12M_Return': metrics['worst_12m_return'],
            'Turnover_Per_Year': metrics['turnover_per_year'],
            'Total_Trades': metrics['total_trades'],
            'Final_Value': metrics['final_value'],
            'Total_Return': metrics['total_return']
        })
    
    # Create DataFrame and save
    df = pd.DataFrame(rows)
    df.to_csv(filename, index=False)
    print(f"Saved results to: {filename}")
    
    # Also save detailed portfolio values
    values_filename = output_path.parent / f"{output_path.stem}_portfolio_values.csv"
    
    values_data = {}
    
    # Add benchmark
    if benchmark_results and 'benchmark_values' in benchmark_results:
        values_data['Benchmark'] = benchmark_results['benchmark_values']
    
    # Add strategies
    for lookback, results in sorted(all_results.items()):
        values_data[f'{lookback}M'] = results['portfolio_values']
    
    values_df = pd.DataFrame(values_data)
    values_df.to_csv(values_filename)
    print(f"Saved portfolio values to: {values_filename}")


def load_results_from_csv(filename: str) -> pd.DataFrame:
    """
    Load backtest results from CSV file.
    
    Args:
        filename: Input filename
        
    Returns:
        DataFrame with results
    """
    return pd.read_csv(filename)


def generate_summary_report(all_results: Dict[int, Dict],
                           benchmark_results: Dict,
                           config) -> str:
    """
    Generate a text summary report.
    
    Args:
        all_results: Dictionary of {lookback_window: results}
        benchmark_results: Benchmark results dictionary
        config: BacktestConfig object
        
    Returns:
        Formatted text report
    """
    lines = []
    lines.append("=" * 80)
    lines.append("ETF MOMENTUM BACKTEST SUMMARY REPORT")
    lines.append("=" * 80)
    lines.append("")
    
    # Configuration
    lines.append("CONFIGURATION")
    lines.append("-" * 80)
    lines.append(f"ETF Universe: {', '.join(config.etf_universe)}")
    lines.append(f"Lookback Windows: {config.momentum_lookback_windows} months")
    lines.append(f"Top-N Selection: {config.top_n_etfs}")
    lines.append(f"Rebalance Frequency: {config.rebalance_frequency}")
    lines.append(f"Absolute Momentum Filter: {config.absolute_momentum_filter}")
    lines.append(f"Transaction Cost: {config.transaction_cost_bps} bps")
    lines.append(f"Cash Return Rate: {config.cash_return_rate}%")
    lines.append(f"Period: {config.start_date} to {config.end_date}")
    lines.append("")
    
    # Results
    lines.append("RESULTS SUMMARY")
    lines.append("-" * 80)
    
    for lookback in sorted(all_results.keys()):
        metrics = all_results[lookback]['metrics']
        lines.append(f"\n{lookback}-Month Momentum Strategy:")
        lines.append(f"  CAGR: {format_percentage(metrics['cagr'])}")
        lines.append(f"  Volatility: {format_percentage(metrics['volatility'])}")
        lines.append(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        lines.append(f"  Max Drawdown: {format_percentage(metrics['max_drawdown'])}")
        lines.append(f"  Calmar Ratio: {metrics['calmar_ratio']:.2f}")
        lines.append(f"  Monthly Win Rate: {format_percentage(metrics['monthly_win_rate'])}")
        lines.append(f"  Final Value: {format_currency(metrics['final_value'])}")
    
    # Benchmark
    if benchmark_results and 'metrics' in benchmark_results:
        metrics = benchmark_results['metrics']
        lines.append(f"\nBenchmark (Nifty 50):")
        lines.append(f"  CAGR: {format_percentage(metrics['cagr'])}")
        lines.append(f"  Volatility: {format_percentage(metrics['volatility'])}")
        lines.append(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        lines.append(f"  Max Drawdown: {format_percentage(metrics['max_drawdown'])}")
        lines.append(f"  Final Value: {format_currency(metrics['final_value'])}")
    
    lines.append("")
    lines.append("=" * 80)
    
    return "\n".join(lines)


def validate_config(config) -> bool:
    """
    Validate configuration parameters.
    
    Args:
        config: BacktestConfig object
        
    Returns:
        True if valid, raises ValueError otherwise
    """
    try:
        config.validate()
        return True
    except AssertionError as e:
        raise ValueError(f"Invalid configuration: {str(e)}")
