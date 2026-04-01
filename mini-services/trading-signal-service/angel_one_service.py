import logging
import time
import json
import base64
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import pyotp
from SmartApi import SmartConnect

logger = logging.getLogger(__name__)

class AngelOneAPI:
    def __init__(self, api_key: str, client_code: str, password: str, totp_secret: str):
        self.api_key = api_key
        self.client_code = client_code
        self.password = password
        self.totp_secret = totp_secret
        self.smart_api = None
        self.access_token = None
        self.refresh_token = None
        self.feed_token = None

        self.nifty_exchange = "NSE"
        self.nifty_symbol = "NIFTY"
        self.nifty_token = "26000"

    def authenticate(self) -> bool:
        try:
            self.smart_api = SmartConnect(api_key=self.api_key)
            totp = pyotp.TOTP(self.totp_secret)
            otp = totp.now()

            session_data = self.smart_api.generateSession(self.client_code, self.password, otp)
            if session_data and session_data.get("status"):
                data = session_data.get("data", {})
                self.access_token = data.get("jwtToken")
                self.refresh_token = data.get("refreshToken")
                self.feed_token = data.get("feedToken")
                logger.info("Angel One authentication successful")
                return True
            else:
                logger.error(f"Authentication failed: {session_data}")
                return False
        except Exception as e:
            logger.error(f"Angel One authentication failed: {e}")
            return False

    def get_ltp(self) -> Optional[Dict[str, Any]]:
        if not self.is_authenticated():
            return None
        try:
            res = self.smart_api.ltpData(
                exchange=self.nifty_exchange, 
                tradingsymbol=self.nifty_symbol, 
                symboltoken=self.nifty_token
            )
            if res and res.get("status"):
                data = res.get("data", {})
                return {
                    "symbol": self.nifty_symbol,
                    "exchange": self.nifty_exchange,
                    "token": self.nifty_token,
                    "ltp": float(data.get("ltp", 0)) if data.get("ltp") else 0,
                    "bid": float(data.get("bid", 0)) if data.get("bid") else 0,
                    "ask": float(data.get("ask", 0)) if data.get("ask") else 0,
                    "volume": int(data.get("volume", 0)) if data.get("volume") else 0,
                    "timestamp": int(time.time()),
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            logger.error(f"Error fetching LTP: {e}")
        return None

    def get_historical_candles(self, exchange="NSE", symbol="NIFTY", token="26000", interval="5minute", interval_count=1, count=100) -> Optional[List[Dict[str, Any]]]:
        if not self.is_authenticated():
            return None
        try:
            interval_map = {
                "1minute": "ONE_MINUTE", "5minute": "FIVE_MINUTE", 
                "15minute": "FIFTEEN_MINUTE", "30minute": "THIRTY_MINUTE", 
                "60minute": "SIXTY_MINUTE", "daily": "ONE_DAY"
            }
            # Fetch data for past 7 days to ensure we have enough candles
            historicParam = {
                "exchange": exchange,
                "symboltoken": token,
                "interval": interval_map.get(interval, "FIVE_MINUTE"),
                "fromdate": (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M"),
                "todate": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            res = self.smart_api.getCandleData(historicParam)
            if res and res.get("status"):
                data_list = res.get("data", [])
                candles = []
                for item in data_list:
                    try:
                        time_str = item[0]
                        # Angel returns format: 2023-11-23T09:15:00+05:30
                        dt = datetime.fromisoformat(time_str)
                        candles.append({
                            "time": dt.strftime("%Y-%m-%d %H:%M"),
                            "timestamp": int(dt.timestamp()),
                            "open": float(item[1]),
                            "high": float(item[2]),
                            "low": float(item[3]),
                            "close": float(item[4]),
                            "volume": int(item[5])
                        })
                    except Exception as e:
                        pass
                if candles:
                    return candles[-count:]
        except Exception as e:
            logger.error(f"Error fetching candles: {e}")
        return None

    def is_authenticated(self) -> bool:
        return self.smart_api is not None and self.access_token is not None

_angel_one_instance = None
def get_angel_one_client(api_key="", client_code="", password="", totp_secret="") -> Optional[AngelOneAPI]:
    global _angel_one_instance
    if _angel_one_instance and _angel_one_instance.is_authenticated():
        return _angel_one_instance
    if not all([api_key, client_code, password, totp_secret]):
        return None
    _angel_one_instance = AngelOneAPI(api_key, client_code, password, totp_secret)
    if _angel_one_instance.authenticate():
        return _angel_one_instance
    return None
