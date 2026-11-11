import json
import tempfile
import unittest
from pathlib import Path

from finetune_lora import check_dataset_size, load_config


class TrainingGateTests(unittest.TestCase):
    def config(self):
        return {
            "base_model_path": "./local-model",
            "output_dir": "./out",
            "max_seq_length": 128,
            "epochs": 1,
            "batch_size": 1,
            "learning_rate": 0.0001,
            "lora_rank": 4,
            "target_modules": ["q_proj", "v_proj"],
            "min_train_examples": 10,
            "min_validation_examples": 2,
        }

    def test_config_loads_and_checks_required_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(self.config()), encoding="utf-8")
            self.assertEqual(load_config(path)["lora_rank"], 4)
            path.write_text('{"epochs": 0}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(path)

    def test_tiny_dataset_is_blocked_by_default(self):
        rows = [
            {"split": "train", "input": "x", "target": "y"},
            {"split": "validation", "input": "x", "target": "y"},
        ]
        with self.assertRaisesRegex(ValueError, "only 1 train examples"):
            check_dataset_size(rows, self.config())

    def test_tiny_dataset_requires_explicit_override(self):
        rows = [
            {"split": "train", "input": "x", "target": "y"},
            {"split": "validation", "input": "x", "target": "y"},
        ]
        train, validation = check_dataset_size(rows, self.config(), allow_small=True)
        self.assertEqual(len(train), 1)
        self.assertEqual(len(validation), 1)

    def test_validation_split_is_mandatory(self):
        rows = [{"split": "train", "input": "x", "target": "y"}]
        with self.assertRaisesRegex(ValueError, "no approved validation"):
            check_dataset_size(rows, self.config(), allow_small=True)


if __name__ == "__main__":
    unittest.main()
