#!/usr/bin/env python3
"""Run faster-whisper on the bundled fixtures and write a WER report."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from faster_whisper import WhisperModel
from jiwer import wer

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "test_data" / "audio"
REFERENCES = ROOT / "test_data" / "references"
OUTPUTS = ROOT / "test_data" / "asr_outputs"
REPORT = ROOT / "docs" / "wer-results.md"

PAIRS = [
    ("call_credit_dialog.wav", "call_credit_dialog.txt"),
    ("card_block_8khz.wav", "card_block_8khz.txt"),
    ("transfer_complaint.mp3", "transfer_complaint.txt"),
    ("card_delivery.ogg", "card_delivery.txt"),
    ("credit_early_repayment.wav", "credit_early_repayment.txt"),
]


def normalize(text: str) -> str:
    text = re.sub(r"\[(оператор|клиент)]", " ", text, flags=re.IGNORECASE)
    text = text.lower().replace("ё", "е")
    text = re.sub(r"[^а-я0-9 ]+", " ", text)
    return " ".join(text.split())


def main() -> None:
    model = WhisperModel("medium", device="cpu", compute_type="int8")
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for audio_name, reference_name in PAIRS:
        started = time.perf_counter()
        segments, info = model.transcribe(
            str(AUDIO / audio_name),
            language="ru",
            vad_filter=True,
            beam_size=5,
        )
        hypothesis = " ".join(segment.text.strip() for segment in segments)
        reference = (REFERENCES / reference_name).read_text(encoding="utf-8")
        score = wer(normalize(reference), normalize(hypothesis))
        elapsed = time.perf_counter() - started
        (OUTPUTS / f"{Path(audio_name).stem}.txt").write_text(
            hypothesis + "\n", encoding="utf-8"
        )
        rows.append(
            {
                "file": audio_name,
                "language_probability": round(info.language_probability, 4),
                "wer": round(score, 4),
                "elapsed_seconds": round(elapsed, 2),
            }
        )
        print(json.dumps(rows[-1], ensure_ascii=False))

    mean = sum(row["wer"] for row in rows) / len(rows)
    lines = [
        "# WER evaluation",
        "",
        "Model: `faster-whisper medium`, CPU INT8, Russian, VAD enabled, beam size 5.",
        "References and hypotheses are lowercased, `ё` is mapped to `е`, speaker labels and punctuation are removed.",
        "",
        "| File | Language confidence | WER | Processing time |",
        "|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['file']}` | {row['language_probability']:.1%} | "
            f"{row['wer']:.2%} | {row['elapsed_seconds']:.2f} s |"
        )
    lines.extend(
        [
            "",
            f"**Macro-average WER: {mean:.2%}.**",
            "",
            "The dialogue is synthetic and clean; the 8 kHz sample measures telephone-band degradation. "
            "These figures do not represent production call-centre accuracy.",
            "",
        ]
    )
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

