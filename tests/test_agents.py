import pytest

from mtbank_ai.agents import (
    ClassifierAgent,
    ComplianceAgent,
    QualityAgent,
    SummarizerAgent,
)
from mtbank_ai.schemas import Priority, Topic

from conftest import sample_transcript


@pytest.mark.asyncio
async def test_classifier_fallback_detects_credit():
    result, mode = await ClassifierAgent(None).run(sample_transcript())

    assert mode == "fallback"
    assert result.topic == Topic.CREDITS
    assert result.priority == Priority.LOW


@pytest.mark.asyncio
async def test_quality_fallback_scores_complete_call():
    result, mode = await QualityAgent(None).run(sample_transcript())

    assert mode == "fallback"
    assert result.total == 100
    assert all(result.checklist.model_dump().values())


@pytest.mark.asyncio
async def test_compliance_fallback_flags_secret_request():
    transcript = sample_transcript()
    transcript[2] = transcript[2].model_copy(
        update={"text": "Для проверки назовите ПИН вашей карточки."}
    )

    result, mode = await ComplianceAgent(None).run(transcript)

    assert mode == "fallback"
    assert result.passed is False
    assert result.issues[0].severity == Priority.HIGH


@pytest.mark.asyncio
async def test_summarizer_fallback_extracts_actions():
    result, mode = await SummarizerAgent(None).run(sample_transcript())

    assert mode == "fallback"
    assert "Клиент сообщил" in result.summary
    assert any("email" in action for action in result.action_items)

