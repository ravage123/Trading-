"""
Backtesting engine: runs a strategy's signals against historical data
and computes performance metrics.
"""

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os

import config


def run_backtest(df, strategy_fn, initial_capital=10_000.0, **strategy_kwargs):
    """
    Simulate trading based on strategy signals.

    Returns a results dict with metrics and the trades DataFrame.
    """
    df = strategy_fn(df, **strategy_kwargs)
    df = df.dropna(subset=["signal"]).copy()

    capital = initial_capital
    shares = 0
    position_open = False
    entry_price = 0.0
    trades = []

    for timestamp, row in df.iterrows():
        price = row["close"]

        if row["signal"] == 1 and not position_open:
            # Buy: go all-in
            shares = int(capital // price)
            if shares > 0:
                entry_price = price
                capital -= shares * price
                position_open = True
                trades.append({
                    "entry_time": timestamp,
                    "entry_price": entry_price,
                    "shares": shares,
                })

        elif row["signal"] == -1 and position_open:
            # Sell: close position
            capital += shares * price
            trades[-1].update({
                "exit_time": timestamp,
                "exit_price": price,
                "pnl": (price - entry_price) * shares,
                "return_pct": (price - entry_price) / entry_price * 100,
            })
            shares = 0
            position_open = False

    # Close any open position at last price
    if position_open:
        last_price = df.iloc[-1]["close"]
        capital += shares * last_price
        trades[-1].update({
            "exit_time": df.index[-1],
            "exit_price": last_price,
            "pnl": (last_price - entry_price) * shares,
            "return_pct": (last_price - entry_price) / entry_price * 100,
        })

    final_value = capital
    total_return = (final_value - initial_capital) / initial_capital * 100
    trades_df = pd.DataFrame(trades)

    winning = trades_df[trades_df["pnl"] > 0] if not trades_df.empty else trades_df
    losing = trades_df[trades_df["pnl"] <= 0] if not trades_df.empty else trades_df

    results = {
        "initial_capital": initial_capital,
        "final_value": round(final_value, 2),
        "total_return_pct": round(total_return, 2),
        "total_trades": len(trades_df),
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate": round(len(winning) / len(trades_df) * 100, 2) if len(trades_df) > 0 else 0,
        "avg_win": round(winning["pnl"].mean(), 2) if not winning.empty else 0,
        "avg_loss": round(losing["pnl"].mean(), 2) if not losing.empty else 0,
        "best_trade": round(trades_df["pnl"].max(), 2) if not trades_df.empty else 0,
        "worst_trade": round(trades_df["pnl"].min(), 2) if not trades_df.empty else 0,
        "trades": trades_df,
        "df": df,
    }
    return results


def print_results(results, strategy_name, symbol):
    """Print a formatted summary of backtest results."""
    print(f"\n{'='*60}")
    print(f"  BACKTEST RESULTS: {strategy_name.upper()} on {symbol}")
    print(f"{'='*60}")
    print(f"  Initial Capital:   ${results['initial_capital']:>12,.2f}")
    print(f"  Final Value:       ${results['final_value']:>12,.2f}")
    print(f"  Total Return:       {results['total_return_pct']:>11.2f}%")
    print(f"{'─'*60}")
    print(f"  Total Trades:       {results['total_trades']:>11}")
    print(f"  Winning Trades:     {results['winning_trades']:>11}")
    print(f"  Losing Trades:      {results['losing_trades']:>11}")
    print(f"  Win Rate:           {results['win_rate']:>10.2f}%")
    print(f"{'─'*60}")
    print(f"  Avg Win:           ${results['avg_win']:>12,.2f}")
    print(f"  Avg Loss:          ${results['avg_loss']:>12,.2f}")
    print(f"  Best Trade:        ${results['best_trade']:>12,.2f}")
    print(f"  Worst Trade:       ${results['worst_trade']:>12,.2f}")
    print(f"{'='*60}\n")


def plot_results(results, strategy_name, symbol):
    """Save an equity curve and trade markers chart."""
    df = results["df"]
    trades_df = results["trades"]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    fig.suptitle(f"{strategy_name.upper()} Backtest - {symbol}", fontsize=14)

    # Price chart with buy/sell markers
    ax1.plot(df.index, df["close"], label="Close Price", linewidth=0.5, color="steelblue")
    if not trades_df.empty and "entry_time" in trades_df.columns:
        ax1.scatter(
            trades_df["entry_time"], trades_df["entry_price"],
            marker="^", color="green", s=40, label="Buy", zorder=5,
        )
    if not trades_df.empty and "exit_time" in trades_df.columns:
        ax1.scatter(
            trades_df["exit_time"], trades_df["exit_price"],
            marker="v", color="red", s=40, label="Sell", zorder=5,
        )
    ax1.set_ylabel("Price ($)")
    ax1.legend(loc="upper left")
    ax1.grid(True, alpha=0.3)

    # Cumulative P&L
    if not trades_df.empty and "pnl" in trades_df.columns:
        cum_pnl = trades_df["pnl"].cumsum()
        ax2.plot(trades_df["exit_time"], cum_pnl, color="darkgreen", linewidth=1.5)
        ax2.fill_between(
            trades_df["exit_time"], cum_pnl, 0,
            where=cum_pnl >= 0, alpha=0.3, color="green",
        )
        ax2.fill_between(
            trades_df["exit_time"], cum_pnl, 0,
            where=cum_pnl < 0, alpha=0.3, color="red",
        )
    ax2.set_ylabel("Cumulative P&L ($)")
    ax2.set_xlabel("Date")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    chart_path = os.path.join(config.DATA_DIR, f"{symbol}_{strategy_name}_backtest.png")
    plt.savefig(chart_path, dpi=150)
    plt.close()
    print(f"Chart saved to {chart_path}")
