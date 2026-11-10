#!/usr/bin/env python3
"""Run an explicitly configured, local-only LoRA fine-tune for Eleptical.

This script never downloads a model or pushes artifacts. The base checkpoint must
already exist on disk. It deliberately refuses tiny datasets unless the operator
passes --allow-small-dataset.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from validate_dataset import validate


def load_config(path: Path) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("config must be a JSON object")
    required = {
        "base_model_path", "output_dir", "max_seq_length", "epochs",
        "batch_size", "learning_rate", "lora_rank", "target_modules",
        "min_train_examples", "min_validation_examples",
    }
    missing = required - config.keys()
    if missing:
        raise ValueError(f"missing config keys: {', '.join(sorted(missing))}")
    if not isinstance(config["base_model_path"], str) or not config["base_model_path"].strip():
        raise ValueError("base_model_path must be a non-empty local path")
    for key in ("max_seq_length", "epochs", "batch_size", "lora_rank",
                "min_train_examples", "min_validation_examples"):
        if not isinstance(config[key], int) or config[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    if not isinstance(config["learning_rate"], (int, float)) or config["learning_rate"] <= 0:
        raise ValueError("learning_rate must be positive")
    if not isinstance(config["target_modules"], list) or not config["target_modules"]:
        raise ValueError("target_modules must be a non-empty list")
    if not all(isinstance(item, str) and item.strip() for item in config["target_modules"]):
        raise ValueError("target_modules entries must be non-empty strings")
    return config


def read_approved_records(dataset_path: Path) -> list[dict[str, str]]:
    errors = validate(dataset_path)
    if errors:
        raise ValueError("dataset validation failed:\n" + "\n".join(errors))
    return [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines()]


def check_dataset_size(records: list[dict[str, str]], config: dict[str, Any],
                       allow_small: bool = False) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    train = [row for row in records if row["split"] == "train"]
    validation = [row for row in records if row["split"] == "validation"]
    if not train:
        raise ValueError("no approved train records found")
    if not validation:
        raise ValueError("no approved validation records found")
    if not allow_small:
        if len(train) < config["min_train_examples"]:
            raise ValueError(
                f"only {len(train)} train examples; need at least "
                f"{config['min_train_examples']} (or explicitly pass --allow-small-dataset)"
            )
        if len(validation) < config["min_validation_examples"]:
            raise ValueError(
                f"only {len(validation)} validation examples; need at least "
                f"{config['min_validation_examples']} (or explicitly pass --allow-small-dataset)"
            )
    return train, validation


def run_training(config: dict[str, Any], train_rows: list[dict[str, str]],
                 validation_rows: list[dict[str, str]]) -> None:
    # Optional heavyweight dependencies are imported only after all safety gates pass.
    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig, TaskType, get_peft_model
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            DataCollatorForLanguageModeling,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Training dependencies are missing. Install training/requirements-training.txt "
            "inside a dedicated virtual environment."
        ) from exc

    base_path = Path(config["base_model_path"]).expanduser().resolve()
    if not base_path.is_dir():
        raise ValueError(
            f"base_model_path does not exist locally: {base_path}. "
            "Place an authorized checkpoint there; this script will not download one."
        )

    tokenizer = AutoTokenizer.from_pretrained(
        str(base_path), local_files_only=True, trust_remote_code=False
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        str(base_path), local_files_only=True, trust_remote_code=False
    )
    model.config.use_cache = False
    lora = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=config["lora_rank"],
        lora_alpha=max(8, config["lora_rank"] * 2),
        lora_dropout=0.05,
        target_modules=config["target_modules"],
        bias="none",
    )
    model = get_peft_model(model, lora)

    def encode(row: dict[str, str]) -> dict[str, list[int]]:
        prompt = f"### Task: {row['task']}\n### Language: {row['language']}\n### Input:\n{row['input']}\n### Response:\n{row['target']}"
        return tokenizer(prompt, truncation=True, max_length=config["max_seq_length"])

    train_ds = Dataset.from_list(train_rows).map(encode, remove_columns=list(train_rows[0]))
    validation_ds = Dataset.from_list(validation_rows).map(
        encode, remove_columns=list(validation_rows[0])
    )
    output_dir = Path(config["output_dir"]).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    args = TrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=config["epochs"],
        per_device_train_batch_size=config["batch_size"],
        per_device_eval_batch_size=config["batch_size"],
        learning_rate=float(config["learning_rate"]),
        evaluation_strategy="epoch",
        save_strategy="epoch",
        logging_steps=5,
        report_to=[],
        push_to_hub=False,
        save_total_limit=2,
        seed=42,
    )
    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=validation_ds,
        data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False),
    )
    print(f"Starting local LoRA training on {torch.device('cuda' if torch.cuda.is_available() else 'cpu')}")
    trainer.train()
    trainer.save_model(str(output_dir / "adapter"))
    tokenizer.save_pretrained(str(output_dir / "adapter"))
    metrics = trainer.evaluate()
    (output_dir / "evaluation.json").write_text(
        json.dumps(metrics, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(f"Training complete. Adapter and evaluation saved to: {output_dir}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="training/data/starter.jsonl")
    parser.add_argument("--config", default="training/config.local.example.json")
    parser.add_argument("--allow-small-dataset", action="store_true",
                        help="explicitly allow tiny datasets for smoke tests only")
    args = parser.parse_args(argv)
    try:
        config = load_config(Path(args.config))
        rows = read_approved_records(Path(args.dataset))
        train_rows, validation_rows = check_dataset_size(
            rows, config, allow_small=args.allow_small_dataset
        )
        run_training(config, train_rows, validation_rows)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
