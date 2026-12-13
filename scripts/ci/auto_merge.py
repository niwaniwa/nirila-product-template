"""マージ対象を GitHub で再確認する。PR のコードは実行しない。"""

import json
import os
import subprocess
from pathlib import Path

REVIEW_PATHS = (".github/", ".devcontainer/", ".claude/", ".codex/", "scripts/", "migrations/",
                "docs/spec/", "docs/adr/", "docs/steering/", "AGENTS.md", "CLAUDE.md")


def api(path, *, pages=False):
    args = ["gh", "api", path]
    if pages:
        args.extend(["--paginate", "--slurp"])
    result = json.loads(subprocess.check_output(args))
    return [item for page in result for item in page] if pages else result


def merge(repo, run):
    branch = run.get("head_branch")
    if (run["event"] != "pull_request" or run["conclusion"] != "success"
            or run["path"] != ".github/workflows/ci.yml"
            or not branch or branch.lower().startswith("kaname/")
            or run["head_repository"]["full_name"] != repo or len(run["pull_requests"]) != 1):
        return
    number = int(run["pull_requests"][0]["number"])
    sha = run["head_sha"]
    endpoint = f"repos/{repo}/pulls/{number}"
    pr = api(endpoint)
    # 本文の識別コメントは自動マージの除外にだけ使う。
    if "<!-- kaname-workflow:" in (pr.get("body") or ""):
        print("KANAME 側での承認とマージを待ちます。")
        return
    if (pr["state"] != "open" or pr["draft"] or pr["base"]["ref"] != "main"
            or pr["head"]["sha"] != sha or pr["head"].get("ref") != branch or pr["head"]["repo"]["full_name"] != repo
            or pr["mergeable_state"] != "clean" or pr["requested_reviewers"] or pr["requested_teams"]
            or any(label["name"] in {"human", "blocked", "needs-spec"} for label in pr["labels"])):
        print("最新の未保留 PR だけが自動マージの対象です。")
        return

    rules = api(f"repos/{repo}/rules/branches/main", pages=True)
    checks = [r["parameters"] for r in rules if r["type"] == "required_status_checks"]
    if not any(r["type"] == "pull_request" for r in rules) or not any(
        p["strict_required_status_checks_policy"] and
        any(c["context"] == "verify" for c in p["required_status_checks"]) for p in checks
    ):
        print("::warning::main のルールセットで PR と最新の main に対する verify を必須にしてください。")
        return

    files = api(f"{endpoint}/files", pages=True)
    if not files or len(files) != pr["changed_files"] or any(
        path.startswith(REVIEW_PATHS) for f in files for path in (f["filename"], f.get("previous_filename", ""))
    ):
        print("担当者の確認が必要な変更です。")
        return
    subprocess.run(["gh", "pr", "merge", str(number), "--repo", repo, "--squash", "--match-head-commit", sha],
                   check=True)


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    merge(os.environ["GITHUB_REPOSITORY"], event["workflow_run"])
