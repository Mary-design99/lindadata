import os
import base64
import uuid
from datetime import datetime
import requests


def trigger_stk_push(phone_number: str, amount: int = 1000) -> dict:
    consumer_key = os.getenv("MPESA_CONSUMER_KEY", "")
    consumer_secret = os.getenv("MPESA_CONSUMER_SECRET", "")
    shortcode = os.getenv("MPESA_SHORTCODE", "174379")
    passkey = os.getenv("MPESA_PASSKEY", "")
    callback_url = os.getenv("MPESA_CALLBACK_URL", "https://example.com")

    # Fallback simulation if Daraja Sandbox keys are not set yet
    if not consumer_key or not consumer_secret or not passkey:
        return {
            "ResponseCode": "0",
            "CheckoutRequestID": f"ws_CO_DEMO_{uuid.uuid4().hex[:10]}",
            "CustomerMessage": "Demo STK Push initiated (add Daraja keys in .env for live prompt)",
            "is_demo": True,
        }

    # 1. Get OAuth Token
    auth_url = "https://safaricom.co.ke"
    token_res = requests.get(auth_url, auth=(consumer_key, consumer_secret), timeout=10)
    access_token = token_res.json().get("access_token")

    # 2. Generate Password & Timestamp
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    raw_password = f"{shortcode}{passkey}{timestamp}"
    password = base64.b64encode(raw_password.encode()).decode()

    # 3. Send STK Push
    stk_url = "https://safaricom.co.ke"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": "LindaDataODPC",
        "TransactionDesc": "ODPC Compliance Plan",
    }
    res = requests.post(stk_url, json=payload, headers=headers, timeout=15)
    return res.json()
