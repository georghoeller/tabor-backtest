"""Bybit USDT linear perpetual definitions (standard VIP-0 fees, 3x leverage)."""
from decimal import Decimal

from nautilus_trader.model.currencies import BTC, ETH, USDT
from nautilus_trader.model.identifiers import InstrumentId, Symbol
from nautilus_trader.model.instruments import CryptoPerpetual
from nautilus_trader.model.objects import Price, Quantity

VENUE = "BYBIT"
LEVERAGE = 3
MAKER_FEE = Decimal("0.0002")   # 0.020%
TAKER_FEE = Decimal("0.00055")  # 0.055%

# symbol -> (base ccy, price precision, size precision)
_SPECS = {
    "BTCUSDT": (BTC, 1, 3),  # tick 0.1, step 0.001
    "ETHUSDT": (ETH, 2, 2),  # tick 0.01, step 0.01
}


def make_perp(symbol: str) -> CryptoPerpetual:
    base, pp, sp = _SPECS[symbol]
    return CryptoPerpetual(
        instrument_id=InstrumentId.from_str(f"{symbol}-PERP.{VENUE}"),
        raw_symbol=Symbol(symbol),
        base_currency=base,
        quote_currency=USDT,
        settlement_currency=USDT,
        is_inverse=False,
        price_precision=pp,
        size_precision=sp,
        price_increment=Price(10 ** -pp, pp),
        size_increment=Quantity(10 ** -sp, sp),
        margin_init=Decimal(1) / LEVERAGE,
        margin_maint=Decimal("0.005"),
        maker_fee=MAKER_FEE,
        taker_fee=TAKER_FEE,
        ts_event=0,
        ts_init=0,
    )
