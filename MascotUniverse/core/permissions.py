"""Capability-based approvals for mascot tool requests."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Any
import secrets
import time


@dataclass(frozen=True)
class Approval:
    token: str
    capability: str
    expires_at: float


class PermissionManager:
    """Default-deny capability gate. Approval tokens are short-lived and single-use."""
    def __init__(self, *, approval_ttl_seconds: int = 120):
        self.ttl = max(10, approval_ttl_seconds)
        self._approvals: dict[str, Approval] = {}
        self._grants: set[str] = set()

    def grant(self, capability: str):
        self._grants.add(capability)

    def revoke(self, capability: str):
        self._grants.discard(capability)
        for token, item in list(self._approvals.items()):
            if item.capability == capability:
                self._approvals.pop(token, None)

    def is_granted(self, capability: str) -> bool:
        return capability in self._grants

    def request_approval(self, capability: str) -> Approval:
        token = secrets.token_urlsafe(24)
        approval = Approval(token, capability, time.time() + self.ttl)
        self._approvals[token] = approval
        return approval

    def consume_approval(self, token: str, capability: str) -> bool:
        approval = self._approvals.pop(token, None)
        return bool(approval and approval.capability == capability and approval.expires_at >= time.time())

    def authorize(self, capability: str, *, approval_token: str | None = None):
        if capability in self._grants:
            return
        if approval_token and self.consume_approval(approval_token, capability):
            return
        raise PermissionError(f"Capability '{capability}' is not authorized.")


class IntegrationRegistry:
    """Only explicitly registered host callbacks can be invoked; no shell fallback."""
    def __init__(self, permissions: PermissionManager):
        self.permissions = permissions
        self._handlers: dict[str, tuple[str, Callable[..., Any]]] = {}

    def register(self, tool_name: str, capability: str, handler: Callable[..., Any]):
        if not tool_name or not callable(handler):
            raise ValueError("A named callable handler is required.")
        self._handlers[tool_name] = (capability, handler)

    def invoke(self, tool_name: str, payload: dict[str, Any], *,
               approval_token: str | None = None) -> dict[str, Any]:
        entry = self._handlers.get(tool_name)
        if not entry:
            return {"status": "unavailable", "verified": False, "message": f"Integration '{tool_name}' is not connected."}
        capability, handler = entry
        try:
            self.permissions.authorize(capability, approval_token=approval_token)
            result = handler(payload)
            if not isinstance(result, dict) or "status" not in result:
                return {"status": "error", "verified": False, "message": "Integration returned an invalid result."}
            # A handler must explicitly attest verification; never infer it.
            return {"verified": False, **result}
        except PermissionError as exc:
            return {"status": "permission_required", "verified": False, "message": str(exc)}
        except Exception as exc:
            return {"status": "error", "verified": False, "message": str(exc)}
