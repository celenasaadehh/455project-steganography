"""Runs the question-assistant check (ask_questions.js) with Node.js. Skipped if Node is not installed."""
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class AskAssistantTest(unittest.TestCase):
    def test_questions_get_the_right_answer(self):
        run = subprocess.run(["node", str(HERE / "ask_questions.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
