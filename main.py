"""dbt ビルド + メタデータ生成パイプライン。"""

import io
import urllib.request
import zipfile
from pathlib import Path

from dbt.cli.main import dbtRunner

URL = "https://www.post.japanpost.jp/service/search/zipcode/download/utf/zip/utf_ken_all.zip"
OFFICE_URL = "https://www.post.japanpost.jp/service/search/zipcode/download/office/zip/jigyosyo.zip"


def extract(body: bytes, filename: str, encoding: str) -> None:
    """配布元のファイル名の大小文字を吸収し、文字コードを UTF-8 にそろえる。"""
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        [member] = [name for name in archive.namelist() if name.lower() == filename]
        csv = archive.read(member).decode(encoding)
    if not csv.strip():
        raise ValueError(f"Empty postal data: {filename}")
    Path("data").mkdir(exist_ok=True)
    Path("data", filename).write_text(csv, encoding="utf-8")


def download() -> None:
    for url, filename, encoding in (
        (URL, "utf_ken_all.csv", "utf-8"),
        (OFFICE_URL, "jigyosyo.csv", "cp932"),
    ):
        with urllib.request.urlopen(url, timeout=300) as res:
            extract(res.read(), filename, encoding)


def main():
    download()
    dbt = dbtRunner()

    result = dbt.invoke(["deps"])
    if not result.success:
        raise SystemExit("dbt deps failed")

    result = dbt.invoke(["run"])
    if not result.success:
        raise SystemExit("dbt run failed")

    # 原典との全件比較を通ったときだけ公開用のメタデータを生成する。
    result = dbt.invoke(["test", "--select", "path:tests/postal_addresses.sql"])
    if not result.success or not result.result.results or any(
        test.status != "pass" for test in result.result.results
    ):
        raise SystemExit("Postal address reconciliation did not pass")

    result = dbt.invoke(["docs", "generate"])
    if not result.success:
        raise SystemExit("dbt docs generate failed")


if __name__ == "__main__":
    main()
