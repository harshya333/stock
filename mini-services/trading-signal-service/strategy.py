"""
Strategy Engine for the Algo Trading Signal System.
Implements early trend detection using multiple technical indicators.

Strategy Logic:
- BUY Signal: RSI > 55 + Price breaks resistance + Volume increasing
- SELL Signal: RSI < 45 + Price breaks support + Volume increasing
- WAIT: No clear signal
"""

import logging
from typing import Dict, Optional, List, Any
from datetime import datetime

import numpy as np
import pandas as pd

from config import config

logger = logging.getLogger(__name__)


class StrategyEngine:
    """
    Multi-indicator strategy engine for early trend detection.
    Combines RSI, EMA, Support/Resistance, and Volume analysis.
    """

    def __init__(self):
        self.cfg = config.strategy
        self._last_signal = "WAIT"
        self._signal_history: List[Dict] = []
        self._max_history = 50  # Keep last 50 signals

    # ──────────────────────────────────────────────────────
    #  INDICATOR CALCULATIONS
    # ──────────────────────────────────────────────────────

    def calculate_rsi(self, close: pd.Series, period: int = None) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI).
        RSI = 100 - (100 / (1 + RS))
        where RS = Average Gain / Average Loss over `period` periods.
        """
        period = period or self.cfg.RSI_PERIOD
        delta = close.diff()

        # Separate gains and losses
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)

        # Calculate exponential moving averages
        avg_gain = gain.ewm(alpha=1 / period, min_periods=period).mean()
        avg_loss = loss.ewm(alpha=1 / period, min_periods=period).mean()

        # Calculate RS and RSI
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))

        return rsi.fillna(50)  # Default to 50 (neutral) when insufficient data

    def calculate_ema(self, close: pd.Series, period: int) -> pd.Series:
        """
        Calculate Exponential Moving Average (EMA).
        EMA gives more weight to recent prices.
        """
        return close.ewm(span=period, adjust=False).mean()

    def calculate_support_resistance(
        self, df: pd.DataFrame, lookback: int = None
    ) -> Dict[str, float]:
        """
        Calculate dynamic support and resistance levels
        using pivot points from recent price action.

        Uses the concept of:
        - Resistance: Price level where selling pressure increases
        - Support: Price level where buying pressure increases

        Returns dict with support, resistance, and pivot levels.
        """
        lookback = lookback or self.cfg.SR_LOOKBACK
        recent = df.tail(lookback)

        if len(recent) < 3:
            return {"support": 0, "resistance": 0, "pivot": 0}

        # Use Donchian-style support/resistance
        resistance = recent["high"].max()
        support = recent["low"].min()
        pivot = (resistance + support + recent["close"].iloc[-1]) / 3

        # Also compute a more refined level using recent closes
        closes = recent["close"].values
        avg_close = np.mean(closes)
        std_close = np.std(closes)

        # Tighter support/resistance using standard deviation
        tight_resistance = avg_close + std_close
        tight_support = avg_close - std_close

        return {
            "support": round(float(support), 2),
            "resistance": round(float(resistance), 2),
            "pivot": round(float(pivot), 2),
            "tight_support": round(float(tight_support), 2),
            "tight_resistance": round(float(tight_resistance), 2),
        }

    def detect_volume_spike(self, volume: pd.Series, period: int = None) -> Dict[str, Any]:
        """
        Detect if current volume is significantly higher than average.

        Returns:
            dict with 'is_spike', 'current_volume', 'avg_volume', 'spike_ratio'
        """
        period = period or self.cfg.VOL_AVG_PERIOD

        if len(volume) < period:
            avg_vol = float(volume.mean())
        else:
            avg_vol = float(volume.iloc[-period:].mean())

        current_vol = float(volume.iloc[-1])
        spike_ratio = current_vol / avg_vol if avg_vol > 0 else 0
        is_spike = bool(spike_ratio >= self.cfg.VOL_SPIKE_MULTIPLIER)

        return {
            "is_spike": is_spike,
            "current_volume": int(current_vol),
            "avg_volume": int(avg_vol),
            "spike_ratio": round(float(spike_ratio), 2),
        }

    # ──────────────────────────────────────────────────────
    #  SIGNAL GENERATION
    # ──────────────────────────────────────────────────────

    def generate_signal(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate trading signal based on all indicators.

        BUY Signal Conditions:
        1. RSI > 55 (bullish momentum)
        2. Price breaks above resistance (breakout)
        3. Volume is increasing (confirms move)

        SELL Signal Conditions:
        1. RSI < 45 (bearish momentum)
        2. Price breaks below support (breakdown)
        3. Volume is increasing (confirms move)

        WAIT: Conditions not met for either signal.
        """
        if len(df) < self.cfg.MIN_CANDLES:
            logger.warning(
                f"Insufficient data: {len(df)} candles, need {self.cfg.MIN_CANDLES}"
            )
            return self._build_response("WAIT", df, "Insufficient historical data")

        # ── Calculate all indicators ──
        close = df["close"]

        # RSI
        rsi_series = self.calculate_rsi(close, self.cfg.RSI_PERIOD)
        current_rsi = round(float(rsi_series.iloc[-1]), 2)
        prev_rsi = round(float(rsi_series.iloc[-2]), 2) if len(rsi_series) > 1 else current_rsi

        # EMA
        ema_short = self.calculate_ema(close, self.cfg.EMA_SHORT_PERIOD)
        ema_long = self.calculate_ema(close, self.cfg.EMA_LONG_PERIOD)
        current_ema_short = round(float(ema_short.iloc[-1]), 2)
        current_ema_long = round(float(ema_long.iloc[-1]), 2)

        # EMA crossover detection
        prev_ema_short = round(float(ema_short.iloc[-2]), 2) if len(ema_short) > 1 else current_ema_short
        prev_ema_long = round(float(ema_long.iloc[-2]), 2) if len(ema_long) > 1 else current_ema_long
        golden_cross = bool(prev_ema_short <= prev_ema_long and current_ema_short > current_ema_long)
        death_cross = bool(prev_ema_short >= prev_ema_long and current_ema_short < current_ema_long)

        # Support / Resistance
        sr_levels = self.calculate_support_resistance(df, self.cfg.SR_LOOKBACK)
        current_price = round(float(close.iloc[-1]), 2)
        prev_close = round(float(close.iloc[-2]), 2) if len(close) > 1 else current_price

        # Breakout detection: price broke above tight resistance
        resistance_break = bool(
            current_price > sr_levels["tight_resistance"]
            and prev_close <= sr_levels["tight_resistance"]
        )
        support_break = bool(
            current_price < sr_levels["tight_support"]
            and prev_close >= sr_levels["tight_support"]
        )

        # Approaching resistance/support (early warning)
        approaching_resistance = bool(
            current_price > sr_levels["pivot"]
            and current_price < sr_levels["tight_resistance"]
        )
        approaching_support = bool(
            current_price < sr_levels["pivot"]
            and current_price > sr_levels["tight_support"]
        )

        # Volume spike detection
        volume_info = self.detect_volume_spike(df["volume"], self.cfg.VOL_AVG_PERIOD)
        volume_increasing = bool(
            df["volume"].iloc[-1] > df["volume"].iloc[-2]
            if len(df["volume"]) > 1
            else False
        )

        # ── Signal Logic ──
        signal = "WAIT"
        reasons = []

        # BUY conditions
        buy_score = 0
        if current_rsi > self.cfg.RSI_BUY_THRESHOLD:
            buy_score += 1
            reasons.append(f"RSI bullish ({current_rsi})")
        if resistance_break or approaching_resistance:
            buy_score += 1
            reasons.append(
                f"Price {'broke' if resistance_break else 'approaching'} resistance ({sr_levels['tight_resistance']})"
            )
        if volume_increasing or volume_info["is_spike"]:
            buy_score += 1
            reasons.append(f"Volume {'spike' if volume_info['is_spike'] else 'increasing'} ({volume_info['spike_ratio']}x)")
        if golden_cross:
            buy_score += 1
            reasons.append("Golden cross detected (EMA20 > EMA50)")

        # SELL conditions
        sell_score = 0
        sell_reasons = []
        if current_rsi < self.cfg.RSI_SELL_THRESHOLD:
            sell_score += 1
            sell_reasons.append(f"RSI bearish ({current_rsi})")
        if support_break or approaching_support:
            sell_score += 1
            sell_reasons.append(
                f"Price {'broke' if support_break else 'approaching'} support ({sr_levels['tight_support']})"
            )
        if volume_increasing or volume_info["is_spike"]:
            sell_score += 1
            sell_reasons.append(f"Volume {'spike' if volume_info['is_spike'] else 'increasing'} ({volume_info['spike_ratio']}x)")
        if death_cross:
            sell_score += 1
            sell_reasons.append("Death cross detected (EMA20 < EMA50)")

        # Determine final signal (need at least 2 conditions met)
        if buy_score >= 2 and buy_score > sell_score:
            signal = "BUY"
        elif sell_score >= 2 and sell_score > buy_score:
            signal = "SELL"
        else:
            signal = "WAIT"

        # Track signal changes
        is_new_signal = signal != self._last_signal

        # Build response
        response = {
            "signal": signal,
            "is_new": is_new_signal,
            "price": current_price,
            "timestamp": int(datetime.now().timestamp()),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "indicators": {
                "rsi": current_rsi,
                "rsi_prev": prev_rsi,
                "ema_short": current_ema_short,
                "ema_long": current_ema_long,
                "golden_cross": golden_cross,
                "death_cross": death_cross,
            },
            "support_resistance": sr_levels,
            "volume": volume_info,
            "strength": max(buy_score, sell_score),
            "reasons": reasons if signal == "BUY" else sell_reasons if signal == "SELL" else ["No clear pattern detected"],
            "buy_score": buy_score,
            "sell_score": sell_score,
        }

        # Update state
        if is_new_signal and signal != "WAIT":
            self._signal_history.insert(0, response)
            if len(self._signal_history) > self._max_history:
                self._signal_history = self._signal_history[: self._max_history]
            logger.info(
                f"NEW SIGNAL: {signal} @ ₹{current_price} | "
                f"RSI={current_rsi} | Reasons: {response['reasons']}"
            )

        self._last_signal = signal
        return response

    def _build_response(
        self, signal: str, df: pd.DataFrame, reason: str
    ) -> Dict[str, Any]:
        """Build a minimal response when data is insufficient."""
        return {
            "signal": signal,
            "is_new": False,
            "price": round(float(df["close"].iloc[-1]), 2) if len(df) > 0 else 0,
            "timestamp": int(datetime.now().timestamp()),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "indicators": {"rsi": 50, "rsi_prev": 50, "ema_short": 0, "ema_long": 0},
            "support_resistance": {"support": 0, "resistance": 0, "pivot": 0},
            "volume": {"is_spike": False, "current_volume": 0, "avg_volume": 0, "spike_ratio": 0},
            "strength": 0,
            "reasons": [reason],
            "buy_score": 0,
            "sell_score": 0,
        }

    def get_signal_history(self) -> List[Dict]:
        """Return the history of generated signals."""
        return self._signal_history


# Global strategy engine instance
strategy_engine = StrategyEngine()
