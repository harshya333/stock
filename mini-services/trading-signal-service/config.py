"""
Configuration module for the Algo Trading Signal System.
All settings are loaded from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()


@dataclass
class DefaultConfig:
    """Default trading configuration."""
    # Default instrument to track
    DEFAULT_SYMBOL: str = os.getenv("DEFAULT_SYMBOL", "NIFTY")
    DEFAULT_EXCHANGE: str = os.getenv("DEFAULT_EXCHANGE", "NSE")
    # Candle intervals
    CANDLE_INTERVAL: str = os.getenv("CANDLE_INTERVAL", "5minute")


@dataclass
class StrategyConfig:
    """Technical analysis strategy parameters."""
    # RSI Configuration
    RSI_PERIOD: int = int(os.getenv("RSI_PERIOD", "14"))
    RSI_OVERBOUGHT: float = float(os.getenv("RSI_OVERBOUGHT", "70"))
    RSI_OVERSOLD: float = float(os.getenv("RSI_OVERSOLD", "30"))
    # Buy signal threshold (RSI must be above this)
    RSI_BUY_THRESHOLD: float = float(os.getenv("RSI_BUY_THRESHOLD", "55"))
    # Sell signal threshold (RSI must be below this)
    RSI_SELL_THRESHOLD: float = float(os.getenv("RSI_SELL_THRESHOLD", "45"))

    # EMA Configuration
    EMA_SHORT_PERIOD: int = int(os.getenv("EMA_SHORT_PERIOD", "20"))
    EMA_LONG_PERIOD: int = int(os.getenv("EMA_LONG_PERIOD", "50"))

    # Support/Resistance Configuration
    SR_LOOKBACK: int = int(os.getenv("SR_LOOKBACK", "20"))
    SR_TOUCH_THRESHOLD: float = float(os.getenv("SR_TOUCH_THRESHOLD", "0.5"))

    # Volume Configuration
    VOL_AVG_PERIOD: int = int(os.getenv("VOL_AVG_PERIOD", "20"))
    VOL_SPIKE_MULTIPLIER: float = float(os.getenv("VOL_SPIKE_MULTIPLIER", "1.5"))

    # Minimum historical candles needed
    MIN_CANDLES: int = 50


@dataclass
class TelegramConfig:
    """Telegram Bot configuration for alerts."""
    BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    ENABLED: bool = os.getenv("TELEGRAM_ENABLED", "false").lower() == "true"


@dataclass
class AngelOneConfig:
    """Angel One SmartAPI configuration."""
    API_KEY: str = os.getenv("ANGEL_ONE_API_KEY", "")
    CLIENT_CODE: str = os.getenv("ANGEL_ONE_CLIENT_CODE", "")
    PASSWORD: str = os.getenv("ANGEL_ONE_PASSWORD", "")
    TOTP_SECRET: str = os.getenv("ANGEL_ONE_TOTP_SECRET", "")
    ENABLED: bool = os.getenv("ANGEL_ONE_ENABLED", "false").lower() == "true"


@dataclass
class ServerConfig:
    """FastAPI server configuration."""
    HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("SERVER_PORT", "8000"))
    RELOAD: bool = os.getenv("SERVER_RELOAD", "true").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Auto-refresh interval for signal analysis (seconds)
    ANALYSIS_INTERVAL: int = int(os.getenv("ANALYSIS_INTERVAL", "5"))

    # API retry configuration
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_DELAY: float = float(os.getenv("RETRY_DELAY", "1.0"))


@dataclass
class AppConfig:
    """Master application configuration."""
    default: DefaultConfig = field(default_factory=DefaultConfig)
    angel_one: AngelOneConfig = field(default_factory=AngelOneConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    telegram: TelegramConfig = field(default_factory=TelegramConfig)
    server: ServerConfig = field(default_factory=ServerConfig)
    # Application metadata
    APP_NAME: str = "Algo Trading Signal System"
    VERSION: str = "1.0.0"


# Global configuration singleton
config = AppConfig()
