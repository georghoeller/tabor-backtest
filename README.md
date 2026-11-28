# TABOR Backtest Repo
## For Model Selection

This repos serves the purpose to backtest models to be later used in the tabor engine.

## Roadmap
# Models to be backtested

- Moving Average Trend Model
- Pair Stock Moving Model
- Volatility Forecasting Model
- Nightly Hold, Daily Buy Model

## Setup (Windows → WSL2)
NautilusTrader's compiled modules are blocked by Windows app-control policy, so everything runs in WSL2 Ubuntu.

```powershell
wsl -d Ubuntu -u root -- bash /mnt/c/Users/Admin/Documents/tabor-backtest/run.sh python scripts/load_data.py      # CSV -> Parquet catalog
wsl -d Ubuntu -u root -- bash /mnt/c/Users/Admin/Documents/tabor-backtest/run.sh python scripts/run_backtest.py BTCUSDT
```
`run.sh` keeps the virtualenv in the Linux filesystem (`/root/.venvs/tabor`). Venue assumptions: Bybit USDT perps, 0.02% maker / 0.055% taker, 1000 USDT, 3x leverage.
