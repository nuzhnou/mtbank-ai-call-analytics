from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Topic(StrEnum):
    CREDITS = "кредиты"
    CARDS = "карты"
    TRANSFERS = "переводы"
    COMPLAINTS = "жалобы"
    OTHER = "другое"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    speaker: str = Field(pattern="^(Оператор|Клиент|Неизвестно)$")
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    text: str = Field(min_length=1)


class DiarizationMeta(BaseModel):
    method: str
    confidence: float = Field(ge=0, le=1)
    limitation: str | None = None


class Classification(BaseModel):
    topic: Topic
    priority: Priority
    rationale: str = ""


class QualityChecklist(BaseModel):
    greeting: bool
    need_detection: bool
    solution_provided: bool
    farewell: bool


class QualityScore(BaseModel):
    total: int = Field(ge=0, le=100)
    checklist: QualityChecklist
    feedback: list[str] = Field(default_factory=list)


class ComplianceIssue(BaseModel):
    severity: Priority
    quote: str = ""
    rule: str
    recommendation: str


class ComplianceResult(BaseModel):
    passed: bool
    issues: list[ComplianceIssue] = Field(default_factory=list)


class SummaryResult(BaseModel):
    summary: str
    action_items: list[str] = Field(default_factory=list)


class AgentMeta(BaseModel):
    mode: str = "llm"
    degraded_agents: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    transcript: list[TranscriptSegment]
    classification: Classification
    quality_score: QualityScore
    compliance: ComplianceResult
    summary: str
    action_items: list[str]
    diarization: DiarizationMeta
    meta: AgentMeta = Field(default_factory=AgentMeta)


class HealthResponse(BaseModel):
    status: str
    version: str
    asr_backend: str
    whisper_model: str
    llm_model: str

