"""Zero-dependency HTTP adapters for Gemini, OpenAI-compatible (Groq/OpenRouter/OpenAI), Ollama, and Mock."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Dict, Optional


class BaseProvider:
    name: str = "base"

    def complete(self, prompt: str, system: str = "", mock_response: Optional[str] = None) -> str:
        raise NotImplementedError


class MockProvider(BaseProvider):
    """Deterministic offline provider for CI and dry-runs without API keys."""

    name = "mock"

    def complete(self, prompt: str, system: str = "", mock_response: Optional[str] = None) -> str:
        if mock_response is not None:
            return mock_response
        return json.dumps({"status": "ok", "echo": prompt[:80]}, ensure_ascii=False)


class GeminiProvider(BaseProvider):
    def __init__(self, model: str = "gemini-2.5-flash", api_key: Optional[str] = None) -> None:
        self.model = model
        self.api_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        self.name = f"gemini:{model}"

    def complete(self, prompt: str, system: str = "", mock_response: Optional[str] = None) -> str:
        if not self.api_key:
            raise RuntimeError("Missing GEMINI_API_KEY environment variable or --api-key")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{urllib.parse.quote(self.model)}:generateContent?key={urllib.parse.quote(self.api_key)}"
        )
        payload: Dict[str, object] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        if system:
            payload["system_instruction"] = {"parts": [{"text": system}]}

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


class OpenAiCompatProvider(BaseProvider):
    """Works with OpenAI, Groq, OpenRouter, DeepSeek, or any /chat/completions endpoint."""

    def __init__(
        self,
        model: str = "llama-3.3-70b-versatile",
        base_url: str = "https://api.groq.com/openai/v1/chat/completions",
        api_key: Optional[str] = None,
    ) -> None:
        self.model = model
        self.base_url = base_url
        self.api_key = (
            api_key
            or os.environ.get("OPENAI_API_KEY")
            or os.environ.get("GROQ_API_KEY")
            or os.environ.get("OPENROUTER_API_KEY")
            or ""
        ).strip()
        self.name = f"openai-compat:{model}"

    def complete(self, prompt: str, system: str = "", mock_response: Optional[str] = None) -> str:
        if not self.api_key:
            raise RuntimeError("Missing API key (OPENAI_API_KEY / GROQ_API_KEY / OPENROUTER_API_KEY / --api-key)")
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        req = urllib.request.Request(
            self.base_url,
            data=json.dumps({"model": self.model, "messages": messages, "temperature": 0.2}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()


class OllamaProvider(BaseProvider):
    def __init__(self, model: str = "llama3.2", host: str = "http://localhost:11434") -> None:
        self.model = model
        self.host = host.rstrip("/")
        self.name = f"ollama:{model}"

    def complete(self, prompt: str, system: str = "", mock_response: Optional[str] = None) -> str:
        payload = {"model": self.model, "prompt": prompt, "system": system, "stream": False}
        req = urllib.request.Request(
            f"{self.host}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return str(data.get("response", "")).strip()
