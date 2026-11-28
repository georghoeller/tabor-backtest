"""Run a backtest with BacktestNode against the Parquet catalog.

Usage: python scripts/run_backtest.py [BTCUSDT|ETHUSDT]
"""
import sys
from pathlib import Path

import pandas as pd
from nautilus_trader.backtest.node import (
    BacktestDataConfig, BacktestEngineConfig, BacktestNode, BacktestRunConfig, BacktestVenueConfig,
)
from nautilus_trader.config import ImportableStrategyConfig, LoggingConfig
from nautilus_trader.model.data import Bar

CATALOG = Path(__file__).resolve().parents[1] / "catalog"
symbol = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
inst_id = f"{symbol}-PERP.BYBIT"
bar_type = f"{inst_id}-15-MINUTE-LAST-EXTERNAL"

venue = BacktestVenueConfig(
    name="BYBIT",
    oms_type="NETTING",
    account_type="MARGIN",
    base_currency="USDT",
    starting_balances=["1000 USDT"],
    default_leverage=3.0,
    bar_execution=True,
)
data = BacktestDataConfig(
    catalog_path=str(CATALOG), data_cls=Bar, instrument_id=inst_id, bar_types=[bar_type],
)
strategy = ImportableStrategyConfig(
    strategy_path="tabor_backtest.strategies.ma_trend:MATrend",
    config_path="tabor_backtest.strategies.ma_trend:MATrendConfig",
    config={"instrument_id": inst_id, "bar_type": bar_type},
)
config = BacktestRunConfig(
    engine=BacktestEngineConfig(strategies=[strategy], logging=LoggingConfig(log_level="ERROR")),
    venues=[venue],
    data=[data],
)

if __name__ == "__main__":
    node = BacktestNode(configs=[config])
    result = node.run()[0]
    pd.set_option("display.width", 200)
    print(result.stats_pnls)
    print(result.stats_returns)
