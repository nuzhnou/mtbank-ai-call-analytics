# MTBank AI Call Analytics

Прототип для транскрибации русскоязычных звонков контакт-центра и параллельного анализа четырьмя специализированными агентами.

**Статус:** API, OpenWebUI Pipeline, Docker Compose, интерфейс, тестовая выборка и WER-оценка реализованы.
**Модель ASR:** `faster-whisper medium`, CPU INT8.
**Лицензия:** MIT.

## Что работает

- загрузка WAV, MP3, OGG, M4A и FLAC через `POST /analyze`;
- безопасная загрузка прямого публичного HTTPS URL;
- русский ASR с таймкодами и VAD;
- базовое разделение ролей `Оператор` / `Клиент`;
- четыре независимых агента:
  - классификация темы и приоритета;
  - оценка качества разговора;
  - compliance-проверка;
  - резюме и action items;
- параллельная fan-out/fan-in оркестрация;
- OpenWebUI Pipeline с моделью `MTBank: Анализ звонка`;
- JSON-логи старта, результата, режима и времени каждого агента;
- локальный OpenWebUI + Ollama без платных API;
- детерминированный fallback при недоступности LLM;
- 16 автоматических тестов;
- пять русскоязычных аудиофайлов общей длительностью более шести минут.

## Архитектура

```mermaid
flowchart LR
    U[OpenWebUI / REST / Demo UI] --> I[Input validation]
    I --> A[faster-whisper medium]
    A --> D[Basic diarization]
    D --> S[Async supervisor]
    S --> C[Classifier]
    S --> Q[Quality]
    S --> P[Compliance]
    S --> M[Summarizer]
    C --> R[Pydantic result]
    Q --> R
    P --> R
    M --> R
```

`AnalysisService` владеет сценарием ASR → диаризация → агенты. FastAPI и `pipeline.py` остаются тонкими адаптерами.

### Почему собственный supervisor, а не LangGraph

Граф фиксирован: один fan-out на четыре независимых агента и один fan-in. Здесь нет циклов, human-in-the-loop или долговременного состояния. `asyncio.gather` делает поток короче, прозрачнее и проще для тестирования. Если появятся повторные запросы, маршрутизация или эскалация, supervisor можно заменить на LangGraph без изменения агентов и API.

### LLM и бесплатный режим

По умолчанию Docker Compose поднимает Ollama с `qwen2.5:3b`, OpenAI-compatible endpoint которого доступен по `/v1`. Все ответы проходят Pydantic-валидацию.

Если LLM недоступна или вернула неверный JSON, агент выполняет детерминированный fallback. В ответе это видно:

```json
{
  "meta": {
    "mode": "degraded",
    "degraded_agents": ["classifier", "quality"]
  }
}
```

Fallback нужен для отказоустойчивости и тестов. Он не выдаётся за LLM-анализ.

## Быстрый старт

### Публичное демо

[mtbank-ai-call-analytics.onrender.com](https://mtbank-ai-call-analytics.onrender.com)

Демо работает на бесплатном Render instance и поэтому может просыпаться до 50 секунд. Чтобы уложиться в 512 МБ RAM, публичный стенд использует `Whisper tiny`; локальная WER-оценка и основной Docker Compose используют требуемый `faster-whisper medium`.

### Полный стек: OpenWebUI + Pipelines + Whisper + Ollama

```bash
cp .env.example .env
docker compose up --build
```

После запуска:

- OpenWebUI: <http://localhost:3000>
- demo UI: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Pipelines API: <http://localhost:9099>

Первый ASR-запрос скачивает модель `medium`. Первый запуск Ollama скачивает `qwen2.5:3b`.

### Только API для разработки

```bash
uv sync --extra dev --extra asr
uv run uvicorn mtbank_ai.api.main:app --reload
```

## REST API

Файл:

```bash
curl -F file=@test_data/audio/card_block_8khz.wav \
  http://localhost:8000/analyze
```

Публичная HTTPS-ссылка:

```bash
curl -F url=https://example.org/call.ogg \
  http://localhost:8000/analyze
```

Ответ:

```json
{
  "transcript": [
    {
      "speaker": "Оператор",
      "start": 0.0,
      "end": 2.4,
      "text": "Добрый день, МТБанк."
    }
  ],
  "classification": {
    "topic": "кредиты",
    "priority": "low",
    "rationale": "..."
  },
  "quality_score": {
    "total": 100,
    "checklist": {
      "greeting": true,
      "need_detection": true,
      "solution_provided": true,
      "farewell": true
    },
    "feedback": []
  },
  "compliance": {
    "passed": true,
    "issues": []
  },
  "summary": "Клиент уточнил условия кредита.",
  "action_items": ["Отправить инструкцию по email."],
  "diarization": {
    "method": "turn-taking-heuristic",
    "confidence": 0.55,
    "limitation": "Role labels are not biometric speaker identification."
  },
  "meta": {
    "mode": "llm",
    "degraded_agents": []
  }
}
```

## OpenWebUI Pipeline

`pipeline.py` следует текущему контракту OpenWebUI Pipelines:

- метаданные и зависимости объявлены в docstring;
- класс содержит `Valves`, `on_startup`, `on_shutdown` и `pipe`;
- manifold публикует модель `call-analytics`;
- Pipeline извлекает HTTPS URL вложения и вызывает общий Analysis API;
- результат форматируется в Markdown для чата.

`Dockerfile.pipelines` добавляет Pipeline в официальный образ. `docker-compose.yml` подключает OpenWebUI к Pipelines как к OpenAI-compatible провайдеру.

## Тестовые данные и WER

Данные синтезированы бесплатными русскими neural-голосами Edge TTS. Скрипт генерации находится в `scripts/generate_test_audio.py`.

| Файл | Формат | Частота | Длительность | Назначение |
|---|---|---:|---:|---|
| `call_credit_dialog.wav` | WAV | 16 kHz | ~2:50 | два голоса, кредитный диалог |
| `card_block_8khz.wav` | WAV | 8 kHz | ~0:53 | телефонная полоса |
| `transfer_complaint.mp3` | MP3 | 16 kHz | ~0:58 | перевод и жалоба |
| `card_delivery.ogg` | OGG | 16 kHz | ~0:54 | доставка карточки |
| `credit_early_repayment.wav` | WAV | 16 kHz | ~0:58 | досрочное погашение |

Результаты `faster-whisper medium`:

| Файл | WER |
|---|---:|
| `call_credit_dialog.wav` | 4,66% |
| `card_block_8khz.wav` | 0,00% |
| `transfer_complaint.mp3` | 0,00% |
| `card_delivery.ogg` | 1,28% |
| `credit_early_repayment.wav` | 2,44% |

**Средний WER: 1,68%.** Полный воспроизводимый отчёт: [docs/wer-results.md](docs/wer-results.md).

Это чистая синтетическая выборка. Цифры не являются оценкой качества на реальных звонках контакт-центра.

## Проверка

```bash
uv sync --extra dev --extra generation --extra evaluation --extra asr
uv run pytest --cov=mtbank_ai
docker compose config --quiet
python -m compileall -q src pipeline.py scripts tests
```

Локальный smoke-тест на Apple Silicon:

- 8 kHz, 53 секунды аудио: HTTP 200 за 22 секунды;
- диалог, почти 3 минуты: HTTP 200 за 57,8 секунды;
- оба запроса использовали `faster-whisper medium`, CPU INT8.

## Безопасность

- принимаются только разрешённые расширения и ограниченный размер;
- URL должен быть публичным HTTPS;
- DNS проверяется до запроса, private, loopback и link-local адреса запрещены;
- redirect при загрузке URL отключён;
- временный файл удаляется в `finally`;
- API-ключи читаются только из переменных окружения;
- логи не содержат полного транскрипта и аудио.

Для production нужны аутентификация, rate limiting, антивирусная проверка, объектное хранилище с TTL и повторная DNS-проверка непосредственно на транспортном уровне.

## Ограничения

Базовая диаризация использует паузы, вопросы и фразы приветствия. Это не speaker verification и не production-замена pyannote. Поле `diarization` всегда раскрывает метод, confidence и ограничение.

Free-tier сервер может иметь cold start. Модель загружается лениво, поэтому первый запрос медленнее последующих. Для production стоит вынести ASR на GPU worker и держать модель прогретой.

## Структура

```text
src/mtbank_ai/
├── agents/        # четыре агента и общий контракт
├── api/           # FastAPI adapter
├── asr/           # faster-whisper и basic diarization
├── audio.py       # загрузка и SSRF-защита
├── llm.py         # OpenAI-compatible JSON client
├── service.py     # application use case
└── supervisor.py  # parallel orchestration
pipeline.py        # OpenWebUI Pipeline
web/               # demo UI
tests/             # unit и integration tests
test_data/         # audio, references, ASR outputs
```

## English summary

This repository implements a Russian call-centre analytics prototype for the MTBank AI Engineer assignment. It uses `faster-whisper medium`, basic role diarization, four validated analysis agents, FastAPI, OpenWebUI Pipelines, Ollama, and Docker Compose. The primary documentation is intentionally in Russian, as requested by the assignment.

Assignment template: [ZubikIT/mtbank-ai-hiring](https://github.com/ZubikIT/mtbank-ai-hiring). The implementation in this repository was developed as an independent submission rather than a fork.
