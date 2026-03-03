import os
import pandas as pd
from datetime import datetime, timedelta, timezone
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.data.enums import DataFeed

import config


def get_client():
    return StockHistoricalDataClient(config.API_KEY, config.SECRET_KEY)


def get_csv_path(symbol):
    return os.path.join(config.DATA_DIR, f"{symbol}_5m.csv")


def fetch_bars(client, symbol, start, end):
    """Fetch 5-minute bars for a symbol between start and end dates."""
    request_params = StockBarsRequest(
        symbol_or_symbols=[symbol],
        timeframe=TimeFrame(5, TimeFrameUnit.Minute),
        start=start,
        end=end,
        feed=DataFeed.IEX,
    )
    bars = client.get_stock_bars(request_params)
    df = bars.df
    if df.empty:
        return df
    # If multi-index (symbol, timestamp), drop the symbol level
    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel("symbol")
    return df


def initial_fetch(symbol, start=datetime(2021, 1, 1), end=None):
    """Pull the full historical dataset and save to CSV."""
    if end is None:
        end = datetime.now(timezone.utc)
    client = get_client()
    print(f"Fetching full history for {symbol} from {start.date()} to {end.date()}...")
    df = fetch_bars(client, symbol, start, end)
    if df.empty:
        print(f"No data returned for {symbol}.")
        return df
    csv_path = get_csv_path(symbol)
    df.to_csv(csv_path)
    print(f"Saved {len(df)} bars to {csv_path}")
    return df


def update_data(symbol):
    """Append new bars since the last stored timestamp."""
    csv_path = get_csv_path(symbol)
    if not os.path.exists(csv_path):
        print(f"No existing data for {symbol}. Running initial fetch...")
        return initial_fetch(symbol)

    df_existing = pd.read_csv(csv_path, index_col=0, parse_dates=True)
    last_timestamp = df_existing.index.max()
    # Start fetching from one interval after the last bar
    start = last_timestamp + timedelta(minutes=5)
    end = datetime.now(timezone.utc)

    if start >= end:
        print(f"{symbol} data is already up to date.")
        return df_existing

    client = get_client()
    print(f"Updating {symbol} from {start} to {end.date()}...")
    df_new = fetch_bars(client, symbol, start, end)

    if df_new.empty:
        print(f"No new data for {symbol}.")
        return df_existing

    df_combined = pd.concat([df_existing, df_new])
    df_combined = df_combined[~df_combined.index.duplicated(keep="last")]
    df_combined.sort_index(inplace=True)
    df_combined.to_csv(csv_path)
    print(f"Added {len(df_new)} new bars. Total: {len(df_combined)} bars.")
    return df_combined


def load_data(symbol):
    """Load stored CSV data for a symbol."""
    csv_path = get_csv_path(symbol)
    if not os.path.exists(csv_path):
        return None
    return pd.read_csv(csv_path, index_col=0, parse_dates=True)
