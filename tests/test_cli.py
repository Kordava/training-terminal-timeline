"""Verify training-terminal-timeline through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
import struct
import time


def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["training-terminal-timeline", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_speed_changes_delays_and_preserves_bytes(self):
        """Confirm the calculated delays and real output runtime at two speeds."""
        with tempfile.TemporaryDirectory() as work:
            recording = Path(work) / "lesson.ttyrec"
            payloads = [b"open\n", b"copy\n", b"done\n"]
            recording.write_bytes(b"".join(struct.pack("<III", 7, t, len(data)) + data
                                           for t, data in zip([0, 300000, 700000], payloads)))
            durations = []
            for speed, delays in [("1", [0, .3, .4]), ("2", [0, .15, .2])]:
                started = time.monotonic()
                replay = command(recording, "--speed", speed, "--timing")
                durations.append(time.monotonic() - started)
                self.assertEqual(replay.stdout, "open\ncopy\ndone\n")
                self.assertEqual([float(item) for item in replay.stderr.splitlines()], delays)
            self.assertGreaterEqual(durations[0], .7)
            self.assertGreaterEqual(durations[1], .35)
            self.assertGreater(durations[0] - durations[1], .15)
        print("open, copy, done; planned gaps 0.30/0.40 s at 1× and 0.15/0.20 s at 2×.")


if __name__ == "__main__":
    unittest.main()
