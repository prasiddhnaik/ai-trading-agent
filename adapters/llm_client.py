"""
OpenRouter client wrapper.

Uses OpenRouter's /chat/completions endpoint with OpenAI-compatible schema.
All configuration is pulled from environment via config.settings (no literals).
"""

from typing import Any, Dict, List, Optional
import json
import requests

from config.settings import settings
from src.utils import logger


class LLMClient:
    """Simple OpenRouter chat client."""

    def __init__(self):
        if not settings.openrouter.is_configured:
            raise RuntimeError("OPENROUTER_API_KEY is required.")

        self.base_url = str(settings.openrouter.base_url).rstrip("/")
        self.model = settings.openrouter.model
        self.session = requests.Session()

    def chat(self, messages: List[Dict[str, str]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Send a chat completion request.

        Args:
            messages: List of messages [{'role': 'system'|'user'|'assistant', 'content': str}]
            tools: Optional OpenAI-style tool definitions

        Returns:
            Response JSON dict
        """
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.openrouter.api_key}",
            "Content-Type": "application/json",
        }
        if settings.openrouter.http_referer:
            headers["HTTP-Referer"] = settings.openrouter.http_referer
        if settings.openrouter.x_title:
            headers["X-Title"] = settings.openrouter.x_title

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools

        logger.debug(f"LLM request payload: {json.dumps(payload)[:500]}...")

        resp = self.session.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code != 200:
            logger.error(f"OpenRouter error {resp.status_code}: {resp.text}")
            raise RuntimeError(f"OpenRouter request failed: {resp.text}")

        data = resp.json()
        logger.debug(f"LLM response: {json.dumps(data)[:500]}...")
        return data


llm_client = LLMClient()

