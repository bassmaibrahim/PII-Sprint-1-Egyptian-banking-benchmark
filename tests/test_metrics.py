import json
import unittest

from shared.metrics.span_metrics import evaluate, parse_prediction

TEXT = "My name is Ahmed and my account number is 123456789012."
GOLD = [{"start": 11, "end": 16, "label": "PERSON", "text": "Ahmed"},
        {"start": 42, "end": 54, "label": "ACCOUNT", "text": "123456789012"}]


def _ex():
    return {"text": TEXT, "entities": GOLD, "dialect": "english"}


class MetricTests(unittest.TestCase):
    def test_spec_example_offsets_are_correct(self):
        for e in GOLD:
            self.assertEqual(TEXT[e["start"]:e["end"]], e["text"])

    def test_perfect_prediction(self):
        m = evaluate([_ex()], [json.dumps({"entities": GOLD})])
        self.assertEqual(m["exact"]["micro"]["f1"], 1.0)
        self.assertEqual(m["invalid_json_rate_strict"], 0.0)
        self.assertEqual(m["span_validity_rate"], 1.0)

    def test_wrong_offsets_exact_vs_text(self):
        bad = [dict(GOLD[1], start=41, end=53)]
        m = evaluate([_ex()], [json.dumps({"entities": bad})])
        self.assertEqual(m["exact"]["micro"]["tp"], 0)
        self.assertEqual(m["text"]["micro"]["tp"], 1)
        self.assertEqual(m["span_validity_rate"], 0.0)

    def test_invalid_json_counts_as_misses(self):
        m = evaluate([_ex()], ["Sure! Here are the entities"])
        self.assertEqual(m["invalid_json_rate_lenient"], 1.0)
        self.assertEqual(m["exact"]["micro"]["fn"], 2)
        self.assertEqual(m["exact"]["micro"]["recall"], 0.0)

    def test_fenced_json_is_lenient_ok_strict_bad(self):
        raw = "```json\n" + json.dumps({"entities": GOLD}) + "\n```"
        ents, strict = parse_prediction(raw)
        self.assertEqual(len(ents), 2)
        self.assertFalse(strict)
        m = evaluate([_ex()], [raw])
        self.assertEqual(m["invalid_json_rate_strict"], 1.0)
        self.assertEqual(m["invalid_json_rate_lenient"], 0.0)

    def test_false_positive_and_label_error(self):
        pred = [dict(GOLD[0], label="ACCOUNT"), GOLD[1]]
        m = evaluate([_ex()], [json.dumps({"entities": pred})])
        self.assertEqual(m["exact"]["micro"]["tp"], 1)
        self.assertEqual(m["exact"]["micro"]["fp"], 1)
        self.assertEqual(m["exact"]["micro"]["fn"], 1)

    def test_no_pii_example_empty_prediction(self):
        m = evaluate([{"text": "hello", "entities": [], "dialect": "english"}], ['{"entities": []}'])
        self.assertEqual(m["example_exact_match_rate"], 1.0)

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            evaluate([_ex()], [])


if __name__ == "__main__":
    unittest.main()
