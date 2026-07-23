from fastapi.testclient import TestClient

from mtbank_ai.api import main
from mtbank_ai.schemas import (
    AgentMeta,
    AnalysisResult,
    Classification,
    ComplianceResult,
    DiarizationMeta,
    Priority,
    QualityChecklist,
    QualityScore,
    Topic,
)

from conftest import sample_transcript


class FakeService:
    async def analyze_path(self, path):
        assert path.exists()
        return AnalysisResult(
            transcript=sample_transcript(),
            classification=Classification(
                topic=Topic.CREDITS,
                priority=Priority.LOW,
            ),
            quality_score=QualityScore(
                total=100,
                checklist=QualityChecklist(
                    greeting=True,
                    need_detection=True,
                    solution_provided=True,
                    farewell=True,
                ),
            ),
            compliance=ComplianceResult(passed=True),
            summary="Клиент уточнил условия кредита.",
            action_items=["Отправить инструкцию."],
            diarization=DiarizationMeta(
                method="provided-labels",
                confidence=0.95,
            ),
            meta=AgentMeta(mode="llm"),
        )


def test_health_reports_required_models():
    with TestClient(main.app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["whisper_model"] == "medium"


def test_analyze_accepts_audio_upload(monkeypatch):
    monkeypatch.setattr(main, "get_analysis_service", lambda: FakeService())
    with TestClient(main.app) as client:
        response = client.post(
            "/analyze",
            files={"file": ("call.wav", b"RIFF-not-real", "audio/wav")},
        )

    assert response.status_code == 200
    assert response.json()["classification"]["topic"] == "кредиты"


def test_analyze_requires_exactly_one_input():
    with TestClient(main.app) as client:
        response = client.post("/analyze")

    assert response.status_code == 422
    assert "exactly one" in response.json()["detail"]

