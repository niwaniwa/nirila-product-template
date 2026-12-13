# テンプレートの初期化

[開発環境](../steering/tech.md)を用意し、`bash scripts/check.sh` で[講座予約の例](development-loop-playbook.md)と初期化・配布のテストを試せます。[設計の理由](../adr/0010-product-template.md)

## 複製先で一度だけ実行

README やテストを書き換える前に、対象一覧とリポジトリ名を確認してください。

```bash
bash scripts/init-template.sh --dry-run
bash scripts/init-template.sh
git diff --stat
```

`--dry-run` は対象と初期化後のリンクを確認します。実行時は `y` で進み、`--yes` で確認を省略できます。対象に未コミットの変更がある場合や、共通 lint に失敗した場合は差し替え前に止まります。

README を差し替え、このガイド、記入例、テンプレート固有の ADR・テスト、初期化スクリプトを削除します。lint と GitHub Actions の設定は引き継ぎます。GitHub 側の設定は変更しません。

## 最初の機能を作る

1. README に利用方法を書き、[目的と用語](../steering/product.md)、[実行環境](../steering/tech.md)を決めます。
2. [開発手順](workflows.md)に沿って仕様を決め、受け入れテストを書きます。`scripts/ci/test.sh` に登録するまで共通の検証は失敗します。文書だけなら `bash scripts/validate-docs.sh` で検証できます。
3. [CI と自動マージ](feedback-loop-setup.md)を設定し、配布先が決まったら[リリース手順](release-checklist.md)を確認します。
