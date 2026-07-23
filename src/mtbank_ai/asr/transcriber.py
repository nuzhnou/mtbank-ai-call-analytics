import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from mtbank_ai.logging import get_logger
from mtbank_ai.schemas import TranscriptSegment
from mtbank_ai.settings import Settings


class TranscriptionError(RuntimeError):
    """Raised when audio cannot be transcribed."""


class Transcriber(Protocol):
    async def transcribe(self, path: Path) -> list[TranscriptSegment]: ...


@dataclass
class FasterWhisperTranscriber:
    settings: Settings

    def __post_init__(self):
        self._model = None
        self.log = get_logger().bind(component="asr")

    def _load_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise TranscriptionError(
                    "faster-whisper is not installed; install the 'asr' extra"
                ) from exc
            self.log.info(
                "asr_model_loading",
                model=self.settings.whisper_model,
                device=self.settings.whisper_device,
                compute_type=self.settings.whisper_compute_type,
            )
            self._model = WhisperModel(
                self.settings.whisper_model,
                device=self.settings.whisper_device,
                compute_type=self.settings.whisper_compute_type,
            )
        return self._model

    def _transcribe_sync(self, path: Path) -> list[TranscriptSegment]:
        model = self._load_model()
        try:
            segments, info = model.transcribe(
                str(path),
                language="ru",
                vad_filter=True,
                beam_size=5,
                word_timestamps=False,
            )
            result = [
                TranscriptSegment(
                    speaker="Неизвестно",
                    start=round(segment.start, 2),
                    end=max(round(segment.end, 2), round(segment.start, 2) + 0.01),
                    text=segment.text.strip(),
                )
                for segment in segments
                if segment.text.strip()
            ]
            self.log.info(
                "asr_completed",
                language=info.language,
                language_probability=round(info.language_probability, 4),
                segment_count=len(result),
            )
            if not result:
                raise TranscriptionError("ASR returned an empty transcript")
            return result
        except TranscriptionError:
            raise
        except Exception as exc:
            self.log.error("asr_failed", error_type=type(exc).__name__)
            raise TranscriptionError("Audio transcription failed") from exc

    async def transcribe(self, path: Path) -> list[TranscriptSegment]:
        return await asyncio.to_thread(self._transcribe_sync, path)

