import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
MART = "models/addresses/mart/mart_postal_codes"


class PostalCodesTest(unittest.TestCase):
    def test_csv_to_mart(self):
        with TemporaryDirectory() as directory, chdir(directory), duckdb.connect() as db:
            Path("data").mkdir()
            Path("data/utf_ken_all.csv").write_text(
                '01101,"001  ","0012345",ケン,シ,ヒガシ,○○県,○○市,東,0,0,0,1,0,0\n'
                '01101,"001  ","0012345",ケン,シ,ニシ,○○県,○○市,西,0,0,0,1,0,0\n',
                encoding="utf-8",
            )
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
                rows, [("0012345", "001  ", "東"), ("0012345", "001  ", "西")]
            )
            check = env.get_template("tests/postal_codes.sql").render()
            self.assertEqual(db.execute(check).fetchall(), [])


if __name__ == "__main__":
    unittest.main()
