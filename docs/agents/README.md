# エージェント用の補足

[開発手順](../guides/workflows.md)は共通です。PR を要約するときは `gh pr view`、`gh pr diff`、`gh pr checks` で差分と結果を確認し、未実行と成功を区別します。

## KANAME を使う場合

開発ワークフローの検証コマンドに `bash scripts/check.sh` を登録し、GitHub への push・PR 作成を有効にします。二重起動を防ぐため、リポジトリ変数 `ENABLE_CODEX` は未設定か `false` にします。

`kaname/` で始まるブランチの PR も CI で検証します。マージは KANAME で対象コミットを承認して行い、GitHub 側では自動マージを予約しません。

## GitHub Actions 用の Bot（任意）

[Bot 用の GitHub App](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/making-authenticated-api-requests-with-a-github-app-in-a-github-actions-workflow) を対象リポジトリだけにインストールします。Contents と Pull requests に読み書きを許可し、main の保護ルールの例外には加えません。

- リポジトリ変数 `BOT_CLIENT_ID` に App の Client ID を設定します。
- GitHub の Environment `agent-bot` を main に制限し、秘密鍵をその環境のシークレット `BOT_PRIVATE_KEY` に登録します。
- [CI 後の自動マージ](../guides/feedback-loop-setup.md)は独立して有効にできます。

## GitHub Actions から Codex に依頼する場合

1. Environment `codex` を main に制限し、`OPENAI_API_KEY` をその環境だけに登録します。[Codex Action](https://developers.openai.com/codex/github-action/) は API を利用するため、課金と送信範囲を確認します。
2. リポジトリ変数 `ENABLE_CODEX=true` を設定し、[ラベル定義](../../.github/labels.yml)の `codex` を GitHub に作成します。
3. 書き込み権限のある人が合意済みの Issue に `codex` を付けると、[実装ジョブ](../../.github/workflows/codex.yml)が差分を作ります。別ジョブが Bot 名義で署名付きコミットと PR を作成します。差分が空の場合や `.github/workflows/` に変更がある場合は PR を作りません。

`human`・`blocked`・`needs-spec` の付いた Issue は対象外です。Issue には秘密情報を含めません。Bot の秘密鍵は実装ジョブに渡しません。

Claude 連携を使う場合のみ、リポジトリ変数 `ENABLE_CLAUDE=true` とシークレット `CLAUDE_CODE_OAUTH_TOKEN` を設定します。
