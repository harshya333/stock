"""
FastAPI Main Application for the Algo Trading Signal System.

API Endpoints:
  GET /signal  -> Latest trading signal with indicators
  GET /data    -> Historical candlestick data
  GET /status  -> System health and running status
  GET /history -> Signal generation history
  GET /alert-stats -> Telegram alert statistics

The system uses Angel One SmartAPI for live market data.
Configure Angel One API credentials in environment variables for live trading signals.
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional, Any

import pandas as pd
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import config
from data_fetch import data_fetcher
from strategy import strategy_engine
from alert import telegram_alert

# ──────────────────────────────────────────────────────
#  LOGGING SETUP
# ──────────────────────────────────────────────────────
logging.basicConfig(
    level=config.server.LOG_LEVEL,
    format="%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


# ──────────────────────────────────────────────────────
#  CUSTOM JSON ENCODER (handles numpy types)
# ──────────────────────────────────────────────────────
class NumpyEncoder(json.JSONEncoder):
    """JSON encoder that converts numpy types to native Python types."""

    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        elif isinstance(obj, (np.floating,)):
            return float(obj)
        elif isinstance(obj, (np.bool_,)):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, pd.Timestamp):
            return str(obj)
        return super().default(obj)


def json_response(data: Any, status_code: int = 200) -> JSONResponse:
    """Return a JSONResponse with numpy-safe encoding."""
    body = json.dumps(data, cls=NumpyEncoder, ensure_ascii=False)
    return JSONResponse(content=body, status_code=status_code, media_type="application/json")


# ──────────────────────────────────────────────────────
#  LIFESPAN MANAGEMENT
# ──────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan: startup and shutdown."""
    # Startup
    logger.info("=" * 50)
    logger.info(f"  {config.APP_NAME} v{config.VERSION}")
    logger.info(f"  Symbol: {config.default.DEFAULT_SYMBOL}")
    logger.info(f"  Strategy: RSI({config.strategy.RSI_PERIOD}) + "
                f"EMA({config.strategy.EMA_SHORT_PERIOD}/{config.strategy.EMA_LONG_PERIOD})")
    logger.info(f"  Telegram: {'Enabled' if config.telegram.ENABLED else 'Disabled'}")
    logger.info("=" * 50)
    run_analysis()
    logger.info("Initial analysis complete")
    task = asyncio.create_task(analysis_loop())
    
    yield
    
    # Shutdown
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        logger.info("Analysis loop cancelled")


# ──────────────────────────────────────────────────────
#  FASTAPI APP
# ──────────────────────────────────────────────────────
app = FastAPI(
    title=config.APP_NAME,
    version=config.VERSION,
    description=(
        "Algorithmic Trading Signal Generation System. "
        "Analyzes market data using RSI, EMA, Support/Resistance, "
        "and Volume analysis to generate BUY/SELL signals."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────
#  APPLICATION STATE
# ──────────────────────────────────────────────────────
start_time = time.time()
latest_signal: Optional[dict] = None
analysis_count: int = 0


def run_analysis():
    """Run a single analysis cycle: fetch data -> calculate indicators -> generate signal."""
    global latest_signal, analysis_count

    try:
        price_data = data_fetcher.get_live_price()
        df = data_fetcher.get_candles_dataframe(count=100)
        signal = strategy_engine.generate_signal(df)
        signal["live_price"] = price_data
        telegram_alert.send_alert(signal)

        latest_signal = signal
        analysis_count += 1

        logger.debug(
            f"Analysis #{analysis_count}: {signal['signal']} @ {signal['price']:.2f} "
            f"| RSI={signal['indicators']['rsi']:.1f}"
        )
        return signal

    except Exception as e:
        logger.error(f"Analysis error: {e}", exc_info=True)
        return None


# ──────────────────────────────────────────────────────
#  BACKGROUND ANALYSIS TASK
# ──────────────────────────────────────────────────────
async def analysis_loop():
    """Continuously run analysis at configured interval."""
    await asyncio.sleep(2)
    logger.info(f"Starting continuous analysis loop (interval: {config.server.ANALYSIS_INTERVAL}s)")
    while True:
        try:
            run_analysis()
        except Exception as e:
            logger.error(f"Analysis loop error: {e}")
        await asyncio.sleep(config.server.ANALYSIS_INTERVAL)


# ──────────────────────────────────────────────────────
#  API ENDPOINTS
# ──────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Root endpoint - API info."""
    data_source = "Angel One SmartAPI" if (hasattr(data_fetcher, 'angel_one_client') and 
                                            data_fetcher.angel_one_client and 
                                            data_fetcher.angel_one_client.is_authenticated()) else "Yahoo Finance / Simulation"
    return json_response({
        "name": config.APP_NAME,
        "version": config.VERSION,
        "docs": "/docs",
        "data_source": data_source,
        "endpoints": ["/signal", "/data", "/nifty", "/status", "/history", "/alert-stats"],
    })


@app.get("/nifty")
async def get_nifty():
    """Get live NIFTY data with technical indicators."""
    try:
        # Get live price
        live_price = data_fetcher.get_live_price()
        
        # Get historical data for indicators
        df = data_fetcher.get_candles_dataframe(count=100)
        
        # Calculate indicators
        rsi = strategy_engine.calculate_rsi(df["close"], config.strategy.RSI_PERIOD)
        ema_short = strategy_engine.calculate_ema(df["close"], config.strategy.EMA_SHORT_PERIOD)
        ema_long = strategy_engine.calculate_ema(df["close"], config.strategy.EMA_LONG_PERIOD)
        sr_levels = strategy_engine.calculate_support_resistance(df)
        volume_spike = strategy_engine.detect_volume_spike(df["volume"], config.strategy.VOL_AVG_PERIOD)
        
        return json_response({
            "symbol": "NIFTY",
            "exchange": "NSE",
            "live_price": live_price,
            "indicators": {
                "rsi": round(float(rsi.iloc[-1]), 2) if len(rsi) > 0 else 50,
                "ema_short": round(float(ema_short.iloc[-1]), 2) if len(ema_short) > 0 else live_price["price"],
                "ema_long": round(float(ema_long.iloc[-1]), 2) if len(ema_long) > 0 else live_price["price"],
                "support": round(float(sr_levels.get("support", 0)), 2),
                "resistance": round(float(sr_levels.get("resistance", 0)), 2),
                "pivot": round(float(sr_levels.get("pivot", 0)), 2),
                "volume_spike": volume_spike,
            },
            "timestamp": int(time.time()),
            "data_source": "Angel One SmartAPI" if (hasattr(data_fetcher, 'angel_one_client') and 
                                                     data_fetcher.angel_one_client and 
                                                     data_fetcher.angel_one_client.is_authenticated()) else "Yahoo Finance / Simulation"
        })
    except Exception as e:
        logger.error(f"Error fetching NIFTY data: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch NIFTY data: {str(e)}")


@app.get("/signal")
async def get_signal():
    """Get the latest trading signal with full indicator breakdown."""
    if latest_signal is None:
        run_analysis()
    if latest_signal is None:
        raise HTTPException(status_code=503, detail="Signal data not yet available")
    return json_response(latest_signal)


@app.get("/data")
async def get_data(count: int = 100):
    """Get historical candlestick data with computed indicators."""
    count = max(10, min(count, 200))
    candles = data_fetcher.get_historical_candles(count)

    df = data_fetcher.get_candles_dataframe(count)
    rsi = strategy_engine.calculate_rsi(df["close"], config.strategy.RSI_PERIOD)
    ema_short = strategy_engine.calculate_ema(df["close"], config.strategy.EMA_SHORT_PERIOD)
    ema_long = strategy_engine.calculate_ema(df["close"], config.strategy.EMA_LONG_PERIOD)

    enriched_candles = []
    for i, candle in enumerate(candles):
        c = dict(candle)
        c["rsi"] = round(float(rsi.iloc[i]), 2) if i < len(rsi) else None
        c["ema_short"] = round(float(ema_short.iloc[i]), 2) if i < len(ema_short) else None
        c["ema_long"] = round(float(ema_long.iloc[i]), 2) if i < len(ema_long) else None
        enriched_candles.append(c)

    return json_response({
        "symbol": config.default.DEFAULT_SYMBOL,
        "exchange": config.default.DEFAULT_EXCHANGE,
        "interval": config.default.CANDLE_INTERVAL,
        "count": len(enriched_candles),
        "candles": enriched_candles,
    })


@app.get("/status")
async def get_status():
    """Get system status and health information."""
    uptime_seconds = round(time.time() - start_time, 1)
    hours = int(uptime_seconds // 3600)
    minutes = int((uptime_seconds % 3600) // 60)
    seconds = int(uptime_seconds % 60)

    return json_response({
        "status": "running",
        "uptime": f"{hours}h {minutes}m {seconds}s",
        "uptime_seconds": uptime_seconds,
        "version": config.VERSION,
        "analysis_count": analysis_count,
        "last_signal": latest_signal["signal"] if latest_signal else "N/A",
        "last_price": latest_signal["price"] if latest_signal else None,
        "last_analysis": latest_signal["time"] if latest_signal else None,
        "configuration": {
            "symbol": config.default.DEFAULT_SYMBOL,
            "exchange": config.default.DEFAULT_EXCHANGE,
            "rsi_period": config.strategy.RSI_PERIOD,
            "ema_short": config.strategy.EMA_SHORT_PERIOD,
            "ema_long": config.strategy.EMA_LONG_PERIOD,
            "analysis_interval": config.server.ANALYSIS_INTERVAL,
            "telegram_enabled": config.telegram.ENABLED,
        },
    })


@app.get("/history")
async def get_signal_history():
    """Get the history of generated BUY/SELL signals."""
    history = strategy_engine.get_signal_history()
    return json_response({"total": len(history), "signals": history})


@app.get("/alert-stats")
async def get_alert_stats():
    """Get Telegram alert statistics."""
    return json_response(telegram_alert.get_stats())


# ──────────────────────────────────────────────────────
#  SERVER ENTRY POINT
# ──────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config.server.HOST,
        port=config.server.PORT,
        reload=False,
        log_level=config.server.LOG_LEVEL.lower(),
    )
