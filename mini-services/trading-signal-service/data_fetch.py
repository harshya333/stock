"""
Data fetching module for the Algo Trading Signal System.
Handles fetching live prices and historical candles from:
- Angel One SmartAPI (primary)
Includes realistic mock data generator as fallback for development/testing.
"""

import time
import random
import logging
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any

import numpy as np
import pandas as pd
import requests

from config import config

logger = logging.getLogger(__name__)

# Try to import Angel One service
try:
    from angel_one_service import get_angel_one_client
    ANGEL_ONE_AVAILABLE = True
except ImportError:
    ANGEL_ONE_AVAILABLE = False
    logger.debug("Angel One service not available")


class DataFetcher:
    """
    Fetches market data from Angel One SmartAPI (primary).
    Falls back to simulated data when API is unavailable.
    """

    def __init__(self):
        self.cfg = config.default
        self._last_signal_type = "WAIT"
        self._price_trend = 0  # Tracks current trend direction
        self._base_price = 24580.0  # Starting price for simulation
        self._current_price = self._base_price
        self._candle_history: List[Dict] = []
        self._volume_base = 150000  # Base volume
        self._trend_switch_counter = 0
        self._trend_length = random.randint(20, 60)
        
        # Initialize Angel One client if credentials are available
        self.angel_one_client = None
        if ANGEL_ONE_AVAILABLE and config.angel_one.ENABLED:
            logger.info("Initializing Angel One SmartAPI client...")
            self.angel_one_client = get_angel_one_client(
                api_key=config.angel_one.API_KEY,
                client_code=config.angel_one.CLIENT_CODE,
                password=config.angel_one.PASSWORD,
                totp_secret=config.angel_one.TOTP_SECRET
            )
            if self.angel_one_client and self.angel_one_client.is_authenticated():
                logger.info("✓ Angel One SmartAPI authenticated successfully")
            else:
                logger.warning("✗ Angel One authentication failed, will use simulated data")
                self.angel_one_client = None
        else:
            logger.info("Angel One not enabled or credentials missing, using simulated data")
        
        self._generate_initial_history()
        self._refresh_history(100)


    def _safe_number(self, values: Dict[str, Any], keys: List[str]) -> Optional[float]:
        """Extract a numeric value from a dictionary using multiple possible keys."""
        for key in keys:
            if key in values:
                try:
                    return float(values[key])
                except (TypeError, ValueError):
                    continue
        return None

    def _normalize_candle_item(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize candle data from Angel One API format."""
        if not isinstance(item, dict):
            return None

        time_value = item.get("timestamp") or item.get("time") or item.get("date")
        if not time_value:
            return None

        if isinstance(time_value, str) and time_value.isdigit():
            timestamp = int(time_value)
            time_text = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")
        else:
            try:
                timestamp = int(time_value)
                time_text = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")
            except Exception:
                time_text = str(time_value)
                try:
                    parsed = datetime.fromisoformat(time_text)
                    timestamp = int(parsed.timestamp())
                except Exception:
                    timestamp = int(time.time())

        open_price = self._safe_number(item, ["open", "openPrice", "o"])
        high = self._safe_number(item, ["high", "highPrice", "h"])
        low = self._safe_number(item, ["low", "lowPrice", "l"])
        close = self._safe_number(item, ["close", "closePrice", "c", "lastPrice", "ltp"])
        volume = self._safe_number(item, ["volume", "vol", "totalTradedVolume"])

        if open_price is None or high is None or low is None or close is None:
            return None

        return {
            "time": time_text,
            "timestamp": timestamp,
            "open": open_price,
            "high": high,
            "low": low,
            "close": close,
            "volume": int(volume) if volume is not None else 0,
        }

    def _fetch_candle_data(self, count: int = 100) -> Optional[List[Dict[str, Any]]]:
        """Placeholder method - no longer used."""
        return None

    def _build_live_price_from_quote(self, quote: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Placeholder method - no longer used."""
        return None

    def _set_history_from_items(self, items: Optional[List[Dict[str, Any]]]) -> bool:
        """Populate candle history from a list of candles."""
        if not items:
            return False

        normalized = [self._normalize_candle_item(item) for item in items]
        normalized = [c for c in normalized if c]
        if not normalized:
            return False

        self._candle_history = normalized[-200:]
        self._current_price = self._candle_history[-1]["close"]
        return True

    def _refresh_history(self, count: int = 100) -> bool:
        """Refresh historical candles from Angel One or use simulated data."""
        # Try Angel One SmartAPI first for live data
        if self.angel_one_client and self.angel_one_client.is_authenticated():
            try:
                candles = self.angel_one_client.get_historical_candles(
                    exchange="NSE",
                    symbol="NIFTY",
                    token="26000",
                    interval="5minute",
                    count=count
                )
                if self._set_history_from_items(candles):
                    logger.info("✓ Loaded historical candles from Angel One SmartAPI")
                    return True
            except Exception as e:
                logger.debug(f"Angel One candle fetch failed: {e}")
        
        # Fall back to simulated data
        logger.info("Using simulated market data")
        return False

    def _generate_initial_history(self):
        """Generate a realistic initial history of 100 candles."""
        logger.info("Generating initial market data history...")

        price = self._base_price
        now = datetime.now()

        for i in range(100):
            candle_time = now - timedelta(minutes=5 * (100 - i))

            # Create realistic OHLCV data
            volatility = random.uniform(0.1, 0.5)
            trend_bias = self._price_trend * random.uniform(0.1, 0.3)

            open_price = price
            change = random.gauss(trend_bias, volatility)
            close_price = round(open_price + change, 2)

            # Ensure close is positive and reasonable
            close_price = max(close_price, open_price * 0.95)

            high = round(max(open_price, close_price) + random.uniform(0, volatility * 2), 2)
            low = round(min(open_price, close_price) - random.uniform(0, volatility * 2), 2)

            # Volume with occasional spikes
            volume = int(self._volume_base * random.uniform(0.5, 2.0))
            if random.random() < 0.1:
                volume = int(volume * random.uniform(2.0, 4.0))

            candle = {
                "time": candle_time.strftime("%Y-%m-%d %H:%M"),
                "timestamp": int(candle_time.timestamp()),
                "open": round(open_price, 2),
                "high": round(high, 2),
                "low": round(low, 2),
                "close": round(close_price, 2),
                "volume": volume,
            }

            self._candle_history.append(candle)
            price = close_price

        self._current_price = price
        logger.info(f"Generated {len(self._candle_history)} historical candles")

    def _generate_new_candle(self) -> Dict:
        """Generate a single new candle based on current market state."""
        self._trend_switch_counter += 1

        # Periodically switch trend to create realistic market behavior
        if self._trend_switch_counter > self._trend_length:
            self._price_trend = random.choice([-1, 0, 1])
            self._trend_length = random.randint(15, 50)
            self._trend_switch_counter = 0
            logger.debug(f"Trend switched to: {['DOWN', 'SIDEWAYS', 'UP'][self._price_trend + 1]}")

        # Calculate candle values
        volatility = random.uniform(0.1, 0.8)
        trend_strength = random.uniform(0.05, 0.4)
        trend_bias = self._price_trend * trend_strength

        # Add mean reversion tendency
        mean_reversion = (self._base_price - self._current_price) * 0.001

        open_price = self._current_price
        change = random.gauss(trend_bias + mean_reversion, volatility)
        close_price = round(open_price + change, 2)
        close_price = max(close_price, open_price * 0.95)  # Floor

        high = round(max(open_price, close_price) + random.uniform(0, volatility * 1.5), 2)
        low = round(min(open_price, close_price) - random.uniform(0, volatility * 1.5), 2)

        # Volume - occasional spikes during trend changes
        base_vol = self._volume_base
        if abs(change) > volatility * 1.5:
            base_vol *= 2.5  # Spike on big moves
        if self._trend_switch_counter <= 3:  # Spike at trend change
            base_vol *= 2.0

        volume = int(base_vol * random.uniform(0.6, 1.8))

        now = datetime.now()
        candle = {
            "time": now.strftime("%Y-%m-%d %H:%M"),
            "timestamp": int(now.timestamp()),
            "open": round(open_price, 2),
            "high": round(high, 2),
            "low": round(low, 2),
            "close": round(close_price, 2),
            "volume": volume,
        }

        self._current_price = close_price
        return candle

    def get_live_price(self) -> Dict[str, Any]:
        """
        Get the current live price from Angel One or simulated data.
        Returns a dict with price, change, and change_percentage.
        """
        # Try Angel One SmartAPI first
        if self.angel_one_client and self.angel_one_client.is_authenticated():
            try:
                ltp_data = self.angel_one_client.get_ltp()
                if ltp_data:
                    return {
                        "symbol": self.cfg.DEFAULT_SYMBOL,
                        "exchange": self.cfg.DEFAULT_EXCHANGE,
                        "price": ltp_data.get("ltp", 0),
                        "open": ltp_data.get("ltp", 0),
                        "high": ltp_data.get("ask", ltp_data.get("ltp", 0)),
                        "low": ltp_data.get("bid", ltp_data.get("ltp", 0)),
                        "change": 0.0,
                        "change_percent": 0.0,
                        "volume": ltp_data.get("volume", 0),
                        "timestamp": ltp_data.get("timestamp", int(time.time())),
                        "time": ltp_data.get("time", datetime.now().strftime("%Y-%m-%d %H:%M")),
                    }
            except Exception as e:
                logger.debug(f"Angel One LTP fetch failed: {e}")
            
        # Fall back to simulated data from candle history
        if self._refresh_history(100) and self._candle_history:
            latest = self._candle_history[-1]
            previous = self._candle_history[-2] if len(self._candle_history) >= 2 else latest
            change = round(latest["close"] - previous["close"], 2)
            change_pct = round((change / previous["close"]) * 100, 2) if previous["close"] != 0 else 0
            return {
                "symbol": self.cfg.DEFAULT_SYMBOL,
                "exchange": self.cfg.DEFAULT_EXCHANGE,
                "price": latest["close"],
                "open": latest["open"],
                "high": latest["high"],
                "low": latest["low"],
                "change": change,
                "change_percent": change_pct,
                "volume": latest["volume"],
                "timestamp": latest["timestamp"],
                "time": latest["time"],
            }

        # Generate new simulated candle
        new_candle = self._generate_new_candle()
        self._candle_history.append(new_candle)

        # Keep only last 200 candles
        if len(self._candle_history) > 200:
            self._candle_history = self._candle_history[-200:]

        prev_candle = self._candle_history[-2] if len(self._candle_history) >= 2 else new_candle
        change = round(new_candle["close"] - prev_candle["close"], 2)
        change_pct = round((change / prev_candle["close"]) * 100, 2) if prev_candle["close"] != 0 else 0

        return {
            "symbol": self.cfg.DEFAULT_SYMBOL,
            "exchange": self.cfg.DEFAULT_EXCHANGE,
            "price": new_candle["close"],
            "open": new_candle["open"],
            "high": new_candle["high"],
            "low": new_candle["low"],
            "change": change,
            "change_percent": change_pct,
            "volume": new_candle["volume"],
            "timestamp": new_candle["timestamp"],
            "time": new_candle["time"],
        }

    def get_historical_candles(self, count: int = 100) -> List[Dict]:
        """
        Get historical candlestick data.
        Returns the last `count` candles.
        """
        candles = self._candle_history[-count:]
        return candles

    def get_candles_dataframe(self, count: int = 100) -> pd.DataFrame:
        """
        Get historical candles as a pandas DataFrame for analysis.
        """
        candles = self.get_historical_candles(count)
        df = pd.DataFrame(candles)

        # Ensure numeric types
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce")
        return df


# Global data fetcher instance
data_fetcher = DataFetcher()
