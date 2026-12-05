import copy
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from roadmap import (
    check_remote,
    issue_labels,
    label_manifest,
    label_payload,
    reconcile_issue_labels,
    stale_managed_labels,
    sync_labels,
    validate_label_manifest,
)

ROOT = Path(__file__).resolve().parents[2]


class LabelManifestTests(unittest.TestCase):
    def test_local_manifest_and_mappings_are_valid(self):
        self.assertEqual(validate_label_manifest(), [])
        manifest = label_manifest()
        for code in ("UX-1", "DB-1", "D01-DEV", "M00", "M01-QA", "AI-1"):
            with self.subTest(code=code):
                self.assertTrue(issue_labels(code, manifest))

    def test_invalid_metadata_and_unknown_mapping_are_rejected(self):
        base = label_manifest()
        cases = []
        value = copy.deepcopy(base)
        value["labels"].append(copy.deepcopy(value["labels"][0]))
        cases.append(value)
        value = copy.deepcopy(base)
        value["labels"][0]["color"] = "red"
        cases.append(value)
        value = copy.deepcopy(base)
        value["labels"][0]["description"] = "长" * 101
        cases.append(value)
        value = copy.deepcopy(base)
        value["area_domains"]["UX"] = "area:missing"
        cases.append(value)
        value = copy.deepcopy(base)
        value["labels"][-1]["rename_from"] = "area:governance"
        cases.append(value)
        for value in cases:
            with self.subTest(value=value):
                self.assertTrue(validate_label_manifest(value))

    def test_label_payload_excludes_manifest_metadata(self):
        label = label_manifest()["labels"][-1]
        self.assertEqual(set(label_payload(label)), {"name", "color", "description"})

    def test_sync_creates_without_metadata(self):
        manifest = {"labels": [label_manifest()["labels"][0]]}
        label = manifest["labels"][0]
        with patch("roadmap.validate_label_manifest", return_value=[]), patch("roadmap.gh", return_value=[]) as gh:
            sync_labels("repos/o/r", manifest)
        self.assertEqual(gh.call_count, 2)
        gh.assert_any_call("repos/o/r/labels", "POST", label_payload(label))

    def test_sync_renames_old_label_only_after_zero_issue_preflight(self):
        manifest = {"labels": [label_manifest()["labels"][-1]]}
        label = manifest["labels"][-1]
        remote = [{**label_payload(label), "name": label["rename_from"]}]

        def api(endpoint, method=None, payload=None):
            if endpoint.endswith("labels?per_page=100"):
                return remote
            if "issues?labels=" in endpoint:
                return []
            return None

        with patch("roadmap.validate_label_manifest", return_value=[]), patch("roadmap.gh", side_effect=api) as gh:
            sync_labels("repos/o/r", manifest)
        self.assertEqual(gh.call_count, 3)
        self.assertIn("issues?labels=ai%3Aready&state=all&per_page=100", gh.call_args_list[1].args[0])
        gh.assert_any_call(
            "repos/o/r/labels/ai%3Aready", "PATCH",
            {**label_payload(label), "new_name": label["name"]},
        )

    def test_sync_blocks_rename_when_old_label_has_issues(self):
        manifest = {"labels": [label_manifest()["labels"][-1]]}
        label = manifest["labels"][-1]
        remote = [{**label_payload(label), "name": label["rename_from"]}]

        def api(endpoint, method=None, payload=None):
            if endpoint.endswith("labels?per_page=100"):
                return remote
            if "issues?labels=" in endpoint:
                return [{"number": 17}]
            return None

        with patch("roadmap.validate_label_manifest", return_value=[]), patch("roadmap.gh", side_effect=api) as gh:
            with self.assertRaisesRegex(ValueError, "has associated issues"):
                sync_labels("repos/o/r", manifest)
        self.assertFalse(any(call.args[1] == "PATCH" for call in gh.call_args_list if len(call.args) > 1))

    def test_sync_finishes_all_rename_preflights_before_any_write(self):
        first = {**label_payload(label_manifest()["labels"][0]), "name": "area:first", "rename_from": "old:first"}
        second = {**label_payload(label_manifest()["labels"][1]), "name": "area:second", "rename_from": "old:second"}
        manifest = {"labels": [first, second]}
        remote = [{"name": "old:first"}, {"name": "old:second"}]

        def api(endpoint, method=None, payload=None):
            if endpoint.endswith("labels?per_page=100"):
                return remote
            if "labels=old%3Afirst" in endpoint:
                return []
            if "labels=old%3Asecond" in endpoint:
                return [{"number": 18}]
            return None

        with patch("roadmap.validate_label_manifest", return_value=[]), patch("roadmap.gh", side_effect=api) as gh:
            with self.assertRaisesRegex(ValueError, "old:second has associated issues"):
                sync_labels("repos/o/r", manifest)
        self.assertFalse(any(len(call.args) > 1 and call.args[1] in {"PATCH", "POST"} for call in gh.call_args_list))

    def test_rename_from_names_must_be_valid_and_unique(self):
        for previous in ("bad name", "", "old:same"):
            with self.subTest(previous=previous):
                manifest = label_manifest()
                manifest["labels"][0]["rename_from"] = previous
                if previous == "old:same":
                    manifest["labels"][1]["rename_from"] = previous
                self.assertTrue(validate_label_manifest(manifest))

    def test_sync_fails_closed_when_both_rename_names_exist(self):
        manifest = {"labels": [label_manifest()["labels"][-1]]}
        label = manifest["labels"][-1]
        remote = [label_payload(label), {**label_payload(label), "name": label["rename_from"]}]
        with patch("roadmap.validate_label_manifest", return_value=[]), patch("roadmap.gh", return_value=remote) as gh:
            with self.assertRaises(ValueError):
                sync_labels("repos/o/r", manifest)
        gh.assert_called_once()

    def test_issue_reconciliation_preserves_unknown_and_status_labels(self):
        existing = ["area:database", "area:workspace", "risk:high", "dispatch:ready", "manual", "unknown:x"]
        self.assertEqual(stale_managed_labels(existing, ["area:workspace"]), ["area:database"])
        with patch("roadmap.gh") as gh:
            reconcile_issue_labels("repos/o/r", 7, ["area:workspace", "work:qa"], existing)
        self.assertEqual(gh.call_args_list[0].args, ("repos/o/r/issues/7/labels/area%3Adatabase", "DELETE"))
        self.assertEqual(gh.call_args_list[1].args, ("repos/o/r/issues/7/labels", "POST", {"labels": ["work:qa"]}))

    def test_remote_check_reports_label_ruleset_and_setting_drift(self):
        manifest = label_manifest()
        ruleset = json.loads((ROOT / "tools/governance/main-ruleset.json").read_text())
        task_ruleset = json.loads((ROOT / "tools/governance/task-branches-ruleset.json").read_text())
        remote_labels = [label_payload(label) for label in manifest["labels"]]
        remote_labels[0]["color"] = "000000"
        responses = {
            "repos/o/r/labels?per_page=100": remote_labels,
            "repos/o/r/rulesets?per_page=100": [
                {"id": 1, "name": ruleset["name"]}, {"id": 2, "name": task_ruleset["name"]},
            ],
            "repos/o/r/rulesets/1": [{**ruleset, "enforcement": "disabled"}],
            "repos/o/r/rulesets/2": [{**task_ruleset, "enforcement": "disabled"}],
            "repos/o/r": [{"allow_squash_merge": True, "allow_merge_commit": False,
                           "allow_rebase_merge": False, "delete_branch_on_merge": True,
                           "allow_auto_merge": True}],
            "repos/o/r/actions/permissions/workflow": [{"default_workflow_permissions": "write",
                                                        "can_approve_pull_request_reviews": True}],
            "repos/o/r/actions/permissions": [{"sha_pinning_required": False}],
        }
        with patch("roadmap.gh", side_effect=lambda endpoint, method=None: responses[endpoint]):
            errors = check_remote("o/r", include_admin=True)
        for expected in ("metadata drift", "ruleset drift: enforcement", "task branch ruleset drift: enforcement", "allow_auto_merge", "Actions permission drift"):
            self.assertTrue(any(expected in error for error in errors), errors)

    def test_remote_check_rejects_archived_managed_label(self):
        manifest = label_manifest()
        ruleset = json.loads((ROOT / "tools/governance/main-ruleset.json").read_text())
        task_ruleset = json.loads((ROOT / "tools/governance/task-branches-ruleset.json").read_text())
        settings = json.loads((ROOT / "tools/governance/repository-settings.json").read_text())
        remote_labels = [{**label_payload(label), "archived_at": None} for label in manifest["labels"]]
        remote_labels[0]["archived_at"] = "2026-01-01T00:00:00Z"
        responses = {
            "repos/o/r/labels?per_page=100": remote_labels,
            "repos/o/r/rulesets?per_page=100": [
                {"id": 1, "name": ruleset["name"]}, {"id": 2, "name": task_ruleset["name"]},
            ],
            "repos/o/r/rulesets/1": [ruleset],
            "repos/o/r/rulesets/2": [task_ruleset],
            "repos/o/r": [settings["repository"]],
            "repos/o/r/actions/permissions/workflow": [settings["actions"]],
            "repos/o/r/actions/permissions": [settings["actions"]],
        }
        with patch("roadmap.gh", side_effect=lambda endpoint, method=None: responses[endpoint]):
            errors = check_remote("o/r")
        self.assertIn("remote label is archived: area:governance", errors)


class RemoteTaskRulesetTests(unittest.TestCase):
    def setUp(self):
        self.main = json.loads((ROOT / "tools/governance/main-ruleset.json").read_text())
        self.task = json.loads((ROOT / "tools/governance/task-branches-ruleset.json").read_text())
        self.settings = json.loads((ROOT / "tools/governance/repository-settings.json").read_text())

    def check(self, task_entries=None, task_detail=None, main_detail=None):
        if task_entries is None:
            task_entries = [{"id": 2, "name": self.task["name"]}]
        responses = {
            "repos/o/r/labels?per_page=100": [label_payload(label) for label in label_manifest()["labels"]],
            "repos/o/r/rulesets?per_page=100": [{"id": 1, "name": self.main["name"]}, *task_entries],
            "repos/o/r/rulesets/1": [self.main if main_detail is None else main_detail],
            "repos/o/r/rulesets/2": [self.task if task_detail is None else task_detail],
            "repos/o/r/rulesets/3": [self.task],
            "repos/o/r": [self.settings["repository"]],
            "repos/o/r/actions/permissions/workflow": [self.settings["actions"]],
            "repos/o/r/actions/permissions": [self.settings["actions"]],
        }
        with patch("roadmap.gh", side_effect=lambda endpoint, method=None: responses[endpoint]) as gh:
            errors = check_remote("o/r")
        self.assertTrue(all(len(call.args) == 1 and not call.kwargs for call in gh.call_args_list))
        return errors

    def test_default_mode_skips_actions_administration_endpoints(self):
        warnings = []
        with patch("roadmap.check_task_branch_ruleset", return_value=[]), patch("roadmap.gh") as gh:
            gh.side_effect = [
                [label_payload(label) for label in label_manifest()["labels"]],
                [{"id": 1, "name": self.main["name"]}],
                [self.main],
                [self.settings["repository"]],
            ]
            errors = check_remote("o/r", warnings=warnings)
        self.assertEqual(errors, [])
        self.assertFalse(any("/actions/permissions" in call.args[0] for call in gh.call_args_list))
        self.assertTrue(any("Actions administration permissions unverified" in warning for warning in warnings))

    def test_missing_bypass_actors_warns_by_default_and_fails_in_strict_mode(self):
        main = copy.deepcopy(self.main)
        task = copy.deepcopy(self.task)
        del main["bypass_actors"]
        del task["bypass_actors"]
        warnings = []
        with patch("roadmap.gh", side_effect=lambda endpoint, method=None: {
            "repos/o/r/labels?per_page=100": [label_payload(label) for label in label_manifest()["labels"]],
            "repos/o/r/rulesets?per_page=100": [
                {"id": 1, "name": self.main["name"]}, {"id": 2, "name": self.task["name"]},
            ],
            "repos/o/r/rulesets/1": [main],
            "repos/o/r/rulesets/2": [task],
            "repos/o/r": [self.settings["repository"]],
        }[endpoint]):
            errors = check_remote("o/r", warnings=warnings)
            strict_errors = check_remote("o/r", require_full_ruleset=True)
        self.assertEqual(errors, [])
        self.assertEqual(sum("bypass actors unverified" in warning for warning in warnings), 2)
        self.assertEqual(sum("bypass actors unverified" in error for error in strict_errors), 2)

    def test_actions_admin_403_is_unverified_not_configuration_drift(self):
        def api(endpoint, method=None):
            if "/actions/permissions" in endpoint:
                raise subprocess.CalledProcessError(1, ["gh", "api", endpoint])
            responses = {
                "repos/o/r/labels?per_page=100": [label_payload(label) for label in label_manifest()["labels"]],
                "repos/o/r/rulesets?per_page=100": [
                    {"id": 1, "name": self.main["name"]}, {"id": 2, "name": self.task["name"]},
                ],
                "repos/o/r/rulesets/1": [self.main],
                "repos/o/r/rulesets/2": [self.task],
                "repos/o/r": [self.settings["repository"]],
            }
            return responses[endpoint]

        with patch("roadmap.gh", side_effect=api):
            errors = check_remote("o/r", include_admin=True)
        self.assertIn("Actions administration permissions unverified with this credential", errors)
        self.assertFalse(any("Actions permission drift" in error or "403" in error for error in errors))

    def test_exact_task_ruleset_passes_read_only(self):
        self.assertEqual(self.check(task_detail=self.task), [])

    def test_missing_task_ruleset_fails(self):
        self.assertEqual(
            self.check(task_entries=[]),
            ["missing remote task branch ruleset: PolarArk protected issue task branches"],
        )

    def test_duplicate_task_ruleset_fails(self):
        errors = self.check(task_entries=[
            {"id": 2, "name": self.task["name"]}, {"id": 3, "name": self.task["name"]},
        ])
        self.assertEqual(errors, ["duplicate remote task branch ruleset: PolarArk protected issue task branches"])

    def test_task_ruleset_policy_drift_fails(self):
        cases = {
            "target": "repository",
            "enforcement": "disabled",
            "bypass_actors": [{"actor_id": 1, "actor_type": "RepositoryRole"}],
            "conditions": {"ref_name": {"include": ["refs/heads/main"], "exclude": []}},
            "rules": [{"type": "deletion"}],
        }
        for field, value in cases.items():
            with self.subTest(field=field):
                actual = copy.deepcopy(self.task)
                actual[field] = value
                errors = self.check(task_detail=actual)
                self.assertTrue(any(f"task branch ruleset drift: {field}" in error for error in errors), errors)

    def test_extra_task_rule_and_wrong_ref_fail(self):
        actual = copy.deepcopy(self.task)
        actual["rules"].append({"type": "pull_request"})
        self.assertIn("remote task branch ruleset drift: rules", self.check(task_detail=actual))
        actual = copy.deepcopy(self.task)
        actual["conditions"]["ref_name"]["include"] = ["refs/heads/issue/**"]
        self.assertIn("remote task branch ruleset drift: conditions", self.check(task_detail=actual))


class GovernanceConsistencyTests(unittest.TestCase):
    def test_ruleset_context_matches_planning_aggregate_job(self):
        ruleset = json.loads((ROOT / "tools/governance/main-ruleset.json").read_text())
        checks = next(rule for rule in ruleset["rules"] if rule["type"] == "required_status_checks")
        contexts = {check["context"] for check in checks["parameters"]["required_status_checks"]}
        workflow = (ROOT / ".github/workflows/planning.yml").read_text()
        match = re.search(r"^  planning:\n    name: (.+)$", workflow, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(contexts, {match.group(1).strip()})

    def test_issue_forms_have_v2_and_triage_label(self):
        for form in sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("0*.yml")):
            with self.subTest(form=form.name):
                text = form.read_text()
                self.assertIn('labels: ["needs:triage"]', text)
                self.assertIn("polarark-issue-contract:v2", text)
                self.assertIn("label: 执行约束", text)
                self.assertNotIn("polarark-issue-contract:v1", text)


class TerminologyTests(unittest.TestCase):
    def test_project_progression_terminology_is_clean(self):
        paths = [
            ROOT / "AGENTS.md", ROOT / "README.md", ROOT / ".github/pull_request_template.md",
            ROOT / "docs/planning/04-roadmap.md", ROOT / "docs/planning/05-governance.md",
            ROOT / "docs/planning/07-repository-topology.md",
            ROOT / "docs/planning/09-github-issues.md", ROOT / "docs/planning/10-repository-layout.md",
            ROOT / "docs/planning/README.md", ROOT / "docs/runbooks/development.md",
            ROOT / "tools/governance/README.md",
            ROOT / "tools/governance/issue_contract.py", ROOT / "tools/governance/check_issue.py",
            ROOT / "tools/governance/roadmap.py", ROOT / "tools/governance/labels.json",
            *sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("0*.yml")),
        ]
        pattern = re.compile(
            r"\bAI\b|\bLLM\b|Claude|Gemini|Codex|Antigravity|ZCode|OpenAI|Anthropic|ChatGPT|Copilot|"
            r"人工智能|大语言|提示词|智能体|模型输出|模型意见|模型原文|测试代理|两个代理|等代理|"
            r"自动派发|ai:ready|ai-ready|AI 执行约束|DEFAULT_AI|AI_FIELDS|DRAFT_AI",
            re.IGNORECASE,
        )
        for path in paths:
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if not pattern.search(line):
                    continue
                # Accepted technical/product/source exceptions are line-scoped.
                allowed = (
                    (path.name == "issue_contract.py" and "V1_EXECUTION_HEADING" in line)
                    or (path.name == "labels.json" and ('"rename_from"' in line or '"AI":' in line))
                    or (path.name == "README.md" and path.parent.name == "governance"
                        and "迁移期 triage 同时移除旧 `ai:ready`" in line)
                    or (path.name == "roadmap.py" and re.search(r'"AI"\s*:', line))
                    or (path.name == "04-roadmap.md" and line.startswith("| M12"))
                    or (path.name == "README.md" and "受控的 AI 操作" in line)
                    or (path.parent.name == "planning" and path.name == "README.md"
                        and ("AI 与基线" in line or "AI 通过受控工具入口" in line))
                    or (path.name == "AGENTS.md" and "andrej-karpathy-skills" in line)
                    or (path.name == "10-repository-layout.md" and ("CLAUDE.md" in line or "GEMINI.md" in line))
                )
                self.assertTrue(allowed, f"{path.relative_to(ROOT)}:{number}: {line}")

    def test_product_ai_roadmap_and_dependencies_are_preserved(self):
        roadmap_text = (ROOT / "docs/planning/04-roadmap.md").read_text()
        for token in ("M12 · AI 受控操作与笔记", "**AI-1：", "**AI-2：", "**AI-3：", "Ollama"):
            self.assertIn(token, roadmap_text)
        readme = (ROOT / "README.md").read_text()
        self.assertIn("受控的 AI 操作", readme)
        self.assertIn('"AI": "area:security"', (ROOT / "tools/governance/labels.json").read_text())

    def test_competitor_and_named_rdp_alternative_scan(self):
        pattern = re.compile(
            r"Termius|Hexhub|Navicat|DBeaver|DataGrip|TablePlus|Sequel\s*(Ace|Pro)|HeidiSQL|pgAdmin|"
            r"MongoDB Compass|RedisInsight|Azure Data Studio|MySQL Workbench|MobaXterm|PuTTY|WinSCP|"
            r"FileZilla|Cyberduck|Transmit|Forklift|FreeRDP",
            re.IGNORECASE,
        )
        paths = list((ROOT / "docs/planning").glob("*.md")) + [
            ROOT / "README.md", ROOT / "AGENTS.md", ROOT / ".github/pull_request_template.md",
            *sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("0*.yml")),
        ]
        for path in paths:
            with self.subTest(path=path.name):
                self.assertIsNone(pattern.search(path.read_text()), path)


if __name__ == "__main__":
    unittest.main()
