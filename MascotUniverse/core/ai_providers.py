"""Local-first and OpenAI-compatible remote companion providers.

No API key is embedded in source. Remote credentials are read from the host
secret store/environment and must never be persisted in conversation memory.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping, Protocol
import json
import os
import urllib.error
import urllib.request


class ProviderError(RuntimeError):
    pass


class ChatProvider(Protocol):
    name: str
    def complete(self, messages: list[dict[str, str]], *, system: str = "") -> str: ...


@dataclass
class OllamaProvider:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "llama3.2"
    timeout: float = 45.0
    name: str = "ollama-local"

    def complete(self, messages: list[dict[str, str]], *, system: str = "") -> str:
        payload_messages = ([{"role": "system", "content": system}] if system else []) + messages
        return _post_json(
            self.base_url.rstrip("/") + "/api/chat",
            {"model": self.model, "messages": payload_messages, "stream": False},
            timeout=self.timeout,
        ).get("message", {}).get("content", "")


@dataclass
class OpenAICompatibleProvider:
    base_url: str
    model: str
    api_key_env: str = "KIDTERM_AI_API_KEY"
    timeout: float = 45.0
    name: str = "remote-openai-compatible"

    def complete(self, messages: list[dict[str, str]], *, system: str = "") -> str:
        key = os.environ.get(self.api_key_env)
        if not key:
            raise ProviderError(f"Remote provider credential is not configured ({self.api_key_env}).")
        payload_messages = ([{"role": "system", "content": system}] if system else []) + messages
        result = _post_json(
            self.base_url.rstrip("/") + "/chat/completions",
            {"model": self.model, "messages": payload_messages, "stream": False},
            timeout=self.timeout,
            headers={"Authorization": "Bearer " + key},
        )
        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Remote provider returned an unexpected response.") from exc


@dataclass
class LocalFirstProvider:
    local: ChatProvider
    remote: ChatProvider | None = None
    allow_remote_fallback: bool = False
    name: str = "local-first"

    def complete(self, messages: list[dict[str, str]], *, system: str = "") -> str:
        try:
            response = self.local.complete(messages, system=system)
            if response:
                return response
        except Exception:
            if not (self.allow_remote_fallback and self.remote):
                raise
        if self.allow_remote_fallback and self.remote:
            return self.remote.complete(messages, system=system)
        raise ProviderError("Local AI is unavailable; remote fallback is disabled.")


def _post_json(url: str, payload: Mapping[str, Any], *, timeout: float,
               headers: Mapping[str, str] | None = None) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json", **dict(headers or {})},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            parsed = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ProviderError(f"AI provider request failed: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ProviderError("AI provider returned invalid JSON.")
    return parsed
