from mtbank_ai.asr.diarizer import BasicDiarizer
from mtbank_ai.schemas import TranscriptSegment


def test_diarizer_recognizes_operator_greeting_and_alternates_turns():
    segments = [
        TranscriptSegment(
            speaker="Неизвестно",
            start=0,
            end=2,
            text="Добрый день, МТБанк, меня зовут Анна.",
        ),
        TranscriptSegment(
            speaker="Неизвестно",
            start=3,
            end=5,
            text="Хочу узнать про карточку.",
        ),
        TranscriptSegment(
            speaker="Неизвестно",
            start=6,
            end=8,
            text="Подскажите последние четыре цифры?",
        ),
    ]

    result, meta = BasicDiarizer().assign(segments)

    assert [row.speaker for row in result] == [
        "Оператор",
        "Клиент",
        "Оператор",
    ]
    assert meta.method == "turn-taking-heuristic"
    assert meta.limitation


def test_diarizer_preserves_provided_labels():
    segments = [
        TranscriptSegment(
            speaker="Оператор", start=0, end=1, text="Добрый день."
        ),
        TranscriptSegment(
            speaker="Клиент", start=1.5, end=2.5, text="Здравствуйте."
        ),
    ]

    result, meta = BasicDiarizer().assign(segments)

    assert result == segments
    assert meta.method == "provided-labels"

