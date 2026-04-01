# Angel One SmartAPI Integration Guide

This trading signal backend now supports **Angel One SmartAPI** for live NIFTY data fetching using **genuine broker API integration** instead of external data sources.

## Why Angel One SmartAPI?

✅ **Live Market Data** - Get real-time NIFTY prices directly from Angel One broker
✅ **Smart Authentication** - Uses TOTP 2FA for secure login
✅ **Fallback Support** - Automatically falls back to Yahoo Finance if Angel One unavailable
✅ **Token Caching** - Saves tokens to avoid repeated authentication

## Setup Instructions

### Step 1: Get Angel One Credentials

1. **Visit Angel One** → https://www.angelone.in/
2. **Open Broker Account** (requires KYC)
3. **Generate SmartAPI Credentials:**
   - Log in to Angel One trader platform
   - Go to Settings → API Integration → SmartAPI
   - Generate API Key, Client Code, and set Password
4. **Enable TOTP 2FA:**
   - In Settings → Security → Two-Factor Authentication
   - Enable TOTP and save the secret key
   - Format: Base32 encoded string (e.g., `JBSWY3DPEBLW64TMMQ======`)

### Step 2: Update Backend Configuration

Edit `.env` file in `mini-services/trading-signal-service/`:

```env
# Angel One SmartAPI Configuration
ANGEL_ONE_ENABLED=true
ANGEL_ONE_API_KEY=your_api_key_here
ANGEL_ONE_CLIENT_CODE=your_client_code_here
ANGEL_ONE_PASSWORD=your_password_here
ANGEL_ONE_TOTP_SECRET=your_totp_secret_here

# Kotak API configuration (optional - used as fallback)
DEFAULT_SYMBOL=NIFTY
DEFAULT_EXCHANGE=NSE
CANDLE_INTERVAL=5minute
```

### Step 3: Install Dependencies

```bash
cd mini-services/trading-signal-service

# Install required packages
pip install smartconnect-open pyotp

# Or from requirements.txt if available
pip install -r requirements.txt
```

### Step 4: Test Authentication

Run the authentication test script:

```bash
python angel_one_login.py
```

**Expected output:**
```
[INFO] Angel One authentication successful
Access Token: eyJhbGciOiJIUzI...
Refresh Token: ...
Feed Token: ...
NIFTY LTP: 23456.75 | Bid: 23456.50 | Ask: 23456.90
```

### Step 5: Start Backend Service

```bash
# Start trading signal service with Angel One
python main.py
```

Backend will start on `http://localhost:8000` and use Angel One SmartAPI automatically.

## API Endpoints

### 1. **GET /nifty** - Live NIFTY Data with Indicators

Returns current NIFTY price, indicators, and support/resistance levels.

**Request:**
```bash
curl http://localhost:8000/nifty
```

**Response:**
```json
{
  "symbol": "NIFTY",
  "exchange": "NSE",
  "live_price": {
    "price": 23456.75,
    "open": 23400.00,
    "high": 23500.00,
    "low": 23350.00,
    "change": 56.75,
    "change_percent": 0.24,
    "volume": 1234567,
    "timestamp": 1711900200
  },
  "indicators": {
    "rsi": 65.42,
    "ema_short": 23450.25,
    "ema_long": 23400.50,
    "support": 23300.00,
    "resistance": 23550.00,
    "pivot": 23450.00,
    "volume_spike": false
  },
  "data_source": "Angel One SmartAPI",
  "timestamp": 1711900200
}
```

### 2. **GET /signal** - Trading Signal

Returns latest BUY/SELL/WAIT signal with complete analysis.

```bash
curl http://localhost:8000/signal
```

### 3. **GET /data** - Historical Candles

Returns historical NIFTY candlestick data with indicators.

```bash
curl http://localhost:8000/data?count=100
```

### 4. **GET /status** - System Health

Returns backend status and configuration.

```bash
curl http://localhost:8000/status
```

## Frontend Integration

Update frontend hook to use the new `/nifty` endpoint:

```typescript
// src/hooks/useTradingSignal.ts
const response = await fetch('http://localhost:8000/nifty');
const data = await response.json();

// Use live_price for current NIFTY value
const current_price = data.live_price.price;
const support = data.indicators.support;
const resistance = data.indicators.resistance;
```

## Data Flow

```
┌─────────────────┐
│   Frontend      │
│  (Next.js)      │
└────────┬────────┘
         │ /nifty API call
         ▼
┌─────────────────────────────────────┐
│   Backend (FastAPI)                 │
│   /nifty endpoint                   │
└────────┬────────────────────────────┘
         │ Fetches live price & indicators
         ▼
┌─────────────────────────────────────┐
│   Angel One SmartAPI                │
│   ✓ Live NIFTY LTP                  │
│   ✓ Historical candles              │
│   ✓ Technical analysis              │
└─────────────────────────────────────┘
         │ Fallback (if unavailable)
         ▼
┌─────────────────────────────────────┐
│   Yahoo Finance / Simulation        │
│   (Automatic fallback)              │
└─────────────────────────────────────┘
```

## Troubleshooting

### Issue: "Angel One authentication failed"

**Possible causes:**
1. ❌ Invalid API credentials
2. ❌ TOTP secret is incorrect
3. ❌ Network connectivity issue
4. ❌ Angel One API is down

**Solution:**
```bash
# Test credentials manually
python angel_one_login.py

# Check if smartconnect is installed
pip list | grep smartconnect-open

# Verify TOTP generation
python -c "import pyotp; print(pyotp.TOTP('YOUR_TOTP_SECRET').now())"
```

### Issue: "Connection refused on port 8000"

```bash
# Check if backend is running
curl http://localhost:8000/status

# Start backend again
python main.py
```

### Issue: "LTP is always 0"

This means Angel One is connected but not returning price data:
1. Verify trading account is active during market hours
2. Check API key has LTP data permission
3. Verify NIFTY token is correct: `26000`

### Issue: Backend falls back to Yahoo Finance

This is normal if:
- Angel One credentials are not configured
- Angel One API is temporarily unavailable
- Market hours have closed

The system automatically falls back to Yahoo Finance for continuous operation.

## Production Deployment

### Checklist

- [ ] Test locally with real Angel One credentials
- [ ] Verify `/nifty` returns live data during market hours
- [ ] Configure secure environment variables (use secrets manager)
- [ ] Set up token refresh mechanism if live trading
- [ ] Monitor API rate limits
- [ ] Implement error logging and alerts
- [ ] Set up health check endpoint for uptime monitoring

### Environment Variables (Secure Storage)

```bash
# Use environment variable secrets, not hardcoded values
export ANGEL_ONE_API_KEY="your_api_key"
export ANGEL_ONE_CLIENT_CODE="your_client_code"
export ANGEL_ONE_PASSWORD="your_password"
export ANGEL_ONE_TOTP_SECRET="your_totp_secret"

# Start backend with environment variables
ANGEL_ONE_ENABLED=true python main.py
```

## API Limits & Best Practices

### Rate Limits (Angel One)
- LTP updates: Every 1 second
- Candle data: Every 5 minutes (market resolution)
- Max parallel connections: 10

### Optimization Tips

1. **Cache LTP data** - Don't refresh more than once per second
2. **Batch candle requests** - Fetch 100 candles at once, not individually
3. **Implement retry logic** - Automatic fallback improves reliability
4. **Monitor API usage** - Check daily API call count in Angel One dashboard

## References

- **Angel One API Docs**: https://www.angelone.in/smartapi/
- **SmartConnect Python**: https://github.com/angelbroking-github/smartapi-python
- **TOTP 2FA Library**: https://github.com/pyauth/pyotp
- **NIFTY Token**: 26000 (NSE Exchange)

## Support

For issues with Angel One SmartAPI:
1. Check [Angel One Support](https://support.angelone.in)
2. Contact Angel One broker support
3. Check SmartAPI Python repository for library issues

For backend integration issues:
1. Check logs: `python main.py` with `LOG_LEVEL=DEBUG`
2. Verify credentials in `.env`
3. Test `/nifty` endpoint directly
