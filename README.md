# Audio to Brief

A local-first Windows workflow that turns meeting recordings and voice memos into timestamped transcripts, optional speaker-labelled conversations, structured briefs, decisions, and action items.

```text
recording -> local faster-whisper -> optional pyannote speaker labels -> transcript + JSON -> brief + decisions + action items
```

Drop in an audio file, run one Windows launcher, then turn the transcript into a concise brief with ChatGPT, Claude, Gemini, Codex, a local model, or your own AI automation.

## What it does

- Transcribes audio locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- Supports MP3, WAV, M4A, MP4, AAC, FLAC, OGG, and WMA files.
- Automatically uses the newest file in `recordings/` when no path is supplied.
- Uses a CUDA GPU when available and falls back to CPU automatically.
- Optionally adds generic `Speaker 1`, `Speaker 2`, ... labels with pyannote.
- Writes a timestamped plain-text transcript and machine-readable JSON.
- Produces platform-neutral files that can be used with hosted AI services, local models, or custom workflows.
- Includes an optional Codex skill integration without making Codex a requirement.
- Keeps recordings, transcripts, generated outputs, and local environments out of Git.

## Privacy boundary

The source audio is processed locally by faster-whisper and, when enabled, pyannote. It is not sent to a transcription API. The optional Hugging Face token is used to download the pyannote model and is not written to output files by this project.

If you upload or paste a transcript into an AI platform, that platform processes the transcript under its own account, retention, and privacy policies. You can keep the analysis local by using the generated text or JSON with a local model instead.

## Requirements

- Windows 10 or 11
- Python 3.11 recommended; Python 3.12 is also supported by the launcher
- Internet access for the first dependency and Whisper model download
- Enough free disk space for the selected Whisper model

Optional speaker labels also require a free Hugging Face account, acceptance of the Community-1 model terms, and a Hugging Face access token. The optional install is much larger because pyannote uses PyTorch.

No OpenAI API key or AI-platform account is required for transcription.

## Quick start

1. Clone or download this repository.
2. Double-click `install_windows.bat` once.
3. Put a recording in `recordings/`.
4. Double-click `run_windows.bat`.
5. Open `outputs/latest_transcript.txt` or provide it to your preferred AI tool.

The default model is `small`. The first run downloads the model, so it takes longer than later runs.

## Optional speaker labels

The normal install stays lightweight and does not install or run pyannote. To add generic speaker labels:

1. Complete the normal installation above.
2. Accept the terms for [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1).
3. Create a [Hugging Face user access token](https://huggingface.co/settings/tokens) with permission to download the model.
4. Double-click `install_speaker_labels_windows.bat` once.
5. Double-click `setup_huggingface_token_windows.bat` once and paste the token when prompted. The input is hidden and saved by Hugging Face for the current Windows user.
6. Put the recording in `recordings/`, then double-click `run_with_speakers_windows.bat`.

The equivalent PowerShell command is:

```powershell
.\run_windows.bat --speaker-labels
```

The script checks `HF_TOKEN`, the Hugging Face login cache, and then a secure interactive prompt. When the number of people is known, supply it for more predictable diarization:

```powershell
.\run_windows.bat --speaker-labels --expected-speakers 2
```

Without `--speaker-labels`, transcription behaves exactly like the base faster-whisper workflow. Speaker labels distinguish voices; they do not determine anyone's real name.

## Use with any AI platform

The output is ordinary UTF-8 text and JSON, so there is no required AI vendor or SDK. You can:

- upload `outputs/latest_transcript.txt` to an AI chat or workspace;
- paste selected passages into a prompt;
- send `outputs/latest_segments.json` through your preferred platform's API;
- analyze either file with a local model; or
- use the transcript directly without any AI analysis.

Example prompts:

```text
Summarize this meeting and list decisions, owners, deadlines, and open questions.
```

```text
Turn this voice memo into a concise follow-up email. Separate facts from recommendations.
```

```text
Create a phone-ready test script from this onboarding transcript.
```

## Optional Codex integration

The core transcription workflow does not require Codex. Codex users can optionally install the bundled skill from GitHub:

```text
Use $skill-installer to install the skill from https://github.com/zhaoxuandong001-alt/audio-to-brief/tree/main/skills/audio-to-brief
```

On the next turn, invoke it directly:

```text
Use $audio-to-brief to transcribe my latest recording and create a meeting brief with action items.
```

The repository also includes a skills-only manifest under `.codex-plugin/` for optional Codex plugin packaging.

## Command-line use

After running the installer, the tool environment is stored outside OneDrive to avoid Windows path-length and sync problems:

```powershell
& "$env:LocalAppData\AudioToBrief\venv\Scripts\python.exe" .\skills\audio-to-brief\scripts\transcribe.py "C:\path\to\meeting.m4a" --output-dir .\outputs
```

Useful options:

```text
--model-size tiny.en   quick English test
--model-size small     default balance
--model-size medium    higher accuracy, slower
--language en          force a known language
--device cpu           force CPU
--device cuda          force NVIDIA CUDA
--speaker-labels       add optional generic speaker labels
--expected-speakers 2  tell pyannote the known speaker count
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

The JSON contains the source filename, detected language, model, device, timestamps, and transcript segments. When speaker labels are enabled, it also records the generic label for each segment, speaker count, pyannote model, and diarization device. It intentionally stores only the source filename, not the original absolute path or Hugging Face token.

When the bundled Skill prepares a standard meeting deliverable, it saves `meeting_brief.md` beside that run's transcript and JSON.

## Current limitations

- Version 0.4 is focused on Windows.
- Speaker diarization is optional and may make mistakes, especially with overlapping speech, short turns, or similar voices.
- Generic speaker labels do not identify people's real names.
- Speech recognition can mishear names, numbers, and specialist terms.
- AI tools should not guess missing owners, deadlines, or speaker identities.
- Processing time depends heavily on recording length, model size, CPU, and GPU.

## Project origin

This workflow grew from a practical need: turn ordinary phone recordings and meetings into useful operational documents without manually replaying the entire recording. Real-world outputs included meeting summaries, task lists, inspection notes, onboarding references, email drafts, and test scripts. Public examples in this repository are synthetic; no private recordings or company transcripts are included.

## License

MIT License. See [LICENSE](LICENSE).
