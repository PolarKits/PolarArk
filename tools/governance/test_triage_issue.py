import copy
import io
import json
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import triage_issue
from issue_contract import SECTION_ORDER, contract_marker, render_issue, validate_issue


ROOT = Path(__file__).resolve().parents[2]


def sample_fields(kind="Task"):
    fields = {heading: f"{heading} 内容" for heading in SECTION_ORDER[kind]}
    fields["预期与验收"] = "- [ ] 可观察通过条件"
    if kind == "Task":
        fields["任务角色"] = "实现"
    evidence_fields = ("候选 SHA", "基线 SHA", "环境", "命令", "预期", "实际", "证据链接")
    if kind == "Milestone":
        evidence_fields += ("已合并/发布 SHA", "版本", "平台/渠道矩阵", "批准", "剩余风险", "延期项去向")
    fields["证据"] = "\n".join(f"{field}：已记录" for field in evidence_fields)
    fields["执行约束"] = "\n".join(
        (
            "允许范围：仅本 Issue",
            "禁止动作：不得访问未经授权的生产、发布、GitHub 管理、外部系统写入和凭据。",
            "停止条件：验收歧义或检查失败时停止",
            "输出格式：变更摘要、验证证据和候选 SHA",
            "派发状态：草稿",
        )
    )
    fields["批准记录"] = "\n".join(
        (
            "批准者：未批准",
            "批准范围：待 Issue 评审后填写",
            "允许工具/环境：未授权",
            "有效期：无",
            "批准引用：无",
        )
    )
    return fields


def valid_body(kind="Task"):
    return render_issue(kind, sample_fields(kind))


def issue(body=None, labels=None, native_type="Task", number=17):
    return {
        "number": number,
        "body": valid_body() if body is None else body,
        "type": {"name": native_type} if native_type else None,
        "labels": labels or [],
    }


class TriageDecisionTests(unittest.TestCase):
    def test_valid_v2_contract_is_accepted_without_guessing_area(self):
        subject = issue(labels=[{"name": "needs:triage"}])
        decision = triage_issue.evaluate_issue(subject, actor="maintainer")
        self.assertTrue(decision.valid)
        self.assertEqual(decision.errors, ())
        self.assertEqual(decision.add_labels, ())
        self.assertEqual(decision.remove_labels, ())
        self.assertIsNone(decision.comment)
        self.assertNotIn("needs:triage", decision.remove_labels)
        self.assertFalse(any(label.startswith("area:") for label in decision.add_labels))

    def test_closed_invalid_issue_is_ignored_without_mutations(self):
        validator = mock.Mock(side_effect=AssertionError("validator must not run"))
        subject = issue(
            body="legacy Issue without a contract marker",
            labels=["contract:invalid", "dispatch:ready", "ai:ready"],
        )
        subject["state"] = "closed"
        decision = triage_issue.evaluate_issue(
            subject, actor="maintainer", validator=validator, action="typed"
        )
        self.assertTrue(decision.ignored)
        self.assertEqual(decision.add_labels, ())
        self.assertEqual(decision.remove_labels, ())
        self.assertIsNone(decision.comment)
        self.assertFalse(decision.dispatch_ready_rejected)
        validator.assert_not_called()

        calls = []
        triage_issue.apply_decision("PolarKits/PolarArk", 17, decision, [], api=lambda *args, **kwargs: calls.append((args, kwargs)))
        self.assertEqual(calls, [])

    def test_reopened_invalid_issue_is_triaged(self):
        subject = issue(body="not a contract")
        subject["state"] = "open"
        decision = triage_issue.evaluate_issue(
            subject, actor="maintainer", action="reopened"
        )
        self.assertFalse(decision.ignored)
        self.assertFalse(decision.valid)
        self.assertEqual(decision.add_labels, ("contract:invalid",))
        self.assertEqual(decision.remove_labels, ())
        self.assertIn("Issue contract validation failed", decision.comment)

    def test_closed_valid_issue_does_not_change_labels_or_comment(self):
        subject = issue(labels=["contract:invalid", "dispatch:ready"])
        subject["state"] = "closed"
        decision = triage_issue.evaluate_issue(subject, actor="maintainer", action="edited")
        self.assertTrue(decision.ignored)
        self.assertEqual(decision.add_labels, ())
        self.assertEqual(decision.remove_labels, ())
        self.assertIsNone(decision.comment)

        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))

        triage_issue.apply_decision(
            "PolarKits/PolarArk",
            17,
            decision,
            [{"id": 99, "body": "<!-- polarark-triage:v1 fingerprint=old -->\n\nold errors", "user": {"login": "github-actions[bot]"}}],
            api=api,
        )
        self.assertEqual(calls, [])

    def test_missing_marker_and_section_are_invalid(self):
        body = valid_body().replace(contract_marker("Task"), "")
        body = body.replace("## 环境\n\n环境 内容\n\n", "")
        decision = triage_issue.evaluate_issue(issue(body=body), actor="maintainer")
        self.assertFalse(decision.valid)
        self.assertIn("contract:invalid", decision.add_labels)
        self.assertTrue(any("marker" in error for error in decision.errors))
        self.assertTrue(any("环境" in error for error in decision.errors))
        self.assertIn("Issue contract validation failed", decision.comment)

    def test_missing_native_type_is_invalid_even_with_valid_marker(self):
        decision = triage_issue.evaluate_issue(issue(native_type=None), actor="maintainer")
        self.assertFalse(decision.valid)
        self.assertTrue(any("native Type" in error for error in decision.errors))
        self.assertIn("contract:invalid", decision.add_labels)

    def test_native_type_mismatch_is_invalid(self):
        decision = triage_issue.evaluate_issue(issue(native_type="Bug"), actor="maintainer")
        self.assertFalse(decision.valid)
        self.assertTrue(any("does not match" in error for error in decision.errors))

    def test_old_v1_contract_requires_migration(self):
        body = valid_body().replace(contract_marker("Task"), "<!-- polarark-issue-contract:v1 kind=task -->")
        body = body.replace("## 执行约束", "## AI 执行约束")
        decision = triage_issue.evaluate_issue(issue(body=body), actor="maintainer")
        self.assertFalse(decision.valid)
        self.assertTrue(any("v1" in error and "v2" in error for error in decision.errors))
        self.assertIn("contract:invalid", decision.add_labels)

    def test_dispatch_ready_is_removed_and_explained(self):
        subject = issue(labels=["dispatch:ready", {"name": "needs:triage"}])
        decision = triage_issue.evaluate_issue(subject, actor="maintainer")
        self.assertTrue(decision.valid)
        self.assertTrue(decision.dispatch_ready_rejected)
        self.assertEqual(decision.remove_labels, ("dispatch:ready",))
        self.assertEqual(decision.add_labels, ())
        self.assertIn("Automatic dispatch is not enabled", decision.comment)
        self.assertIn("never grants execution permission", decision.comment)
        self.assertNotIn("needs:triage", decision.remove_labels)

    def test_manual_dispatch_label_is_removed_after_structural_preflight_passes(self):
        fields = sample_fields()
        fields["执行约束"] = fields["执行约束"].replace("派发状态：草稿", "派发状态：就绪")
        fields["批准记录"] = "\n".join(
            (
                "批准者：@maintainer",
                "批准范围：仅本 Issue",
                "允许工具/环境：仓库写入",
                "有效期：2099-01-01",
                "批准引用：#1",
            )
        )
        body = render_issue("Task", fields)
        self.assertEqual(validate_issue(body, "Task", dispatch_ready=True), [])
        decision = triage_issue.evaluate_issue(
            issue(body=body, labels=["dispatch:ready"]), actor="maintainer"
        )
        self.assertTrue(decision.valid)
        self.assertEqual(decision.remove_labels, ("dispatch:ready",))
        self.assertEqual(decision.add_labels, ())
        self.assertIn("no work was dispatched", decision.comment)

    def test_invalid_dispatch_issue_gets_both_invalid_label_and_rejection(self):
        subject = issue(body="not a contract", labels=["dispatch:ready"])
        decision = triage_issue.evaluate_issue(subject, actor="maintainer")
        self.assertFalse(decision.valid)
        self.assertEqual(decision.add_labels, ("contract:invalid",))
        self.assertEqual(decision.remove_labels, ("dispatch:ready",))
        self.assertIn("Automatic dispatch is not enabled", decision.comment)

    def test_type_changes_revalidate_and_clear_or_restore_invalid_label(self):
        for action in ("typed", "untyped"):
            with self.subTest(action=action):
                invalid = triage_issue.evaluate_issue(
                    issue(native_type="Bug", labels=["contract:invalid"]),
                    actor="maintainer", action=action,
                )
                self.assertFalse(invalid.valid)
                fixed = triage_issue.evaluate_issue(
                    issue(labels=["contract:invalid"]), actor="maintainer", action=action
                )
                self.assertTrue(fixed.valid)
                self.assertEqual(fixed.remove_labels, ("contract:invalid",))
                self.assertEqual(fixed.add_labels, ())
                self.assertEqual(triage_issue.parse_args(["--input", "-", "--action", action]).action, action)
                cleared = triage_issue.evaluate_issue(
                    issue(native_type=None, labels=["contract:invalid"]),
                    actor="maintainer", action=action,
                )
                self.assertFalse(cleared.valid)
                self.assertEqual(cleared.add_labels, ())

    def test_opened_valid_issue_gets_triage_label_but_unlabeled_does_not(self):
        subject = issue()
        opened = triage_issue.evaluate_issue(subject, actor="maintainer", action="opened")
        self.assertEqual(opened.add_labels, ("needs:triage",))
        unlabeled = triage_issue.evaluate_issue(subject, actor="maintainer", action="unlabeled")
        self.assertEqual(unlabeled.add_labels, ())
        edited = triage_issue.evaluate_issue(subject, actor="maintainer", action="edited")
        self.assertEqual(edited.add_labels, ())

    def test_fixed_invalid_issue_clears_invalid_label_without_readding_triage(self):
        invalid = triage_issue.evaluate_issue(issue(body="not a contract"), actor="maintainer", action="opened")
        self.assertEqual(invalid.add_labels, ("contract:invalid",))
        fixed = triage_issue.evaluate_issue(
            issue(labels=["contract:invalid"]), actor="maintainer", action="edited"
        )
        self.assertTrue(fixed.valid)
        self.assertEqual(fixed.remove_labels, ("contract:invalid",))
        self.assertEqual(fixed.add_labels, ())

    def test_legacy_dispatch_label_is_removed_during_migration(self):
        decision = triage_issue.evaluate_issue(issue(labels=["ai:ready"]), actor="maintainer")
        self.assertTrue(decision.dispatch_ready_rejected)
        self.assertEqual(decision.remove_labels, ("ai:ready",))
        self.assertIn("ai:ready", decision.comment)

    def test_valid_issue_resolves_previous_error_comment(self):
        decision = triage_issue.evaluate_issue(issue(), actor="maintainer")
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))

        triage_issue.apply_decision(
            "PolarKits/PolarArk", 17, decision,
            [{"id": 99, "body": "<!-- polarark-triage:v1 fingerprint=old -->\n\nold errors", "user": {"login": "github-actions[bot]"}}],
            api=api,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "repos/PolarKits/PolarArk/issues/comments/99")
        self.assertEqual(calls[0][1]["method"], "PATCH")
        self.assertIn("previous triage errors are resolved", calls[0][1]["payload"]["body"])

    def test_label_mutations_are_idempotent(self):
        invalid = issue(body="not a contract", labels=["contract:invalid"])
        self.assertEqual(triage_issue.evaluate_issue(invalid).add_labels, ())
        valid = issue(labels=["contract:invalid"])
        self.assertEqual(triage_issue.evaluate_issue(valid).remove_labels, ("contract:invalid",))
        valid["labels"] = []
        self.assertEqual(triage_issue.evaluate_issue(valid).remove_labels, ())

    def test_same_error_does_not_post_duplicate_comment(self):
        subject = issue(body="not a contract", labels=["contract:invalid"])
        decision = triage_issue.evaluate_issue(subject)
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))
            return None

        triage_issue.apply_decision("PolarKits/PolarArk", 17, decision, [], api=api)
        self.assertEqual(len(calls), 1)
        posted = calls[0][1]["payload"]["body"]
        triage_issue.apply_decision(
            "PolarKits/PolarArk",
            17,
            decision,
            [{"id": 99, "body": posted, "user": {"login": "github-actions[bot]"}}],
            api=api,
        )
        self.assertEqual(len(calls), 1)

    def test_changed_error_updates_existing_triage_comment(self):
        subject = issue(body="not a contract", labels=["contract:invalid"])
        first = triage_issue.evaluate_issue(subject)
        second = triage_issue.triage_decision(subject, ["a different concrete error"])
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))
            return None

        triage_issue.apply_decision(
            "PolarKits/PolarArk",
            17,
            second,
            [{"id": 99, "body": first.comment, "user": {"login": "github-actions[bot]"}}],
            api=api,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "repos/PolarKits/PolarArk/issues/comments/99")
        self.assertEqual(calls[0][1]["method"], "PATCH")

    def test_user_comment_cannot_forge_triage_idempotency_marker(self):
        subject = issue(body="not a contract", labels=["contract:invalid"])
        decision = triage_issue.evaluate_issue(subject)
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))
            return None

        triage_issue.apply_decision(
            "PolarKits/PolarArk",
            17,
            decision,
            [{"id": 99, "body": decision.comment, "user": {"login": "attacker"}}],
            api=api,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "repos/PolarKits/PolarArk/issues/17/comments")

    def test_self_bot_event_is_ignored_before_validation(self):
        validator = mock.Mock(side_effect=AssertionError("validator must not run"))
        decision = triage_issue.evaluate_issue(
            issue(labels=["dispatch:ready"]),
            actor="github-actions[bot]",
            validator=validator,
        )
        self.assertTrue(decision.ignored)
        self.assertEqual(decision.remove_labels, ())
        self.assertIsNone(decision.comment)
        validator.assert_not_called()

    def test_other_bot_events_are_not_ignored(self):
        decision = triage_issue.evaluate_issue(
            issue(labels=["dispatch:ready"]),
            actor="dependabot[bot]",
        )
        self.assertFalse(decision.ignored)
        self.assertIn("dispatch:ready", decision.remove_labels)

    def test_errors_are_redacted_and_bounded(self):
        error = "invalid Task role: ghp_abcdefghijklmnopqrstuvwxyz1234567890 token=supersecret"
        decision = triage_issue.triage_decision(issue(), [error])
        self.assertNotIn("ghp_", decision.comment)
        self.assertNotIn("supersecret", decision.comment)
        self.assertIn("[REDACTED TOKEN]", decision.comment)

    def test_validator_uses_trusted_script_and_stdin(self):
        result = mock.Mock(returncode=1, stderr="missing section: 环境\n")
        with mock.patch.object(triage_issue.subprocess, "run", return_value=result) as run:
            errors = triage_issue.validate_with_check_issue("body", "Task")
        self.assertEqual(errors, ["missing section: 环境"])
        command = run.call_args.args[0]
        self.assertEqual(command[0], triage_issue.sys.executable)
        self.assertEqual(Path(command[1]), triage_issue.CHECK_ISSUE)
        self.assertEqual(run.call_args.kwargs["input"], "body")
        self.assertNotIsInstance(command, str)

    def test_cli_reads_issue_event_json_from_stdin(self):
        subject = issue(labels=["dispatch:ready"])
        payload = {"issue": subject, "sender": {"login": "maintainer"}}
        decision = triage_issue.evaluate_issue(subject, actor="maintainer")
        output = io.StringIO()
        with (
            mock.patch.dict(triage_issue.os.environ, {"GITHUB_ACTOR": "ci-actor"}, clear=True),
            mock.patch.object(triage_issue.sys, "stdin", io.StringIO(json.dumps(payload))),
            mock.patch.object(triage_issue, "evaluate_issue", return_value=decision) as evaluate,
            redirect_stdout(output),
        ):
            status = triage_issue.main(["--input", "-", "--actor", "cli-actor"])
        self.assertEqual(status, 0)
        self.assertEqual(evaluate.call_args.kwargs["actor"], {"login": "maintainer"})
        self.assertTrue(json.loads(output.getvalue())["dispatch_ready_rejected"])

    def test_cli_input_uses_environment_actor_when_event_actor_is_missing(self):
        subject = issue()
        payload = {"issue": subject}
        decision = triage_issue.evaluate_issue(subject)
        output = io.StringIO()
        with (
            mock.patch.dict(triage_issue.os.environ, {"GITHUB_ACTOR": "ci-actor"}, clear=True),
            mock.patch.object(triage_issue.sys, "stdin", io.StringIO(json.dumps(payload))),
            mock.patch.object(triage_issue, "evaluate_issue", return_value=decision) as evaluate,
            redirect_stdout(output),
        ):
            status = triage_issue.main(["--input", "-"])
        self.assertEqual(status, 0)
        self.assertEqual(evaluate.call_args.kwargs["actor"], "ci-actor")

    def test_cli_input_uses_explicit_actor_when_event_actor_is_missing(self):
        subject = issue()
        payload = {"issue": subject}
        decision = triage_issue.evaluate_issue(subject)
        output = io.StringIO()
        with (
            mock.patch.dict(triage_issue.os.environ, {"GITHUB_ACTOR": "ci-actor"}, clear=True),
            mock.patch.object(triage_issue.sys, "stdin", io.StringIO(json.dumps(payload))),
            mock.patch.object(triage_issue, "evaluate_issue", return_value=decision) as evaluate,
            redirect_stdout(output),
        ):
            status = triage_issue.main(["--input", "-", "--actor", "explicit-actor"])
        self.assertEqual(status, 0)
        self.assertEqual(evaluate.call_args.kwargs["actor"], "explicit-actor")

    def test_cli_fetches_issue_by_number(self):
        subject = issue()
        decision = triage_issue.evaluate_issue(subject)
        output = io.StringIO()
        with (
            mock.patch.dict(triage_issue.os.environ, {"GITHUB_ACTOR": "ci-actor"}, clear=True),
            mock.patch.object(triage_issue, "gh_api", return_value=subject) as api,
            mock.patch.object(triage_issue, "evaluate_issue", return_value=decision) as evaluate,
            redirect_stdout(output),
        ):
            status = triage_issue.main(["--issue", "17", "--repo", "PolarKits/PolarArk"])
        self.assertEqual(status, 0)
        api.assert_called_once_with("repos/PolarKits/PolarArk/issues/17")
        self.assertEqual(evaluate.call_args.kwargs["actor"], "ci-actor")
        self.assertEqual(json.loads(output.getvalue())["issue"], 17)


class TaskBranchRulesetTests(unittest.TestCase):
    def setUp(self):
        self.expected = json.loads(triage_issue.TASK_RULESET.read_text(encoding="utf-8"))

    def test_manifest_has_exact_task_branch_policy(self):
        self.assertEqual(self.expected["target"], "branch")
        self.assertEqual(self.expected["enforcement"], "active")
        self.assertEqual(self.expected["bypass_actors"], [])
        self.assertEqual(
            self.expected["conditions"]["ref_name"],
            {"include": ["refs/heads/issue/*"], "exclude": []},
        )
        self.assertEqual(
            [rule["type"] for rule in self.expected["rules"]],
            ["deletion", "non_fast_forward"],
        )

    def test_missing_remote_ruleset_is_reported_without_writing(self):
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))
            return []

        errors = triage_issue.check_task_branch_ruleset("PolarKits/PolarArk", api=api)
        self.assertEqual(errors, ["missing remote task branch ruleset: PolarArk protected issue task branches"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "repos/PolarKits/PolarArk/rulesets?per_page=100")
        self.assertNotIn("method", calls[0][1])

    def test_exact_active_ruleset_passes_with_read_only_api_calls(self):
        calls = []

        def api(endpoint, **kwargs):
            calls.append((endpoint, kwargs))
            if endpoint.endswith("rulesets?per_page=100"):
                return [{"id": 42, "name": self.expected["name"]}]
            return copy.deepcopy(self.expected)

        errors = triage_issue.check_task_branch_ruleset("PolarKits/PolarArk", api=api)
        self.assertEqual(errors, [])
        self.assertEqual(len(calls), 2)
        self.assertTrue(all("method" not in kwargs for _, kwargs in calls))

    def test_drift_in_each_required_policy_field_is_reported(self):
        cases = {
            "target": "repository",
            "enforcement": "disabled",
            "bypass_actors": [{"actor_id": 1, "actor_type": "RepositoryRole"}],
            "conditions": {"ref_name": {"include": ["refs/heads/main"], "exclude": []}},
            "rules": [{"type": "deletion"}],
        }
        for field, value in cases.items():
            with self.subTest(field=field):
                actual = copy.deepcopy(self.expected)
                actual[field] = value
                errors = triage_issue.task_ruleset_drift(self.expected, actual)
                self.assertTrue(any(field in error for error in errors), errors)

    def test_extra_task_branch_rule_is_rejected(self):
        actual = copy.deepcopy(self.expected)
        actual["rules"].append({"type": "pull_request"})
        errors = triage_issue.task_ruleset_drift(self.expected, actual)
        self.assertIn("remote task branch ruleset drift: rules", errors)


class WorkflowSecurityTests(unittest.TestCase):
    def read_workflow(self, name):
        return (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")

    def test_issue_workflow_has_minimal_permissions(self):
        text = self.read_workflow("issue-triage.yml")
        self.assertRegex(text, r"(?m)^permissions:\n  contents: read\n  issues: write\n")
        self.assertNotRegex(text, r"(?m)^  (?:pull-requests|actions|checks|deployments|packages): write")

    def test_issue_workflow_triggers_required_issue_events_only(self):
        text = self.read_workflow("issue-triage.yml")
        self.assertRegex(text, r"(?m)^  issues:\n    types: \[opened, edited, reopened, labeled, unlabeled, typed, untyped\]")
        self.assertNotIn("pull_request", text)
        self.assertNotIn("issue_comment", text)

    def test_issue_workflow_checks_out_default_branch_without_credentials(self):
        text = self.read_workflow("issue-triage.yml")
        self.assertIn("ref: ${{ github.event.repository.default_branch }}", text)
        self.assertIn("persist-credentials: false", text)
        self.assertNotIn("github.event.issue.body", text)
        self.assertNotIn("github.event.pull_request", text)

    def test_issue_workflow_groups_concurrency_by_issue(self):
        text = self.read_workflow("issue-triage.yml")
        self.assertIn("group: polarark-triage-${{ github.event.issue.number }}", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertIn("ISSUE_ACTION: ${{ github.event.action }}", text)
        self.assertIn('--action "$ISSUE_ACTION"', text)

    def test_all_action_references_are_full_commit_shas(self):
        for name in ("issue-triage.yml", "governance-drift.yml", "planning.yml"):
            with self.subTest(workflow=name):
                text = self.read_workflow(name)
                references = re.findall(r"(?m)^\s*-?\s*uses:\s*([^\s]+)", text)
                self.assertTrue(references)
                for reference in references:
                    self.assertRegex(reference, r"@[0-9a-f]{40}$")
                    self.assertFalse(reference.startswith("./"))

    def test_governance_drift_is_read_only_and_checks_remote(self):
        text = self.read_workflow("governance-drift.yml")
        self.assertRegex(text, r"(?m)^  schedule:\n    - cron:")
        self.assertIn("workflow_dispatch:", text)
        self.assertRegex(text, r"(?m)^permissions:\n  contents: read\n  actions: read\n")
        self.assertIn("roadmap.py --check-remote PolarKits/PolarArk", text)
        self.assertNotIn("--include-admin", text)
        self.assertNotIn("--require-admin", text)
        self.assertNotIn("Check task branch ruleset", text)
        self.assertNotIn("--apply", text)
        self.assertNotRegex(text, r"(?m)^\s+issues: write")
        self.assertIn("persist-credentials: false", text)
        self.assertIn("ref: ${{ github.event.repository.default_branch }}", text)

    def test_planning_keeps_aggregate_name_and_checks_labels(self):
        text = self.read_workflow("planning.yml")
        self.assertIn("name: PolarArk planning manifest", text)
        self.assertIn("python3 tools/governance/roadmap.py --check-labels", text)
        self.assertIn("python3 -m unittest discover -s tools/governance -p 'test_*.py'", text)


if __name__ == "__main__":
    unittest.main()
