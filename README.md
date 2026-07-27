# Local Audio to Codex

A local-first Windows workflow that turns meeting recordings and voice memos into timestamped transcripts, structured JSON, and Codex-ready source material.

```text
recording -> local faster-whisper transcription -> transcript + JSON -> Codex -> useful work
```

Drop in an audio file, run one Windows launcher, and ask Codex to turn the transcript into a meeting summary, decisions, action items, a follow-up email, a test script, or a structured report.

## What it does

- Transcribes audio locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- Supports MP3, WAV, M4A, MP4, AAC, FLAC, OGG, and WMA files.
- Automatically uses the newest file in `recordings/` when no path is supplied.
- Uses a CUDA GPU when available and falls back to CPU automatically.
- Writes a timestamped transcript and machine-readable segment JSON.
- Includes a Codex skill that turns the transcript into faithful, structured follow-up work.
- Keeps recordings, transcripts, generated outputs, and local environments out of Git.

## Privacy boundary

The source audio is processed locally by faster-whisper and is not sent to a transcription API.

When you ask Codex to analyze the transcript, the transcript text is processed through your configured Codex environment. This project is local-first, not a claim that the complete Codex analysis step is offline. Review your account and organization policies before processing sensitive material.

## Requirements

- Windows 10 or 11
- Python 3.11 recommended; Python 3.12 is also supported by the launcher
- Internet access for the first dependency and Whisper model download
- Enough free disk space for the selected Whisper model

No OpenAI API key is required. The transcription step does not call the OpenAI API.

## Quick start

1. Clone or download this repository.
2. Double-click `install_windows.bat` once.
3. Put a recording in `recordings/`.
4. Double-click `run_windows.bat`.
5. Open `outputs/latest_transcript.txt` or ask Codex to analyze it.

The default model is `small`. The first run downloads the model, so it takes longer than later runs.

## Install the Codex skill from GitHub

Paste this into Codex:

```text
Use $skill-installer to install the skill from https://github.com/zhaoxuandong001-alt/local-audio-to-codex/tree/main/skills/local-audio-to-codex
```

On the next turn, invoke it directly:

```text
Use $local-audio-to-codex to transcribe my latest recording and create a meeting summary with action items.
```

The repository also includes a skills-only plugin manifest under `.codex-plugin/` for plugin packaging and distribution.

## Command-line use

After running the installer:

```powershell
.\.venv\Scripts\python.exe .\skills\local-audio-to-codex\scripts\transcribe.py "C:\path\to\meeting.m4a" --output-dir .\outputs
```

Useful options:

```text
--model-size tiny.en   quick English test
--model-size small     default balance
--model-size medium    higher accuracy, slower
--language en          force a known language
--device cpu           force CPU
--device cuda          force NVIDIA CUDA
```

Run `transcribe.py --help` for the full interface.

## Output

Each run creates a timestamped directory:

```text
outputs/
├── latest_transcript.txt
├── latest_segments.json
└── recording_YYYYMMDD_HHMMSS/
    ├── transcript.txt
    └── segments.json
```

The JSON contains the source filename, detected language, model, device, timestamps, and transcript segments. It intentionally stores only the source filename, not the original absolute path.

## Example Codex requests

```text
Summarize this meeting and list decisions, owners, deadlines, and open questions.
```

```text
Turn this voice memo into a concise follow-up email. Separate facts from recommendations.
```

```text
Create a phone-ready test script from this onboarding transcript.
```

## Current limitations

- Version 0.1 is focused on Windows.
- Automatic speaker identification is not included yet.
- Speech recognition can mishear names, numbers, and specialist terms.
- Codex should not guess missing owners, deadlines, or speaker identities.
- Processing time depends heavily on recording length, model size, CPU, and GPU.

## Project origin

This workflow grew from a practical need: turn ordinary phone recordings and meetings into useful operational documents without manually replaying the entire recording. Real-world outputs included meeting summaries, task lists, inspection notes, onboarding references, email drafts, and test scripts. Public examples in this repository are synthetic; no private recordings or company transcripts are included.

## License

MIT License. See [LICENSE](LICENSE).
