# Eleptical

**Eleptical** is an independent, free-first AI research and engineering project intended to become the model and learning core used by JARVIS.

This repository starts as a safe, auditable foundation—not a claim that a trained foundation model, AGI, or Super General Intelligence (SGI) already exists.

## Project goals

- Build a provider-neutral runtime with explicit, permissioned adapters.
- Support bounded multi-teacher comparison without treating agreement as truth.
- Create a governed data pipeline: provenance, source-specific training rights, privacy/safety checks, human review, deduplication, and held-out evaluation.
- Benchmark reasoning, coding, research/factuality, Hindi/English, safety, latency, and resource use.
- Explore small open-weight models and parameter-efficient fine-tuning on genuinely free, authorized compute.
- Integrate Eleptical into the existing [JARVIS](https://github.com/vivekshende812/JARVIS) project without replacing JARVIS features or user data.

## Current state

This repository was newly created and is being bootstrapped. No model weights, reviewed training corpus, provider credentials, GPU runner, or production inference endpoint are included or claimed.

## Safety and cost defaults

- No provider calls happen unless an explicit adapter is configured by the operator.
- No API keys or credentials belong in source files, prompts, commits, or issues.
- Raw teacher outputs are never automatically added to training data.
- Training requires documented source-specific permission, provenance, human safety/privacy review, and explicit approval.
- No private chats, Drive files, or personal files are collected by default.
- No paid compute, subscriptions, billing changes, or hosted inference requests are initiated automatically.
- Model agreement is not factual verification; factual claims require independent trusted sources.
- No model may execute arbitrary shell commands or access user files without a separately authorized, least-privilege tool boundary.

## Planned milestones

1. **Foundation:** tests, governance, CI, threat model, reproducible project layout.
2. **Teacher adapters:** local/open-weight first; provider terms and quotas checked before enabling any remote adapter.
3. **Evaluation:** fixed held-out benchmark and baseline tracking, including Hindi and English.
4. **Training:** only after reviewed data and a genuinely available, authorized free GPU are verified.
5. **JARVIS integration:** versioned API/adapter contract, tests, rollback, and explicit deployment approval.

See [TASKS.md](TASKS.md), [ROADMAP.md](ROADMAP.md), and [SECURITY.md](SECURITY.md).

## Development

Python 3.11+ is the target. The core and tests use the Python standard library.

```bash
python -m unittest discover -s tests -v
```

Optional training dependencies must be installed only in a dedicated environment and are not required for tests or normal development.

## Relationship to JARVIS

JARVIS remains the assistant application, tool gateway, and user-facing product. Eleptical is developed separately as a model/runtime/learning project. Integration will use a reviewed, versioned interface; neither repository should silently overwrite the other's data or configuration.

## Status language

- **Verified:** supported by a reproducible test, run, or artifact.
- **Implemented, unverified:** code exists but has not been exercised by an available runner.
- **Blocked:** requires access, permission, reviewed data, hardware, or approval not currently available.
- **Not implemented:** no working implementation exists yet.
