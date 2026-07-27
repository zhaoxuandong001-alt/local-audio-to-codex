from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
from typing import Any


SUPPORTED_AUDIO = {".mp3", ".wav", ".m4a", ".mp4", ".aac", ".flac", ".ogg", ".wma"}
DIARIZATION_MODEL = "pyannote/speaker-diarization-community-1"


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
    lines = []
    for item in segments:
        speaker = str(item.get("speaker", "")).strip()
        prefix = f"{speaker}: " if speaker else ""
        lines.append(
            f"[{format_time(float(item['start']))} - "
            f"{format_time(float(item['end']))}] {prefix}{item['text']}"
        )
    return "\n".join(lines) + "\n"


def transcribe(
    recording: Path,
    model_size: str,
    language: str,
    requested_device: str,
    requested_compute: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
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
        "speaker_labels": False,
    }
    return segments, metadata


def get_hugging_face_token() -> str:
    token = (
        os.environ.get("HF_TOKEN")
        or os.environ.get("HUGGINGFACE_TOKEN")
        or ""
    ).strip()
    if token:
        return token
    try:
        from huggingface_hub import get_token

        token = (get_token() or "").strip()
    except ImportError:
        token = ""
    if token:
        return token
    if sys.stdin.isatty():
        token = getpass.getpass("Hugging Face access token (input hidden): ").strip()
        if token:
            return token
    raise RuntimeError(
        "Speaker labels require a Hugging Face access token. Accept the model terms, "
        "then set HF_TOKEN or run this command in an interactive terminal."
    )


def load_audio_for_diarization(recording: Path) -> dict[str, Any]:
    try:
        import imageio_ffmpeg
        import soundfile as sf
        import torch
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "Optional speaker-label dependencies are missing or incompatible. "
            "Run install_speaker_labels_windows.bat first."
        ) from exc

    with tempfile.TemporaryDirectory(prefix="local-audio-to-codex-") as temp_dir:
        wav_path = Path(temp_dir) / "audio_16k_mono.wav"
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(recording),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(wav_path),
        ]
        try:
            subprocess.run(
                command,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or "unknown ffmpeg error").strip()
            raise RuntimeError(f"Could not prepare audio for speaker labels: {detail}") from exc

        samples, sample_rate = sf.read(
            str(wav_path),
            dtype="float32",
            always_2d=True,
        )

    if samples.size == 0:
        raise RuntimeError("The recording contained no audio samples for speaker labeling.")
    waveform = torch.from_numpy(samples[:, 0]).unsqueeze(0)
    return {"waveform": waveform, "sample_rate": sample_rate}


def extract_speaker_turns(annotation: Any) -> list[tuple[float, float, str]]:
    turns = [
        (float(turn.start), float(turn.end), str(speaker))
        for turn, _, speaker in annotation.itertracks(yield_label=True)
        if float(turn.end) - float(turn.start) >= 0.05
    ]
    if not turns:
        raise RuntimeError("No speaker turns were detected.")
    return turns


def pick_speaker(
    segment: dict[str, Any],
    turns: list[tuple[float, float, str]],
) -> str:
    start = float(segment["start"])
    end = max(float(segment["end"]), start + 0.1)
    scores: dict[str, float] = {}
    for turn_start, turn_end, speaker in turns:
        overlap = max(0.0, min(end, turn_end) - max(start, turn_start))
        if overlap:
            scores[speaker] = scores.get(speaker, 0.0) + overlap
    if scores:
        return max(scores.items(), key=lambda item: item[1])[0]

    midpoint = (start + end) / 2
    return min(
        turns,
        key=lambda item: min(abs(midpoint - item[0]), abs(midpoint - item[1])),
    )[2]


def apply_speaker_labels(
    segments: list[dict[str, Any]],
    turns: list[tuple[float, float, str]],
) -> tuple[list[dict[str, Any]], int]:
    speaker_map: dict[str, str] = {}
    labeled_segments = []
    for segment in segments:
        raw_speaker = pick_speaker(segment, turns)
        if raw_speaker not in speaker_map:
            speaker_map[raw_speaker] = f"Speaker {len(speaker_map) + 1}"
        labeled_segments.append({**segment, "speaker": speaker_map[raw_speaker]})
    return labeled_segments, len(speaker_map)


def diarize(
    recording: Path,
    expected_speakers: int,
) -> tuple[list[tuple[float, float, str]], str]:
    token = get_hugging_face_token()
    try:
        import torch

        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"\s*torchcodec is not installed correctly",
                category=UserWarning,
            )
            from pyannote.audio import Pipeline
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "Optional speaker-label dependencies are missing or incompatible. "
            "Run install_speaker_labels_windows.bat first."
        ) from exc

    print(f"Speaker model: {DIARIZATION_MODEL}")
    audio = load_audio_for_diarization(recording)
    try:
        pipeline = Pipeline.from_pretrained(DIARIZATION_MODEL, token=token)
    except Exception as exc:
        raise RuntimeError(
            "The pyannote model could not be downloaded. Confirm that the Community-1 "
            "model terms are accepted and that the Hugging Face token has read access."
        ) from exc
    if pipeline is None:
        raise RuntimeError(
            "The pyannote model could not be loaded. Confirm that you accepted its "
            "Hugging Face terms and that HF_TOKEN is valid."
        )

    diarization_device = "cuda" if torch.cuda.is_available() else "cpu"
    if diarization_device == "cuda":
        pipeline.to(torch.device("cuda"))
    print(f"Speaker device: {diarization_device}")

    options = {"num_speakers": expected_speakers} if expected_speakers else {}
    result = pipeline(audio, **options)
    annotation = getattr(result, "exclusive_speaker_diarization", None)
    if annotation is None:
        annotation = getattr(result, "speaker_diarization", result)
    return extract_speaker_turns(annotation), diarization_device


def save_outputs(
    recording: Path,
    output_dir: Path,
    segments: list[dict[str, Any]],
    metadata: dict[str, Any],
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
    parser.add_argument(
        "--speaker-labels",
        action="store_true",
        help="Add optional pyannote Speaker 1, Speaker 2, ... labels.",
    )
    parser.add_argument(
        "--expected-speakers",
        type=int,
        default=0,
        metavar="N",
        help="Known speaker count for pyannote; requires --speaker-labels.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.expected_speakers < 0:
            raise RuntimeError("--expected-speakers cannot be negative.")
        if args.expected_speakers and not args.speaker_labels:
            raise RuntimeError("--expected-speakers requires --speaker-labels.")
        recording = resolve_input(args.input, Path(args.recordings_dir))
        segments, metadata = transcribe(
            recording,
            args.model_size,
            args.language,
            args.device,
            args.compute_type,
        )
        if args.speaker_labels:
            print("Detecting speakers...")
            turns, diarization_device = diarize(recording, args.expected_speakers)
            segments, speaker_count = apply_speaker_labels(segments, turns)
            metadata.update(
                {
                    "speaker_labels": True,
                    "speaker_count": speaker_count,
                    "diarization_model": DIARIZATION_MODEL,
                    "diarization_device": diarization_device,
                }
            )
            print(f"Speaker labels added: {speaker_count} speaker(s)")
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
