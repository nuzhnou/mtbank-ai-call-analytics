import json
from typing import Any

import httpx
from pydantic import BaseModel

from mtbank_ai.logging import get_logger
from mtbank_ai.settings import Settings


class LLMError(RuntimeError):
    """Raised when the configured LLM cannot return a valid response."""


class OpenAICompatibleClient:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.settings = settings
        self.client = client
        self.log = get_logger().bind(component="llm")

    async def complete_json(
        self,
        *,
        agent: str,
        system: str,
        user: str,
        schema: type[BaseModel],
    ) -> BaseModel:
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(
            timeout=self.settings.llm_timeout_seconds
        )
        payload = {
            "model": self.settings.llm_model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        system
                        + "\nReturn only valid JSON matching this JSON Schema:\n"
                        + json.dumps(schema.model_json_schema(), ensure_ascii=False)
                    ),
                },
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        try:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
            content = data["choices"][0]["message"]["content"]
            result = schema.model_validate_json(content)
            self.log.info("llm_completed", agent=agent)
            return result
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            self.log.warning(
                "llm_failed",
                agent=agent,
                error_type=type(exc).__name__,
            )
            raise LLMError(f"{agent} LLM request failed") from exc
        finally:
            if owns_client:
                await client.aclose()

