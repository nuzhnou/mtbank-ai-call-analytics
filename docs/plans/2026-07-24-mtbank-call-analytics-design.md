# MTBank Call Analytics — design

## Goal

Build a reproducible prototype that accepts a Russian call recording, transcribes it, separates operator and client turns, runs four focused analysis agents, and returns one structured report through REST and OpenWebUI Pipelines.

The repository must run without paid services. Local Docker Compose uses `faster-whisper` and Ollama. The public demo uses the same API and orchestration contracts, with configuration hooks for a free OpenAI-compatible backend when the hosting CPU cannot meet the response-time target.

## Architecture

The system has five layers:

1. `asr` validates audio, transcribes it with `faster-whisper`, and assigns speaker labels.
2. `agents` contains classifier, quality, compliance, and summarizer agents. Each agent owns its schema, prompt, and deterministic fallback.
3. `orchestration` runs independent agents concurrently, validates their outputs, and combines them into one report.
4. `api` exposes health, model status, and `POST /analyze` for a file or URL.
5. `pipeline.py` adapts the same application service to the OpenWebUI Pipelines contract.

The application service is the only layer allowed to coordinate ASR and agents. REST and OpenWebUI remain thin adapters.

## Data flow

1. The adapter receives a file or HTTPS URL.
2. Input validation rejects unsupported formats, oversized files, local-network URLs, and invalid media.
3. ASR normalizes audio through FFmpeg and emits timed segments.
4. The diarizer groups adjacent segments and alternates speakers when no external speaker model is configured. The limitation is explicit in the report.
5. The supervisor sends the transcript to four agents concurrently.
6. Pydantic validates each result. A failed LLM call falls back to deterministic analysis and records degraded mode.
7. The adapter returns JSON or a compact Markdown report.

## Agent strategy

The prototype uses a custom async supervisor instead of LangGraph. The graph is fixed, has one fan-out/fan-in stage, and needs no loops or durable state. A small supervisor is easier to test and inspect. Each agent uses an OpenAI-compatible chat endpoint when configured. Offline fallbacks keep tests and local evaluation free.

Agents log start, finish, latency, mode, and validation errors as JSON. Logs never include raw audio or full transcripts by default.

## ASR and diarization

Local evaluation defaults to `faster-whisper medium` with INT8 CPU compute and VAD. Model loading is lazy. The hosted configuration may use a compatible remote ASR provider only when free CPU hosting cannot meet the demo latency target; the repository still includes and tests the required local implementation.

Basic diarization is intentionally lightweight. It uses channel information when available; otherwise it groups timed utterances and assigns alternating roles using greeting and question heuristics. This is not biometric speaker identification. The API exposes the method and confidence.

## Testing and acceptance

Unit tests cover every agent, schemas, URL safety, diarization, and error mapping. Integration tests exercise the complete pipeline with fake ASR and LLM clients. A Docker smoke test checks health and one analysis request.

The repository includes at least five Russian audio samples, one 8 kHz file, one two-speaker dialogue longer than one minute, reference transcripts, and a generated WER table. Generated or public-source data is documented with attribution.

Acceptance requires:

- `pytest` passes;
- `docker compose config` passes;
- the REST schema matches the assignment;
- OpenWebUI discovers the custom Pipeline;
- public GitHub and HTTPS demo are reachable without credentials;
- no secret is committed.

## Deployment and cleanup

GitHub stores the canonical public source. A free public host serves the demo. After remote verification, the local repository may be deleted at the user's request. Deletion happens only after the remote commit hash and live URL are recorded.
