from mtbank_ai.agents.base import Agent
from mtbank_ai.schemas import (
    Classification,
    Priority,
    Topic,
    TranscriptSegment,
)


class ClassifierAgent(Agent[Classification]):
    name = "classifier"
    result_schema = Classification
    system_prompt = """Ты классифицируешь обращения в контакт-центр банка.
Определи одну тему и приоритет. Высокий приоритет используй для мошенничества,
блокировки средств, угроз, повторных жалоб и срочных финансовых потерь.
Не добавляй факты, которых нет в разговоре."""

    KEYWORDS = {
        Topic.CREDITS: ("кредит", "ставк", "платёж", "погаш"),
        Topic.CARDS: ("карт", "карточ", "пин", "банкомат"),
        Topic.TRANSFERS: ("перевод", "платеж", "транзакц"),
        Topic.COMPLAINTS: ("жалоб", "претенз", "недоволен", "обман"),
    }
    HIGH_PRIORITY = (
        "мошен",
        "украл",
        "заблок",
        "пропали деньги",
        "срочно",
    )

    def fallback(self, transcript: list[TranscriptSegment]) -> Classification:
        text = " ".join(item.text for item in transcript).lower()
        topic = Topic.OTHER
        best = 0
        for candidate, words in self.KEYWORDS.items():
            score = sum(text.count(word) for word in words)
            if score > best:
                topic, best = candidate, score
        if any(word in text for word in self.HIGH_PRIORITY):
            priority = Priority.HIGH
        elif topic in (Topic.COMPLAINTS, Topic.TRANSFERS):
            priority = Priority.MEDIUM
        else:
            priority = Priority.LOW
        return Classification(
            topic=topic,
            priority=priority,
            rationale="Deterministic keyword fallback.",
        )

