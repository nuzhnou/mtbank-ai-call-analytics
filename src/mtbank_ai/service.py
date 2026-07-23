from pathlib import Path

from mtbank_ai.asr.diarizer import BasicDiarizer
from mtbank_ai.asr.transcriber import Transcriber
from mtbank_ai.schemas import AgentMeta, AnalysisResult
from mtbank_ai.supervisor import Supervisor


class AnalysisService:
    def __init__(
        self,
        *,
        transcriber: Transcriber,
        diarizer: BasicDiarizer,
        supervisor: Supervisor,
    ):
        self.transcriber = transcriber
        self.diarizer = diarizer
        self.supervisor = supervisor

    async def analyze_path(self, path: Path) -> AnalysisResult:
        raw_transcript = await self.transcriber.transcribe(path)
        transcript, diarization = self.diarizer.assign(raw_transcript)
        agent_results = await self.supervisor.analyze(transcript)
        summary_result = agent_results.pop("summary_result")
        degraded_agents = agent_results.pop("degraded_agents")
        return AnalysisResult(
            transcript=transcript,
            summary=summary_result.summary,
            action_items=summary_result.action_items,
            diarization=diarization,
            meta=AgentMeta(
                mode="llm" if not degraded_agents else "degraded",
                degraded_agents=degraded_agents,
            ),
            **agent_results,
        )

