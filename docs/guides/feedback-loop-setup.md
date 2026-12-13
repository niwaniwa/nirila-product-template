# CI と自動マージ

[CI の verify](../../.github/workflows/ci.yml) とローカルは `bash scripts/check.sh` で同じ検証を実行します。対象は main 向け PR、マージキュー、main への push です。

1. 文書と[配布設定](release-checklist.md)を検証します。
2. [共通 lint](../../scripts/ci/lint.py) は Python に Ruff、`scripts/` のシェルに ShellCheck、Actions に actionlint を使います。Linux・macOS の x64 / ARM64 に対応し、初回取得した配布物を[固定した SHA-256](../../scripts/ci/linters.lock)と照合します。
3. `scripts/ci/` の `lint.sh` → `typecheck.sh` → **`test.sh`** → `build.sh` を Bash で実行します。プロダクト固有の lint は `lint.sh` に追加できます。

初期化後は **`scripts/ci/test.sh` が必須** です。受け入れテストと回帰テストを登録し、0件でも失敗するようランナーを設定します。必要なランタイムや依存関係は CI でも検証前に用意します。

## main を保護する

1. PR で `verify` を一度実行し、[CODEOWNERS](../../.github/CODEOWNERS) のコメント例を実際の担当者に置き換えます。
2. Settings → Rules → Rulesets で [main 用の設定](../../.github/rulesets/main.json) を[インポート](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)するか、既存ルールに PR 必須と最新の main を含む `verify` 必須を追加します。発行元は GitHub Actions にします。失敗する PR と承認待ちの変更が止まることを確認します。
3. Settings → General → Pull Requests で squash を有効にし、[コミットの既定メッセージ](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests)に PR のタイトルと説明を選びます。

## 自動マージを使う場合

[Bot の設定](../agents/README.md)後、リポジトリ変数 `ENABLE_AUTO_MERGE=true` で[自動マージ](../../.github/workflows/auto-merge.yml)を有効にします。CI 成功時に、同じリポジトリから main に向けた PR の最新コミットが検証済みで、マージ可能な場合に限り squash します。人が作った PR も対象です。

[KANAME](../agents/README.md#kaname-を使う場合) の PR は、ブランチの先頭が `kaname/` または本文に `<!-- kaname-workflow:… -->` があれば除外します。

下書き、レビュー待ち、`human`・`blocked`・`needs-spec` 付きの PR、[要確認パス](../../scripts/ci/auto_merge.py)の変更は残します。保留を解消したら CI を再実行します。
