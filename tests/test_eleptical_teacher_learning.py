import unittest
from eleptical_teacher_learning import (
    LearningRecord, MultiTeacherCouncil, Teacher, TeacherAnswer, to_distillation_example,
)

class CouncilTests(unittest.TestCase):
    def test_agreement_is_not_truth(self):
        council = MultiTeacherCouncil([
            Teacher("a", "local", lambda _: "same answer"),
            Teacher("b", "remote", lambda _: " SAME   ANSWER "),
        ])
        result = council.consensus(council.consult("question"))
        self.assertEqual(result["agreement"], 1.0)
        self.assertEqual(result["answer"], "same answer")
        self.assertIn("not proof of truth", result["warning"])

    def test_disagreement_is_not_majority_voted(self):
        result = MultiTeacherCouncil.consensus([
            TeacherAnswer("a", "x", "one"), TeacherAnswer("b", "y", "one"),
            TeacherAnswer("c", "z", "two"),
        ])
        self.assertEqual(result["answer"], "")
        self.assertEqual(result["agreement"], 0.6667)

    def test_provider_failure_is_isolated(self):
        def fail(_): raise RuntimeError("do not expose this")
        answers = MultiTeacherCouncil([
            Teacher("bad", "x", fail), Teacher("good", "y", lambda _: "ok")
        ]).consult("question")
        self.assertEqual(answers[0].error, "RuntimeError")
        self.assertEqual(answers[1].answer, "ok")

    def test_secret_prompt_and_output_are_rejected(self):
        council = MultiTeacherCouncil([Teacher("a", "x", lambda _: "api_key=secret")])
        with self.assertRaises(ValueError): council.consult("api_key=secret")
        answer = council.consult("question")[0]
        self.assertEqual(answer.answer, "")
        self.assertIn("secret", answer.error)

    def test_bounded_teacher_iterator_and_answer(self):
        consumed = []
        def stream():
            for i in range(100):
                consumed.append(i)
                yield Teacher(str(i), "x", lambda _: "abcdef")
        with self.assertRaises(ValueError): MultiTeacherCouncil(stream(), max_teachers=2)
        self.assertEqual(consumed, [0, 1, 2])
        council = MultiTeacherCouncil([Teacher("a", "x", lambda _: "abcdef")],
                                      max_answer_chars=3)
        self.assertEqual(council.consult("q")[0].answer, "abc")

    def test_nonfinite_weight_rejected(self):
        with self.assertRaises(ValueError):
            MultiTeacherCouncil([Teacher("a", "x", lambda _: "ok", weight=float("inf"))])

    def record(self, **changes):
        data = dict(prompt="question", response="answer", teacher="reviewer",
                    provider="curated", provenance="source:item-1", license_id="MIT",
                    safety_reviewed=True, user_approved=True, training_permission=True)
        data.update(changes)
        return LearningRecord(**data)

    def test_training_gate_requires_rights_and_human_approval(self):
        self.assertEqual(to_distillation_example(self.record())["license"], "mit")
        for changes in (
            {"training_permission": False}, {"safety_reviewed": False},
            {"user_approved": False}, {"license_id": "unknown"},
            {"provenance": ""}, {"response": "password=secret"},
            {"prompt": "me@example.org"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                to_distillation_example(self.record(**changes))

if __name__ == "__main__":
    unittest.main()
