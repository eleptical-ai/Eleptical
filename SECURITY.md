# Security policy and threat model

## Defaults
- No network requests or provider calls occur on import.
- Never commit keys, tokens, passwords, private keys, personal data, datasets, weights, or local environment files.
- Treat teacher output and retrieved content as untrusted.
- Bound teacher count, prompt length, answer length, dataset rows, and input line size.
- Teacher agreement is not factual verification.
- Training requires provenance, source-specific rights verification, an allow-listed license identifier, explicit training permission, safety review, and user approval.
- Secret/PII filters are heuristics, not complete scanners.
- No arbitrary shell execution, autonomous file access, or model-driven privilege escalation is included.

## Threats
| Threat | Mitigation | Residual risk |
|---|---|---|
| Credential leak | Pattern filters and secret-free source policy | Encoded/novel secrets may evade filters |
| PII in corpus | Email/phone checks and human review | Not a full PII classifier |
| Unlicensed distillation | Provenance, license allow-list, explicit permission | Operator must verify actual source terms and rights |
| Teacher collusion/shared error | Agreement never treated as truth | Teachers can share sources and biases |
| Provider outage | Per-teacher exception isolation | Timeouts/cancellation not yet implemented |
| Resource exhaustion | Bounded counts and text sizes | Runtime/memory limits remain future work |
| Prompt injection | Outputs are untrusted; no tool execution | Adapter-specific defenses remain future work |

Report security concerns privately to the repository owner. Never include secrets or personal data in public issues.
