#!/usr/bin/env bash
# 検証中は --check で構文まで確認する。配布時にも同じ検査を行う。
set -euo pipefail
case "$#:${1:-}" in
  0:|1:--check) ;;
  *) echo "使い方: bash scripts/deploy.sh [--check]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")/.."

for script in scripts/cd/deploy.sh scripts/cd/smoke.sh; do
  if [[ ! -f "$script" ]] || ! grep -Eq '^[[:space:]]*[^#[:space:]]' "$script"; then
    echo "エラー: $script を設定してから配布を有効にしてください。" >&2
    exit 1
  fi
  bash -n "$script"
done
[[ "${1:-}" != --check ]] || exit 0

bash -eo pipefail scripts/cd/deploy.sh
bash -eo pipefail scripts/cd/smoke.sh
