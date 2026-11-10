# Eleptical training data preparation

This directory is the first executable stage of the learning pipeline. It prepares and validates a tiny, deterministic **synthetic** starter set; it does not train model weights.

## Dataset contract

Each JSONL record must contain:
- `id`: stable unique identifier
- `task`: task family
- `language`: `en` or `hi`
- `input` and `target`: supervised example
- `source`: provenance description
- `license`: rights basis (starter records use `synthetic`)
- `review_status`: `approved` before training
- `split`: `train`, `validation`, or `test`

Only records that pass validation and human review may enter a training run. Keep held-out validation/test records out of the optimizer. Never add private chats, credentials, raw teacher responses, or scraped content without documented rights and review.

## Validate

From the repository root, run:

```bash
python training/validate_dataset.py training/data/starter.jsonl
```

The starter file intentionally contains a few synthetic, deterministic examples to test the data contract. It is not a meaningful training corpus and cannot establish model capability. Actual fine-tuning remains blocked until a reviewed corpus, model/base checkpoint, training hardware, and explicit run configuration are available.
