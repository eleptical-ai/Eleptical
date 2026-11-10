# Eleptical roadmap

## Phase 0 — foundation
- [x] Create independent private Eleptical repository.
- [x] Add provider-neutral multi-teacher council.
- [x] Add council regression tests.
- [x] Add strict data governance, deduplication, and leakage-aware deterministic split.
- [x] Add read-only CI and security policy.
- [ ] Verify GitHub Actions and fix failures.
- [ ] Add benchmark schema and baseline manifest.

## Phase 1 — provider adapters
- [ ] Define timeouts, output caps, quotas, cancellation, and explicit opt-in.
- [ ] Add local/open-weight adapter only after hardware checks.
- [ ] Enable remote providers only after terms, no-charge quota, and credential path are verified.

## Phase 2 — evaluation
- [ ] Benchmark reasoning, coding, research/factuality, Hindi/English, safety, latency, and resource use.
- [ ] Establish reproducible baseline and regression thresholds.
- [ ] Independently verify factuality; agreement/answer length are not truth metrics.

## Phase 3 — training
- [ ] Require reviewed data passing governance and audit.
- [ ] Verify authorized free GPU before training.
- [ ] Record base-model license, dataset hashes, hyperparameters, hardware, and logs.
- [ ] Evaluate held-out baseline and preserve rollback.
- [ ] Claim trained weights only after artifact and evaluation verification.

## Phase 4 — JARVIS integration
- [ ] Publish versioned API contract.
- [ ] Add JARVIS adapter and integration tests without replacing existing data/features.
- [ ] Deploy only after explicit approval and health verification.
