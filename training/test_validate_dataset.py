import json
import tempfile
import unittest
from pathlib import Path

from validate_dataset import validate


class DatasetValidationTests(unittest.TestCase):
    def write_rows(self, rows):
        handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".jsonl", delete=False)
        with handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def valid_row(self):
        return {
            "id": "test-1", "task": "reasoning", "language": "en",
            "input": "What is 2 + 2?", "target": "4",
            "source": "Synthetic test fixture.", "license": "synthetic",
            "review_status": "approved", "split": "train"
        }

    def test_accepts_valid_synthetic_record(self):
        self.assertEqual(validate(self.write_rows([self.valid_row()])), [])

    def test_rejects_unreviewed_record(self):
        row = self.valid_row()
        row["review_status"] = "pending"
        self.assertTrue(any("not approved" in error for error in validate(self.write_rows([row]))))

    def test_rejects_duplicate_ids(self):
        row = self.valid_row()
        second = dict(row, input="Different input")
        errors = validate(self.write_rows([row, second]))
        self.assertTrue(any("duplicate id" in error for error in errors))

    def test_rejects_secret_like_content(self):
        row = self.valid_row()
        row["target"] = "api_key=supersecret123"
        self.assertTrue(any("possible secret" in error for error in validate(self.write_rows([row]))))


if __name__ == "__main__":
    unittest.main()
