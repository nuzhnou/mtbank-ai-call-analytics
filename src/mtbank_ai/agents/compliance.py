from mtbank_ai.agents.base import Agent
from mtbank_ai.schemas import (
    ComplianceIssue,
    ComplianceResult,
    Priority,
    TranscriptSegment,
)


class ComplianceAgent(Agent[ComplianceResult]):
    name = "compliance"
    result_schema = ComplianceResult
    system_prompt = """Ты проверяешь банковский разговор на явные compliance-риски.
Отмечай гарантии одобрения, запрос PIN/CVV/пароля, давление на клиента,
оскорбления и вводящие в заблуждение обещания. Не делай юридических выводов:
укажи правило, точную цитату и безопасную рекомендацию."""

    RULES = (
        (
            ("гарантированно одобрим", "точно одобрим", "сто процентов одобрим"),
            "Нельзя гарантировать кредитное решение до скоринга.",
            Priority.HIGH,
        ),
        (
            ("назовите пин", "сообщите cvv", "скажите пароль"),
            "Оператор не должен запрашивать секретные реквизиты.",
            Priority.HIGH,
        ),
        (
            ("вы обязаны", "иначе потеряете"),
            "Нельзя давить на клиента или создавать ложную срочность.",
            Priority.MEDIUM,
        ),
    )

    def fallback(self, transcript: list[TranscriptSegment]) -> ComplianceResult:
        operator = " ".join(
            item.text.lower()
            for item in transcript
            if item.speaker == "Оператор"
        )
        issues: list[ComplianceIssue] = []
        for phrases, rule, severity in self.RULES:
            for phrase in phrases:
                if phrase in operator:
                    issues.append(
                        ComplianceIssue(
                            severity=severity,
                            quote=phrase,
                            rule=rule,
                            recommendation="Убрать формулировку и следовать утверждённому скрипту.",
                        )
                    )
                    break
        return ComplianceResult(passed=not issues, issues=issues)

