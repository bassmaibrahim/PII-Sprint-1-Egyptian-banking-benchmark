import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dpl_01_lora_prep" / "data"))
sys.path.insert(0, str(ROOT / "dpl_01_lora_prep" / "scripts"))

import generate_dataset as gd  # noqa: E402
import convert_to_llamafactory as conv  # noqa: E402
from shared.data_utils.checksums import luhn_valid  # noqa: E402
from shared.data_utils.spans import to_ascii_digits, validate_example  # noqa: E402
from shared.schemas.labels import DIALECTS, ENTITY_LABELS  # noqa: E402


def _generate(seed=7, n=(60, 20, 20), weights=None):
    with tempfile.TemporaryDirectory() as tmp:
        args = ["--out-dir", tmp, "--seed", str(seed), "--n-train", str(n[0]), "--n-val", str(n[1]), "--n-test", str(n[2])]
        if weights:
            args += ["--dialect-weights", weights]
        assert gd.main(args) == 0
        out = {}
        for s in ("train", "validation", "test"):
            out[s] = [json.loads(l) for l in (Path(tmp) / f"{s}.jsonl").read_text(encoding="utf-8").splitlines()]
        out["files"] = {s: (Path(tmp) / f"{s}.jsonl").read_bytes() for s in ("train", "validation", "test")}
        return out


class GenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = _generate()

    def test_all_spans_valid(self):
        for s in ("train", "validation", "test"):
            for ex in self.data[s]:
                self.assertEqual(validate_example(ex), [], ex)

    def test_determinism(self):
        again = _generate()
        self.assertEqual(self.data["files"], again["files"])

    def test_seed_changes_output(self):
        self.assertNotEqual(self.data["files"]["train"], _generate(seed=8)["files"]["train"])

    def test_template_disjoint_splits(self):
        ids = {s: {e["template_id"] for e in self.data[s]} for s in ("train", "validation", "test")}
        self.assertFalse(ids["train"] & ids["validation"])
        self.assertFalse(ids["train"] & ids["test"])
        self.assertFalse(ids["validation"] & ids["test"])

    def test_leakage_checker_detects_shared_text(self):
        a = [dict(self.data["train"][0])]
        b = [dict(self.data["train"][0], template_id="other")]
        self.assertFalse(gd.check_leakage({"a": a, "b": b})["ok"])

    def test_all_labels_in_every_split(self):
        for s in ("train", "validation", "test"):
            self.assertEqual({e["label"] for ex in self.data[s] for e in ex["entities"]}, set(ENTITY_LABELS))

    def test_dialects_and_negatives_present(self):
        for s in ("train", "validation", "test"):
            self.assertEqual({e["dialect"] for e in self.data[s]}, set(DIALECTS))
            self.assertTrue(any(not e["entities"] for e in self.data[s]))

    def test_configurable_dialect_distribution(self):
        d = _generate(n=(100, 20, 20), weights="egyptian_arabic=0.7,msa=0.1,english=0.1,franco_arabic=0.1")
        n_egy = sum(e["dialect"] == "egyptian_arabic" for e in d["train"])
        self.assertEqual(n_egy, 70)

    def test_card_luhn_and_safety_markers(self):
        for s in ("train", "validation", "test"):
            for ex in self.data[s]:
                for e in ex["entities"]:
                    v = to_ascii_digits(e["text"])
                    if e["label"] == "CARD":
                        digits = re.sub(r"\D", "", v)
                        self.assertTrue(luhn_valid(digits)); self.assertTrue(digits.startswith("0000"))
                    if e["label"] == "IBAN":
                        self.assertTrue(v.replace(" ", "").startswith("EG00"))
                    if e["label"] == "NATIONAL_ID":
                        digits = re.sub(r"\D", "", v)
                        self.assertEqual(len(digits), 14); self.assertEqual(digits[7:9], "00")
                    if e["label"] == "EMAIL":
                        self.assertRegex(v, r"@example\.(com|org|net)$")

    def test_conversion_roundtrip(self):
        ex = self.data["test"][0]
        rec = {"instruction": conv.INSTRUCTION, "input": ex["text"], "output": conv.build_output(ex["entities"])}
        self.assertEqual(conv.validate_record(ex, rec), [])
        parsed = json.loads(rec["output"])
        self.assertEqual(len(parsed["entities"]), len(ex["entities"]))

    def test_conversion_detects_bad_span(self):
        ex = {"text": "abc def", "entities": [{"start": 0, "end": 3, "label": "PERSON", "text": "abc"}]}
        rec = {"instruction": "x", "input": "abc def",
               "output": json.dumps({"entities": [{"text": "abc", "start": 1, "end": 4, "label": "PERSON"}]})}
        self.assertTrue(conv.validate_record(ex, rec))
        rec["output"] = "{not json"
        self.assertTrue(any("malformed" in e for e in conv.validate_record(ex, rec)))


if __name__ == "__main__":
    unittest.main()
