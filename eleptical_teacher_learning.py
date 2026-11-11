"""Safe multi-teacher orchestration and reviewed distillation-data gate."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Iterable, Optional
import math
import re

@dataclass(frozen=True)
class Teacher:
    name: str
    provider: str
    call: Callable[[str], str]
    enabled: bool = True
    weight: float = 1.0  # compatibility only; never used as a truth score

@dataclass(frozen=True)
class TeacherAnswer:
    teacher: str
    provider: str
    answer: str
    score: float = 0.0  # deprecated; always zero
    error: Optional[str] = None

@dataclass(frozen=True)
class LearningRecord:
    prompt: str
    response: str
    teacher: str
    provider: str
    provenance: str
    license_id: str
    safety_reviewed: bool
    user_approved: bool
    training_permission: bool = False

_SECRET = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"(?i)authorization\s*[:=]\s*bearer\s+\S+"),
    re.compile(r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
_EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)")
_ALLOWED = {"cc0-1.0", "cc-by-4.0", "apache-2.0", "mit", "bsd-3-clause", "unlicense"}

def _clean(value: str, limit: int) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""

def _secret(value: str) -> bool:
    return any(pattern.search(value) for pattern in _SECRET)

def _pii(value: str) -> bool:
    return bool(_EMAIL.search(value) or _PHONE.search(value))

class MultiTeacherCouncil:
    """Calls only explicitly supplied adapters, with bounded inputs and outputs."""
    def __init__(self, teachers: Iterable[Teacher], max_prompt_chars: int = 12000,
                 max_answer_chars: int = 20000, max_teachers: int = 5):
        if min(max_prompt_chars, max_answer_chars, max_teachers) < 1:
            raise ValueError("All council limits must be positive.")
        configured = []
        for teacher in teachers:
            if len(configured) >= max_teachers:
                raise ValueError("Teacher count exceeds the configured council limit.")
            configured.append(teacher)
        active = []
        for teacher in configured:
            if not callable(teacher.call):
                raise ValueError("Each teacher must provide a callable adapter.")
            if not math.isfinite(teacher.weight):
                raise ValueError("Teacher weight must be finite.")
            if teacher.enabled and teacher.weight > 0:
                if not teacher.name.strip() or not teacher.provider.strip():
                    raise ValueError("Teacher and provider names are required.")
                active.append(teacher)
        self.teachers = tuple(active)
        self.max_prompt_chars = max_prompt_chars
        self.max_answer_chars = max_answer_chars

    def consult(self, prompt: str) -> list[TeacherAnswer]:
        prompt = _clean(prompt, self.max_prompt_chars)
        if not prompt or _secret(prompt):
            raise ValueError("Prompt is empty or appears to contain a secret.")
        answers = []
        for teacher in self.teachers:
            try:
                answer = _clean(teacher.call(prompt), self.max_answer_chars)
                if not answer or _secret(answer):
                    answers.append(TeacherAnswer(teacher.name, teacher.provider, "",
                                                 error="empty response or possible secret detected"))
                else:
                    answers.append(TeacherAnswer(teacher.name, teacher.provider, answer))
            except Exception as exc:
                answers.append(TeacherAnswer(teacher.name, teacher.provider, "",
                                             error=type(exc).__name__))
        return answers

    @staticmethod
    def consensus(answers: Iterable[TeacherAnswer]) -> dict:
        usable = [a for a in answers if a.answer and a.error is None]
        if not usable:
            return {"answer": "", "teachers": [], "agreement": 0.0,
                    "agreement_type": "exact_normalized_text",
                    "warning": "No teacher returned a usable answer."}
        groups = {}
        for answer in usable:
            key = " ".join(answer.answer.casefold().split())
            groups.setdefault(key, []).append(answer)
        agreement = max(map(len, groups.values())) / len(usable)
        unanimous = len(groups) == 1
        return {
            "answer": usable[0].answer if unanimous else "",
            "teachers": [{"name": a.teacher, "provider": a.provider, "answer": a.answer}
                         for a in usable],
            "agreement": round(agreement, 4),
            "agreement_type": "exact_normalized_text",
            "warning": ("Agreement is not proof of truth; independently verify factual claims."
                        if unanimous else "Teachers disagree; verify claims against trusted sources."),
        }

def to_distillation_example(record: LearningRecord) -> dict:
    prompt, response = _clean(record.prompt, 12000), _clean(record.response, 20000)
    provenance = _clean(record.provenance, 2048)
    license_id = _clean(record.license_id, 64).lower()
    if not prompt or not response:
        raise ValueError("Prompt and response are required.")
    if _secret(prompt) or _secret(response):
        raise ValueError("Potential secret detected; record rejected.")
    if _pii(prompt) or _pii(response):
        raise ValueError("Potential personal data detected; record rejected.")
    if not record.teacher.strip() or not record.provider.strip():
        raise ValueError("Teacher and provider identity are required.")
    if not provenance:
        raise ValueError("Source provenance is required.")
    if license_id not in _ALLOWED:
        raise ValueError("License identifier is not on the training allow-list.")
    if record.training_permission is not True:
        raise ValueError("Explicit permission for training/distillation is required.")
    if record.safety_reviewed is not True or record.user_approved is not True:
        raise ValueError("Safety review and explicit user approval are required.")
    return {"prompt": prompt, "response": response, "provenance": provenance,
            "license": license_id, "teacher": record.teacher, "provider": record.provider,
            "training_permission": True}
