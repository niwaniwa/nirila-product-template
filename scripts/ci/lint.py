"""公式配布物を SHA-256 で検証し、ローカルと CI で同じ lint を実行する。"""

import hashlib
import io
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def install_tools(directory):
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine(), platform.machine())
    cache = Path(os.environ.get("LINT_CACHE_DIR", ".cache/linters"))
    cache.mkdir(parents=True, exist_ok=True)
    for row in Path(__file__).with_name("linters.lock").read_text().splitlines():
        system, cpu, name, digest, url = row.split()
        if (system, cpu) != (sys.platform, arch):
            continue
        archive = cache / digest
        if not archive.exists():
            print(f"取得中 {name}", flush=True)
            data = subprocess.check_output(["curl", "-fsSL", "--proto", "=https", "--retry", "2",
                                            "--max-time", "90", url])
        else:
            data = archive.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            sys.exit(f"{name} の SHA-256 が一致しません。{archive} を確認してください。")
        if not archive.exists():
            archive.write_bytes(data)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as package:
            member = next(m for m in package if m.isfile() and Path(m.name).name == name)
            target = directory / name
            target.write_bytes(package.extractfile(member).read())
            target.chmod(0o755)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tools = Path(tmp)
        install_tools(tools)
        checks = [
            ("ruff", "check", "--no-cache", "."),
            ("shellcheck", "-s", "bash", *sorted(Path("scripts").rglob("*.sh"))),
            ("actionlint", "-shellcheck", tools / "shellcheck", *sorted(Path(".github/workflows").glob("*.y*ml"))),
        ]
        for name, *args in checks:
            if not (tools / name).is_file():
                sys.exit(f"{name} の配布設定がありません ({sys.platform}, {platform.machine()})")
            print(f"==> {name}", flush=True)
            if result := subprocess.run([tools / name, *args], check=False).returncode:
                sys.exit(result)


if __name__ == "__main__":
    main()
