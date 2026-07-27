from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "local-audio-to-codex"
    / "scripts"
    / "transcribe.py"
)
SPEC = importlib.util.spec_from_file_location("local_audio_transcribe", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TranscribeHelpersTest(unittest.TestCase):
    def test_format_time(self) -> None:
        self.assertEqual(MODULE.format_time(3661.9), "01:01:01")

    def test_safe_name(self) -> None:
        self.assertEqual(MODULE.safe_name(Path("Team Meeting 01.m4a")), "Team_Meeting_01")
        self.assertEqual(MODULE.safe_name(Path("会议.m4a")), "recording")

    def test_find_newest_recording(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            older = root / "older.wav"
            newer = root / "newer.m4a"
            ignored = root / "notes.txt"
            older.write_bytes(b"old")
            newer.write_bytes(b"new")
            ignored.write_text("ignore", encoding="utf-8")
            os.utime(older, (1, 1))
            os.utime(newer, (2, 2))
            self.assertEqual(MODULE.find_newest_recording(root), newer)

    def test_render_transcript(self) -> None:
        rendered = MODULE.render_transcript(
            [{"start": 0.0, "end": 2.5, "text": "Hello world."}]
        )
        self.assertEqual(rendered, "[00:00:00 - 00:00:02] Hello world.\n")

    def test_render_transcript_with_speaker(self) -> None:
        rendered = MODULE.render_transcript(
            [
                {
                    "start": 0.0,
                    "end": 2.5,
                    "speaker": "Speaker 1",
                    "text": "Hello world.",
                }
            ]
        )
        self.assertEqual(
            rendered,
            "[00:00:00 - 00:00:02] Speaker 1: Hello world.\n",
        )

    def test_pick_speaker_uses_most_overlap(self) -> None:
        turns = [(0.0, 1.0, "raw-a"), (1.0, 4.0, "raw-b")]
        segment = {"start": 0.5, "end": 3.0, "text": "Mixed segment"}
        self.assertEqual(MODULE.pick_speaker(segment, turns), "raw-b")

    def test_apply_speaker_labels_numbers_first_appearance(self) -> None:
        segments = [
            {"start": 0.0, "end": 1.0, "text": "First"},
            {"start": 2.0, "end": 3.0, "text": "Second"},
            {"start": 4.0, "end": 5.0, "text": "Third"},
        ]
        turns = [
            (0.0, 1.0, "cluster-b"),
            (2.0, 3.0, "cluster-a"),
            (4.0, 5.0, "cluster-b"),
        ]
        labeled, speaker_count = MODULE.apply_speaker_labels(segments, turns)
        self.assertEqual(speaker_count, 2)
        self.assertEqual(
            [item["speaker"] for item in labeled],
            ["Speaker 1", "Speaker 2", "Speaker 1"],
        )
        self.assertNotIn("speaker", segments[0])

    def test_hugging_face_token_prefers_environment(self) -> None:
        with mock.patch.dict(os.environ, {"HF_TOKEN": "test-token"}, clear=True):
            self.assertEqual(MODULE.get_hugging_face_token(), "test-token")

    def test_hugging_face_token_uses_login_cache(self) -> None:
        with (
            mock.patch.dict(os.environ, {}, clear=True),
            mock.patch("huggingface_hub.get_token", return_value="cached-token"),
        ):
            self.assertEqual(MODULE.get_hugging_face_token(), "cached-token")


if __name__ == "__main__":
    unittest.main()
