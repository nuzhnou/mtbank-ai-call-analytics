from functools import lru_cache

from mtbank_ai.asr import BasicDiarizer, FasterWhisperTranscriber
from mtbank_ai.llm import OpenAICompatibleClient
from mtbank_ai.service import AnalysisService
from mtbank_ai.settings import get_settings
from mtbank_ai.supervisor import Supervisor


@lru_cache
def get_analysis_service() -> AnalysisService:
    settings = get_settings()
    llm = OpenAICompatibleClient(settings)
    return AnalysisService(
        transcriber=FasterWhisperTranscriber(settings),
        diarizer=BasicDiarizer(),
        supervisor=Supervisor(llm),
    )
