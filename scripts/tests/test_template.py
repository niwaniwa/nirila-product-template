"""テンプレートの受け入れテスト。初期化・配布の検証はすべて一時コピーで行う。"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TemplateTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name)
        for name in ("README.md", "CLAUDE.md", "AGENTS.md"):
            shutil.copyfile(ROOT / name, self.repo / name)
        for name in ("docs", ".github", "scripts", ".devcontainer"):
            # 実際の配布先や任意の CI 処理をテスト用リポジトリに持ち込まない。
            skip = ("cd", "lint.sh", "typecheck.sh", "build.sh") if name == "scripts" else ()
            ignore = shutil.ignore_patterns("__pycache__", *skip)
            shutil.copytree(ROOT / name, self.repo / name, ignore=ignore)

    def command(self, *args, success=True, stdin=""):
        result = subprocess.run(args, check=False, cwd=self.repo, input=stdin, text=True,
                                env={**os.environ, "ENABLE_DEPLOY": "false",
                                     "LINT_CACHE_DIR": os.getenv("LINT_CACHE_DIR", str(ROOT / ".cache/linters"))},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode == 0, success, result.stdout)
        return result.stdout

    def initialize_git(self):
        self.command("git", "init", "-q")
        self.command("git", "add", ".")
        self.command("git", "-c", "user.name=test", "-c", "user.email=test@example.org",
                     "commit", "-qm", "template", "--no-gpg-sign")

    def test_devcontainer_uses_a_single_image_without_host_privileges(self):
        config = json.loads((self.repo / ".devcontainer/devcontainer.json").read_text())
        self.assertRegex(config["image"], r"@sha256:[a-f0-9]{64}$")
        self.assertNotIn(config["remoteUser"], ("", "root", "0"))
        self.assertFalse(config.get("privileged"))
        self.assertNotIn("dockerComposeFile", config)
        self.assertNotIn("docker.sock", json.dumps(config))

    def test_init_preserves_ci_and_rejects_lint_errors_before_product_tests(self):
        self.initialize_git()
        extra = self.repo / "scripts/ci/lint.sh"
        extra.write_text("echo app-lint\n")
        self.command("bash", "scripts/init-template.sh", "--yes")
        self.assertIn("bash scripts/check.sh", (self.repo / ".github/workflows/ci.yml").read_text())
        (self.repo / "scripts/ci/test.sh").write_text("echo ran-product-tests\n")
        for name, content, diagnostic in (
            ("example.py", "import os\n", "F401"),
            ("scripts/example.sh", "echo $HOME\n", "SC2086"),
            (".github/workflows/example.yml", "on: push\njobs: {}\n", "example.yml"),
        ):
            with self.subTest(path=name):
                file = self.repo / name
                file.write_text(content)
                log = self.command("bash", "scripts/check.sh", success=False)
                file.unlink()
                self.assertIn(diagnostic, log)
                self.assertNotIn("ran-product-tests", log)
        result = self.command("bash", "scripts/check.sh")
        self.assertIn("app-lint", result)
        self.assertIn("ran-product-tests", result)

    def test_init_stops_before_writing_if_ci_is_missing_or_invalid(self):
        self.initialize_git()
        ci = self.repo / ".github/workflows/ci.yml"
        for content in (None, "on: push\njobs: {}\n"):
            with self.subTest(content=content):
                if content is None:
                    ci.unlink()
                else:
                    ci.write_text(content)
                before = self.command("git", "status", "--porcelain")
                self.command("bash", "scripts/init-template.sh", "--yes", success=False)
                self.assertEqual(before, self.command("git", "status", "--porcelain"))

    def test_init_creates_product_and_requires_its_own_tests(self):
        self.initialize_git()
        self.command("bash", "scripts/init-template.sh", "--yes")
        for name in ("scripts/init-template.sh", "docs/adr/0010-product-template.md",
                     "scripts/ci/test.sh", "scripts/tests/test_auto_merge.py",
                     "docs/guides/template-overview.md", "docs/guides/development-loop-playbook.md"):
            self.assertFalse((self.repo / name).exists(), name)
        for section in ("spec", "adr", "research"):
            self.assertEqual([p.name for p in (self.repo / "docs" / section).glob("*.md")],
                             ["_template.md"])
        self.assertIn("プロダクト名", (self.repo / "README.md").read_text())
        for config in (".devcontainer/devcontainer.json", ".github/workflows/ci.yml",
                       ".github/workflows/codex.yml", ".github/workflows/auto-merge.yml",
                       "scripts/ci/auto_merge.py", "scripts/ci/linters.lock"):
            self.assertEqual((self.repo / config).read_bytes(), (ROOT / config).read_bytes())
        self.command("bash", "scripts/validate-docs.sh")
        (self.repo / "AGENTS.md").unlink()
        (self.repo / "CLAUDE.md").unlink()
        self.command("bash", "scripts/validate-docs.sh")
        self.assertIn("scripts/ci/test.sh", self.command("bash", "scripts/check.sh", success=False))
        test = self.repo / "scripts/ci/test.sh"
        test.parent.mkdir(exist_ok=True)
        for invalid in ("", "# no tests\n", "false\necho not-reached\n"):
            test.write_text(invalid)
            self.command("bash", "scripts/check.sh", success=False)
        test.write_text("test -s README.md\necho product-test\n")
        self.assertIn("product-test", self.command("bash", "scripts/check.sh"))
        (self.repo / "scripts/ci/build.sh").write_text("exit 2\n")
        self.command("bash", "scripts/check.sh", success=False)

    def test_preview_and_cancel_leave_checkout_unchanged(self):
        self.initialize_git()
        self.command("bash", "scripts/init-template.sh", "--dry-run")
        self.command("bash", "scripts/init-template.sh", stdin="n\n")
        self.assertEqual(self.command("git", "status", "--porcelain"), "")

    def test_init_rejects_conflicting_options_before_writing(self):
        self.initialize_git()
        self.command("bash", "scripts/init-template.sh", "--yes", "--dry-run", success=False)
        self.assertEqual(self.command("git", "status", "--porcelain"), "")

    def test_init_checks_the_result_before_changing_files(self):
        # 初期化前は有効で、初期化すると切れるリンク。
        (self.repo / "docs/extra.md").write_text("[例](spec/0001-example.md)\n")
        self.initialize_git()
        log = self.command("bash", "scripts/init-template.sh", "--yes", success=False)
        self.assertIn("docs/extra.md", log)
        self.assertEqual(self.command("git", "status", "--porcelain"), "")

    def test_init_validates_new_readme_without_its_own_script(self):
        template = self.repo / "scripts/templates/README.md.in"
        template.write_text("[初期化](scripts/init-template.sh)\n")
        self.initialize_git()
        self.command("bash", "scripts/init-template.sh", "--yes", success=False)
        self.assertEqual(self.command("git", "status", "--porcelain"), "")

    def test_init_keeps_product_records_named_like_retired_template_documents(self):
        # 統合済みの文書と同じ名前を複製先で使っても、削除対象に含めない。
        self.initialize_git()
        record = self.repo / "docs/spec/0006-github-workflow.md"
        content = '---\nid: "0006"\nstatus: wip\n---\n# プロダクト固有の運用\n'
        record.write_text(content)
        self.command("bash", "scripts/init-template.sh", "--yes")
        self.assertEqual(record.read_text(), content)

    def test_init_preserves_local_work_even_with_yes(self):
        self.initialize_git()
        readme = self.repo / "README.md"
        readme.write_text("Draft")
        self.command("bash", "scripts/init-template.sh", "--yes", success=False)
        self.assertEqual(readme.read_text(), "Draft")
        self.assertTrue((self.repo / "scripts/ci/test.sh").exists())
        self.assertTrue((self.repo / "docs/adr/0010-product-template.md").exists())

    def test_rejects_broken_internal_links(self):
        readme = self.repo / "README.md"
        readme.write_text(readme.read_text() + "\n`[example](unknown.md)`\n")
        self.command("bash", "scripts/validate-docs.sh")
        readme.write_text(readme.read_text() + "\n[missing](docs/unknown.md)\n")
        log = self.command("bash", "scripts/validate-docs.sh", success=False)
        self.assertIn("docs/unknown.md", log)

    def test_adr_needs_no_metadata_but_links_are_checked(self):
        adr = self.repo / "docs/adr/booking.md"
        adr.write_text("# 残席を一括更新する\n\n同時予約で定員を超えないようにする。\n")
        self.command("bash", "scripts/validate-docs.sh")
        adr.write_text(adr.read_text() + "\n[仕様](../spec/missing.md)\n")
        log = self.command("bash", "scripts/validate-docs.sh", success=False)
        self.assertIn("../spec/missing.md", log)

    def test_rejects_invalid_specifications(self):
        spec = self.repo / "docs/spec/0001-example.md"
        original = spec.read_text()
        for changes in (
            original.replace("status: accepted", "status: unknown"),
            original.replace("status: accepted", "status: accepted\nstatus: wip"),
            original.replace("\n---\n", "\n", 1),
            original.split("## 受け入れ基準")[0],
            original.replace("AC-02", "AC-01"),
            original.replace("1 席申し込む", ""),
            original + "\n## 未解決事項\n- 要検討\n",
        ):
            with self.subTest(content=changes[:80]):
                self.assertNotEqual(changes, original)
                spec.write_text(changes)
                log = self.command("bash", "scripts/validate-docs.sh", success=False)
                self.assertIn(spec.name, log)

    def test_deployment_checks_both_scripts_before_running_either(self):
        cd = self.repo / "scripts/cd"
        cd.mkdir()
        deployed = self.repo / "deployed"
        (cd / "deploy.sh").write_text("touch deployed\n")
        self.command("bash", "scripts/deploy.sh", success=False)
        self.assertFalse(deployed.exists())
        (cd / "smoke.sh").write_text("test -f deployed\n")
        self.command("bash", "scripts/deploy.sh")
        self.assertTrue(deployed.exists())
        (cd / "smoke.sh").write_text("exit 1\n")
        self.command("bash", "scripts/deploy.sh", success=False)

    def test_ci_checks_deployment_without_running_it(self):
        (self.repo / "scripts/ci/test.sh").write_text("test -s README.md\n")
        cd = self.repo / "scripts/cd"
        cd.mkdir()
        check = ("bash", "scripts/check.sh")
        self.command("env", "ENABLE_DEPLOY=true", *check, success=False)
        (cd / "deploy.sh").write_text("touch deployed\n")
        self.command(*check, success=False)
        for invalid in ("# TODO\n", "if then\n"):
            (cd / "smoke.sh").write_text(invalid)
            self.command(*check, success=False)
        (cd / "smoke.sh").write_text("touch smoke-ran\n")
        self.command("env", "ENABLE_DEPLOY=true", *check)
        self.command("bash", "scripts/deploy.sh", "--unknown", success=False)
        self.assertFalse((self.repo / "deployed").exists())
        self.assertFalse((self.repo / "smoke-ran").exists())

    def test_failed_deployment_stops_before_smoke(self):
        cd = self.repo / "scripts/cd"
        cd.mkdir()
        (cd / "deploy.sh").write_text("exit 1\n")
        (cd / "smoke.sh").write_text("touch smoke-ran\n")
        self.command("bash", "scripts/deploy.sh", success=False)
        self.assertFalse((self.repo / "smoke-ran").exists())
