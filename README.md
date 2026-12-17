# 郵便番号

日本郵便が公開する全国の郵便番号と、都道府県・市区町村・町域の名称（漢字・カナ）、全国地方公共団体コードの対応を収録したデータセットです。郵便番号から `local_government_code` を引いて、市区町村単位の統計と結合できます。

## 出典と利用条件

- [日本郵便「郵便番号データダウンロード」](https://www.post.japanpost.jp/zipcode/dl/utf-zip.html)の住所の郵便番号（UTF-8 の CSV）を加工して作成しています
- 郵便番号データは[自由に利用できます](https://www.post.japanpost.jp/zipcode/dl/utf-readme.html)

## テーブル

`addresses.postal_codes` は 1 行が 1 郵便番号 × 1 町域です。

| 列 | 内容 |
| --- | --- |
| `postal_code` | 郵便番号（ハイフンなし 7 桁） |
| `old_postal_code` | 旧郵便番号（5 桁） |
| `local_government_code` | 全国地方公共団体コード（6 桁） |
| `prefecture` / `city` / `town` | 都道府県 / 市区町村 / 町域（漢字） |
| `prefecture_kana` / `city_kana` / `town_kana` | 都道府県 / 市区町村 / 町域（カナ） |
| `has_multiple_postal_codes` | 1 つの町域に複数の郵便番号がある（0/1） |
| `is_numbered_by_small_administrative_unit` | 小字ごとに番地を振っている町域（0/1） |
| `has_chome` | 丁目がある町域（0/1） |
| `has_multiple_towns` | 1 つの郵便番号が複数の町域を表す（0/1） |
| `update_status` | 0=変更なし、1=変更あり、2=廃止 |
| `update_reason` | 0=変更なし、1=市政施行、2=住居表示、3=区画整理、4=郵便区調整、5=訂正、6=廃止 |

## 使い方

郵便番号から住所と団体コードを引く:

```sql
SELECT postal_code, local_government_code, prefecture, city, town
FROM zipcode.addresses.postal_codes
WHERE postal_code = '1910011';
```

統計と結合する手順は [郵便番号から市区町村統計につなげる](docs/join-municipal-stats.md) にあります。

## 注意

- 1 つの郵便番号が複数の町域にまたがると複数行になります。郵便番号で結合するときは、`local_government_code` の重複を除くか `has_multiple_towns` を確認してください
- 町域が「以下に掲載がない場合」の行は、その市区町村の既定の郵便番号です
- 事業所の個別郵便番号は収録していません

## ローカルテスト

`uv run python -m unittest discover -s tests` で合成 CSV から公開テーブルまでの SQL を DuckDB で検証できます。元データの取得や公開は行いません。列の型と順序は dbt の契約と照合します。

`tests/postal_codes.sql` は郵便番号が半角数字 7 桁であることと、旧郵便番号の末尾の空白や同じ郵便番号の複数町域を含めて入力と出力が一致することを確認します。
