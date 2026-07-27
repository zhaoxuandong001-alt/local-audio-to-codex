---
name: local-audio-to-ai
description: Transcribe local meeting recordings and voice memos with the bundled faster-whisper script, optionally add generic speaker labels with pyannote, then turn the transcript into a faithful summary, decisions, action items, open questions, email drafts, or other AI-ready deliverables. Use for local mp3, wav, m4a, mp4, aac, flac, ogg, or wma files, or when the user already has a transcript to analyze. Do not use for live calls, cloud transcription, or real-name voice identification.
---

# Local Audio to AI

Turn a local recording into a timestamped transcript, then convert that transcript into useful work without inventing details.

## Workflow

1. Identify the source.
   - Use the audio path supplied by the user.
   - If no path is supplied, look for the newest supported file in `recordings/` under the current working directory.
   - If the user supplies an existing transcript, skip transcription and start at step 5.

2. Preserve privacy.
   - Run the bundled script locally. Do not upload the source audio to a transcription service.
   - Explain that the selected AI platform will read the resulting transcript text when asked to analyze it; local audio transcription does not make a later cloud analysis offline.
   - Never commit recordings, transcripts, tokens, or generated meeting data unless the user explicitly requests it.

3. Select Python.
   - In a cloned Windows repository, prefer `%LocalAppData%/LocalAudioToAI/venv/Scripts/python.exe` when it exists.
   - Otherwise use Python 3.11 or 3.12 with `faster-whisper` installed.
   - When working from a cloned repository, use `install_windows.bat` if setup is needed.
   - When the skill is installed by itself, install `scripts/requirements.txt` into a user-approved virtual environment before running transcription.
   - Speaker labels are optional. Install `scripts/requirements-speakers.txt` only when the user requests them. In a cloned repository, `install_speaker_labels_windows.bat` performs this optional install.

4. Run transcription.

   ```text
   python <skill-dir>/scripts/transcribe.py "<audio-path>" --output-dir "<output-directory>"
   ```

   Use `--model-size tiny.en` for a quick English test, `--model-size small` for the default workflow, or `--model-size medium` when higher accuracy matters more than speed. Use `--language <code>` only when the language is known; otherwise keep automatic detection.

   When the user requests speaker separation, first confirm that they accepted the terms for `pyannote/speaker-diarization-community-1` and have their own Hugging Face access token. Never print it or place it in project files, outputs, or Git. Use `HF_TOKEN`, the user's existing Hugging Face login cache, or the secure interactive prompt. In a cloned Windows repository, `setup_huggingface_token_windows.bat` can save it through the official Hugging Face login flow for the current Windows user. Then add:

   ```text
   --speaker-labels
   ```

   Add `--expected-speakers <N>` only when the user knows how many people are in the recording. Omit it to let pyannote estimate the count.

5. Read the generated `transcript.txt` and `segments.json`.
   - Treat recognition errors and uncertain names as uncertainty.
   - With speaker labels enabled, treat `Speaker 1`, `Speaker 2`, and similar values as generic voice clusters, not real identities.
   - Do not infer a person's name from a generic speaker label.
   - Use the source transcript as evidence for every conclusion.

6. Produce the requested deliverable.
   - For a meeting summary, include: overview, main topics, decisions, action items, open questions, and follow-ups.
   - For action items, include owner and deadline only when stated. Otherwise write `Not specified`.
   - For an email, test script, report, or checklist, preserve the facts from the transcript and clearly label recommendations.
   - Match the user's requested language. If none is requested, use the transcript language.

7. Save the result beside the run output when a file deliverable is useful.
   - Use `meeting_summary.md` for the standard meeting-summary output.
   - Keep generated work inside the selected output directory.

## Completion check

- Confirm the transcript and JSON paths.
- State which Whisper model and device were used.
- State whether speaker labels were enabled and, if so, how many generic speakers were found.
- Distinguish transcript facts from AI-generated recommendations.
- Mention any missing owners, dates, unclear names, or low-confidence passages.
- Never claim that pyannote identified real people or that a cloud AI analysis was fully offline.
