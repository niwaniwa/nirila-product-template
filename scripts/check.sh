#!/usr/bin/env bash
# ローカルと GitHub Actions で同じ順序、同じ終了コードを使う。
set -euo pipefail
cd "$(dirname "$0")/.."

bash scripts/validate-docs.sh

if [[ "${ENABLE_DEPLOY:-}" == true || -e scripts/cd/deploy.sh || -e scripts/cd/smoke.sh ]]; then
  echo "==> 配布と疎通のスクリプトを検査（実行なし）"
  bash scripts/deploy.sh --check
fi

python3 -B scripts/ci/lint.py
for name in lint typecheck test build; do
  script="scripts/ci/$name.sh"
  if [[ "$name" != test && ! -e "$script" ]]; then
    continue
  fi
  if [[ ! -f "$script" ]] || ! grep -Eq '^[[:space:]]*[^#[:space:]]' "$script"; then
    echo "エラー: $script に実際の検証コマンドを設定してください。" >&2
    exit 1
  fi
  echo "==> $script"
  bash -eo pipefail "$script"
done
echo "検証完了"
