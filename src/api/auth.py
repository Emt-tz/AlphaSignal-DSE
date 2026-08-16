from fastapi import Depends, HTTPException, Header
from enum import Enum
import hashlib
import time


class Tier(str, Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"


TIER_LIMITS = {
    Tier.FREE: {
        "requests_per_hour": 10,
        "endpoints": ["/", "/market/summary", "/stocks"],
        "delay_minutes": 30,
    },
    Tier.BASIC: {
        "requests_per_hour": 100,
        "endpoints": ["/", "/market/summary", "/stocks", "/signals", "/stocks/{symbol}/history"],
        "delay_minutes": 5,
    },
    Tier.PRO: {
        "requests_per_hour": 1000,
        "endpoints": "all",
        "delay_minutes": 0,
    },
    Tier.ENTERPRISE: {
        "requests_per_hour": 10000,
        "endpoints": "all",
        "delay_minutes": 0,
    },
}

# In production, replace with database-backed API key management
API_KEYS: dict[str, dict] = {}

_rate_tracker: dict[str, list[float]] = {}


def generate_api_key(user_id: str, tier: Tier = Tier.FREE) -> str:
    raw = f"{user_id}:{tier.value}:{time.time()}"
    key = f"as_{hashlib.sha256(raw.encode()).hexdigest()[:32]}"
    API_KEYS[key] = {"user_id": user_id, "tier": tier, "created_at": time.time()}
    return key


def validate_api_key(x_api_key: str = Header(None)) -> dict:
    if x_api_key is None:
        return {"tier": Tier.FREE, "user_id": "anonymous"}

    if x_api_key not in API_KEYS:
        raise HTTPException(401, "Invalid API key")

    info = API_KEYS[x_api_key]
    now = time.time()
    tracker_key = x_api_key

    if tracker_key not in _rate_tracker:
        _rate_tracker[tracker_key] = []

    _rate_tracker[tracker_key] = [t for t in _rate_tracker[tracker_key] if now - t < 3600]

    limit = TIER_LIMITS[info["tier"]]["requests_per_hour"]
    if len(_rate_tracker[tracker_key]) >= limit:
        raise HTTPException(429, f"Rate limit exceeded ({limit}/hour for {info['tier'].value} tier)")

    _rate_tracker[tracker_key].append(now)
    return info
