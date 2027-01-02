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
| `old_postal_code` | 旧郵便番号（半角数字 5 桁、または半角数字 3 桁と末尾の半角スペース 2 つ） |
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
- 事業所の個別郵便番号は次の表で引けます

## 町域と事業所の郵便番号

`addresses.postal_addresses` は住所の郵便番号に[日本郵便の事業所の個別郵便番号](https://www.post.japanpost.jp/service/search/zipcode/download/office/index-zip.html)を加えた表です。[配布元の説明](https://www.post.japanpost.jp/service/search/zipcode/download/office/readme.html)で大口事業所個別番号データの自由な配布が認められています。掲載を希望しない事業所と料金受取人払の番号は含まれません。

```sql
SELECT postal_code, kind, prefecture, city, town, address_detail, building, floor,
       office_name, town_raw
FROM zipcode.addresses.postal_addresses
WHERE postal_code = '1630501';
```

- 廃止行を除いた原典の1行につき1行を収録します。同じ番号に複数の候補がある場合もすべて残します。種別は町域とビルが `area`、大口事業所が `office`、私書箱が `po_box` です。
- 原文は `town_raw` です。住所の `town` と `town_kana` は括弧内の注記を除きます。「以下に掲載がない場合」、市区町村名の直後に番地が続く場合、市区町村の全域を指す場合は null です。
- 階のある行では同じ市区町村で漢字とカナの両方が先頭から一致する最長の町域名を選び、残りを建物名と階に分けます。町域が特定できないときは町域と建物名が、地階・階層不明のときは階が null です。
- 事業所は原典の小字・丁目・番地等を `address_detail` に、事業所名と半角カナを `office_name` と `office_name_kana` に収録します。住所のカナ、建物名と階の分割値はありません。

## テスト

PR と main への push で、GitHub Actions が次のコマンドを実行します。ローカルでも同じコマンドで実行できます。

```sh
uv run --frozen python -B -m unittest discover -s tests
```

合成 CSV を DuckDB で公開テーブルの形式に変換し、列の型と順序を dbt の契約と照合します。元データの取得や公開は行いません。

`tests/postal_codes.sql` は郵便番号が半角数字 7 桁で、旧郵便番号が上記の 5 文字の形式に合うことを確認します。同じ郵便番号の複数町域や重複行も含めて入力と出力を照合します。Python のテストでは、不正な旧郵便番号をこの SQL が検出することも確認します。

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。

## 更新の確認

日本郵便の月次データを対象に、毎日 19:17（日本時間）に町域と事業所の配布ファイルの変更を確認します。入力と公開済みのバージョンが同じ場合は共通処理でビルドを省きます。ビルドでは原典の掲載対象と候補の過不足を重複行も含めて照合し、検査が成功したときだけ次の処理に進みます。
