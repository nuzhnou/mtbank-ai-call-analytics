from mtbank_ai.agents.base import Agent
from mtbank_ai.schemas import SummaryResult, TranscriptSegment


class SummarizerAgent(Agent[SummaryResult]):
    name = "summarizer"
    result_schema = SummaryResult
    system_prompt = """Суммируй банковский разговор на русском языке.
Напиши 3–5 коротких предложений: причина обращения, ключевые условия,
решение и результат. Отдельно перечисли только явно согласованные следующие шаги.
Не выдумывай персональные данные или обязательства."""

    def fallback(self, transcript: list[TranscriptSegment]) -> SummaryResult:
        client_turns = [
            item.text for item in transcript if item.speaker == "Клиент"
        ]
        operator_turns = [
            item.text for item in transcript if item.speaker == "Оператор"
        ]
        opening = client_turns[0] if client_turns else transcript[0].text
        resolution = operator_turns[-1] if operator_turns else transcript[-1].text
        summary = (
            f"Клиент сообщил: {opening.rstrip('.')}."
            f" Последний ответ оператора: {resolution.rstrip('.')}."
        )
        text = " ".join(item.text.lower() for item in transcript)
        actions = []
        if "отправ" in text and ("email" in text or "почт" in text):
            actions.append("Отправить клиенту согласованную информацию по email.")
        if "заявк" in text:
            actions.append("Проверить статус или подачу заявки.")
        return SummaryResult(summary=summary, action_items=actions)

