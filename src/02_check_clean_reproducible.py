"""Check that the cleaning step is reproducible.

Reruns src/01_clean.py into a temporary folder (deleted afterwards) and compares the
new outputs with the existing ones. No randomness, so no seed is needed.

Reads:  data/derived/01_clean_reviews.parquet  (from src/01_clean.py)
        results/01_clean_log.csv               (from src/01_clean.py)
        results/01_clean_abv_flags.csv         (from src/01_clean.py)
        src/01_clean.py                        (run again, with --out-dir <temp folder>)
Writes: results/02_check_clean_reproducible.csv  one row per check: PASS or FAIL

Run:  uv run python src/02_check_clean_reproducible.py
Exits with an error if any check fails (the CSV is still written first).
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OLD_CLEAN = ROOT / "data" / "derived" / "01_clean_reviews.parquet"
OLD_LOG = ROOT / "results" / "01_clean_log.csv"
OLD_FLAGS = ROOT / "results" / "01_clean_abv_flags.csv"
OUT = ROOT / "results" / "02_check_clean_reproducible.csv"


def frames_equal(a: pd.DataFrame, b: pd.DataFrame) -> tuple[bool, str]:
    try:
        pd.testing.assert_frame_equal(a, b, check_exact=True)
        return True, "identical"
    except AssertionError as e:
        return False, str(e).replace("\n", " ")[:300]


def main() -> None:
    old = pd.read_parquet(OLD_CLEAN)
    old_log = pd.read_csv(OLD_LOG)
    old_flags = pd.read_csv(OLD_FLAGS)

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [sys.executable, str(ROOT / "src" / "01_clean.py"), "--out-dir", tmp],
            check=True, stdout=subprocess.DEVNULL,
        )
        new = pd.read_parquet(Path(tmp) / "01_clean_reviews.parquet")
        new_log = pd.read_csv(Path(tmp) / "01_clean_log.csv")
        new_flags = pd.read_csv(Path(tmp) / "01_clean_abv_flags.csv")

    rows = []

    def check(name: str, ok: bool, previous, rerun, detail: str = "") -> None:
        rows.append({"check": name, "result": "PASS" if ok else "FAIL",
                     "previous": previous, "rerun": rerun, "detail": detail})

    check("Same number of rows", len(old) == len(new), len(old), len(new))
    check("Same columns, same order", list(old.columns) == list(new.columns),
          len(old.columns), len(new.columns), ", ".join(old.columns))
    check("Same column types", old.dtypes.equals(new.dtypes),
          "; ".join(f"{c}={t}" for c, t in old.dtypes.items()),
          "; ".join(f"{c}={t}" for c, t in new.dtypes.items()))
    ok, detail = frames_equal(old, new)
    check("Same values in every cell, same row order", ok, "", "", detail)
    ok, detail = frames_equal(old_log, new_log)
    check("Same cleaning log", ok, len(old_log), len(new_log), detail)
    ok, detail = frames_equal(old_flags, new_flags)
    check("Same ABV flags", ok, len(old_flags), len(new_flags), detail)

    report = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(OUT, index=False)
    print(report[["check", "result"]].to_string(index=False))
    print(f"Wrote {OUT.relative_to(ROOT)}")
    if (report["result"] == "FAIL").any():
        sys.exit("Reproducibility check FAILED")


if __name__ == "__main__":
    main()
