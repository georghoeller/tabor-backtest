"""Grid-sweep EMA periods on a train window, evaluate on a held-out test window.

Writes results/ema_sweep.csv (all runs) and results/ema_sweep.md (summary).
Usage: python scripts/sweep_ema.py
"""
import itertools
import time
from pathlib import Path

import pandas as pd
from nautilus_trader.backtest.node import (
    BacktestDataConfig, BacktestEngineConfig, BacktestNode, BacktestRunConfig, BacktestVenueConfig,
)
from nautilus_trader.config import ImportableStrategyConfig, LoggingConfig
from nautilus_trader.model.data import Bar

ROOT = Path(__file__).resolve().parents[1]
CATALOG, OUT = ROOT / "catalog", ROOT / "results"
WINDOWS = {
    "train": ("2021-03-02", "2022-12-31"),
    "test": ("2023-01-01", "2024-05-31"),
}
FASTS = [24, 48, 96, 192]
SLOWS = [96, 192, 384, 768, 1536]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]


def run(symbol: str, fast: int, slow: int, window: str) -> dict:
    inst_id = f"{symbol}-PERP.BYBIT"
    bar_type = f"{inst_id}-15-MINUTE-LAST-EXTERNAL"
    start, end = WINDOWS[window]
    cfg = BacktestRunConfig(
        engine=BacktestEngineConfig(
            strategies=[ImportableStrategyConfig(
                strategy_path="tabor_backtest.strategies.ma_trend:MATrend",
                config_path="tabor_backtest.strategies.ma_trend:MATrendConfig",
                config={"instrument_id": inst_id, "bar_type": bar_type,
                        "fast_period": fast, "slow_period": slow},
            )],
            logging=LoggingConfig(log_level="ERROR"),
        ),
        venues=[BacktestVenueConfig(
            name="BYBIT", oms_type="NETTING", account_type="MARGIN", base_currency="USDT",
            starting_balances=["1000 USDT"], default_leverage=3.0, bar_execution=True)],
        data=[BacktestDataConfig(catalog_path=str(CATALOG), data_cls=Bar, instrument_id=inst_id,
                                 bar_types=[bar_type], start_time=start, end_time=end)],
    )
    res = BacktestNode(configs=[cfg]).run()[0]
    pnl = res.stats_pnls.get("USDT", {})
    ret = res.stats_returns
    return {
        "symbol": symbol, "fast": fast, "slow": slow, "window": window,
        "pnl_pct": pnl.get("PnL% (total)"), "win_rate": pnl.get("Win Rate"),
        "sharpe": ret.get("Sharpe Ratio (252 days)"), "profit_factor": ret.get("Profit Factor"),
        "positions": res.total_positions,
    }


if __name__ == "__main__":
    csv = OUT / "ema_sweep.csv"
    rows = pd.read_csv(csv).to_dict("records") if csv.exists() else []  # resume
    done = {(r["symbol"], r["fast"], r["slow"], r["window"]) for r in rows}
    t0 = time.time()
    combos = [(s, f, sl, w) for s in SYMBOLS for f, sl in itertools.product(FASTS, SLOWS)
              if f < sl for w in WINDOWS]
    for i, (s, f, sl, w) in enumerate(combos, 1):
        if (s, f, sl, w) in done:
            continue
        rows.append(run(s, f, sl, w))
        print(f"[{i}/{len(combos)}] {s} {f}/{sl} {w}: {rows[-1]['pnl_pct']:.1f}%  ({time.time()-t0:.0f}s)", flush=True)
        pd.DataFrame(rows).to_csv(OUT / "ema_sweep.csv", index=False)

    df = pd.DataFrame(rows)
    wide = df.pivot_table(index=["symbol", "fast", "slow"], columns="window",
                          values=["pnl_pct", "sharpe", "positions"]).reset_index()
    wide.columns = ["_".join(c).strip("_") for c in wide.columns]
    lines = ["# EMA trend sweep", "",
             f"Train {WINDOWS['train'][0]}..{WINDOWS['train'][1]}, test {WINDOWS['test'][0]}..{WINDOWS['test'][1]}. "
             "15m bars, Bybit perps, 1000 USDT, 2.5x deployed leverage, taker 0.055%.", ""]
    for sym, g in wide.groupby("symbol"):
        g = g.sort_values("pnl_pct_train", ascending=False)
        lines += [f"## {sym} (sorted by train PnL%)", "", g.round(2).to_markdown(index=False), ""]
        best = g.iloc[0]
        lines += [f"**Best on train:** {int(best.fast)}/{int(best.slow)} -> train {best.pnl_pct_train:.1f}%, "
                  f"**test {best.pnl_pct_test:.1f}%**", ""]
    (OUT / "ema_sweep.md").write_text("\n".join(lines), encoding="utf-8")
    print("done", time.time() - t0)
