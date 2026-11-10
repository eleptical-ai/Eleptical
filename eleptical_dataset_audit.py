"""Strict deterministic dataset audit; preserves rights metadata in both splits."""
from __future__ import annotations
import argparse, hashlib, json, random, re
from pathlib import Path

ALLOWED = {"cc0-1.0", "cc-by-4.0", "apache-2.0", "mit", "bsd-3-clause", "unlicense"}
SECRETS = (
 re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"),
 re.compile(r"(?i)authorization\s*[:=]\s*bearer\s+\S+"),
 re.compile(r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)")
MAX_ROWS, MAX_LINE = 50000, 50000

def audit_split(source: Path, output_dir: Path, *, eval_fraction: float = 0.1,
                seed: int = 42, min_examples: int = 10) -> dict:
    if not 0.05 <= eval_fraction <= 0.3:
        raise ValueError("eval_fraction must be between 0.05 and 0.30")
    if not 2 <= min_examples <= MAX_ROWS:
        raise ValueError("min_examples must be between 2 and 50000")
    rows, seen, errors, duplicates = [], set(), [], 0
    with source.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip(): continue
            if line_no > MAX_ROWS: raise ValueError("dataset exceeds the 50000-line limit")
            if len(line) > MAX_LINE:
                errors.append({"line": line_no, "error": "line_too_long"}); continue
            try: item = json.loads(line)
            except json.JSONDecodeError:
                errors.append({"line": line_no, "error": "invalid_json"}); continue
            if not isinstance(item, dict):
                errors.append({"line": line_no, "error": "not_object"}); continue
            prompt, response = item.get("prompt"), item.get("response")
            if not isinstance(prompt, str) or not prompt.strip() or not isinstance(response, str) or not response.strip():
                errors.append({"line": line_no, "error": "missing_prompt_or_response"}); continue
            if len(prompt) > 12000 or len(response) > 20000:
                errors.append({"line": line_no, "error": "text_too_long"}); continue
            if any(p.search(prompt) or p.search(response) for p in SECRETS):
                errors.append({"line": line_no, "error": "possible_secret"}); continue
            if EMAIL.search(prompt) or EMAIL.search(response) or PHONE.search(prompt) or PHONE.search(response):
                errors.append({"line": line_no, "error": "possible_personal_data"}); continue
            provenance, license_id = item.get("provenance"), item.get("license")
            teacher, provider = item.get("teacher"), item.get("provider")
            if not isinstance(provenance, str) or not provenance.strip():
                errors.append({"line": line_no, "error": "missing_provenance"}); continue
            if not isinstance(license_id, str) or license_id.strip().lower() not in ALLOWED:
                errors.append({"line": line_no, "error": "license_not_allowlisted"}); continue
            if not isinstance(teacher, str) or not teacher.strip() or not isinstance(provider, str) or not provider.strip():
                errors.append({"line": line_no, "error": "missing_teacher_or_provider"}); continue
            if item.get("training_permission") is not True:
                errors.append({"line": line_no, "error": "training_permission_missing"}); continue
            if item.get("safety_reviewed") is not True:
                errors.append({"line": line_no, "error": "safety_review_missing"}); continue
            if item.get("user_approved") is not True:
                errors.append({"line": line_no, "error": "user_approval_missing"}); continue
            p, r = prompt.strip(), response.strip()
            canonical = json.dumps([p, r], ensure_ascii=False, separators=(",", ":"))
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if digest in seen:
                duplicates += 1; continue
            seen.add(digest)
            rows.append({"prompt": p, "response": r, "provenance": provenance.strip()[:2048],
                         "license": license_id.strip().lower(), "teacher": teacher.strip()[:128],
                         "provider": provider.strip()[:128], "training_permission": True,
                         "safety_reviewed": True, "user_approved": True,
                         "record_sha256": digest, "source_line": line_no})
    if errors: raise ValueError(f"Dataset audit rejected {len(errors)} row(s); first errors: {errors[:10]}")
    if len(rows) < min_examples:
        raise ValueError(f"Need at least {min_examples} unique reviewed examples; found {len(rows)}")
    groups = {}
    for row in rows:
        key = " ".join(row["prompt"].casefold().split())
        groups.setdefault(key, []).append(row)
    if len(groups) < 2:
        raise ValueError("Need at least two distinct prompts for leakage-safe train/eval splits")
    grouped = list(groups.values()); random.Random(seed).shuffle(grouped)
    eval_n = max(1, min(len(grouped)-1, round(len(grouped)*eval_fraction)))
    eval_rows = [r for g in grouped[:eval_n] for r in g]
    train_rows = [r for g in grouped[eval_n:] for r in g]
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, subset in (("train.jsonl", train_rows), ("eval.jsonl", eval_rows)):
        with (output_dir/name).open("w", encoding="utf-8") as stream:
            for row in subset:
                payload = {"messages":[{"role":"user","content":row["prompt"]},
                                       {"role":"assistant","content":row["response"]}],
                           **{k:v for k,v in row.items() if k not in {"prompt","response"}}}
                stream.write(json.dumps(payload, ensure_ascii=False)+"\n")
    report = {"source_file":source.name,"unique_examples":len(rows),
              "unique_prompt_groups":len(groups),"duplicate_examples_removed":duplicates,
              "train_examples":len(train_rows),"eval_examples":len(eval_rows),
              "eval_fraction_requested":eval_fraction,"random_seed":seed,
              "train_record_sha256":[r["record_sha256"] for r in train_rows],
              "eval_record_sha256":[r["record_sha256"] for r in eval_rows],
              "split_strategy":"deterministic normalized-prompt groups never cross train/eval",
              "warning":"Human review and source-specific rights verification remain mandatory; automated checks are incomplete."}
    (output_dir/"audit-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path); parser.add_argument("--output-dir",type=Path,default=Path("data/audited"))
    parser.add_argument("--eval-fraction",type=float,default=0.1); parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--min-examples",type=int,default=10); args=parser.parse_args()
    report=audit_split(args.source,args.output_dir,eval_fraction=args.eval_fraction,seed=args.seed,min_examples=args.min_examples)
    print(json.dumps({k:v for k,v in report.items() if not k.endswith("record_sha256")},indent=2))

if __name__=="__main__": main()
