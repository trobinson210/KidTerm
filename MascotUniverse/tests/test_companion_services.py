import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from ai_providers import LocalFirstProvider, ProviderError, OpenAICompatibleProvider
from memory_store import MascotMemoryStore, MemoryConsentRequired
from permissions import PermissionManager, IntegrationRegistry
from integrations import create_integration_registry, register_host_adapter, default_connection_status


class FakeProvider:
    def __init__(self, value=None, fail=False):
        self.value, self.fail = value, fail
    def complete(self, messages, *, system=""):
        if self.fail:
            raise ProviderError("offline")
        return self.value


class CompanionServicesTests(unittest.TestCase):
    def test_local_first_never_falls_back_without_opt_in(self):
        provider = LocalFirstProvider(FakeProvider(fail=True), FakeProvider("remote"), False)
        with self.assertRaises(ProviderError):
            provider.complete([{"role":"user","content":"hello"}])

    def test_local_first_fallback_when_enabled(self):
        provider = LocalFirstProvider(FakeProvider(fail=True), FakeProvider("remote"), True)
        self.assertEqual(provider.complete([{"role":"user","content":"hello"}]), "remote")

    def test_remote_provider_requires_environment_secret(self):
        p = OpenAICompatibleProvider("https://example.invalid/v1", "model")
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ProviderError):
                p.complete([{"role":"user","content":"hello"}])

    def test_memory_requires_consent_and_expires(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MascotMemoryStore(Path(tmp)/"memory.sqlite")
            with self.assertRaises(MemoryConsentRequired):
                store.remember("KT","preference","likes concise explanations")
            store.set_consent(True)
            mid = store.remember("KT","preference","likes concise explanations")
            self.assertEqual(len(store.list_memories("KT")), 1)
            self.assertTrue(store.delete(mid))
            store.set_consent(False)
            self.assertEqual(store.list_memories(), [])

    def test_memory_rejects_unapproved_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MascotMemoryStore(Path(tmp)/"memory.sqlite", consent_enabled=True)
            with self.assertRaises(ValueError):
                store.remember("KT","credential","API token")

    def test_integration_requires_explicit_approval(self):
        permissions = PermissionManager()
        registry = IntegrationRegistry(permissions)
        registry.register("kidterm.terminal.execute","terminal.execute",
                          lambda payload: {"status":"success","verified":True})
        denied = registry.invoke("kidterm.terminal.execute", {"command":"safe-demo"})
        self.assertEqual(denied["status"], "permission_required")
        approval = permissions.request_approval("terminal.execute")
        accepted = registry.invoke("kidterm.terminal.execute", {"command":"safe-demo"},
                                   approval_token=approval.token)
        self.assertTrue(accepted["verified"])
        replay = registry.invoke("kidterm.terminal.execute", {"command":"safe-demo"},
                                 approval_token=approval.token)
        self.assertEqual(replay["status"], "permission_required")

    def test_unknown_integrations_report_not_connected(self):
        registry = create_integration_registry(PermissionManager())
        self.assertEqual(registry.invoke("mathmind.compute", {}).get("status"), "unavailable")
        self.assertTrue(all(v == "not_connected" for v in default_connection_status().values()))

    def test_registered_adapter_must_be_known(self):
        registry = create_integration_registry(PermissionManager())
        with self.assertRaises(ValueError):
            register_host_adapter(registry, "shell.exec", lambda p: {"status":"success"})


if __name__ == "__main__":
    unittest.main()
