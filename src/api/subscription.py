import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta

from src.payments.mpesa import MpesaClient, SUBSCRIPTION_PLANS
from src.api.auth import generate_api_key, Tier

router = APIRouter(prefix="/subscribe", tags=["subscription"])

mpesa = MpesaClient()


class SubscribeRequest(BaseModel):
    phone: str
    plan: str
    user_id: str


class SubscribeResponse(BaseModel):
    checkout_request_id: str
    plan: str
    amount: int
    message: str


class PaymentCallback(BaseModel):
    Body: dict


@router.get("/plans")
def list_plans():
    return [
        {
            "id": plan_id,
            "name": plan["name"],
            "amount_tzs": plan["amount_tzs"],
            "tier": plan["tier"],
            "duration_days": plan["duration_days"],
            "features": _get_tier_features(plan["tier"]),
        }
        for plan_id, plan in SUBSCRIPTION_PLANS.items()
    ]


@router.post("/initiate", response_model=SubscribeResponse)
def initiate_subscription(req: SubscribeRequest):
    if req.plan not in SUBSCRIPTION_PLANS:
        raise HTTPException(400, f"Invalid plan: {req.plan}")

    plan = SUBSCRIPTION_PLANS[req.plan]

    if not mpesa.is_configured:
        api_key = generate_api_key(req.user_id, Tier(plan["tier"]))
        return SubscribeResponse(
            checkout_request_id="demo-mode",
            plan=req.plan,
            amount=plan["amount_tzs"],
            message=f"Demo mode: API key generated. Key: {api_key}",
        )

    result = mpesa.stk_push(
        phone=req.phone,
        amount=plan["amount_tzs"],
        reference=f"AS-{req.user_id[:8]}",
        description=f"AlphaSignal {plan['name']}",
    )

    if "error" in result:
        raise HTTPException(500, result["error"])

    return SubscribeResponse(
        checkout_request_id=result.get("CheckoutRequestID", ""),
        plan=req.plan,
        amount=plan["amount_tzs"],
        message="Check your phone to complete M-Pesa payment",
    )


@router.post("/callback")
def mpesa_callback(callback: PaymentCallback):
    stk_callback = callback.Body.get("stkCallback", {})
    result_code = stk_callback.get("ResultCode")
    checkout_id = stk_callback.get("CheckoutRequestID")

    if result_code == 0:
        metadata = stk_callback.get("CallbackMetadata", {}).get("Item", [])
        amount = next((i["Value"] for i in metadata if i["Name"] == "Amount"), 0)
        phone = next((i["Value"] for i in metadata if i["Name"] == "PhoneNumber"), "")

        plan = _match_plan_by_amount(amount)
        if plan:
            api_key = generate_api_key(str(phone), Tier(plan["tier"]))

        return {"status": "success", "checkout_id": checkout_id}

    return {"status": "failed", "result_code": result_code}


def _match_plan_by_amount(amount: int) -> dict | None:
    for plan in SUBSCRIPTION_PLANS.values():
        if plan["amount_tzs"] == amount:
            return plan
    return None


def _get_tier_features(tier: str) -> list[str]:
    features = {
        "basic": [
            "Daily BUY/SELL signals",
            "Market summary",
            "100 API calls/hour",
            "5-minute delay",
        ],
        "pro": [
            "Real-time signals",
            "ML predictions",
            "Portfolio optimization",
            "Telegram/WhatsApp alerts",
            "1,000 API calls/hour",
            "Full history access",
        ],
        "enterprise": [
            "Everything in Pro",
            "Custom models",
            "Priority support",
            "10,000 API calls/hour",
            "White-label dashboard",
            "Dedicated account manager",
        ],
    }
    return features.get(tier, [])
