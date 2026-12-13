# 開発例　講座の最後の一席を予約する

参加希望者は、申し込んだ時点で席を確保できたか知りたい。そこで、一人が一席を申し込む場面を [仕様の記入例](../spec/0001-example.md) にしました。ここでは、その条件をどうテストにするかを追います。

## どこで判断するか

講座管理は開催回と初期定員を決めます。予約受付は開催回ごとの残席を管理します。残席を減らせるのは予約受付だけです。

[設計と依存方向](../steering/structure.md) に従い、業務ルールをドメイン、読み出しと保存の順序をユースケースに置きます。保存先を外から渡せば、DB がなくても業務ルールを試せます。

## テストで区別する結果

- **AC-01**　最後の一席に申し込むと、保存先から読み直した残席が 0 になる。
- **AC-02**　満席ならエラーを返し、書き込みは一度も行わない。画面に満席と表示されても裏で保存してしまう不具合を検出できる。

実際の開発では条件を一つ選び、テストが期待どおり失敗することを確かめ、通るために必要な実装を加えます。以下の完成例は上から順に実行できます。

## Python で試す

開催回が残席を判定します。すでに満席のときと、データ自体が不正なときを区別します。

```pycon
>>> from dataclasses import dataclass, replace
>>> class SoldOut(Exception):
...     pass
>>> @dataclass(frozen=True)
... class Session:
...     remaining: int
...     def __post_init__(self):
...         if self.remaining < 0:
...             raise ValueError("残席は負にできません")
...     def reserve_one(self):
...         if self.remaining == 0:
...             raise SoldOut()
...         return replace(self, remaining=self.remaining - 1)

```

ユースケースは保存方法を外から受け取ります。AC-01 では、辞書を保存先として結果を読み直します。

```pycon
>>> def book_one(session_id, load, save):
...     session = load(session_id)
...     save(session_id, session.reserve_one())
>>> sessions = {"morning": Session(1)}
>>> book_one("morning", sessions.get, sessions.__setitem__)
>>> sessions["morning"].remaining
0

```

AC-02 では、直前に満席になった回にもう一度申し込みます。保存処理が呼ばれないことも確認します。

```pycon
>>> from unittest import TestCase
>>> from unittest.mock import Mock
>>> save = Mock()
>>> with TestCase().assertRaises(SoldOut):
...     book_one("morning", sessions.get, save)
>>> save.assert_not_called()
>>> with TestCase().assertRaises(ValueError):
...     Session(-1)

```

このページのコード例はテンプレートのルートでまとめて検証できます。

```bash
python3 -B -m doctest -v docs/guides/development-loop-playbook.md
```

この例は一件ずつ処理する場合を扱います。同時に二人が最後の一席を読み取る場合は、条件付き更新などで競合を検出し、実際の保存先を使う結合テストで一件だけ確定することを確認します。
