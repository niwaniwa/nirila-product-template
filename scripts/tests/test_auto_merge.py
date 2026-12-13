"""GitHub への通信や実マージを行わずに判定を確認する。"""

import unittest
from unittest.mock import patch

from scripts.ci import auto_merge

REPO = "owner/project"
SHA = "a" * 40
BRANCH = "feature/login"


class AutoMergeTest(unittest.TestCase):
    def setUp(self):
        self.run_info = {
            "conclusion": "success", "event": "pull_request", "path": ".github/workflows/ci.yml",
            "head_repository": {"full_name": REPO}, "head_branch": BRANCH, "head_sha": SHA,
            "pull_requests": [{"number": 7}],
        }
        self.pr = {
            "state": "open", "draft": False, "base": {"ref": "main"}, "changed_files": 1,
            "head": {"ref": BRANCH, "sha": SHA, "repo": {"full_name": REPO}}, "mergeable_state": "clean",
            "labels": [], "requested_reviewers": [], "requested_teams": [],
        }
        self.rules = [
            {"type": "pull_request"},
            {"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": True,
                "required_status_checks": [{"context": "verify"}],
            }},
        ]

    @patch("builtins.print")
    def attempt(self, _print, *, run=None, pr=None, rules=None, files=None):
        replies = [self.pr | (pr or {}), self.rules if rules is None else rules,
                   [{"filename": "src/product.py"}] if files is None else files]
        with patch.object(auto_merge, "api", side_effect=replies), patch.object(auto_merge.subprocess, "run") as cmd:
            auto_merge.merge(REPO, self.run_info | (run or {}))
        return cmd

    def test_merges_only_tested_head(self):
        self.attempt().assert_called_once_with(
            ["gh", "pr", "merge", "7", "--repo", REPO, "--squash", "--match-head-commit", SHA],
            check=True,
        )

    def test_leaves_kaname_prs_to_kaname(self):
        for branch in ("kaname/issue-42", "KANAME/issue-42"):
            with self.subTest(branch=branch):
                self.attempt(run={"head_branch": branch},
                             pr={"head": self.pr["head"] | {"ref": branch}}).assert_not_called()
        self.attempt(pr={"body": "PR\n\n<!-- kaname-workflow:issue-42 -->"}).assert_not_called()

    def test_ordinary_branches_remain_eligible(self):
        for branch in ("kaname-fix", "feature/kaname/docs", "codex/issue-42"):
            with self.subTest(branch=branch):
                self.attempt(run={"head_branch": branch},
                             pr={"head": self.pr["head"] | {"ref": branch}, "body": None}).assert_called_once()

    def test_skips_unknown_or_changed_branch_even_with_the_same_sha(self):
        self.attempt(run={"head_branch": None}).assert_not_called()
        self.attempt(run={"head_branch": "kaname/issue-42"}).assert_not_called()
        self.attempt(pr={"head": self.pr["head"] | {"ref": "kaname/issue-42"}}).assert_not_called()

    def test_skips_ineligible_runs_and_prs(self):
        for change in ({"conclusion": "failure"}, {"event": "push"}, {"pull_requests": []},
                       {"path": "other.yml"}, {"head_repository": {"full_name": "fork/project"}}):
            self.attempt(run=change).assert_not_called()
        for change in ({"draft": True}, {"state": "closed"}, {"base": {"ref": "other"}},
                       {"mergeable_state": "blocked"}, {"requested_reviewers": [{"login": "person"}]},
                       {"head": self.pr["head"] | {"sha": "b" * 40}}, {"labels": [{"name": "human"}]}):
            self.attempt(pr=change).assert_not_called()

    def test_requires_current_main_and_verify(self):
        for rules in ([], self.rules[:1], self.rules[1:]):
            self.attempt(rules=rules).assert_not_called()
        checks = self.rules[1]["parameters"]
        checks["strict_required_status_checks_policy"] = False
        self.attempt().assert_not_called()
        checks.update(strict_required_status_checks_policy=True, required_status_checks=[{"context": "other"}])
        self.attempt().assert_not_called()

    def test_protected_and_incomplete_file_lists_need_review(self):
        for files in ([], [{"filename": "scripts/check.sh"}],
                      [{"filename": "src/file", "previous_filename": ".github/workflows/ci.yml"}]):
            self.attempt(files=files).assert_not_called()
