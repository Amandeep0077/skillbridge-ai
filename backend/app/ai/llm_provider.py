from abc import ABC, abstractmethod
import json
import logging
import re
from typing import Any, Dict, Optional

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class BaseLLMProvider(ABC):
    """Abstract LLM interface enabling provider swapping without changing business logic."""

    provider_name: str = "base"

    @abstractmethod
    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate free-form text from a prompt."""

    @abstractmethod
    def generate_json(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Generate structured JSON output; returns None if parsing fails."""

    @abstractmethod
    def is_available(self) -> bool:
        """Check whether the provider is ready to serve requests."""


class OllamaLLMProvider(BaseLLMProvider):
    """Open-source local LLM provider backed by Ollama."""

    provider_name: str = "ollama"

    def __init__(self, base_url: str, model: str, timeout: float = 25.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def is_available(self) -> bool:
        try:
            with httpx.Client(timeout=2.5) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                if resp.status_code != 200:
                    return False
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                if not models:
                    return False
                # Match exact name or model family prefix
                base_family = self.model.split(":")[0]
                return any(self.model == m or m.startswith(base_family) for m in models)
        except Exception:
            return False

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.3},
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip()

    def generate_json(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        messages = []
        sys_msg = (system_prompt or "") + "\nRespond strictly with valid JSON only."
        messages.append({"role": "system", "content": sys_msg.strip()})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                content = resp.json().get("message", {}).get("content", "")
                return _extract_json_dict(content)
        except Exception as exc:
            logger.warning("Ollama generate_json failed: %s", exc)
            return None


class RuleBasedFallbackProvider(BaseLLMProvider):
    """
    Deterministic fallback provider used when Ollama is offline or no model is pulled.
    Ensures the platform runs reliably without paid APIs.
    """

    provider_name: str = "deterministic_fallback"

    def is_available(self) -> bool:
        return True

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        return (
            "Generated using SkillBridge deterministic career intelligence engine "
            "(connect local Ollama with Llama/Qwen for generative enrichment)."
        )

    def generate_json(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        return None


def _extract_json_dict(raw: str) -> Optional[Dict[str, Any]]:
    raw = raw.strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None
    return None


def get_llm_provider() -> BaseLLMProvider:
    """Factory returning configured open-source LLM provider with graceful fallback."""
    settings = get_settings()
    mode = settings.LLM_PROVIDER.lower()
    if mode == "fallback":
        return RuleBasedFallbackProvider()

    ollama = OllamaLLMProvider(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.OLLAMA_MODEL,
        timeout=settings.OLLAMA_TIMEOUT_SECONDS,
    )
    if mode == "ollama":
        return ollama
    # auto mode
    if ollama.is_available():
        return ollama
    return RuleBasedFallbackProvider()
