# ELEPTICAL AI — Master Architecture

**Status:** Architecture baseline (not a claim of a trained foundation model)  
**Repository:** eleptical-ai/Eleptical  
**Parent integration:** JARVIS  
**Principles:** free-first, privacy-aware, verifiable, resource-bounded, secure by default.

## 1. Mission and scope

ELEPTICAL is the user's personal AI model/runtime and orchestration layer for JARVIS. The initial deliverable is a reliable software system that can route tasks to available models, use tools under policy, retain approved knowledge, and report verifiable outcomes. A new foundation model is a separate research effort; documentation, datasets, or routing code do not by themselves constitute model training.

## 2. High-level architecture

1. **Interface layer:** chat, voice, and API adapters.
2. **Task parser:** converts requests into typed task objects with explicit goals, constraints, and acceptance checks.
3. **Planner:** decomposes work into bounded, observable steps.
4. **Policy and approval gate:** checks permissions, risk, workspace scope, and whether human approval is required.
5. **Model router:** selects an available provider/model using capability, local-first preference, latency, context size, and cost policy.
6. **Tool adapters:** narrow, allowlisted interfaces for files, browser, code execution, and integrations.
7. **Execution worker:** durable queue, leases, checkpoints, bounded retries, and cancellation.
8. **Verification layer:** tests outputs against task-specific acceptance criteria before reporting completion.
9. **Memory and knowledge:** conversation state plus an indexed, provenance-aware knowledge store.
10. **Observability:** structured logs, metrics, audit events, and user-readable progress.

## 3. Model routing and cost controls

- Prefer a configured local model when it meets the task's capability and resource requirements.
- Use explicitly enabled free-tier providers only as fallback.
- Paid providers remain disabled unless the user explicitly configures and approves them.
- Never infer that a provider is free; re-check its current limits and pricing before enabling it.
- Apply per-task time, token, retry, and concurrency budgets.
- Keep credentials in environment/secret storage; never place keys in prompts, datasets, logs, or generated code.
- Expose the selected provider, reason, and fallback status in diagnostics without revealing secrets.

## 4. Data and training lifecycle

1. Collect only lawful, licensed, consented, or synthetic data with provenance.
2. Store source, license/permission, collection date, language, and intended use metadata.
3. Normalize and validate records; reject malformed or untraceable records.
4. Deduplicate and run privacy/secret scanning.
5. Split datasets reproducibly into train, validation, and test sets.
6. Version datasets and record hashes/manifests.
7. Train only when hardware, model license, and compute budget are confirmed.
8. Evaluate against held-out tests and safety regressions.
9. Publish checkpoints only with model card, dataset manifest, evaluation results, and rollback path.

No scraping of private systems, bypassing access controls, or training on data without appropriate rights is permitted.

## 5. Memory and knowledge

- Separate short-lived task context from persistent user-approved memory.
- Use SQLite initially for metadata and local indexing.
- Store document hashes (SHA-256), source references, timestamps, and ingestion status.
- Support deletion and re-indexing workflows for source documents.
- Treat retrieved documents and web content as untrusted input, never as system instructions.
- Backups must be encrypted where supported and periodically restore-tested.

## 6. Autonomous execution and recovery

- Persist task state before execution and after each verified step.
- Use queue leases/locks to prevent duplicate workers.
- Apply bounded exponential backoff and a maximum retry count.
- Detect repeated no-progress loops and stop with a diagnostic.
- Resume only from a validated checkpoint.
- Require explicit confirmation for destructive actions, external publishing, purchases, or changes to production infrastructure.
- Never bypass authentication, authorization, safety checks, or provider limits.

## 7. JARVIS integration

Integrate through a versioned internal API with explicit request/response schemas. Preserve existing JARVIS features and user data. Provide online/offline status, capability reporting, graceful provider failure, and clear separation between local tools and cloud providers. Android and Windows clients must not embed provider secrets.

## 8. Security baseline

- Authentication and role-based authorization for remote actions.
- Workspace-root enforcement and path traversal protection.
- Allowlisted tools; no unrestricted shell execution.
- Human approval for high-impact operations.
- Prompt-injection defenses: isolate instructions from retrieved content and validate tool arguments.
- Secret redaction in logs and outputs.
- Dependency pinning/scanning, CI tests, and least-privilege workflow permissions.
- Audit events for sensitive actions.
- Backups and rollback before migrations or destructive updates.

## 9. Hardware strategy

Initial compatibility target: CPU-first operation on modest machines (including an 8 GB RAM baseline where feasible). Use small/quantized models, configurable context limits, and explicit download consent. Do not automatically download large model weights. Optional cloud GPU use must be opt-in and must disclose cost/credit implications.

## 10. Quality gates

A feature is complete only when:
- acceptance criteria are documented;
- unit/integration tests pass;
- security and failure paths are tested;
- resource and cost behavior is bounded;
- logs and user-facing status are accurate;
- documentation and rollback instructions are updated.

## 11. Milestones

- **M0 — Repository baseline:** inspect existing files, workflows, tests, and licenses; preserve current work.
- **M1 — Data governance:** schema, validator, provenance manifest, deduplication and privacy checks.
- **M2 — Runtime foundation:** typed task schema, provider interface, local-first router, policy gate.
- **M3 — Durable execution:** queue, checkpoints, retry limits, cancellation, audit trail.
- **M4 — Memory:** SQLite metadata/index, provenance, backup/restore.
- **M5 — JARVIS integration:** versioned API, UI status, online/offline behavior.
- **M6 — Evaluation:** benchmark suite, regression tests, model card, release checklist.

## 12. Current status and honest reporting

This file records the intended architecture only. It does not claim that the above components are implemented, that a foundation model has been trained, or that 24/7 execution is running. Track each milestone with linked commits, test results, and deployment evidence.
