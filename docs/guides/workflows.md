# 開発手順

ローカルと CI の検証は `bash scripts/check.sh` で実行します。

- **機能追加・仕様変更**　[業務用語](../steering/product.md) をそろえ、[仕様](../spec/_template.md) で正常時と境界での結果を決めます（SDD）。合意した例を先に受け入れテストにします（ATDD）。
- **不具合**　既存の仕様に沿って再現テストを書きます。
- **内部の整理・文言修正**　既存の振る舞いを確かめます。新しい文書は不要です。

テストが意図した理由で失敗することを確かめ、最小の実装で通してから[設計](../steering/structure.md)を整えます（TDD）。

[PR](../../.github/pull_request_template.md) は一つの目的に絞り、変更理由、対象の条件とテスト結果、未検証の範囲を残します。[人の判断](human-in-the-loop.md)が済み、[必須チェック](feedback-loop-setup.md)を通った変更をマージします。
