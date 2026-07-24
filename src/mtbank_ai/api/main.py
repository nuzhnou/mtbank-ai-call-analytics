from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from mtbank_ai import __version__
from mtbank_ai.asr.transcriber import TranscriptionError
from mtbank_ai.audio import (
    AudioInputError,
    download_audio,
    save_upload,
)
from mtbank_ai.container import get_analysis_service
from mtbank_ai.logging import configure_logging, get_logger
from mtbank_ai.schemas import AnalysisResult, HealthResponse
from mtbank_ai.settings import get_settings

WEB_DIR = Path(os.getenv("WEB_DIR", Path.cwd() / "web")).resolve()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    get_logger().info(
        "application_started",
        version=__version__,
        environment=settings.app_env,
    )
    yield


app = FastAPI(
    title="MTBank AI Call Analytics",
    version=__version__,
    description="Russian call transcription and multi-agent quality analytics.",
    lifespan=lifespan,
)

if WEB_DIR.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        asr_backend=settings.asr_backend,
        whisper_model=settings.whisper_model,
        llm_model=settings.llm_model,
    )


@app.post("/analyze", response_model=AnalysisResult)
async def analyze(
    file: UploadFile | None = File(default=None),
    url: str | None = Form(default=None),
) -> AnalysisResult:
    if bool(file) == bool(url):
        raise HTTPException(
            status_code=422,
            detail="Provide exactly one input: an audio file or an HTTPS URL.",
        )

    settings = get_settings()
    path: Path | None = None
    try:
        if file is not None:
            data = await file.read(settings.max_audio_bytes + 1)
            path = await save_upload(
                data=data,
                filename=file.filename or "audio.wav",
                max_bytes=settings.max_audio_bytes,
            )
        else:
            path = await download_audio(
                url=url or "",
                max_bytes=settings.max_audio_bytes,
                timeout_seconds=settings.request_timeout_seconds,
            )
        return await get_analysis_service().analyze_path(path)
    except AudioInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TranscriptionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if path is not None:
            path.unlink(missing_ok=True)
