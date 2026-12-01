import json
import subprocess
import sys
import unittest
from pathlib import Path

from shared.data_utils.validators import (card_valid, egypt_mobile_valid, email_valid, iban_mod97_valid,
                                          make_iban, national_id_errors, national_id_gender)

ROOT = Path(__file__).resolve().parents[1]


class ValidatorTests(unittest.TestCase):
    def test_public_sample_iban_is_valid(self):  # sample IBAN published by a payments provider ("example only")
        self.assertTrue(iban_mod97_valid("EG38 0019 0005 0000 0000 2631 8000 2"))

    def test_made_iban_roundtrip_and_typo(self):
        iban = make_iban("0000", "0000", "00000000000000001")
        self.assertTrue(iban_mod97_valid(iban))
        self.assertFalse(iban_mod97_valid(iban[:-1] + str((int(iban[-1]) + 1) % 10)))
        self.assertFalse(iban_mod97_valid("EG12"))

    def test_national_id(self):
        self.assertEqual(national_id_errors("29001010012345", True), [])
        self.assertTrue(national_id_errors("29001010012345"))          # governorate 00 rejected by default
        self.assertTrue(national_id_errors("49001010112345"))          # bad century
        self.assertTrue(national_id_errors("29013320112345"))          # impossible date
        self.assertTrue(national_id_errors("123"))
        self.assertEqual(national_id_gender("29001010012345"), "female")
        self.assertEqual(national_id_gender("29001010012335"), "male")

    def test_mobile(self):
        for ok in ("01000001234", "+201100005678", "+20 12 0000 9012", "٠١٠٠٠٠٠١٢٣٤", "0020 15 0000 3456"):
            self.assertTrue(egypt_mobile_valid(ok), ok)
        for bad in ("02 2345 6789", "03456789012", "0100000123", "+20100000123456"):
            self.assertFalse(egypt_mobile_valid(bad), bad)

    def test_card_and_email(self):
        self.assertTrue(card_valid("4539 5787 6362 1486"))
        self.assertFalse(card_valid("4539 5787 6362 1487"))
        self.assertFalse(card_valid("1234"))
        self.assertTrue(email_valid("a.b@example.com"))
        self.assertFalse(email_valid("@handle"))


class TaxonomyExamplesTests(unittest.TestCase):
    def test_examples_build_and_validate(self):
        for script in ("build_examples.py", "validate_taxonomy_examples.py"):
            r = subprocess.run([sys.executable, str(ROOT / "dpl_02_pii_taxonomy" / "scripts" / script)],
                               capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_yaml_covers_all_labels(self):
        import yaml
        from shared.schemas.labels import ENTITY_LABELS
        d = yaml.safe_load((ROOT / "dpl_02_pii_taxonomy/taxonomy/entities.yaml").read_text(encoding="utf-8"))
        self.assertEqual(set(d["entities"]), set(ENTITY_LABELS))


if __name__ == "__main__":
    unittest.main()
