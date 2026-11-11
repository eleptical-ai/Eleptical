# Eleptical training data preparation and local fine-tuning

This directory contains a governed data contract and an **optional local LoRA fine-tuning runner**. The runner is code, not a trained Eleptical model. No model weights are included.

## 1. Dataset contract

Each JSONL record must contain:
- `id`: stable unique identifier
- `task`: task family
- `language`: `en` or `hi`
- `input` and `target`: supervised example
- `source`: provenance description
- `license`: rights basis (starter records use `synthetic`)
- `review_status`: `approved` before training
- `split`: `train`, `validation`, or `test`

Only approved records may enter training. Keep held-out validation/test records out of the optimizer. Never add private chats, credentials, raw teacher responses, or scraped content without documented rights and review.

Validate from the repository root:

```bash
python training/validate_dataset.py training/data/starter.jsonl
```

The starter file contains only a handful of synthetic examples for pipeline tests. It is not a meaningful corpus and is blocked by the default minimum dataset thresholds.

## 2. Local-only LoRA runner

The fine-tuning runner:
- Requires a base checkpoint already present on local disk.
- Uses `local_files_only=True` and `trust_remote_code=False`; it will not download model code or weights.
- Uses approved `train` and `validation` records only; `test` remains held out.
- Blocks datasets below the configured minimum unless `--allow-small-dataset` is explicitly supplied for a smoke test.
- Saves an adapter and evaluation metrics locally; it never pushes to a hub or calls a hosted API.

Create a dedicated virtual environment and install optional dependencies:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r training/requirements-training.txt
```

Copy `training/config.local.example.json` to a private local config file and set `base_model_path` to a checkpoint you are authorized to use. Keep downloaded weights and local configs out of Git.

Run only after a suitable reviewed corpus and local checkpoint exist:

```bash
python training/finetune_lora.py --dataset training/data/approved.jsonl --config training/config.local.json
```

Do not use `--allow-small-dataset` for real training. It exists only to smoke-test the runner; it does not make a tiny dataset useful.

## 3. Current blocker

The starter corpus currently has 4 train, 1 validation, and 1 test example. It is deliberately insufficient for a meaningful run. A reviewed corpus, authorized local base checkpoint, suitable compute, and benchmark baseline are still required. The script and CI tests do not claim that Eleptical has been trained.
