"""
Visualization Module for ETF Momentum Backtesting

Generates charts and plots for backtest analysis.
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import pandas as pd
import numpy as np
from typing import Dict, List
from pathlib import Path

# Set style
sns.set_style("darkgrid")
plt.rcParams['figure.figsize'] = (14, 8)
plt.rcParams['font.size'] = 10


class BacktestVisualizer:
    """Creates visualizations for backtest results."""
    
    def __init__(self, output_dir: str = 'results'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def plot_equity_curve(self, portfolio_values: pd.Series, 
                         benchmark_values: pd.Series,
                         lookback_window: int,
                         save: bool = True) -> None:
        """
        Plot equity curve vs benchmark.
        
        Args:
            portfolio_values: Portfolio value series
            benchmark_values: Benchmark value series
            lookback_window: Momentum lookback window (for title)
            save: Whether to save the plot
        """
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Plot both series
        ax.plot(portfolio_values.index, portfolio_values.values, 
               label=f'Strategy ({lookback_window}M)', linewidth=2, color='#2E86AB')
        ax.plot(benchmark_values.index, benchmark_values.values,
               label='Benchmark (Nifty 50)', linewidth=2, color='#A23B72', alpha=0.7)
        
        # Formatting
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Portfolio Value (₹)', fontsize=12, fontweight='bold')
        ax.set_title(f'Equity Curve: {lookback_window}-Month Momentum Strategy vs Benchmark',
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper left', fontsize=11)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        plt.xticks(rotation=45)
        
        # Add value labels
        final_port = portfolio_values.iloc[-1]
        final_bench = benchmark_values.iloc[-1]
        ax.text(0.02, 0.98, f'Final Portfolio: ₹{final_port:,.0f}',
               transform=ax.transAxes, fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        ax.text(0.02, 0.92, f'Final Benchmark: ₹{final_bench:,.0f}',
               transform=ax.transAxes, fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))
        
        plt.tight_layout()
        
        if save:
            filename = self.output_dir / f'equity_curve_{lookback_window}m.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
    
    def plot_drawdown_curve(self, portfolio_values: pd.Series,
                           benchmark_values: pd.Series,
                           save: bool = True) -> None:
        """
        Plot drawdown curve (underwater equity).
        
        Args:
            portfolio_values: Portfolio value series
            benchmark_values: Benchmark value series
            save: Whether to save the plot
        """
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Calculate drawdowns
        port_cummax = portfolio_values.cummax()
        port_dd = (portfolio_values - port_cummax) / port_cummax * 100
        
        bench_cummax = benchmark_values.cummax()
        bench_dd = (benchmark_values - bench_cummax) / bench_cummax * 100
        
        # Plot
        ax.fill_between(port_dd.index, port_dd.values, 0, 
                        alpha=0.3, color='#2E86AB', label='Strategy')
        ax.plot(port_dd.index, port_dd.values, 
               linewidth=2, color='#2E86AB')
        
        ax.fill_between(bench_dd.index, bench_dd.values, 0,
                        alpha=0.3, color='#A23B72', label='Benchmark')
        ax.plot(bench_dd.index, bench_dd.values,
               linewidth=2, color='#A23B72', alpha=0.7)
        
        # Formatting
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Drawdown (%)', fontsize=12, fontweight='bold')
        ax.set_title('Drawdown Curve: Strategy vs Benchmark',
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='lower right', fontsize=11)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        plt.xticks(rotation=45)
        
        # Add max drawdown labels
        max_port_dd = port_dd.min()
        max_bench_dd = bench_dd.min()
        ax.text(0.02, 0.05, f'Max Strategy DD: {max_port_dd:.1f}%',
               transform=ax.transAxes, fontsize=10,
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        ax.text(0.02, 0.11, f'Max Benchmark DD: {max_bench_dd:.1f}%',
               transform=ax.transAxes, fontsize=10,
               bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))
        
        plt.tight_layout()
        
        if save:
            filename = self.output_dir / 'drawdown_curve.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
    
    def plot_annual_returns_heatmap(self, results_dict: Dict[int, Dict],
                                   save: bool = True) -> None:
        """
        Plot year-by-year returns heatmap for different lookback windows.
        
        Args:
            results_dict: Dictionary of {lookback_window: results}
            save: Whether to save the plot
        """
        # Collect annual returns for each lookback window
        annual_returns_data = {}
        
        for lookback, result in results_dict.items():
            portfolio_values = result['portfolio_values']
            returns = portfolio_values.pct_change().fillna(0)
            
            # Calculate annual returns
            annual_returns = returns.resample('Y').apply(lambda x: (1 + x).prod() - 1) * 100
            annual_returns.index = annual_returns.index.year
            
            annual_returns_data[f'{lookback}M'] = annual_returns
        
        # Create DataFrame
        df = pd.DataFrame(annual_returns_data)
        
        if df.empty:
            print("No data for heatmap")
            return
        
        # Create heatmap
        fig, ax = plt.subplots(figsize=(12, 8))
        
        sns.heatmap(df, annot=True, fmt='.1f', cmap='RdYlGn', center=0,
                   cbar_kws={'label': 'Annual Return (%)'}, ax=ax,
                   linewidths=0.5, linecolor='gray')
        
        ax.set_xlabel('Lookback Window', fontsize=12, fontweight='bold')
        ax.set_ylabel('Year', fontsize=12, fontweight='bold')
        ax.set_title('Annual Returns by Lookback Window (%)',
                    fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        
        if save:
            filename = self.output_dir / 'annual_returns_heatmap.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
    
    def plot_lookback_comparison(self, results_dict: Dict[int, Dict],
                                save: bool = True) -> None:
        """
        Plot comparison of different lookback windows.
        
        Args:
            results_dict: Dictionary of {lookback_window: results}
            save: Whether to save the plot
        """
        fig, ax = plt.subplots(figsize=(14, 8))
        
        colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D', '#6A994E', '#BC4B51']
        
        for idx, (lookback, result) in enumerate(results_dict.items()):
            portfolio_values = result['portfolio_values']
            metrics = result['metrics']
            
            label = (f"{lookback}M (CAGR: {metrics['cagr']*100:.1f}%, "
                    f"Sharpe: {metrics['sharpe_ratio']:.2f})")
            
            ax.plot(portfolio_values.index, portfolio_values.values,
                   label=label, linewidth=2, color=colors[idx % len(colors)])
        
        # Formatting
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Portfolio Value (₹)', fontsize=12, fontweight='bold')
        ax.set_title('Lookback Window Comparison',
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        if save:
            filename = self.output_dir / 'lookback_comparison.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
    
    def plot_monthly_returns_distribution(self, returns: pd.Series,
                                         lookback_window: int,
                                         save: bool = True) -> None:
        """
        Plot distribution of monthly returns.
        
        Args:
            returns: Daily returns series
            lookback_window: Lookback window (for title)
            save: Whether to save the plot
        """
        # Calculate monthly returns
        monthly_returns = returns.resample('M').apply(lambda x: (1 + x).prod() - 1) * 100
        monthly_returns = monthly_returns.dropna()
        
        if len(monthly_returns) == 0:
            print("No monthly returns data")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Histogram
        ax1.hist(monthly_returns, bins=30, alpha=0.7, color='#2E86AB', edgecolor='black')
        ax1.axvline(monthly_returns.mean(), color='red', linestyle='--', 
                   linewidth=2, label=f'Mean: {monthly_returns.mean():.2f}%')
        ax1.axvline(0, color='black', linestyle='-', linewidth=1, alpha=0.5)
        ax1.set_xlabel('Monthly Return (%)', fontsize=11, fontweight='bold')
        ax1.set_ylabel('Frequency', fontsize=11, fontweight='bold')
        ax1.set_title(f'Monthly Returns Distribution ({lookback_window}M)',
                     fontsize=12, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Box plot
        ax2.boxplot(monthly_returns, vert=True, patch_artist=True,
                   boxprops=dict(facecolor='#2E86AB', alpha=0.7),
                   medianprops=dict(color='red', linewidth=2))
        ax2.set_ylabel('Monthly Return (%)', fontsize=11, fontweight='bold')
        ax2.set_title(f'Monthly Returns Box Plot ({lookback_window}M)',
                     fontsize=12, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        
        if save:
            filename = self.output_dir / f'monthly_returns_dist_{lookback_window}m.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
    
    def plot_rolling_sharpe(self, returns: pd.Series, window: int = 252,
                           lookback_window: int = None,
                           save: bool = True) -> None:
        """
        Plot rolling Sharpe ratio.
        
        Args:
            returns: Daily returns series
            window: Rolling window in days
            lookback_window: Lookback window (for title)
            save: Whether to save the plot
        """
        # Calculate rolling Sharpe
        rolling_sharpe = returns.rolling(window=window).apply(
            lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0
        )
        
        fig, ax = plt.subplots(figsize=(14, 6))
        
        ax.plot(rolling_sharpe.index, rolling_sharpe.values,
               linewidth=2, color='#2E86AB')
        ax.axhline(0, color='black', linestyle='-', linewidth=1, alpha=0.5)
        ax.axhline(1, color='green', linestyle='--', linewidth=1, alpha=0.5, label='Sharpe = 1')
        
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Rolling Sharpe Ratio', fontsize=12, fontweight='bold')
        title = f'Rolling {window}-Day Sharpe Ratio'
        if lookback_window:
            title += f' ({lookback_window}M)'
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        if save:
            suffix = f'_{lookback_window}m' if lookback_window else ''
            filename = self.output_dir / f'rolling_sharpe{suffix}.png'
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Saved: {filename}")
        
        plt.close()
