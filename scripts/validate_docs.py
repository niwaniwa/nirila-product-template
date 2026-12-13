"""テンプレートで使う frontmatter の項目とリポジトリ内の参照を検証する。"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path.cwd()
PRODUCT = Path("docs")
SECTIONS = {"adr", "spec", "research"}
LINK = re.compile(r"\]\(\s*<?([^<>\s)]+)>?(?:\s+['\"][^)]*['\"])?\s*\)")


def prose(text):
    """コメント、コードブロックを記入例として読み飛ばす。"""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$",
                  "", text, flags=re.MULTILINE | re.DOTALL)


def check_links(path, text, removed):
    for line in text.splitlines():
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            if re.match(r"^(?:[a-zA-Z][\w+.-]*:|//|#)", target):
                continue
            relative = unquote(re.split("[?#]", target)[0])
            dest = (path.parent / relative).resolve()
            if not dest.is_relative_to(ROOT) or dest in removed or not dest.exists():
                yield f"リンク先がありません ({target})"


def section(body, heading):
    match = re.search(rf"^## +{heading}[ \t]*$", body, re.MULTILINE)
    if not match:
        return ""
    return re.split(r"^#{1,2} ", body[match.end():], maxsplit=1, flags=re.MULTILINE)[0].strip()


def check_criteria(body):
    criteria = section(body, "受け入れ基準")
    ids = set()
    for line in criteria.splitlines():
        if not re.match(r"^ *\| *AC-", line):
            continue
        number, *fields = (cell.strip() for cell in line.strip().strip("|").split("|"))
        if not re.fullmatch(r"AC-[0-9]+", number) or number in ids:
            yield f"受け入れ基準の番号が不正または重複しています ({number})"
        ids.add(number)
        if len(fields) < 4 or not all(fields[:4]):
            yield f"{number} の前提・操作・結果・検証方法を記入してください"
    if not ids and not re.search(r"^ *[-*] +\[[ xX]\] +\S", criteria, re.MULTILINE):
        yield "受け入れ基準に AC 番号の行かチェック項目が必要です"
    if section(body, "未解決事項") not in {"", "なし", "- なし"}:
        yield "accepted の仕様に未解決事項が残っています"


def check_record(path, text, seen):
    # ADR は通常の Markdown で書ける。従来の番号付き形式も引き続き検査する。
    if path.parent.name == "adr" and not text.startswith("---\n"):
        return
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        yield "文頭の frontmatter を --- で囲んでください"
        return

    metadata, body = text[4:].split("\n---\n", 1)
    # 雛形の単一行フィールドのみを読む。YAML 全体の解釈は行わない。
    fields = {}
    for line in metadata.splitlines():
        key, _, value = line.partition(":")
        key = key.strip()
        if key not in {"status", "id"}:
            continue
        if key in fields:
            yield f"{key} が重複しています"
        value = re.sub(r"\s+#.*$", "", value).strip()
        if len(value) >= 2 and value[0] in "'\"" and value[-1] == value[0]:
            value = value[1:-1]
        fields[key] = value

    status = fields.get("status")
    if status not in {"wip", "accepted", "archive"}:
        yield "status は wip / accepted / archive のいずれかにしてください"
    if path.name == "_template.md":
        if status != "wip":
            yield "雛形は wip から始めてください"
        return

    doc_id = fields.get("id", "")
    if not re.fullmatch("[0-9]{4}", doc_id) or not path.name.startswith(doc_id + "-"):
        yield "4 桁の id とファイル名の先頭を一致させてください"
    elif (path.parent, doc_id) in seen:
        yield f"id {doc_id} が重複しています"
    seen.add((path.parent, doc_id))

    if path.parent == PRODUCT / "spec" and status == "accepted":
        yield from check_criteria(body)


def main(readme, removed):
    paths = {Path("README.md"), PRODUCT / "README.md"}
    paths.update(path for path in (Path("AGENTS.md"), Path("CLAUDE.md")) if path.exists())
    paths.update(PRODUCT.rglob("*.md"))
    paths.difference_update(removed)
    removed_paths = {ROOT / path for path in removed}
    seen = set()
    errors = []
    for path in sorted(paths):
        source = readme if path == Path("README.md") else path
        if not source.is_file():
            errors.append(f"{source} が見つかりません")
            continue
        text = prose(source.read_text(encoding="utf-8"))
        errors.extend(f"{source} - {error}" for error in check_links(path, text, removed_paths))
        if path.parent.name in SECTIONS and path.parent.parent == PRODUCT:
            errors.extend(f"{path} - {error}" for error in check_record(path, text, seen))

    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"文書 {len(paths)} 件を検証、エラー {len(errors)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readme", type=Path, default=Path("README.md"), help="置換後の README の元ファイル")
    parser.add_argument("--removed", type=Path, nargs="+", default=(), help="削除予定のファイル")
    args = parser.parse_args()
    sys.exit(main(args.readme, args.removed))
