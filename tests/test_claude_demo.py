import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("claude_pii_demo", ROOT / "dpl_04_baselines/llm_zero_shot/claude_demo/claude_pii_demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class _Resp:
    def __init__(self, text):
        self.content = [type("B", (), {"text": text})()]


class _Scripted:
    """Client returning a scripted reply (simulates Claude's behaviours offline)."""
    def __init__(self, reply):
        self.reply, self.messages = reply, self

    def create(self, **kw):
        return _Resp(self.reply)


class DemoTests(unittest.TestCase):
    def test_locate_spans_basic_and_repeated(self):
        text = "call 0100 then 0100 again"
        spans = demo.locate_spans(text, [{"text": "0100", "label": "PHONE"}, {"text": "0100", "label": "PHONE"}])
        self.assertEqual([(s["start"], s["end"]) for s in spans], [(5, 9), (15, 19)])
        for s in spans:
            self.assertEqual(text[s["start"]:s["end"]], s["text"])

    def test_invented_entity_is_dropped(self):
        self.assertEqual(demo.locate_spans("hello", [{"text": "not here", "label": "PERSON"}]), [])

    def test_ask_claude_joins_text_blocks(self):
        client = _Scripted('{"entities": []}')
        self.assertEqual(demo.ask_claude(client, "m", "x"), '{"entities": []}')

    def test_fenced_reply_is_parsed(self):
        from shared.metrics.span_metrics import parse_prediction
        raw = '```json\n{"entities": [{"text": "Ahmed", "label": "PERSON"}]}\n```'
        ents, _ = parse_prediction(raw)
        self.assertEqual(ents[0]["text"], "Ahmed")

    def test_dry_run_end_to_end_and_safety_gate(self):
        import subprocess, sys, tempfile
        script = str(ROOT / "dpl_04_baselines/llm_zero_shot/claude_demo/claude_pii_demo.py")
        with tempfile.TemporaryDirectory() as tmp:
            ok = subprocess.run([sys.executable, script, "--dry-run", "--n", "5", "--out", f"{tmp}/o.jsonl"], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("DRY RUN", ok.stdout)
            self.assertEqual(len((Path(tmp) / "o.jsonl").read_text(encoding="utf-8").strip().splitlines()), 5)
            blocked = subprocess.run([sys.executable, script, "--n", "1"], capture_output=True, text=True)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("confirm-synthetic", blocked.stderr)


if __name__ == "__main__":
    unittest.main()
