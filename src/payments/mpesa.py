import os
import base64
import requests
from datetime import datetime
import logging

log = logging.getLogger("alphasignal.mpesa")


class MpesaClient:
    SANDBOX_URL = "https://sandbox.safaricom.co.ke"
    PRODUCTION_URL = "https://api.safaricom.co.ke"

    def __init__(self, sandbox: bool = True):
        self.consumer_key = os.getenv("MPESA_CONSUMER_KEY", "")
        self.consumer_secret = os.getenv("MPESA_CONSUMER_SECRET", "")
        self.shortcode = os.getenv("MPESA_SHORTCODE", "")
        self.passkey = os.getenv("MPESA_PASSKEY", "")
        self.callback_url = os.getenv("MPESA_CALLBACK_URL", "")
        self.base_url = self.SANDBOX_URL if sandbox else self.PRODUCTION_URL
        self._token = None

    @property
    def is_configured(self) -> bool:
        return all([self.consumer_key, self.consumer_secret, self.shortcode])

    def _get_token(self) -> str:
        if self._token:
            return self._token

        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        creds = base64.b64encode(
            f"{self.consumer_key}:{self.consumer_secret}".encode()
        ).decode()

        resp = requests.get(url, headers={"Authorization": f"Basic {creds}"}, timeout=10)
        resp.raise_for_status()
        self._token = resp.json()["access_token"]
        return self._token

    def _generate_password(self) -> tuple[str, str]:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        raw = f"{self.shortcode}{self.passkey}{timestamp}"
        password = base64.b64encode(raw.encode()).decode()
        return password, timestamp

    def stk_push(self, phone: str, amount: int, reference: str, description: str = "AlphaSignal DSE Subscription") -> dict:
        if not self.is_configured:
            return {"error": "M-Pesa not configured"}

        token = self._get_token()
        password, timestamp = self._generate_password()

        if phone.startswith("0"):
            phone = "255" + phone[1:]
        elif phone.startswith("+"):
            phone = phone[1:]

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": self.shortcode,
            "PhoneNumber": phone,
            "CallBackURL": self.callback_url,
            "AccountReference": reference,
            "TransactionDesc": description,
        }

        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
        resp = requests.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        resp.raise_for_status()
        result = resp.json()
        log.info(f"STK push initiated: {result.get('CheckoutRequestID')}")
        return result

    def query_status(self, checkout_request_id: str) -> dict:
        token = self._get_token()
        password, timestamp = self._generate_password()

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        }

        url = f"{self.base_url}/mpesa/stkpushquery/v1/query"
        resp = requests.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()


SUBSCRIPTION_PLANS = {
    "basic_monthly": {
        "name": "Basic Monthly",
        "amount_tzs": 15000,
        "tier": "basic",
        "duration_days": 30,
    },
    "pro_monthly": {
        "name": "Pro Monthly",
        "amount_tzs": 50000,
        "tier": "pro",
        "duration_days": 30,
    },
    "pro_quarterly": {
        "name": "Pro Quarterly",
        "amount_tzs": 120000,
        "tier": "pro",
        "duration_days": 90,
    },
    "enterprise_monthly": {
        "name": "Enterprise Monthly",
        "amount_tzs": 200000,
        "tier": "enterprise",
        "duration_days": 30,
    },
}
