from mtbank_ai.agents.base import Agent
from mtbank_ai.schemas import (
    QualityChecklist,
    QualityScore,
    TranscriptSegment,
)


class QualityAgent(Agent[QualityScore]):
    name = "quality"
    result_schema = QualityScore
    system_prompt = """Ты оцениваешь качество работы банковского оператора.
Проверь приветствие, выявление потребности, предложенное решение и прощание.
Итоговый балл должен строго соответствовать чеклисту: 25 баллов за каждый пункт.
Дай короткие конкретные рекомендации только по отсутствующим пунктам."""

    def fallback(self, transcript: list[TranscriptSegment]) -> QualityScore:
        operator = " ".join(
            item.text.lower()
            for item in transcript
            if item.speaker == "Оператор"
        )
        checklist = QualityChecklist(
            greeting=any(
                phrase in operator
                for phrase in ("добрый день", "здравствуйте", "доброе утро")
            ),
            need_detection=any(
                phrase in operator
                for phrase in ("чем могу помочь", "подскажите", "вас интересует")
            ),
            solution_provided=any(
                phrase in operator
                for phrase in ("можно", "предлагаю", "через приложение", "отправить")
            ),
            farewell=any(
                phrase in operator
                for phrase in ("хорошего дня", "до свидания", "спасибо за обращение")
            ),
        )
        values = checklist.model_dump()
        feedback = [
            message
            for key, message in {
                "greeting": "Добавить представление и приветствие.",
                "need_detection": "Задать уточняющий вопрос о потребности.",
                "solution_provided": "Зафиксировать предложенное решение.",
                "farewell": "Завершить разговор и подтвердить дальнейший шаг.",
            }.items()
            if not values[key]
        ]
        return QualityScore(
            total=sum(25 for value in values.values() if value),
            checklist=checklist,
            feedback=feedback,
        )

