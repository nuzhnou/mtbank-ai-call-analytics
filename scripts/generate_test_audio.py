#!/usr/bin/env python3
"""Generate free Russian TTS fixtures with Microsoft Edge neural voices."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "test_data" / "references"
OUTPUT = ROOT / "test_data" / "audio"


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def speak(text: str, target: Path, voice: str, rate: str = "-20%") -> None:
    command = (
        sys.executable,
        "-m",
        "edge_tts",
        "--voice",
        voice,
        f"--rate={rate}",
        "--text",
        text,
        "--write-media",
        str(target),
    )
    for attempt in range(4):
        try:
            run(*command)
            if target.stat().st_size > 1_000:
                return
        except (subprocess.CalledProcessError, FileNotFoundError):
            target.unlink(missing_ok=True)
        if attempt < 3:
            time.sleep(2**attempt)
    raise RuntimeError(f"TTS failed after four attempts: {text[:40]}")


def generate_single(reference: str, output: str, sample_rate: int) -> None:
    text = (REFERENCES / reference).read_text(encoding="utf-8").strip()
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "speech.mp3"
        speak(text, source, "ru-RU-SvetlanaNeural", "-25%")
        run(
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-ar",
            str(sample_rate),
            "-ac",
            "1",
            str(OUTPUT / output),
        )


def generate_dialogue() -> None:
    lines = (
        REFERENCES / "call_credit_dialog.txt"
    ).read_text(encoding="utf-8").splitlines()
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        rendered: list[Path] = []
        for index, line in enumerate(filter(None, lines)):
            match = re.match(r"^\[(Оператор|Клиент)]\s*(.+)$", line)
            if not match:
                raise ValueError(f"Invalid dialogue line: {line}")
            speaker, text = match.groups()
            source = temp / f"{index:03d}.mp3"
            converted = temp / f"{index:03d}.wav"
            voice = (
                "ru-RU-SvetlanaNeural"
                if speaker == "Оператор"
                else "ru-RU-DmitryNeural"
            )
            speak(text, source, voice, "-20%")
            run(
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(source),
                "-af",
                "apad=pad_dur=0.8",
                "-ar",
                "16000",
                "-ac",
                "1",
                str(converted),
            )
            rendered.append(converted)

        concat = temp / "concat.txt"
        concat.write_text(
            "\n".join(f"file '{path}'" for path in rendered),
            encoding="utf-8",
        )
        run(
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat),
            "-ar",
            "16000",
            "-ac",
            "1",
            str(OUTPUT / "call_credit_dialog.wav"),
        )


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    generate_dialogue()
    generate_single("card_block_8khz.txt", "card_block_8khz.wav", 8000)
    generate_single("transfer_complaint.txt", "transfer_complaint.mp3", 16000)
    generate_single("card_delivery.txt", "card_delivery.ogg", 16000)
    generate_single(
        "credit_early_repayment.txt",
        "credit_early_repayment.wav",
        16000,
    )
    print(f"Generated five files in {OUTPUT}")


if __name__ == "__main__":
    main()
