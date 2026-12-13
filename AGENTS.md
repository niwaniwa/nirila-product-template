# エージェントの入口

- [README](README.md) と [文書の索引](docs/README.md) から、変更に関係する方針、仕様、ADR を選んで読む。
- [共通の開発手順](docs/guides/workflows.md) に従う。振る舞いを変えるときは受け入れ条件に対応するテストを先に書く。
- `bash scripts/check.sh` を実行し、結果と未検証の範囲を報告する。判断が必要な場合は [判断基準](docs/guides/human-in-the-loop.md) を参照する。
- このファイルは AI が保守してよい。共通の知識は `docs/` の該当箇所へ、ツール特有の補足は [docs/agents/](docs/agents/README.md) へ置き、ここには入口だけを残す。
