from mtbank_ai.schemas import DiarizationMeta, TranscriptSegment


class BasicDiarizer:
    """Assign call-centre roles without biometric speaker identification."""

    OPERATOR_HINTS = (
        "мтбанк",
        "чем могу помочь",
        "меня зовут",
        "спасибо за обращение",
        "подскажите",
    )

    def assign(
        self, segments: list[TranscriptSegment]
    ) -> tuple[list[TranscriptSegment], DiarizationMeta]:
        if not segments:
            return [], DiarizationMeta(
                method="empty",
                confidence=0,
                limitation="No speech segments were available.",
            )

        known = all(segment.speaker != "Неизвестно" for segment in segments)
        if known:
            return segments, DiarizationMeta(
                method="provided-labels",
                confidence=0.95,
            )

        first_text = segments[0].text.lower()
        current = (
            "Оператор"
            if any(hint in first_text for hint in self.OPERATOR_HINTS)
            else "Клиент"
        )
        assigned: list[TranscriptSegment] = []
        previous_end = 0.0
        for index, segment in enumerate(segments):
            gap = segment.start - previous_end
            text = segment.text.lower()
            explicit_operator = any(hint in text for hint in self.OPERATOR_HINTS)
            if explicit_operator:
                current = "Оператор"
            elif index and (gap >= 0.65 or segment.text.rstrip().endswith("?")):
                current = "Клиент" if current == "Оператор" else "Оператор"
            assigned.append(segment.model_copy(update={"speaker": current}))
            previous_end = segment.end

        return assigned, DiarizationMeta(
            method="turn-taking-heuristic",
            confidence=0.55,
            limitation=(
                "Role labels use pauses, questions, and greeting phrases; "
                "they are not biometric speaker diarization."
            ),
        )

