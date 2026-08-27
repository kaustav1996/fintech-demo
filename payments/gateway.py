"""Mock acquiring-gateway client.

Stands in for the external processor. Deterministic for demo purposes:
amounts ending in 13 are declined (so failure paths can be exercised).
"""
from __future__ import annotations

import uuid

from .errors import GatewayDeclinedError


class MockGateway:
    def authorize(self, amount_cents: int, currency: str, method: str) -> str:
        if amount_cents % 100 == 13:
            raise GatewayDeclinedError(f"issuer declined {amount_cents}c {currency}")
        return f"auth_{uuid.uuid4().hex[:12]}"

    def capture(self, auth_ref: str) -> str:
        return f"cap_{uuid.uuid4().hex[:12]}"

    def refund(self, capture_ref: str, amount_cents: int) -> str:
        return f"gwre_{uuid.uuid4().hex[:12]}"
