# Eleptical dataset governance

Each JSONL row must include prompt, response, provenance, license, teacher, provider, training_permission=true, safety_reviewed=true, and user_approved=true.

Illustrative schema only; this is not an approved training example:

    {
      "prompt": "A reviewed prompt",
      "response": "A reviewed response",
      "provenance": "source identifier or rights record",
      "license": "MIT",
      "teacher": "reviewer",
      "provider": "curated",
      "training_permission": true,
      "safety_reviewed": true,
      "user_approved": true
    }

Requirements:
1. Provenance identifies the source.
2. Verify source-specific terms and rights. An SPDX identifier alone does not prove training permission.
3. Training permission must be backed by applicable terms or explicit rights-holder permission.
4. Safety review and explicit user approval must be true.
5. Secret/email/phone checks must pass; these heuristics are incomplete.
6. Duplicate prompt/response pairs are removed by SHA-256.
7. Identical normalized prompts stay in the same train/eval partition.
8. Rights, review flags, provenance, and hashes are preserved in both outputs.

Run:
    python eleptical_dataset_audit.py reviewed.jsonl --output-dir data/audited --min-examples 10

The audit rejects the dataset if any row fails. It does not train weights or establish legal permission or factuality. Keep private datasets out of Git.
