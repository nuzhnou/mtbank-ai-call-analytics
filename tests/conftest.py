from mtbank_ai.schemas import TranscriptSegment


def sample_transcript() -> list[TranscriptSegment]:
    return [
        TranscriptSegment(
            speaker="Оператор",
            start=0.0,
            end=3.0,
            text="Добрый день, МТБанк, меня зовут Анна. Чем могу помочь?",
        ),
        TranscriptSegment(
            speaker="Клиент",
            start=3.6,
            end=7.0,
            text="Хочу узнать условия по кредиту наличными.",
        ),
        TranscriptSegment(
            speaker="Оператор",
            start=7.8,
            end=12.0,
            text="Подскажите сумму. Заявку можно подать через приложение.",
        ),
        TranscriptSegment(
            speaker="Клиент",
            start=12.8,
            end=15.0,
            text="Пришлите инструкцию на email.",
        ),
        TranscriptSegment(
            speaker="Оператор",
            start=15.7,
            end=18.0,
            text="Отправлю инструкцию. Спасибо за обращение, хорошего дня!",
        ),
    ]

