from pathlib import Path

import pytest

from mtbank_ai.asr.diarizer import BasicDiarizer
from mtbank_ai.schemas import TranscriptSegment
from mtbank_ai.service import AnalysisService
from mtbank_ai.supervisor import Supervisor

from conftest import sample_transcript


class FakeTranscriber:
    async def transcribe(self, path: Path) -> list[TranscriptSegment]:
        assert path.name == "call.wav"
        return sample_transcript()


@pytest.mark.asyncio
async def test_full_pipeline_with_deterministic_agents():
    service = AnalysisService(
        transcriber=FakeTranscriber(),
        diarizer=BasicDiarizer(),
        supervisor=Supervisor(None),
    )

    result = await service.analyze_path(Path("call.wav"))

    assert result.classification.topic == "кредиты"
    assert result.quality_score.total == 100
    assert result.compliance.passed is True
    assert result.meta.mode == "degraded"
    assert set(result.meta.degraded_agents) == {
        "classifier",
        "quality",
        "compliance",
        "summarizer",
    }

