#!/usr/bin/env bash
# テンプレート自身のテスト。複製後はプロダクトのテストに置き換える。
set -euo pipefail

python3 -B -m doctest docs/guides/development-loop-playbook.md
python3 -B -m unittest discover -s scripts/tests -v
