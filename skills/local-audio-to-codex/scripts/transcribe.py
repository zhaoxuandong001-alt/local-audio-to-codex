from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import shutil
import sys
from typing import Any


SUPPORTED_AUDIO = {".mp3", ".wav", ".m4a", ".mp4", ".aac", ".flac", ".ogg", ".wma"}


def format_time(seconds: float) -> str:
    value = max(0, int(seconds))
    hours = value // 3600
    minutes = (value % 3600) // 60
    secs = value % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def safe_name(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", path.stem).strip("_") or "recording"


def find_newest_recording(recordings_dir: Path) -> Path:
    recordings_dir.mkdir(parents=True, exist_ok=True)
    files = [
        path
        for path in recordings_dir.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO
    ]
    if not files:
        supported = ", ".join(sorted(SUPPORTED_AUDIO))
        raise RuntimeError(
            f"No supported audio file was found in {recordings_dir}. "
            f"Supported extensions: {supported}"
        )
    return max(files, key=lambda path: path.stat().st_mtime)


def resolve_input(input_value: str | None, recordings_dir: Path) -> Path:
    path = Path(input_value).expanduser() if input_value else find_newest_recording(recordings_dir)
    path = path.resolve()
    if not path.is_file():
        raise RuntimeError(f"Audio file not found: {path}")
    if path.suffix.lower() not in SUPPORTED_AUDIO:
        raise RuntimeError(f"Unsupported audio type: {path.suffix or '(none)'}")
    return path


def choose_runtime(requested_device: str, requested_compute: str) -> tuple[str, str]:
    if requested_device != "auto":
        compute = requested_compute
        if compute == "auto":
            compute = "int8_float16" if requested_device == "cuda" else "int8"
        return requested_device, compute

    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "int8_float16" if requested_compute == "auto" else requested_compute
    except Exception:
        pass

    return "cpu", "int8" if requested_compute == "auto" else requested_compute


def render_transcript(segments: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"[{format_time(float(item['start']))} - {format_time(float(item['end']))}] {item['text']}"
        for item in segments
    ) + "\n"


def transcribe(
    recording: Path,
    model_size: str,
    language: str,
    requested_device: str,
    requested_compute: str,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Run install_windows.bat from the cloned repository "
            "or install scripts/requirements.txt in a virtual environment."
        ) from exc

    device, compute_type = choose_runtime(requested_device, requested_compute)
    language_value = None if language == "auto" else language

    print(f"Audio: {recording.name}")
    print(f"Model: {model_size}")
    print(f"Device: {device}")

    try:
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        raw_segments, info = model.transcribe(
            str(recording),
            language=language_value,
            beam_size=5,
            vad_filter=True,
        )
        raw_segments = list(raw_segments)
    except Exception:
        if device != "cuda" or requested_device == "cuda":
            raise
        print("CUDA transcription failed. Retrying on CPU.")
        device, compute_type = "cpu", "int8"
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        raw_segments, info = model.transcribe(
            str(recording),
            language=language_value,
            beam_size=5,
            vad_filter=True,
        )
        raw_segments = list(raw_segments)

    segments = [
        {
            "start": float(segment.start),
            "end": float(segment.end),
            "text": segment.text.strip(),
        }
        for segment in raw_segments
        if segment.text.strip()
    ]
    if not segments:
        raise RuntimeError("No speech was detected in the recording.")

    metadata = {
        "detected_language": str(getattr(info, "language", "")),
        "model_size": model_size,
        "device": device,
        "compute_type": compute_type,
    }
    return segments, metadata


def save_outputs(
    recording: Path,
    output_dir: Path,
    segments: list[dict[str, Any]],
    metadata: dict[str, str],
) -> tuple[Path, Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = output_dir / f"{safe_name(recording)}_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=False)

    transcript = render_transcript(segments)
    payload = {
        "source_file": recording.name,
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        **metadata,
        "segments": segments,
    }

    transcript_path = run_dir / "transcript.txt"
    segments_path = run_dir / "segments.json"
    transcript_path.write_text(transcript, encoding="utf-8")
    segments_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    shutil.copyfile(transcript_path, output_dir / "latest_transcript.txt")
    shutil.copyfile(segments_path, output_dir / "latest_segments.json")
    return run_dir, transcript_path, segments_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcribe a local recording with faster-whisper."
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Audio file. If omitted, use the newest supported file in recordings/.",
    )
    parser.add_argument("--recordings-dir", default="recordings")
    parser.add_argument("--output-dir", default="outputs")
    parser.add_argument("--model-size", default="small")
    parser.add_argument("--language", default="auto")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--compute-type", default="auto")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        recording = resolve_input(args.input, Path(args.recordings_dir))
        segments, metadata = transcribe(
            recording,
            args.model_size,
            args.language,
            args.device,
            args.compute_type,
        )
        run_dir, transcript_path, segments_path = save_outputs(
            recording,
            Path(args.output_dir),
            segments,
            metadata,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"RUN_DIRECTORY={run_dir.resolve()}")
    print(f"TRANSCRIPT_PATH={transcript_path.resolve()}")
    print(f"SEGMENTS_PATH={segments_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
