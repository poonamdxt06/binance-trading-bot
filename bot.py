#!/usr/bin/env python3
"""
Precision-safe Binance Futures Testnet Bot
- Auto-adjusts quantity & price to symbol stepSize/tickSize
- Supports MARKET, LIMIT, STOP_MARKET, STOP (stop-limit)
- Sets leverage & margin type after symbol selection
- Use Testnet by default via config.py or prompt
"""
import logging
import sys
from getpass import getpass
from decimal import Decimal, ROUND_DOWN, getcontext
from typing import Optional
import config

print(config.API_KEY)
print(config.API_SECRET)
print(config.TESTNET)

# Set decimal context for high precision
getcontext().prec = 18

try:
    from binance.client import Client
    from binance.exceptions import BinanceAPIException, BinanceRequestException
except Exception:
    print("Missing dependency. Run: pip install python-binance")
    sys.exit(1)

LOGFILE = getattr(config, "LOGFILE", "trading.log") if config else "trading.log"
logging.basicConfig(
    filename=LOGFILE,
    filemode="a",
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
console.setFormatter(formatter)
logging.getLogger().addHandler(console)


def to_decimal(x) -> Decimal:
    return Decimal(str(x))


def floor_to_step(value: Decimal, step: Decimal) -> Decimal:
    """Round down value to nearest step (Decimal)"""
    if step == 0:
        return value
    multiplier = (value // step)
    return (multiplier * step).quantize(step.normalize(), rounding=ROUND_DOWN)


def decimals_from_step(step: Decimal) -> int:
    s = format(step.normalize(), 'f')
    if '.' in s:
        return len(s.split('.')[1])
    return 0


class PreciseBot:
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.client = Client(api_key, api_secret)
        # ensure futures testnet base URL is used
        if testnet:
            self.client.API_URL = "https://testnet.binancefuture.com"
            logging.info("Client configured for Binance Futures TESTNET (API_URL set).")
        else:
            logging.info("Client configured for Binance LIVE (use with caution).")

        self.exchange_info = None
        self.symbol_info = {}

    def load_exchange_info(self):
        if not self.exchange_info:
            self.exchange_info = self.client.futures_exchange_info()
        return self.exchange_info

    def get_symbol_filters(self, symbol: str):
        """Return tickSize and stepSize as Decimals for given symbol"""
        info = self.load_exchange_info()
        for s in info.get("symbols", []):
            if s.get("symbol") == symbol:
                f = {filt["filterType"]: filt for filt in s.get("filters", [])}
                step = to_decimal(f.get("LOT_SIZE", {}).get("stepSize", "0"))
                tick = to_decimal(f.get("PRICE_FILTER", {}).get("tickSize", "0"))
                min_qty = to_decimal(f.get("LOT_SIZE", {}).get("minQty", "0"))
                return {
                    "stepSize": step,
                    "tickSize": tick,
                    "minQty": min_qty,
                    "minPrice": to_decimal(f.get("PRICE_FILTER", {}).get("minPrice", "0"))
                }
        raise ValueError("Symbol info not found in exchange info")

    def validate_symbol(self, symbol: str) -> bool:
        try:
            info = self.load_exchange_info()
            for s in info.get("symbols", []):
                if s.get("symbol") == symbol:
                    return True
            return False
        except Exception as e:
            logging.warning(f"Could not validate symbol: {e}")
            return False

    def adjust_qty_price(self, symbol: str, qty: Decimal, price: Optional[Decimal]):
        """Adjust quantity and price according to filters"""
        filters = self.get_symbol_filters(symbol)
        step = filters["stepSize"]
        tick = filters["tickSize"]

        adj_qty = floor_to_step(qty, step) if step and qty else qty
        if price is not None and tick:
            adj_price = floor_to_step(price, tick)
        else:
            adj_price = price

        min_qty = filters.get("minQty", Decimal('0'))
        if adj_qty < min_qty:
            raise ValueError(f"Adjusted quantity {adj_qty} less than minQty {min_qty}")

        return adj_qty, adj_price

    # Order methods
    def place_market_order(self, symbol: str, side: str, quantity: Decimal):
        try:
            q_str = format(quantity, 'f')
            logging.info(f"Placing MARKET order: {side} {q_str} {symbol}")
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type="MARKET",
                quantity=q_str,
            )
            logging.info(f"Market order response: {order}")
            return order
        except (BinanceAPIException, BinanceRequestException) as e:
            logging.error(f"API error (market): {e}")
            return {"error": str(e)}
        except Exception as e:
            logging.error(f"Unexpected (market): {e}")
            return {"error": str(e)}

    def place_limit_order(self, symbol: str, side: str, quantity: Decimal, price: Decimal, tif: str = "GTC"):
        try:
            q_str = format(quantity, 'f')
            p_str = format(price, 'f')
            logging.info(f"Placing LIMIT order: {side} {q_str} {symbol} @ {p_str}")
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type="LIMIT",
                timeInForce=tif,
                quantity=q_str,
                price=p_str,
            )
            logging.info(f"Limit response: {order}")
            return order
        except (BinanceAPIException, BinanceRequestException) as e:
            logging.error(f"API error (limit): {e}")
            return {"error": str(e)}
        except Exception as e:
            logging.error(f"Unexpected (limit): {e}")
            return {"error": str(e)}

    def place_stop_market(self, symbol: str, side: str, quantity: Decimal, stop_price: Decimal):
        """STOP_MARKET: trigger-only (market when triggered)"""
        try:
            q_str = format(quantity, 'f')
            sp = format(stop_price, 'f')
            logging.info(f"Placing STOP_MARKET: {side} {q_str} {symbol} stop={sp}")
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type="STOP_MARKET",
                stopPrice=sp,
                closePosition=False,
                quantity=q_str
            )
            logging.info(f"Stop-market response: {order}")
            return order
        except (BinanceAPIException, BinanceRequestException) as e:
            logging.error(f"API error (stop-market): {e}")
            return {"error": str(e)}
        except Exception as e:
            logging.error(f"Unexpected (stop-market): {e}")
            return {"error": str(e)}

    def place_stop_limit(self, symbol: str, side: str, quantity: Decimal, stop_price: Decimal, price: Decimal, tif: str = "GTC"):
        """STOP (stop-limit): require both stopPrice (trigger) and price (limit)"""
        try:
            q_str = format(quantity, 'f')
            sp = format(stop_price, 'f')
            p = format(price, 'f')
            logging.info(f"Placing STOP (limit) {side} {q_str} {symbol} stop={sp} limit={p}")
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type="STOP",
                stopPrice=sp,
                price=p,
                timeInForce=tif,
                quantity=q_str
            )
            logging.info(f"Stop-limit response: {order}")
            return order
        except (BinanceAPIException, BinanceRequestException) as e:
            logging.error(f"API error (stop-limit): {e}")
            return {"error": str(e)}
        except Exception as e:
            logging.error(f"Unexpected (stop-limit): {e}")
            return {"error": str(e)}

    def set_leverage_margin(self, symbol: str, leverage: int = 20, margin_type: Optional[str] = None):
        """Set leverage and optionally margin type for the symbol"""
        try:
            self.client.futures_change_leverage(symbol=symbol, leverage=leverage)
            logging.info(f"Set leverage={leverage} for {symbol}")
            if margin_type:
                self.client.futures_change_margin_type(symbol=symbol, marginType=margin_type)
                logging.info(f"Set marginType={margin_type} for {symbol}")
        except Exception as e:
            logging.warning(f"Could not set leverage/margin: {e}")


# ---------- CLI helpers ----------
def safe_decimal(s: str) -> Optional[Decimal]:
    try:
        return to_decimal(s)
    except Exception:
        return None




def main():
    api_key = config.API_KEY
    api_secret = config.API_SECRET
    testnet_flag = config.TESTNET

    client = Client(api_key, api_secret)
    if testnet_flag:
        client.API_URL = "https://testnet.binancefuture.com"
        print("Using Binance Futures TESTNET")
    else:
        print("Using Binance Futures LIVE")

    try:
        client.ping()
        print("Ping successful! Connected to Binance API.")
    except Exception as e:
        print(f"Ping failed: {e}")
        sys.exit(1)

    symbol = input("Enter symbol to validate (e.g., BTCUSDT): ").strip().upper()
    try:
        info = client.futures_exchange_info()
        symbols = [s['symbol'] for s in info['symbols']]
        if symbol in symbols:
            print(f"Symbol '{symbol}' is valid and available on Binance Futures.")
        else:
            print(f"Symbol '{symbol}' not found on Binance Futures.")
    except Exception as e:
        print(f"Error fetching exchange info: {e}")

if __name__ == "__main__":
    main()
