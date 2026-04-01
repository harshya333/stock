#!/bin/bash
# Startup script for the trading signal service
cd "$(dirname "$0")"
exec python3 -u -c "
import uvicorn
from main import app
uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info')
"
