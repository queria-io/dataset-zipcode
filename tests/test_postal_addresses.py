import io
import unittest
import zipfile
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import duckdb
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from main import extract, main

ROOT = Path(__file__).resolve().parents[1]


def office_zip():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(
            "JIGYOSYO.CSV",
            (
                '01101,ﾃｽﾄ,試験局,○○県,○○市,東,,0012345,001,○○,0,0,0\n'
                '01101,ﾃｽﾄ,試験局,○○県,○○市,,（私書箱）,0012346,001,○○,1,0,1\n'
                '01101,ﾊｲｼ,旧局,○○県,○○市,東,,0012347,001,○○,0,0,5\n'
            ).encode("cp932"),
        )
    return data.getvalue()


class PostalAddresses(unittest.TestCase):
    @patch("main.download")
    @patch("main.dbtRunner")
    def test_requires_reconciliation_before_docs(self, runner, _download):
        for status in ("pass", "fail", "skipped", None):
            with self.subTest(status=status):
                calls = []

                def invoke(args):
                    calls.append(args)
                    tests = [] if status is None else [SimpleNamespace(status=status)]
                    return SimpleNamespace(
                        success=args[0] != "test" or status != "fail",
                        result=SimpleNamespace(results=tests),
                    )

                runner.return_value.invoke.side_effect = invoke
                if status == "pass":
                    main()
                    self.assertEqual(calls[-1], ["docs", "generate"])
                else:
                    with self.assertRaises(SystemExit):
                        main()
                    self.assertNotIn(["docs", "generate"], calls)
                self.assertEqual(calls[2], ["test", "--select", "path:tests/postal_addresses.sql"])

    def test_candidates(self):
        with TemporaryDirectory() as folder, chdir(folder), duckdb.connect() as db:
            extract(office_zip(), "jigyosyo.csv", "cp932")
            extract(office_zip(), "jigyosyo.csv", "cp932")
            rows = [
                ("0012345", "東", "ヒガシ"),
                ("0012345", "一円", "イチエン"),
                ("0012348", "東町（次のビルを除く）", "ヒガシチョウ（ツギノビルヲノゾク）"),
                ("0012349", "東町ビル（２階）", "ヒガシチョウビル（２カイ）"),
                ("0012350", "東町ビル（地階・階層不明）", "ヒガシチョウビル（チカイ）"),
                ("0012351", "以下に掲載がない場合", "イカニケイサイガナイバアイ"),
                ("0012352", "○○市一円", "マルマルシイチエン"),
                ("0012353", "○○市の次に番地がくる場合", "マルマルシ"),
                ("0012354", "西ビル（１階）", "ニシビル（１カイ）"),
            ]
            Path("data/utf_ken_all.csv").write_text("".join(
                f'01101,"001  ",{code},ケン,シ,{kana},○○県,○○市,{town},0,0,0,0,0,0\n'
                for code, town, kana in rows
            ), encoding="utf-8")
            env = Environment(loader=FileSystemLoader(ROOT), undefined=StrictUndefined)
            env.globals["ref"] = lambda name: name
            env.globals["read_zipcode_csv"] = env.get_template(
                "macros/read_zipcode_csv.sql"
            ).module.read_zipcode_csv
            env.globals["lg_code_with_check_digit"] = env.get_template(
                "macros/lg_check_digit.sql"
            ).module.lg_code_with_check_digit
            for model in (
                "raw/raw_zipcode", "raw/raw_postal_offices", "stg/stg_zipcode",
                "stg/stg_postal_offices", "mart/mart_postal_addresses",
            ):
                sql = env.get_template(f"models/addresses/{model}.sql").render()
                db.execute(f"CREATE TABLE {Path(model).name} AS {sql}")
            mart = ROOT / "models/addresses/mart/mart_postal_addresses"
            fields = db.execute("DESCRIBE mart_postal_addresses").fetchall()
            self.assertEqual(
                [{"name": x[0], "data_type": x[1]} for x in fields],
                yaml.safe_load(mart.with_suffix(".yml").read_text())["models"][0]["columns"],
            )
            self.assertEqual(
                [x[0] for x in fields],
                [x["name"] for x in yaml.safe_load(mart.with_suffix(".fdl.yml").read_text())["columns"]],
            )
            check = env.get_template("tests/postal_addresses.sql").render()
            self.assertEqual(db.execute(check).fetchall(), [])
            got = db.execute("""
                SELECT postal_code, kind, town, town_kana, building, floor, office_name_kana
                FROM mart_postal_addresses
            """).fetchall()
            self.assertCountEqual(got, [
                ("0012345", "area", "東", "ヒガシ", None, None, None),
                ("0012345", "area", "一円", "イチエン", None, None, None),
                ("0012345", "office", "東", None, None, None, "ﾃｽﾄ"),
                ("0012346", "po_box", None, None, None, None, "ﾃｽﾄ"),
                ("0012348", "area", "東町", "ヒガシチョウ", None, None, None),
                ("0012349", "area", "東町", "ヒガシチョウ", "ビル", "２階", None),
                ("0012350", "area", "東町", "ヒガシチョウ", "ビル", None, None),
                ("0012351", "area", None, None, None, None, None),
                ("0012352", "area", None, None, None, None, None),
                ("0012353", "area", None, None, None, None, None),
                ("0012354", "area", None, None, None, "１階", None),
            ])
