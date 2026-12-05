"""Read the UCI Online Retail II workbook once and write one Parquet file.

No cleaning here: every row is kept as delivered, plus its sheet and Excel row number,
so each later filter can be traced back to a cell in the original file.
"""
import hashlib
from pathlib import Path

import pandas as pd

RAW = Path("data/raw/online_retail_II.xlsx")
OUT = Path("data/online_retail_ii.parquet")
SHA256 = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"  # see decisions.md
ROWS = 1_067_371  # UCI dataset page


def main():
    assert hashlib.sha256(RAW.read_bytes()).hexdigest() == SHA256, "workbook differs from the UCI file"
    sheets = pd.read_excel(RAW, sheet_name=None, engine="calamine", dtype={"Invoice": str, "StockCode": str, "Description": str})
    df = pd.concat(
        [d.assign(sheet=name, excel_row=range(2, len(d) + 2)) for name, d in sheets.items()],
        ignore_index=True,
    )
    assert len(df) == ROWS, len(df)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df["customer_id"] = df["customer_id"].astype("Int64")
    df.to_parquet(OUT, index=False)
    print(f"{len(df):,} rows, sheets {list(sheets)} -> {OUT}")


if __name__ == "__main__":
    main()
