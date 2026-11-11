import json, tempfile, unittest
from pathlib import Path
from eleptical_dataset_audit import audit_split

def row(i, **changes):
    data={"prompt":f"question {i}","response":f"answer {i}","provenance":f"curated:item-{i}",
          "license":"MIT","teacher":"reviewer","provider":"curated","training_permission":True,
          "safety_reviewed":True,"user_approved":True}
    data.update(changes)
    return data

class DatasetAuditTests(unittest.TestCase):
    def write(self,path,rows):
        path.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")

    def test_requires_rights_review_and_identity(self):
        cases=(
            ({"provenance":""},"missing_provenance"),
            ({"license":"unknown"},"license_not_allowlisted"),
            ({"teacher":""},"missing_teacher_or_provider"),
            ({"provider":""},"missing_teacher_or_provider"),
            ({"training_permission":False},"training_permission_missing"),
            ({"safety_reviewed":False},"safety_review_missing"),
            ({"user_approved":False},"user_approval_missing"),
        )
        for changes,reason in cases:
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as d:
                source=Path(d)/"in.jsonl"
                self.write(source,[row(1),row(2),row(3,**changes)])
                with self.assertRaisesRegex(ValueError,reason):
                    audit_split(source,Path(d)/"out",min_examples=2)

    def test_rejects_secrets_and_pii(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"in.jsonl"
            self.write(source,[row(1),row(2),row(3,response="api_key=secret"),
                               row(4,prompt="a@b.example"),row(5,response="call 123-456-7890")])
            with self.assertRaisesRegex(ValueError,"possible_secret|possible_personal_data"):
                audit_split(source,Path(d)/"out",min_examples=2)

    def test_dedup_preserves_metadata_and_prevents_prompt_leakage(self):
        with tempfile.TemporaryDirectory() as d:
            source,out=Path(d)/"in.jsonl",Path(d)/"out"
            self.write(source,[row(i) for i in range(8)]+[row(0)])
            report=audit_split(source,out,eval_fraction=0.25,min_examples=4)
            self.assertEqual(report["unique_examples"],8)
            self.assertEqual(report["duplicate_examples_removed"],1)
            train=[json.loads(x) for x in (out/"train.jsonl").read_text().splitlines()]
            ev=[json.loads(x) for x in (out/"eval.jsonl").read_text().splitlines()]
            for item in train+ev:
                for key in ("provenance","license","record_sha256","training_permission","safety_reviewed","user_approved"):
                    self.assertIn(key,item)
            a={" ".join(x["messages"][0]["content"].split()) for x in train}
            b={" ".join(x["messages"][0]["content"].split()) for x in ev}
            self.assertFalse(a&b)

    def test_split_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"in.jsonl"
            self.write(source,[row(i) for i in range(12)])
            a,b=Path(d)/"a",Path(d)/"b"
            audit_split(source,a,eval_fraction=0.25,seed=9,min_examples=4)
            audit_split(source,b,eval_fraction=0.25,seed=9,min_examples=4)
            self.assertEqual((a/"train.jsonl").read_text(),(b/"train.jsonl").read_text())
            self.assertEqual((a/"eval.jsonl").read_text(),(b/"eval.jsonl").read_text())

    def test_requires_distinct_prompt_groups(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"in.jsonl"
            self.write(source,[row(i,prompt="same") for i in range(4)])
            with self.assertRaisesRegex(ValueError,"distinct prompts"):
                audit_split(source,Path(d)/"out",min_examples=2)

if __name__=="__main__":
    unittest.main()
