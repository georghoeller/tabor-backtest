"""Convert Bybit CSVs into a Nautilus ParquetDataCatalog.

Usage: python scripts/load_data.py [BTCUSDT-15m ETHUSDT-15m ...]
CSV columns (no header): 'YYYY.MM.DD HH:MM', open, high, low, close, volume
"""
import sys
from pathlib import Path

import pandas as pd
from nautilus_trader.model.data import BarType
from nautilus_trader.persistence.catalog import ParquetDataCatalog
from nautilus_trader.persistence.wranglers import BarDataWrangler

from tabor_backtest.instruments import make_perp

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "bybit-crypto-data"
CATALOG = ROOT / "catalog"
AGG = {"1m": ("1-MINUTE", pd.Timedelta(minutes=1)), "15m": ("15-MINUTE", pd.Timedelta(minutes=15))}


def load(folder: str, catalog: ParquetDataCatalog) -> None:
    symbol, tf = folder.split("-")
    step, delta = AGG[tf]
    inst = make_perp(symbol)
    files = sorted((DATA / folder).glob("*.csv"))
    df = pd.concat(
        pd.read_csv(f, header=None, names=["ts", "open", "high", "low", "close", "volume"]) for f in files
    )
    df["ts"] = pd.to_datetime(df["ts"], format="%Y.%m.%d %H:%M", utc=True)
    df = df.drop_duplicates("ts").sort_values("ts").set_index("ts")
    df.index = df.index + delta  # CSV stamps bar OPEN; Nautilus expects bar CLOSE
    bar_type = BarType.from_str(f"{inst.id}-{step}-LAST-EXTERNAL")
    bars = BarDataWrangler(bar_type, inst).process(df)
    catalog.write_data([inst])
    catalog.write_data(bars)
    print(f"{folder}: {len(bars):,} bars  {df.index[0]} -> {df.index[-1]}")


if __name__ == "__main__":
    catalog = ParquetDataCatalog(CATALOG)
    for folder in sys.argv[1:] or ["BTCUSDT-15m", "ETHUSDT-15m"]:
        load(folder, catalog)
