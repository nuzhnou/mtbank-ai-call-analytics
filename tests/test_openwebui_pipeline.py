from pipeline import Pipeline


def test_pipeline_extracts_https_url_from_message():
    url = Pipeline._extract_url(
        "Проанализируй https://cdn.example.org/call.wav.", {}
    )

    assert url == "https://cdn.example.org/call.wav"


def test_pipeline_formats_markdown_report():
    markdown = Pipeline._markdown(
        {
            "classification": {"topic": "кредиты", "priority": "low"},
            "quality_score": {"total": 75},
            "compliance": {"passed": True, "issues": []},
            "summary": "Клиент уточнил условия.",
            "action_items": [],
            "transcript": [
                {
                    "speaker": "Клиент",
                    "start": 0.0,
                    "end": 2.0,
                    "text": "Здравствуйте.",
                }
            ],
            "diarization": {
                "method": "turn-taking-heuristic",
                "confidence": 0.55,
            },
        }
    )

    assert "# Анализ звонка" in markdown
    assert "**Качество:** 75/100" in markdown
    assert "Клиент" in markdown

