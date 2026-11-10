# Eleptical initial architecture

- Eleptical: model/runtime abstractions, explicit teacher adapters, evaluation, data governance, optional training.
- JARVIS: user-facing assistant, tool gateway, permissions, workflows, and application integrations.

## Data flow
1. Operator supplies a prompt to explicitly configured teacher adapters.
2. Council calls only those adapters; no built-in network clients exist.
3. Outputs are bounded; provider failures are isolated; secret-bearing answers are discarded.
4. Exact normalized-text agreement is descriptive only; disagreement remains visible.
5. Factual claims require independent trusted-source verification.
6. Training rows require provenance, rights, safety/privacy review, and explicit user approval.
7. Audit filters common secret/PII patterns, deduplicates, and creates deterministic prompt-group splits.
8. Training and JARVIS integration remain gated on compute, benchmark, permissions, and approval.

No AGI/SGI claim, trained weights, provider credentials, hidden chain-of-thought collection, private dataset collection, autonomous shell access, or paid compute provisioning is included.
