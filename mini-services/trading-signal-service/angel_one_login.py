"""
Angel One SmartAPI Login with TOTP Authentication
Generates session tokens for API access
"""

import pyotp
from SmartApi import SmartConnect
import json
from datetime import datetime

# ============================================================================
# CONFIGURATION - Update with your credentials
# ============================================================================

API_KEY = ""  # Get from Angel One dashboard
CLIENT_CODE = ""  # Your trading account code
PASSWORD = ""  # Your trading account password
TOTP_SECRET = ""  # Get from Angel One 2FA setup
API_BASE_URL = "https://apiconnect.angelone.in"

# ============================================================================
# LOGIN FUNCTION
# ============================================================================

def login_angel_one():
    """
    Login to Angel One SmartAPI using SmartConnect with TOTP authentication
    Returns: access_token, refresh_token, feed_token
    """
    
    print("=" * 70)
    print("Angel One SmartAPI Login with TOTP")
    print("=" * 70)
    
    try:
        # Initialize SmartConnect object
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Initializing SmartConnect...")
        smart_api = SmartConnect(api_key=API_KEY)
        
        # Generate TOTP (Time-based One-Time Password)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating TOTP...")
        totp = pyotp.TOTP(TOTP_SECRET)
        otp = totp.now()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] TOTP Generated: {otp}")
        
        # Generate session
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating session...")
        session_data = smart_api.generateSession(
            CLIENT_CODE,
            PASSWORD,
          
        )
        
        # Check if session generation was successful
        if session_data:
            status = session_data.get("status", False)
            if status:
                print(f"\n{'=' * 70}")
                print("✓ LOGIN SUCCESSFUL")
                print(f"{'=' * 70}\n")
                
                # Extract tokens
                data = session_data.get("data", {})
                access_token = data.get("jwtToken")
                refresh_token = data.get("refreshToken")
                feed_token = data.get("feedToken")
                
                # Print tokens
                print(f"Access Token (JWT):   {access_token}")
                print(f"Refresh Token:        {refresh_token}")
                print(f"Feed Token:           {feed_token}")
                print(f"\nClient Code:          {data.get('clientcode', 'N/A')}")
                print(f"eMail:                {data.get('email', 'N/A')}")
                print(f"Mobile:               {data.get('mobile', 'N/A')}")
                
                # Save tokens to a secure file (optional)
                save_tokens(access_token, refresh_token, feed_token)
                
                return {
                    "smart_api": smart_api,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "feed_token": feed_token,
                    "status": True
                }
            else:
                error_msg = session_data.get("message", "Unknown error")
                print(f"\n✗ LOGIN FAILED: {error_msg}")
                return {"status": False, "error": error_msg}
        else:
            print("\n✗ LOGIN FAILED: No response from SmartAPI")
            return {"status": False, "error": "No response from SmartAPI"}
    
    except Exception as e:
        print(f"\n✗ Exception occurred: {str(e)}")
        print(f"Error type: {type(e).__name__}")
        return {"status": False, "error": str(e)}


def save_tokens(access_token, refresh_token, feed_token):
    """
    Save tokens to a JSON file for later use (optional)
    """
    try:
        tokens = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "feed_token": feed_token,
            "generated_at": datetime.now().isoformat()
        }
        
        with open("angel_one_tokens.json", "w") as f:
            json.dump(tokens, f, indent=2)
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Tokens saved to: angel_one_tokens.json")
    except Exception as e:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Could not save tokens: {str(e)}")


# ============================================================================
# FETCH NIFTY LTP FUNCTION
# ============================================================================

def fetch_nifty_ltp(smart_api):
    """
    Fetch live NIFTY LTP (Last Traded Price) using SmartConnect ltpData()
    
    Args:
        smart_api: SmartConnect object after successful login
    
    Returns:
        LTP value or None if error occurs
    """
    try:
        print("\n" + "=" * 70)
        print("Fetching Live NIFTY LTP")
        print("=" * 70)
        
        # NIFTY parameters
        exchange = "NSE"
        tradingsymbol = "NIFTY"
        symboltoken = "26000"
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Requesting LTP for {tradingsymbol} ({exchange})")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Symbol Token: {symboltoken}")
        
        # Fetch LTP using ltpData()
        ltp_response = smart_api.ltpData(
            exchange=exchange,
            tradingsymbol=tradingsymbol,
            symboltoken=symboltoken
        )
        
        # Check response
        if ltp_response:
            status = ltp_response.get("status", False)
            if status:
                ltp_data = ltp_response.get("data", {})
                ltp_value = ltp_data.get("ltp")
                
                print(f"\n{'=' * 70}")
                print("✓ LTP FETCHED SUCCESSFULLY")
                print(f"{'=' * 70}\n")
                
                print(f"Symbol:        {ltp_data.get('tradingsymbol', 'N/A')}")
                print(f"LTP:           {ltp_value}")
                print(f"Close:         {ltp_data.get('close', 'N/A')}")
                print(f"High:          {ltp_data.get('high', 'N/A')}")
                print(f"Low:           {ltp_data.get('low', 'N/A')}")
                print(f"Volume:        {ltp_data.get('volume', 'N/A')}")
                print(f"Bid:           {ltp_data.get('bid', 'N/A')}")
                print(f"Ask:           {ltp_data.get('ask', 'N/A')}")
                
                return ltp_value
            else:
                error_msg = ltp_response.get("message", "Unknown error")
                print(f"\n✗ LTP FETCH FAILED: {error_msg}")
                return None
        else:
            print("\n✗ LTP FETCH FAILED: No response from SmartAPI")
            return None
    
    except Exception as e:
        print(f"\n✗ Exception occurred: {str(e)}")
        print(f"Error type: {type(e).__name__}")
        return None



# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Validate credentials are set
    if API_KEY == "" :
        print("\n⚠️  ERROR: Please update the credentials in this script:")
        print("   -  (API_KEY)")
        print("   -  (CLIENT_CODE)")
        print("   -  (PASSWORD)")
       
        exit(1)
    
    # Login and get tokens and smart_api object
    result = login_angel_one()
    
    if result["status"]:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Ready to fetch live data!")
        
        # Get the SmartConnect object
        smart_api = result.get("smart_api")
        
        # Fetch NIFTY LTP
        ltp = fetch_nifty_ltp(smart_api)
        
        if ltp:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] NIFTY LTP: {ltp}")
        else:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Failed to fetch NIFTY LTP")
    else:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Login failed. Check credentials and try again.")
        exit(1)
