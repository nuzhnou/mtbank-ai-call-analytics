"""
title: MTBank Call Analytics
author: Pavel Nuzhnou
date: 2026-07-24
version: 0.1.0
license: MIT
description: Transcribe Russian calls and run four banking quality agents.
requirements: httpx>=0.27,<1,pydantic>=2.9,<3
"""

import json
import os
import re
from typing import Generator, Iterator, List, Union

import httpx
from pydantic import BaseModel, Field


class Pipeline:
    class Valves(BaseModel):
        API_BASE_URL: str = Field(
            default=os.getenv("ANALYSIS_API_URL", "http://api:8000")
        )
        REQUEST_TIMEOUT_SECONDS: int = 180

    def __init__(self):
        self.type = "manifold"
        self.name = "MTBank: "
        self.pipelines = [
            {
                "id": "call-analytics",
                "name": "Анализ звонка",
            }
        ]
        self.valves = self.Valves()

    async def on_startup(self):
        return None

    async def on_shutdown(self):
        return None

    @staticmethod
    def _extract_url(user_message: str, body: dict) -> str | None:
        candidates: list[str] = []
        candidates.extend(re.findall(r"https://[^\s<>\"]+", user_message or ""))
        for item in body.get("files", []) or []:
            if isinstance(item, dict):
                value = item.get("url") or item.get("file", {}).get("url")
                if isinstance(value, str):
                    candidates.append(value)
        return candidates[0].rstrip(".,)") if candidates else None

    @staticmethod
    def _markdown(result: dict) -> str:
        classification = result["classification"]
        quality = result["quality_score"]
        compliance = result["compliance"]
        transcript = "\n".join(
            f"- `{row['start']:.1f}–{row['end']:.1f}` **{row['speaker']}**: {row['text']}"
            for row in result["transcript"]
        )
        issues = (
            "\n".join(
                f"- **{item['severity']}** — {item['rule']} ({item['quote']})"
                for item in compliance["issues"]
            )
            or "- Нарушений по базовому чеклисту не найдено."
        )
        actions = (
            "\n".join(f"- {item}" for item in result["action_items"])
            or "- Нет явно согласованных действий."
        )
        return f"""# Анализ звонка

**Тема:** {classification['topic']} · **Приоритет:** {classification['priority']}  
**Качество:** {quality['total']}/100 · **Compliance:** {'пройден' if compliance['passed'] else 'требует внимания'}

## Резюме
{result['summary']}

## Следующие действия
{actions}

## Compliance
{issues}

## Транскрипт
{transcript}

_Диаризация: {result['diarization']['method']}; confidence {result['diarization']['confidence']:.0%}._
"""

    async def pipe(
        self,
        user_message: str,
        model_id: str,
        messages: List[dict],
        body: dict,
    ) -> Union[str, Generator, Iterator]:
        del model_id, messages
        audio_url = self._extract_url(user_message, body)
        if not audio_url:
            return (
                "Прикрепите аудиофайл с доступным HTTPS URL или вставьте "
                "прямую HTTPS-ссылку на WAV, MP3, OGG, M4A или FLAC."
            )
        endpoint = self.valves.API_BASE_URL.rstrip("/") + "/analyze"
        try:
            async with httpx.AsyncClient(
                timeout=self.valves.REQUEST_TIMEOUT_SECONDS
            ) as client:
                response = await client.post(endpoint, data={"url": audio_url})
                response.raise_for_status()
                return self._markdown(response.json())
        except httpx.HTTPStatusError as exc:
            try:
                detail = exc.response.json().get("detail", "analysis failed")
            except (ValueError, AttributeError):
                detail = "analysis failed"
            return f"Не удалось обработать запись: {detail}"
        except httpx.HTTPError:
            return "Сервис анализа временно недоступен. Повторите запрос позже."


if __name__ == "__main__":
    sample = {
        "classification": {"topic": "кредиты", "priority": "low"},
        "quality_score": {"total": 100},
        "compliance": {"passed": True, "issues": []},
        "summary": "Клиент уточнил условия кредита.",
        "action_items": ["Отправить инструкцию."],
        "transcript": [
            {
                "speaker": "Оператор",
                "start": 0.0,
                "end": 2.0,
                "text": "Добрый день.",
            }
        ],
        "diarization": {"method": "turn-taking-heuristic", "confidence": 0.55},
    }
    print(json.dumps(sample, ensure_ascii=False))

