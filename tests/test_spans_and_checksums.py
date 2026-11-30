import unittest

from shared.data_utils.checksums import luhn_check_digit, luhn_valid
from shared.data_utils.spans import find_overlaps, to_arabic_indic, to_ascii_digits, validate_entity, validate_example


class SpanTests(unittest.TestCase):
    def test_valid_entity(self):
        text = "My name is Ahmed"
        self.assertEqual(validate_entity(text, {"start": 11, "end": 16, "label": "PERSON", "text": "Ahmed"}), [])

    def test_text_mismatch(self):
        errs = validate_entity("My name is Ahmed", {"start": 10, "end": 15, "label": "PERSON", "text": "Ahmed"})
        self.assertTrue(any("mismatch" in e for e in errs))

    def test_out_of_range_and_empty(self):
        for s, e in [(-1, 3), (3, 3), (0, 99)]:
            self.assertTrue(validate_entity("abc", {"start": s, "end": e, "label": "PERSON", "text": "a"}))

    def test_unknown_label(self):
        self.assertTrue(validate_entity("abc", {"start": 0, "end": 1, "label": "FOO", "text": "a"}))

    def test_exclusive_end_arabic(self):
        text = "اسمي أحمد"
        ent = {"start": 5, "end": 9, "label": "PERSON", "text": "أحمد"}
        self.assertEqual(validate_entity(text, ent), [])

    def test_overlap_detection(self):
        ents = [{"start": 0, "end": 5}, {"start": 4, "end": 8}]
        self.assertEqual(len(find_overlaps(ents)), 1)
        self.assertEqual(find_overlaps([{"start": 0, "end": 4}, {"start": 4, "end": 8}]), [])

    def test_validate_example_overlap(self):
        ex = {"text": "abcdefgh", "entities": [
            {"start": 0, "end": 5, "label": "PERSON", "text": "abcde"},
            {"start": 4, "end": 8, "label": "ACCOUNT", "text": "efgh"}]}
        self.assertIn("overlapping entities", validate_example(ex))

    def test_digit_conversion_roundtrip(self):
        self.assertEqual(to_ascii_digits(to_arabic_indic("0123456789")), "0123456789")

    def test_luhn(self):
        self.assertTrue(luhn_valid("4539578763621486"))  # well-known public test-style number
        self.assertFalse(luhn_valid("4539578763621487"))
        body = "000012345678901"
        self.assertTrue(luhn_valid(body + luhn_check_digit(body)))


if __name__ == "__main__":
    unittest.main()
