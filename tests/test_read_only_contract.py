import unittest
from prompt_forge.pipeline import run_pipeline
from prompt_forge.evaluator import evaluate_prompt

class ReadOnlyContractTests(unittest.TestCase):
    def test_original_warp_review_is_read_only(self):
        result = run_pipeline({
            "request": "Independent engineering review of public Agent Sensory Modality development preview: reproduce the README quick start on a clean checkout, identify one concrete first-user usability defect or evidence-backed improvement. Read-only source, run existing local tests, no external publication or changes. Return commands/results, file/line evidence, severity and one next action; no speculative claims.",
            "preferred_agent": "Warp Oz",
            "constraints": ["Only inspect ./product and run standard-library tests; no installs, network, purchases, git writes, production, or other directories. Stop after one review."]
        })
        self.assertEqual(result.composition.meta["execution_mode"], "RESEARCH")
        self.assertNotIn("implement minimal fix", result.composition.sections["Scope"])
        self.assertNotIn("Make the smallest relevant code change", result.composition.sections["Execution Task"])
        self.assertTrue(result.evaluation.passed)

    def test_constraint_only_read_only(self):
        result = run_pipeline({"request": "Review repo and test the callback bug", "constraints": ["唯讀，不修改程式碼"]})
        self.assertEqual(result.composition.meta["execution_mode"], "RESEARCH")
        self.assertNotIn("open/update PR", result.composition.sections["Scope"])

    def test_injected_mutation_fails_hard_evaluation(self):
        result = run_pipeline({"request": "Review code read-only", "constraints": ["No source changes"]})
        prompt = result.composition
        prompt.sections["Execution Task"] += "\n9. Make the smallest relevant code change on an isolated branch."
        prompt.rendered += "\n9. Make the smallest relevant code change on an isolated branch."
        evaluation = evaluate_prompt(result.input, result.intent, result.risk, result.route, result.context_policy, prompt)
        self.assertFalse(evaluation.hard_pass)
        self.assertFalse(evaluation.passed)

    def test_billing_only_constraint_does_not_disable_build(self):
        result = run_pipeline({"request": "給 Codex 一個任務，把登入 callback bug 修好並驗證。", "constraints": ["Do not change billing"]})
        self.assertEqual(result.composition.meta["execution_mode"], "BUILD")
        self.assertTrue(result.evaluation.passed)
    def test_read_only_feature_is_not_read_only_authority(self):
        result = run_pipeline({"request": "給 Codex 一個任務，建立 read-only dashboard UI 並測試。"})
        # The feature is read-only, but implementing it is still a build task.
        self.assertEqual(result.composition.meta["execution_mode"], "BUILD")

    def test_explicit_read_only_scheduled_task_does_not_write(self):
        result = run_pipeline({"request": "每小時排程檢查 repo", "constraints": ["唯讀"]})
        self.assertEqual(result.composition.meta["execution_mode"], "SCHEDULED_RUN")
        self.assertNotIn("Make the smallest relevant code change", result.composition.sections["Execution Task"])
        self.assertTrue(result.evaluation.hard_pass)

    def test_edit_source_directive_is_rejected(self):
        result = run_pipeline({"request": "Review code read-only"})
        prompt = result.composition
        prompt.sections["Execution Task"] += "\n9. Edit the source files."
        evaluation = evaluate_prompt(result.input, result.intent, result.risk, result.route, result.context_policy, prompt)
        self.assertFalse(evaluation.hard_pass)

    def test_review_in_read_only_mode(self):
        r = run_pipeline({"request": "Review the repo in read-only mode."})
        self.assertEqual(r.composition.meta["execution_mode"], "RESEARCH")

    def test_any_source_code(self):
        r = run_pipeline({"request": "Inspect only; do not modify any source code"})
        self.assertEqual(r.composition.meta["execution_mode"], "RESEARCH")

    def test_scoped_database_constraint(self):
        r = run_pipeline({"request": "Implement an API that reads a read-only database", "constraints": ["DB connection must be read-only"]})
        self.assertEqual(r.composition.meta["execution_mode"], "BUILD")

    def test_commit_push_injection(self):
        r = run_pipeline({"request": "Review code read-only"})
        r.composition.sections["Execution Task"] += "\n9. Commit and push the fix."
        self.assertFalse(evaluate_prompt(r.input, r.intent, r.risk, r.route, r.context_policy, r.composition).hard_pass)
