import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dpl_01_lora_prep" / "scripts"))
import generate_report as gr  # noqa: E402


class ReportTests(unittest.TestCase):
    def test_missing_results_are_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = gr.collect(Path(tmp))
            self.assertIn("NOT_RUN", gr.table(data))
            self.assertEqual(gr.observations(data), [f"{gr.NA}: no results available yet."])

    def test_numbers_flow_through_and_failed_run_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name, f1 in (("base", 0.1), ("lora", 0.7)):
                (tmp / name).mkdir()
                m = {"exact": {"micro": {"precision": f1, "recall": f1, "f1": f1}},
                     "text": {"micro": {"f1": f1}}}
                (tmp / name / "metrics.json").write_text(json.dumps(m))
            (tmp / "full").mkdir()
            (tmp / "full" / "run_status.json").write_text(json.dumps({"status": "FAILED_RESOURCE_LIMIT"}))
            data = gr.collect(tmp)
            self.assertIn("0.700", gr.table(data))
            obs = " ".join(gr.observations(data))
            self.assertIn("FAILED_RESOURCE_LIMIT", obs)
            self.assertIn("+0.600", obs)


if __name__ == "__main__":
    unittest.main()
