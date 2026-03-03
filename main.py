#!/usr/bin/env python3
"""
Stock Data & Backtesting App

Commands:
  fetch    - Pull full historical data from Alpaca
  update   - Append latest data since last fetch
  backtest - Run a strategy backtest on stored data
  run      - Update data + backtest (daily workflow)
"""

import argparse
import sys

import config
from data_fetcher import initial_fetch, update_data, load_data
from strategy import STRATEGIES
from backtester import run_backtest, print_results, plot_results


def cmd_fetch(args):
    for symbol in config.SYMBOLS:
        initial_fetch(symbol)


def cmd_update(args):
    for symbol in config.SYMBOLS:
        update_data(symbol)


def cmd_backtest(args):
    strategy_name = args.strategy
    if strategy_name not in STRATEGIES:
        print(f"Unknown strategy '{strategy_name}'. Available: {list(STRATEGIES.keys())}")
        sys.exit(1)

    strategy_fn = STRATEGIES[strategy_name]

    for symbol in config.SYMBOLS:
        df = load_data(symbol)
        if df is None:
            print(f"No data for {symbol}. Run 'fetch' first.")
            continue

        print(f"\nRunning {strategy_name} backtest on {symbol} ({len(df)} bars)...")
        results = run_backtest(df, strategy_fn, initial_capital=args.capital)
        print_results(results, strategy_name, symbol)
        plot_results(results, strategy_name, symbol)

        if not results["trades"].empty:
            print("Last 10 trades:")
            display_cols = [c for c in ["entry_time", "entry_price", "exit_time", "exit_price", "shares", "pnl", "return_pct"] if c in results["trades"].columns]
            print(results["trades"][display_cols].tail(10).to_string(index=False))


def cmd_run(args):
    """Daily workflow: update data then backtest."""
    print("--- Updating data ---")
    cmd_update(args)
    print("\n--- Running backtest ---")
    cmd_backtest(args)


def main():
    parser = argparse.ArgumentParser(description="Stock Data & Backtesting App")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # fetch
    subparsers.add_parser("fetch", help="Pull full historical data from Alpaca")

    # update
    subparsers.add_parser("update", help="Append latest data since last fetch")

    # backtest
    bt_parser = subparsers.add_parser("backtest", help="Run a strategy backtest")
    bt_parser.add_argument(
        "-s", "--strategy",
        default="sma_crossover",
        choices=list(STRATEGIES.keys()),
        help="Strategy to backtest (default: sma_crossover)",
    )
    bt_parser.add_argument(
        "-c", "--capital",
        type=float, default=10_000.0,
        help="Initial capital (default: 10000)",
    )

    # run (update + backtest)
    run_parser = subparsers.add_parser("run", help="Update data then run backtest")
    run_parser.add_argument(
        "-s", "--strategy",
        default="sma_crossover",
        choices=list(STRATEGIES.keys()),
        help="Strategy to backtest (default: sma_crossover)",
    )
    run_parser.add_argument(
        "-c", "--capital",
        type=float, default=10_000.0,
        help="Initial capital (default: 10000)",
    )

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "fetch": cmd_fetch,
        "update": cmd_update,
        "backtest": cmd_backtest,
        "run": cmd_run,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
