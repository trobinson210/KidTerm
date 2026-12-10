"""Named integration contracts for KidTerm, MathMind, TriGear, and GitHub.

Concrete handlers are injected by the host app after its own capability and
account setup. This avoids pretending that a connection exists when it does not.
"""
from __future__ import annotations
from typing import Any, Callable
from permissions import IntegrationRegistry, PermissionManager


INTEGRATION_CAPABILITIES = {
    "kidterm.terminal.read": "terminal.read",
    "kidterm.terminal.execute": "terminal.execute",
    "kidterm.computer.build": "computer.build",
    "mathmind.compute": "mathmind.compute",
    "mathmind.geometry": "mathmind.geometry",
    "trigear.geometry": "trigear.geometry",
    "github.repository.read": "github.repository.read",
    "github.repository.write": "github.repository.write",
}


def create_integration_registry(permissions: PermissionManager) -> IntegrationRegistry:
    return IntegrationRegistry(permissions)


def register_host_adapter(registry: IntegrationRegistry, tool_name: str,
                          handler: Callable[[dict[str, Any]], dict[str, Any]]):
    capability = INTEGRATION_CAPABILITIES.get(tool_name)
    if capability is None:
        raise ValueError(f"Unknown KidTerm integration contract: {tool_name}")
    registry.register(tool_name, capability, handler)


def default_connection_status() -> dict[str, str]:
    return {name: "not_connected" for name in INTEGRATION_CAPABILITIES}
