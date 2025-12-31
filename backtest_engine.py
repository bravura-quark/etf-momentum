"""
ETF Momentum Backtesting Engine

A comprehensive backtesting framework for India-focused ETF momentum strategies.
Supports multiple lookback windows, configurable parameters, and realistic trading costs.
"""

import warnings
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings('ignore', category=FutureWarning)


@dataclass
class BacktestConfig:
    """Configuration parameters for backtesting."""
    
    # ETF Universe
    etf_universe: List[str] = field(default_factory=lambda: [
        'NIFTYBEES.NS',
        'BANKBEES.NS', 
        'JUNIORBEES.NS',
        'MID150BEES.NS',
        'GOLDBEES.NS',
        'MON100.NS'
    ])
    
    # Strategy Parameters
    momentum_lookback_windows: List[int] = field(default_factory=lambda: [3, 6, 9, 12])
    top_n_etfs: int = 3
    rebalance_frequency: str = 'monthly'  # 'monthly' or 'quarterly'
    absolute_momentum_filter: bool = True
    
    # Cost Parameters
    cash_return_rate: float = 4.0  # Annualized %
    transaction_cost_bps: float = 10.0  # Basis points
    risk_free_rate: float = 6.5  # Annualized % for Sharpe ratio
    
    # Backtest Period
    start_date: str = '2015-01-01'
    end_date: str = '2024-12-31'
    benchmark_ticker: str = 'NIFTYBEES.NS'
    
    def validate(self):
        """Validate configuration parameters."""
        assert len(self.etf_universe) > 0, "ETF universe cannot be empty"
        assert self.top_n_etfs > 0, "top_n_etfs must be positive"
        assert self.top_n_etfs <= len(self.etf_universe), "top_n_etfs cannot exceed universe size"
        assert self.rebalance_frequency in ['monthly', 'quarterly'], "Invalid rebalance frequency"
        assert all(w > 0 for w in self.momentum_lookback_windows), "Lookback windows must be positive"
        assert 0 <= self.transaction_cost_bps <= 1000, "Transaction cost must be between 0-1000 bps"
        assert 0 <= self.cash_return_rate <= 20, "Cash return rate must be between 0-20%"


class DataLoader:
    """Handles data fetching and validation from Yahoo Finance."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.data_cache: Dict[str, pd.DataFrame] = {}
        self.inception_dates: Dict[str, datetime] = {}
        
    def fetch_etf_data(self, ticker: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily adjusted closing prices from Yahoo Finance.
        
        Args:
            ticker: ETF ticker symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            DataFrame with Date index and 'Close' column, or None if fetch fails
        """
        try:
            print(f"Fetching data for {ticker}...")
            etf = yf.Ticker(ticker)
            df = etf.history(start=start_date, end=end_date, auto_adjust=True)
            
            if df.empty:
                print(f"  WARNING: No data available for {ticker}")
                return None
                
            # Keep only Close price
            df = df[['Close']].copy()
            df.index = pd.to_datetime(df.index)
            
            # Store inception date (first available date)
            self.inception_dates[ticker] = df.index[0]
            
            print(f"  Loaded {len(df)} days from {df.index[0].date()} to {df.index[-1].date()}")
            return df
            
        except Exception as e:
            print(f"  ERROR fetching {ticker}: {str(e)}")
            return None
    
    def get_etf_inception_date(self, ticker: str) -> Optional[datetime]:
        """Get the inception date for an ETF."""
        return self.inception_dates.get(ticker)
    
    def load_all_etfs(self) -> pd.DataFrame:
        """
        Load all ETFs in the universe and align dates.
        
        Returns:
            DataFrame with Date index and columns for each ETF's closing price
        """
        all_data = {}
        
        for ticker in self.config.etf_universe:
            df = self.fetch_etf_data(ticker, self.config.start_date, self.config.end_date)
            if df is not None:
                all_data[ticker] = df['Close']
                self.data_cache[ticker] = df
        
        if not all_data:
            raise ValueError("No data could be loaded for any ETF in the universe")
        
        # Combine all ETFs into single DataFrame
        combined_df = pd.DataFrame(all_data)
        
        # Forward-fill missing values (handles holidays and missing data)
        combined_df = combined_df.fillna(method='ffill')
        
        # Clean data: Remove unrealistic daily returns (>50% or <-50%)
        # This handles data glitches like unadjusted splits (e.g., NIFTYBEES Dec 2019)
        pct_change = combined_df.pct_change()
        mask = (pct_change > 0.5) | (pct_change < -0.5)
        
        if mask.any().any():
            print("\nWARNING: Detected data anomalies (daily change > 50%). Cleaning data...")
            # We iterate to handle consecutive anomalies if any
            for col in combined_df.columns:
                anomalies = mask[col]
                if anomalies.any():
                    print(f"  Cleaning {anomalies.sum()} anomalies in {col}")
                    # Replace anomaly with NaN then forward fill
                    combined_df.loc[anomalies, col] = np.nan
                    combined_df[col] = combined_df[col].ffill()
        
        # Drop rows where all values are NaN (before any ETF started trading)
        combined_df = combined_df.dropna(how='all')
        
        print(f"\nCombined dataset: {len(combined_df)} days from {combined_df.index[0].date()} to {combined_df.index[-1].date()}")
        print(f"ETFs loaded: {list(combined_df.columns)}")
        
        return combined_df
    
    def validate_data_quality(self, df: pd.DataFrame) -> Dict[str, any]:
        """
        Validate data quality and report issues.
        
        Returns:
            Dictionary with validation results
        """
        report = {
            'total_days': len(df),
            'start_date': df.index[0],
            'end_date': df.index[-1],
            'etfs': list(df.columns),
            'missing_data_pct': {},
            'inception_dates': {}
        }
        
        for ticker in df.columns:
            # Calculate missing data percentage
            missing_pct = df[ticker].isna().sum() / len(df) * 100
            report['missing_data_pct'][ticker] = missing_pct
            
            # Store inception date
            first_valid = df[ticker].first_valid_index()
            report['inception_dates'][ticker] = first_valid
            
            if missing_pct > 5:
                print(f"  WARNING: {ticker} has {missing_pct:.1f}% missing data")
        
        return report


class MomentumSignalGenerator:
    """Generates momentum-based trading signals."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
    
    def calculate_momentum(self, prices: pd.Series, lookback_months: int) -> float:
        """
        Calculate trailing return over lookback period.
        
        Args:
            prices: Price series
            lookback_months: Number of months to look back
            
        Returns:
            Total return over the period (e.g., 0.15 for 15% return)
        """
        if len(prices) < 2:
            return 0.0
        
        # Calculate approximate trading days for lookback period
        lookback_days = lookback_months * 21  # ~21 trading days per month
        
        if len(prices) < lookback_days:
            # Not enough data, use all available
            lookback_days = len(prices)
        
        start_price = prices.iloc[-lookback_days]
        end_price = prices.iloc[-1]
        
        if start_price == 0 or pd.isna(start_price):
            return 0.0
        
        momentum = (end_price / start_price) - 1.0
        return momentum
    
    def rank_etfs(self, momentum_scores: Dict[str, float]) -> List[Tuple[str, float]]:
        """
        Rank ETFs by momentum score (highest to lowest).
        
        Args:
            momentum_scores: Dictionary of {ticker: momentum_score}
            
        Returns:
            List of (ticker, score) tuples sorted by score descending
        """
        ranked = sorted(momentum_scores.items(), key=lambda x: x[1], reverse=True)
        return ranked
    
    def apply_absolute_filter(self, momentum_scores: Dict[str, float], 
                              threshold: float = 0.0) -> Dict[str, float]:
        """
        Filter out ETFs with momentum below threshold.
        
        Args:
            momentum_scores: Dictionary of {ticker: momentum_score}
            threshold: Minimum momentum threshold (default 0 = positive momentum only)
            
        Returns:
            Filtered dictionary with only ETFs above threshold
        """
        if not self.config.absolute_momentum_filter:
            return momentum_scores
        
        filtered = {ticker: score for ticker, score in momentum_scores.items() 
                   if score > threshold}
        return filtered
    
    def generate_signals(self, prices_df: pd.DataFrame, date: pd.Timestamp, 
                        lookback_window: int) -> Dict[str, float]:
        """
        Generate trading signals for a specific date.
        
        Args:
            prices_df: DataFrame with ETF prices
            date: Date to generate signals for
            lookback_window: Momentum lookback window in months
            
        Returns:
            Dictionary of {ticker: momentum_score} for tradeable ETFs
        """
        # Get prices up to this date
        prices_to_date = prices_df.loc[:date]
        
        momentum_scores = {}
        
        for ticker in prices_df.columns:
            # Calculate momentum for this ETF
            momentum = self.calculate_momentum(prices_to_date[ticker], lookback_window)
            momentum_scores[ticker] = momentum
        
        # Apply absolute momentum filter if enabled
        momentum_scores = self.apply_absolute_filter(momentum_scores)
        
        return momentum_scores


class PortfolioManager:
    """Manages portfolio rebalancing and tracking."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.rebalance_history: List[Dict] = []
        self.total_turnover = 0.0
        self.trade_count = 0
    
    def get_rebalance_dates(self, prices_df: pd.DataFrame) -> List[pd.Timestamp]:
        """
        Generate rebalance dates based on frequency.
        
        Args:
            prices_df: DataFrame with price data
            
        Returns:
            List of rebalance dates
        """
        all_dates = prices_df.index
        rebalance_dates = []
        
        if self.config.rebalance_frequency == 'monthly':
            # Rebalance on first trading day of each month
            for date in all_dates:
                if len(rebalance_dates) == 0 or date.month != rebalance_dates[-1].month:
                    rebalance_dates.append(date)
        
        elif self.config.rebalance_frequency == 'quarterly':
            # Rebalance on first trading day of each quarter
            for date in all_dates:
                if len(rebalance_dates) == 0:
                    rebalance_dates.append(date)
                else:
                    last_quarter = (rebalance_dates[-1].month - 1) // 3
                    current_quarter = (date.month - 1) // 3
                    if current_quarter != last_quarter or date.year != rebalance_dates[-1].year:
                        rebalance_dates.append(date)
        
        return rebalance_dates
    
    def calculate_target_weights(self, signals: Dict[str, float], 
                                 all_tickers: List[str]) -> Dict[str, float]:
        """
        Calculate target portfolio weights based on signals.
        
        Args:
            signals: Dictionary of {ticker: momentum_score} for selected ETFs
            all_tickers: List of all possible tickers
            
        Returns:
            Dictionary of {ticker: weight} for all tickers (0 if not selected)
        """
        weights = {ticker: 0.0 for ticker in all_tickers}
        
        if not signals:
            # No signals, hold 100% cash
            return weights
        
        # Rank and select top N
        ranked = sorted(signals.items(), key=lambda x: x[1], reverse=True)
        top_n = ranked[:self.config.top_n_etfs]
        
        # Equal weight among selected ETFs
        weight_per_etf = 1.0 / len(top_n)
        
        for ticker, _ in top_n:
            weights[ticker] = weight_per_etf
        
        return weights
    
    def calculate_turnover(self, old_weights: Dict[str, float], 
                          new_weights: Dict[str, float]) -> float:
        """
        Calculate portfolio turnover as sum of absolute weight changes.
        
        Args:
            old_weights: Previous portfolio weights
            new_weights: New target weights
            
        Returns:
            Turnover as decimal (e.g., 0.5 for 50% turnover)
        """
        turnover = 0.0
        all_tickers = set(old_weights.keys()) | set(new_weights.keys())
        
        for ticker in all_tickers:
            old_w = old_weights.get(ticker, 0.0)
            new_w = new_weights.get(ticker, 0.0)
            turnover += abs(new_w - old_w)
        
        # Divide by 2 because buying and selling both contribute
        return turnover / 2.0
    
    def apply_transaction_costs(self, turnover: float) -> float:
        """
        Calculate transaction costs based on turnover.
        
        Args:
            turnover: Portfolio turnover (decimal)
            
        Returns:
            Cost as decimal (e.g., 0.001 for 0.1% cost)
        """
        cost_rate = self.config.transaction_cost_bps / 10000.0  # Convert bps to decimal
        return turnover * cost_rate
    
    def rebalance_portfolio(self, date: pd.Timestamp, signals: Dict[str, float],
                           current_weights: Dict[str, float], 
                           all_tickers: List[str]) -> Tuple[Dict[str, float], float]:
        """
        Execute portfolio rebalancing.
        
        Args:
            date: Rebalance date
            signals: Trading signals
            current_weights: Current portfolio weights
            all_tickers: List of all tickers
            
        Returns:
            Tuple of (new_weights, transaction_cost)
        """
        # Calculate target weights
        target_weights = self.calculate_target_weights(signals, all_tickers)
        
        # Calculate turnover
        turnover = self.calculate_turnover(current_weights, target_weights)
        self.total_turnover += turnover
        
        # Calculate transaction costs
        transaction_cost = self.apply_transaction_costs(turnover)
        
        # Count trades (number of positions changed)
        trades = sum(1 for ticker in all_tickers 
                    if abs(current_weights.get(ticker, 0) - target_weights.get(ticker, 0)) > 0.001)
        self.trade_count += trades
        
        # Record rebalance
        self.rebalance_history.append({
            'date': date,
            'weights': target_weights.copy(),
            'turnover': turnover,
            'transaction_cost': transaction_cost,
            'trades': trades
        })
        
        return target_weights, transaction_cost
    
    def get_cash_weight(self, weights: Dict[str, float]) -> float:
        """Calculate cash weight (1 - sum of ETF weights)."""
        etf_weight = sum(weights.values())
        return 1.0 - etf_weight
    
    def apply_cash_return(self, cash_weight: float, days: int) -> float:
        """
        Calculate return on cash holdings.
        
        Args:
            cash_weight: Proportion of portfolio in cash
            days: Number of days
            
        Returns:
            Cash return as decimal
        """
        annual_rate = self.config.cash_return_rate / 100.0
        daily_rate = annual_rate / 252.0  # 252 trading days per year
        return cash_weight * daily_rate * days


class PerformanceAnalyzer:
    """Calculates portfolio performance metrics."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
    
    def calculate_returns(self, portfolio_values: pd.Series) -> pd.Series:
        """Calculate daily returns from portfolio values."""
        returns = portfolio_values.pct_change().fillna(0)
        return returns
    
    def calculate_cagr(self, portfolio_values: pd.Series) -> float:
        """Calculate Compound Annual Growth Rate."""
        if len(portfolio_values) < 2:
            return 0.0
        
        start_value = portfolio_values.iloc[0]
        end_value = portfolio_values.iloc[-1]
        years = (portfolio_values.index[-1] - portfolio_values.index[0]).days / 365.25
        
        if years == 0 or start_value == 0:
            return 0.0
        
        cagr = (end_value / start_value) ** (1 / years) - 1
        return cagr
    
    def calculate_volatility(self, returns: pd.Series) -> float:
        """Calculate annualized volatility."""
        if len(returns) < 2:
            return 0.0
        
        daily_vol = returns.std()
        annual_vol = daily_vol * np.sqrt(252)
        return annual_vol
    
    def calculate_sharpe_ratio(self, returns: pd.Series) -> float:
        """Calculate Sharpe ratio."""
        if len(returns) < 2:
            return 0.0
        
        excess_returns = returns - (self.config.risk_free_rate / 100.0 / 252.0)
        sharpe = excess_returns.mean() / returns.std() * np.sqrt(252)
        return sharpe
    
    def calculate_max_drawdown(self, portfolio_values: pd.Series) -> float:
        """Calculate maximum drawdown."""
        if len(portfolio_values) < 2:
            return 0.0
        
        cummax = portfolio_values.cummax()
        drawdown = (portfolio_values - cummax) / cummax
        max_dd = drawdown.min()
        return abs(max_dd)
    
    def calculate_calmar_ratio(self, cagr: float, max_drawdown: float) -> float:
        """Calculate Calmar ratio (CAGR / Max Drawdown)."""
        if max_drawdown == 0:
            return 0.0
        return cagr / max_drawdown
    
    def calculate_win_rate(self, returns: pd.Series, frequency: str = 'M') -> float:
        """Calculate win rate for specified frequency."""
        if len(returns) < 2:
            return 0.0
        
        # Resample to specified frequency
        period_returns = returns.resample(frequency).apply(lambda x: (1 + x).prod() - 1)
        period_returns = period_returns.dropna()
        
        if len(period_returns) == 0:
            return 0.0
        
        win_rate = (period_returns > 0).sum() / len(period_returns)
        return win_rate
    
    def calculate_rolling_returns(self, returns: pd.Series, 
                                  window_months: int = 12) -> Tuple[float, float]:
        """
        Calculate best and worst rolling returns.
        
        Args:
            returns: Daily returns series
            window_months: Rolling window in months
            
        Returns:
            Tuple of (best_return, worst_return)
        """
        if len(returns) < 252:  # Need at least 1 year of data
            return 0.0, 0.0
        
        # Calculate rolling returns
        window_days = window_months * 21  # Approximate trading days
        rolling = returns.rolling(window=window_days).apply(lambda x: (1 + x).prod() - 1)
        rolling = rolling.dropna()
        
        if len(rolling) == 0:
            return 0.0, 0.0
        
        best = rolling.max()
        worst = rolling.min()
        
        return best, worst
    
    def generate_metrics_dict(self, portfolio_values: pd.Series, 
                             portfolio_manager: PortfolioManager) -> Dict[str, any]:
        """Generate comprehensive performance metrics."""
        returns = self.calculate_returns(portfolio_values)
        
        years = (portfolio_values.index[-1] - portfolio_values.index[0]).days / 365.25
        
        metrics = {
            'cagr': self.calculate_cagr(portfolio_values),
            'volatility': self.calculate_volatility(returns),
            'sharpe_ratio': self.calculate_sharpe_ratio(returns),
            'max_drawdown': self.calculate_max_drawdown(portfolio_values),
            'calmar_ratio': 0.0,  # Will calculate below
            'monthly_win_rate': self.calculate_win_rate(returns, 'M'),
            'best_12m_return': 0.0,  # Will calculate below
            'worst_12m_return': 0.0,  # Will calculate below
            'turnover_per_year': portfolio_manager.total_turnover / years if years > 0 else 0,
            'total_trades': portfolio_manager.trade_count,
            'final_value': portfolio_values.iloc[-1],
            'total_return': (portfolio_values.iloc[-1] / portfolio_values.iloc[0]) - 1
        }
        
        # Calculate Calmar ratio
        metrics['calmar_ratio'] = self.calculate_calmar_ratio(
            metrics['cagr'], metrics['max_drawdown']
        )
        
        # Calculate rolling returns
        best_12m, worst_12m = self.calculate_rolling_returns(returns, 12)
        metrics['best_12m_return'] = best_12m
        metrics['worst_12m_return'] = worst_12m
        
        return metrics


class BenchmarkComparator:
    """Compares portfolio performance against benchmark."""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.benchmark_data: Optional[pd.Series] = None
    
    def load_benchmark(self, prices_df: pd.DataFrame) -> pd.Series:
        """Load benchmark data (already in prices_df if it's in universe)."""
        if self.config.benchmark_ticker in prices_df.columns:
            self.benchmark_data = prices_df[self.config.benchmark_ticker]
        else:
            # Load separately
            loader = DataLoader(self.config)
            df = loader.fetch_etf_data(
                self.config.benchmark_ticker,
                self.config.start_date,
                self.config.end_date
            )
            if df is not None:
                self.benchmark_data = df['Close']
        
        return self.benchmark_data
    
    def calculate_benchmark_metrics(self) -> Dict[str, any]:
        """Calculate performance metrics for benchmark."""
        if self.benchmark_data is None:
            return {}
        
        analyzer = PerformanceAnalyzer(self.config)
        
        # Create a simple buy-and-hold portfolio value series
        benchmark_values = self.benchmark_data / self.benchmark_data.iloc[0] * 100000
        
        # Create a dummy portfolio manager for interface compatibility
        class DummyPM:
            total_turnover = 0.0
            trade_count = 0
        
        metrics = analyzer.generate_metrics_dict(benchmark_values, DummyPM())
        return metrics
    
    def calculate_alpha_beta(self, portfolio_returns: pd.Series, 
                            benchmark_returns: pd.Series) -> Tuple[float, float]:
        """
        Calculate alpha and beta relative to benchmark.
        
        Returns:
            Tuple of (alpha, beta)
        """
        # Align returns
        aligned = pd.DataFrame({
            'portfolio': portfolio_returns,
            'benchmark': benchmark_returns
        }).dropna()
        
        if len(aligned) < 2:
            return 0.0, 0.0
        
        # Calculate beta using covariance
        covariance = aligned['portfolio'].cov(aligned['benchmark'])
        benchmark_variance = aligned['benchmark'].var()
        
        if benchmark_variance == 0:
            beta = 0.0
        else:
            beta = covariance / benchmark_variance
        
        # Calculate alpha (annualized)
        portfolio_mean = aligned['portfolio'].mean() * 252
        benchmark_mean = aligned['benchmark'].mean() * 252
        alpha = portfolio_mean - beta * benchmark_mean
        
        return alpha, beta
