from abc import ABC, abstractmethod
from time import perf_counter
from typing import Generic, TypeVar

from pydantic import BaseModel

from mtbank_ai.llm import LLMError, OpenAICompatibleClient
from mtbank_ai.logging import get_logger
from mtbank_ai.schemas import TranscriptSegment

ResultT = TypeVar("ResultT", bound=BaseModel)


class Agent(Generic[ResultT], ABC):
    name: str
    system_prompt: str
    result_schema: type[ResultT]

    def __init__(self, llm: OpenAICompatibleClient | None):
        self.llm = llm
        self.log = get_logger().bind(component="agent", agent=self.name)

    async def run(
        self, transcript: list[TranscriptSegment]
    ) -> tuple[ResultT, str]:
        started = perf_counter()
        self.log.info("agent_started", segment_count=len(transcript))
        mode = "fallback"
        try:
            if self.llm is not None:
                result = await self.llm.complete_json(
                    agent=self.name,
                    system=self.system_prompt,
                    user=self._format_transcript(transcript),
                    schema=self.result_schema,
                )
                mode = "llm"
            else:
                result = self.fallback(transcript)
        except LLMError:
            result = self.fallback(transcript)
        self.log.info(
            "agent_finished",
            mode=mode,
            latency_ms=round((perf_counter() - started) * 1000, 2),
        )
        return result, mode

    @staticmethod
    def _format_transcript(transcript: list[TranscriptSegment]) -> str:
        return "\n".join(
            f"[{item.start:.1f}-{item.end:.1f}] {item.speaker}: {item.text}"
            for item in transcript
        )

    @abstractmethod
    def fallback(self, transcript: list[TranscriptSegment]) -> ResultT:
        raise NotImplementedError

