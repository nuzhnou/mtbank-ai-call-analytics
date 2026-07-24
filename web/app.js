const form = document.querySelector("#upload-form");
const input = document.querySelector("#audio");
const label = document.querySelector("#file-label");
const button = document.querySelector("#analyze-button");
const status = document.querySelector("#status");
const result = document.querySelector("#result");

fetch("/health")
  .then((response) => response.json())
  .then((data) => {
    document.querySelector("#asr-model").textContent =
      `Whisper ${data.whisper_model}`;
    document.querySelector("#system-mode").textContent =
      `${data.asr_backend} · ${data.llm_model}`;
  })
  .catch(() => {
    document.querySelector("#system-mode").textContent = "недоступен";
  });

input.addEventListener("change", () => {
  label.textContent = input.files[0]?.name || "Выберите запись звонка";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!input.files[0]) return;
  button.disabled = true;
  status.textContent = "Транскрибируем запись и запускаем четыре проверки…";
  result.hidden = true;

  const payload = new FormData();
  payload.append("file", input.files[0]);
  try {
    const response = await fetch("/analyze", { method: "POST", body: payload });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Анализ не выполнен.");
    renderResult(data);
    status.textContent = data.meta.mode === "degraded"
      ? `Готово. Fallback использовали: ${data.meta.degraded_agents.join(", ")}.`
      : "Готово. Все агенты получили валидированные LLM-ответы.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

function renderResult(data) {
  document.querySelector("#quality-score").textContent = `${data.quality_score.total}`;
  document.querySelector("#topic").textContent = data.classification.topic;
  document.querySelector("#priority").textContent = `priority · ${data.classification.priority}`;
  document.querySelector("#compliance").textContent =
    data.compliance.passed ? "compliance · пройден" : "compliance · внимание";
  document.querySelector("#summary").textContent = data.summary;
  document.querySelector("#diarization").textContent =
    `${data.diarization.method} · ${Math.round(data.diarization.confidence * 100)}%`;

  const actions = document.querySelector("#actions");
  actions.replaceChildren();
  (data.action_items.length ? data.action_items : ["Нет явно согласованных действий."])
    .forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      actions.append(li);
    });

  const transcript = document.querySelector("#transcript");
  transcript.replaceChildren();
  data.transcript.forEach((row) => {
    const li = document.createElement("li");
    const time = document.createElement("time");
    const speaker = document.createElement("strong");
    const text = document.createElement("span");
    time.textContent = `${row.start.toFixed(1)}–${row.end.toFixed(1)}`;
    speaker.textContent = row.speaker;
    text.textContent = row.text;
    li.append(time, speaker, text);
    transcript.append(li);
  });
  result.hidden = false;
  result.scrollIntoView({ behavior: "smooth", block: "start" });
}
