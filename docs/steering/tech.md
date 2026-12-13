# 開発環境

共通の検証には Git、Bash、Python 3.10 以上、curl を使います。[共通 lint](../guides/feedback-loop-setup.md) の初回実行には GitHub Releases への接続が必要です。

[Dev Container](../../.devcontainer/devcontainer.json) を使う場合は、Docker を起動し、VS Code の Dev Containers 拡張で `Dev Containers: Reopen in Container` を実行します。開いたターミナルで `bash scripts/check.sh` を実行できます。

## アプリケーションの準備

1. ［ランタイムとバージョン、依存関係の導入コマンド］
2. ［必要な環境変数の名前・用途・取得先。秘密値は Git やログに残さない］
3. ［起動コマンド、接続先、成功時の表示］

[CI の設定](../guides/feedback-loop-setup.md)にも同じ環境を反映します。

## 運用

- **データ**　［保存先、保持期間、移行と復旧の方法］
- **配布**　［配布先、異常を検知する指標、切り戻し手順、担当者］
