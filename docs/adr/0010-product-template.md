# 人と AI が同じ仕様を使い、受け入れ条件を CI で確かめる

- **理由**　ツール別の指示に仕様を複製すると、更新漏れが起きる。[共通の文書](../README.md)に現在の約束を集め、ツール固有の手順だけを[分ける](../agents/README.md)。
- **影響**　通常の変更は[必須チェック](../guides/feedback-loop-setup.md)を通してマージする。複製先でテストと保護ルールの設定が必要になる。未決の仕様や不可逆な操作は[人が判断する](../guides/human-in-the-loop.md)。

旧テンプレートの着手承認、GitHub 運用、観測基盤の検討と調査は [旧版の docs](https://github.com/niwaniwa/ai-tools-template/tree/a6a667ec6442fb5b459d3e94f988c348e5d8a244/docs) にある。元のリポジトリでは `git ls-tree -r --name-only a6a667e docs` で探せる。
