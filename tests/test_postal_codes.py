import unittest
from contextlib import chdir, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
MART = "models/addresses/mart/mart_postal_codes"


class PostalCodesTest(unittest.TestCase):
    @contextmanager
    def build_mart(self, csv):
        with TemporaryDirectory() as directory, chdir(directory), duckdb.connect() as db:
            Path("data").mkdir()
            Path("data/utf_ken_all.csv").write_text(csv, encoding="utf-8")
            env = Environment(loader=FileSystemLoader(ROOT), undefined=StrictUndefined)
            env.globals["ref"] = lambda name: name
            env.globals["read_zipcode_csv"] = env.get_template(
                "macros/read_zipcode_csv.sql"
            ).module.read_zipcode_csv
            env.globals["lg_code_with_check_digit"] = env.get_template(
                "macros/lg_check_digit.sql"
            ).module.lg_code_with_check_digit

            for model in ("raw/raw_zipcode", "stg/stg_zipcode", "mart/mart_postal_codes"):
                sql = env.get_template(f"models/addresses/{model}.sql").render()
                db.execute(f"CREATE TABLE {Path(model).name} AS {sql}")

            check = env.get_template("tests/postal_codes.sql").render()
            yield db, check

    def test_csv_to_mart(self):
        csv = (
            '01101,"001  ","0012345",ケン,シ,ヒガシ,○○県,○○市,東,0,0,0,1,0,0\n'
            '01101,"001  ","0012345",ケン,シ,ニシ,○○県,○○市,西,0,0,0,1,0,0\n'
            '01101,"00123","0012346",ケン,シ,キタ,○○県,○○市,北,0,0,0,0,0,0\n'
        )
        with self.build_mart(csv) as (db, check):
            contract = yaml.safe_load((ROOT / f"{MART}.yml").read_text())
            columns = contract["models"][0]["columns"]
            schema = db.execute("DESCRIBE mart_postal_codes").fetchall()
            self.assertEqual(
                [(name, dtype) for name, dtype, *_ in schema],
                [(col["name"], col["data_type"]) for col in columns],
            )
            rows = db.execute(
                "SELECT postal_code, old_postal_code, town FROM mart_postal_codes"
            ).fetchall()
            self.assertCountEqual(
                rows,
                [
                    ("0012345", "001  ", "東"),
                    ("0012345", "001  ", "西"),
                    ("0012346", "00123", "北"),
                ],
            )
            self.assertEqual(db.execute(check).fetchall(), [])

    def test_invalid_old_postal_code(self):
        invalid = ["001", "0012 ", "001AB", "001234", ""]
        csv = "".join(
            f'01101,"{code}","0012345",ケン,シ,ヒガシ,○○県,○○市,東,0,0,0,0,0,0\n'
            for code in invalid
        )
        with self.build_mart(csv) as (db, check):
            failures = db.execute(check).fetchall()
            self.assertCountEqual(
                [(problem, old_code) for problem, _, old_code, *_ in failures],
                [("invalid old_postal_code", code or None) for code in invalid],
            )


if __name__ == "__main__":
    unittest.main()
