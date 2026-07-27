from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest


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


if __name__ == "__main__":
    unittest.main()
