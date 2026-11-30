"""Moving Average Trend Model: long when fast EMA > slow EMA, short otherwise."""
from decimal import Decimal

from nautilus_trader.config import StrategyConfig
from nautilus_trader.indicators import ExponentialMovingAverage
from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.enums import OrderSide
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.trading.strategy import Strategy


class MATrendConfig(StrategyConfig, frozen=True):
    instrument_id: InstrumentId
    bar_type: BarType
    fast_period: int = 20
    slow_period: int = 100
    leverage_used: float = 2.5  # fraction of the 3x max leverage we actually deploy


class MATrend(Strategy):
    def __init__(self, config: MATrendConfig) -> None:
        super().__init__(config)
        self.fast = ExponentialMovingAverage(config.fast_period)
        self.slow = ExponentialMovingAverage(config.slow_period)
        self.instrument = None
        self.side = 0  # +1 long, -1 short, 0 flat

    def on_start(self) -> None:
        self.instrument = self.cache.instrument(self.config.instrument_id)
        self.register_indicator_for_bars(self.config.bar_type, self.fast)
        self.register_indicator_for_bars(self.config.bar_type, self.slow)
        self.subscribe_bars(self.config.bar_type)

    def on_bar(self, bar: Bar) -> None:
        if not (self.fast.initialized and self.slow.initialized):
            return
        target = 1 if self.fast.value > self.slow.value else -1
        if target == self.side:
            return
        self.close_all_positions(self.config.instrument_id)
        qty = self._size(bar)
        if qty is not None:
            self.submit_order(
                self.order_factory.market(
                    self.config.instrument_id,
                    OrderSide.BUY if target > 0 else OrderSide.SELL,
                    qty,
                )
            )
            self.side = target

    def _size(self, bar: Bar):
        account = self.portfolio.account(self.config.instrument_id.venue)
        equity = float(account.balance_total().as_decimal())
        if equity <= 0:
            return None  # account wiped out: stop trading
        notional = equity * self.config.leverage_used
        return self.instrument.make_qty(Decimal(str(notional / float(bar.close))))

    def on_stop(self) -> None:
        self.close_all_positions(self.config.instrument_id)
