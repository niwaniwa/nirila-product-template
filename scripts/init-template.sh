#!/usr/bin/env bash
# 新しいプロダクトの複製先で一度だけ実行する。削除対象を明示し、ほかの記録は残す。
set -euo pipefail

case "$#:${1:-}" in
  0:|1:--yes|1:--dry-run) ;;
  *) echo "使い方: bash scripts/init-template.sh [--dry-run|--yes]" >&2; exit 2 ;;
esac

cd "$(dirname "$0")/.."
if [[ "$(git rev-parse --show-toplevel 2>/dev/null)" != "$PWD" ]]; then
  echo "複製先の Git リポジトリで実行してください。" >&2
  exit 1
fi

template_files=(
  docs/adr/0010-product-template.md
  docs/spec/0001-example.md
  docs/guides/template-overview.md
  docs/guides/development-loop-playbook.md
  scripts/ci/test.sh
  scripts/tests/test_template.py
  scripts/tests/test_auto_merge.py
  scripts/init-template.sh
)
readme=scripts/templates/README.md.in
echo "対象リポジトリ $PWD"
echo "$readme を README.md に移動し、以下を削除します。"
printf '  %s\n' "${template_files[@]}"
echo "Ruff・ShellCheck・actionlint を準備し、GitHub Actions の CI と Dev Container を残します。"

if [[ ! -f "$readme" ]]; then
  echo "README の雛形がありません。初期化済みか確認してください。" >&2
  exit 1
fi
# 初期化後のリンク切れを、ファイルの移動・削除前に検出する。
bash scripts/validate-docs.sh
bash scripts/validate-docs.sh --readme "$readme" --removed "$readme" "${template_files[@]}"
[[ "${1:-}" != --dry-run ]] || exit 0

changes=$(git status --porcelain --untracked-files=all -- README.md "$readme" "${template_files[@]}")
if [[ -n "$changes" ]]; then
  echo "対象に未コミットの変更があります。初期化を中止します。" >&2
  echo "$changes" >&2
  exit 1
fi
if [[ "${1:-}" != --yes ]]; then
  read -r -p "複製先を初期化しますか？ [y/N] " answer
  case "$answer" in
    [yY]|[yY][eE][sS]) ;;
    *) echo "中止しました。"; exit 0 ;;
  esac
fi

# 共通の CI 設定はそのまま引き継ぐ。lint に失敗したらテンプレートを残す。
python3 -B scripts/ci/lint.py
mv "$readme" README.md
rm -f -- "${template_files[@]}"

echo "初期化しました。git diff で確認してください。"
echo "docs/README.md を参考に、README.md と docs/steering/ を記入してください。"
echo "CI の verify は bash scripts/check.sh を実行し、テストを登録するまで失敗します。"
echo "scripts/ci/test.sh の設定方法は docs/guides/feedback-loop-setup.md を参照してください。"
