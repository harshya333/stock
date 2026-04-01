"""
Telegram Alert System for the Algo Trading Signal System.
Sends real-time alerts via Telegram Bot API when new signals are detected.
Includes deduplication logic to avoid spamming.
"""

import logging
import hashlib
import requests
from typing import Optional
from datetime import datetime

from config import config

logger = logging.getLogger(__name__)


class TelegramAlert:
    """
    Telegram alert manager.
    Sends formatted trading signals to a Telegram chat.
    Tracks sent alerts to prevent duplicates.
    """

    def __init__(self):
        self.cfg = config.telegram
        self._sent_alerts: dict = {}  # signal_hash -> timestamp
        self._cooldown_seconds = 300  # 5 minutes cooldown for same signal type
        self._total_sent = 0

    def _build_message(self, signal_data: dict) -> str:
        """
        Build a richly formatted Telegram message for the signal.
        Uses Markdown-style formatting supported by Telegram.
        """
        signal = signal_data["signal"]
        price = signal_data["price"]
        indicators = signal_data["indicators"]
        sr = signal_data["support_resistance"]
        volume = signal_data["volume"]
        reasons = signal_data.get("reasons", [])
        strength = signal_data.get("strength", 0)

        # Signal emoji
        emoji_map = {"BUY": "🟢", "SELL": "🔴", "WAIT": "⚪"}
        emoji = emoji_map.get(signal, "⚪")

        # Signal strength bars
        bars = "█" * strength + "░" * (4 - strength)

        # Build message
        message = (
            f"{'━' * 30}\n"
            f"{emoji} *ALGO SIGNAL: {signal}*\n"
            f"{'━' * 30}\n\n"
            f"📊 *Price:* ₹{price:,.2f}\n"
            f"⏰ *Time:* {signal_data['time']}\n\n"
            f"📈 *Indicators:*\n"
            f"  RSI (14): {indicators['rsi']:.1f}\n"
            f"  EMA (20):  ₹{indicators['ema_short']:,.2f}\n"
            f"  EMA (50):  ₹{indicators['ema_long']:,.2f}\n\n"
            f"📐 *Levels:*\n"
            f"  Resistance: ₹{sr.get('resistance', 0):,.2f}\n"
            f"  Support:    ₹{sr.get('support', 0):,.2f}\n"
            f"  Pivot:      ₹{sr.get('pivot', 0):,.2f}\n\n"
            f"📊 *Volume:*\n"
            f"  Current: {volume['current_volume']:,}\n"
            f"  Average: {volume['avg_volume']:,}\n"
            f"  Ratio:   {volume['spike_ratio']}x\n\n"
            f"💪 *Strength:* [{bars}] {strength}/4\n\n"
            f"📝 *Reasons:*\n"
        )

        for i, reason in enumerate(reasons[:4], 1):
            message += f"  {i}. {reason}\n"

        if indicators.get("golden_cross"):
            message += "\n⚡ *Golden Cross detected!*"
        elif indicators.get("death_cross"):
            message += "\n⚠️ *Death Cross detected!*"

        message += f"\n{'━' * 30}"
        message += "\n⚠️ *This is a signal only - NOT a trading recommendation*"

        return message

    def _get_signal_hash(self, signal: str, price: float) -> str:
        """Generate a unique hash for deduplication."""
        content = f"{signal}_{price:.2f}_{datetime.now().strftime('%Y-%m-%d %H')}"
        return hashlib.md5(content.encode()).hexdigest()

    def _is_duplicate(self, signal: str, price: float) -> bool:
        """
        Check if this signal was recently sent.
        Returns True if a similar alert was sent within cooldown period.
        """
        sig_hash = self._get_signal_hash(signal, price)

        if sig_hash in self._sent_alerts:
            last_sent = self._sent_alerts[sig_hash]
            elapsed = (datetime.now() - last_sent).total_seconds()

            if elapsed < self._cooldown_seconds:
                remaining = int(self._cooldown_seconds - elapsed)
                logger.debug(
                    f"Duplicate alert suppressed ({signal} @ ₹{price}). "
                    f"Cooldown: {remaining}s remaining"
                )
                return True

        return False

    def _mark_sent(self, signal: str, price: float):
        """Mark an alert as sent to prevent duplicates."""
        sig_hash = self._get_signal_hash(signal, price)
        self._sent_alerts[sig_hash] = datetime.now()

        # Clean up old entries (older than 1 hour)
        cutoff = datetime.now().timestamp() - 3600
        self._sent_alerts = {
            k: v for k, v in self._sent_alerts.items()
            if v.timestamp() > cutoff
        }

    def send_alert(self, signal_data: dict) -> bool:
        """
        Send a trading signal alert via Telegram.

        Args:
            signal_data: Dict containing signal info, indicators, etc.

        Returns:
            True if alert was sent, False otherwise.
        """
        signal = signal_data["signal"]

        # Skip WAIT signals
        if signal == "WAIT":
            return False

        # Skip non-new signals
        if not signal_data.get("is_new", False):
            return False

        # Check if Telegram is configured
        if not self.cfg.ENABLED:
            logger.info(
                f"Telegram alerts disabled. Would have sent: {signal} @ ₹{signal_data['price']}"
            )
            return False

        if not self.cfg.BOT_TOKEN or not self.cfg.CHAT_ID:
            logger.warning("Telegram bot token or chat ID not configured")
            return False

        # Check for duplicates
        if self._is_duplicate(signal, signal_data["price"]):
            return False

        # Build and send message
        message = self._build_message(signal_data)
        url = f"https://api.telegram.org/bot{self.cfg.BOT_TOKEN}/sendMessage"

        payload = {
            "chat_id": self.cfg.CHAT_ID,
            "text": message,
            "parse_mode": "Markdown",
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()

            result = response.json()
            if result.get("ok"):
                self._mark_sent(signal, signal_data["price"])
                self._total_sent += 1
                logger.info(
                    f"✅ Telegram alert sent: {signal} @ ₹{signal_data['price']} "
                    f"(Total sent: {self._total_sent})"
                )
                return True
            else:
                logger.error(f"Telegram API error: {result}")
                return False

        except requests.exceptions.Timeout:
            logger.error("Telegram API request timed out")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Telegram API request failed: {e}")
            return False

    def get_stats(self) -> dict:
        """Return alert statistics."""
        return {
            "enabled": self.cfg.ENABLED,
            "configured": bool(self.cfg.BOT_TOKEN and self.cfg.CHAT_ID),
            "total_sent": self._total_sent,
            "pending_unique": len(self._sent_alerts),
        }


# Global alert manager instance
telegram_alert = TelegramAlert()
