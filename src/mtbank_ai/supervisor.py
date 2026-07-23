import asyncio

from mtbank_ai.agents import (
    ClassifierAgent,
    ComplianceAgent,
    QualityAgent,
    SummarizerAgent,
)
from mtbank_ai.llm import OpenAICompatibleClient
from mtbank_ai.schemas import TranscriptSegment


class Supervisor:
    """Fixed fan-out/fan-in orchestration for four independent agents."""

    def __init__(self, llm: OpenAICompatibleClient | None):
        self.classifier = ClassifierAgent(llm)
        self.quality = QualityAgent(llm)
        self.compliance = ComplianceAgent(llm)
        self.summarizer = SummarizerAgent(llm)

    async def analyze(self, transcript: list[TranscriptSegment]) -> dict:
        classifier, quality, compliance, summarizer = await asyncio.gather(
            self.classifier.run(transcript),
            self.quality.run(transcript),
            self.compliance.run(transcript),
            self.summarizer.run(transcript),
        )
        results = {
            "classification": classifier[0],
            "quality_score": quality[0],
            "compliance": compliance[0],
            "summary_result": summarizer[0],
        }
        modes = {
            "classifier": classifier[1],
            "quality": quality[1],
            "compliance": compliance[1],
            "summarizer": summarizer[1],
        }
        results["degraded_agents"] = [
            name for name, mode in modes.items() if mode != "llm"
        ]
        return results
