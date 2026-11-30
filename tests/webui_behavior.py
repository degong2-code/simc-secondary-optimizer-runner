"""Run complete production browser script in a small deterministic Node VM.

This is a component test, not a real browser. Mock only browser/service
boundaries; do not read source snippets to decide whether behavior passed.
"""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run_web_behavior(test, script):
    node = shutil.which("node")
    if node is None:
        test.skipTest("Node unavailable")
    result = subprocess.run(
        [node, str(ROOT / "tests/webui_behavior_harness.js"),
         str(ROOT / "runner/webui/app.js")],
        cwd=ROOT, input=script, capture_output=True, text=True, encoding="utf8",
        errors="replace", timeout=20)
    test.assertEqual(result.returncode, 0, result.stderr)
