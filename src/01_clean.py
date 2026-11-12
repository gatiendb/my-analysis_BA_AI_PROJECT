"""Clean the raw beer reviews, following plan.md ("Sample and cleaning").

Reads:  data/raw/beer_reviews.csv                (read-only; never modified)
Writes: data/derived/01_clean_reviews.parquet    cleaned reviews
        results/01_clean_log.csv                 rows removed at each step, and why
        results/01_clean_abv_flags.csv           beers with unusual ABV (flagged, NOT removed)

No randomness, so no seed is needed.

Run:  uv run python src/01_clean.py
      uv run python src/01_clean.py --out-dir <folder>
      With --out-dir, all three outputs go to <folder> instead. Use this only for the
      reproducibility check; the project outputs are the default paths above.
"""

import argparse
import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"

# SHA-256 of the raw file as downloaded on 2026-11-05 (also recorded in data/README.md).
EXPECTED_SHA256 = "951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26"

EXPECTED_COLUMNS = [
    "brewery_id", "brewery_name", "review_time", "review_overall", "review_aroma",
    "review_appearance", "review_profilename", "beer_style", "review_palate",
    "review_taste", "beer_name", "beer_abv", "beer_beerid",
]
NUMERIC_COLUMNS = [
    "brewery_id", "review_time", "review_overall", "review_aroma", "review_appearance",
    "review_palate", "review_taste", "beer_abv", "beer_beerid",
]
RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
REQUIRED_BEER_FIELDS = ["beer_abv", "beer_style", "beer_name", "beer_beerid"]
PAIR = ["review_profilename", "beer_beerid"]

# Flag thresholds for the ABV investigation. These only FLAG beers to look at; nothing
# is excluded on ABV. Any exclusion rule must first be written into plan.md.
ABV_LOW_FLAG = 0.5   # flag ABV <= 0.5 %
ABV_HIGH_FLAG = 20.0  # flag ABV > 20 %


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    if args.out_dir:
        out_clean = args.out_dir / "01_clean_reviews.parquet"
        out_log = args.out_dir / "01_clean_log.csv"
        out_flags = args.out_dir / "01_clean_abv_flags.csv"
    else:
        out_clean = ROOT / "data" / "derived" / "01_clean_reviews.parquet"
        out_log = ROOT / "results" / "01_clean_log.csv"
        out_flags = ROOT / "results" / "01_clean_abv_flags.csv"

    log: list[dict] = []

    def record(step: str, rule: str, before: int, removed: int, reason: str) -> None:
        log.append({"step": step, "rule": rule, "rows_before": before,
                    "rows_removed": removed, "rows_after": before - removed,
                    "reason": reason})
        print(f"[{step}] {rule}: {before:,} -> {before - removed:,} (removed {removed:,})")

    # ---- Step 0: load and check the input ------------------------------------
    sha_before = sha256(RAW)
    assert sha_before == EXPECTED_SHA256, f"Raw file changed: SHA-256 {sha_before}"
    raw = pd.read_csv(RAW)  # read-only
    assert list(raw.columns) == EXPECTED_COLUMNS, f"Unexpected columns: {list(raw.columns)}"
    for c in NUMERIC_COLUMNS:
        assert pd.api.types.is_numeric_dtype(raw[c]), f"{c} is not numeric ({raw[c].dtype})"
    blank_names = int(raw["review_profilename"].dropna().str.strip().eq("").sum())
    assert blank_names == 0, (
        f"{blank_names} reviewer names are blank/whitespace; plan.md does not say how "
        "to treat them. Stop and ask."
    )
    n_raw = len(raw)
    record("0", "Load raw file", n_raw, 0,
           "Checksum, 13 columns and numeric types verified; no blank reviewer names.")

    # ---- Step 1: exclude rows missing required beer fields -------------------
    missing = raw[REQUIRED_BEER_FIELDS].isna()
    step1_drop = missing.any(axis=1)
    per_col = ", ".join(f"{c}: {int(missing[c].sum()):,}" for c in REQUIRED_BEER_FIELDS)
    df = raw[~step1_drop]
    record("1", "Exclude rows missing beer_abv, beer_style, beer_name or beer_beerid",
           n_raw, int(step1_drop.sum()), f"Missing per column ({per_col}).")

    # ---- Step 2: one review per named reviewer-beer pair ---------------------
    named = df[df["review_profilename"].notna()]
    anon = df[df["review_profilename"].isna()]
    before = len(df)

    # 2a. Drop reviews older than the pair's latest review.
    pair_max = named.groupby(PAIR)["review_time"].transform("max")
    older = named["review_time"] < pair_max
    latest = named[~older]
    record("2a", "Named pairs: drop reviews older than the pair's latest", before,
           int(older.sum()), "plan.md: retain the most recent review per reviewer-beer pair.")

    # 2b. Ties for the latest time that are identical in every column: keep one.
    latest_unique = latest.drop_duplicates(subset=EXPECTED_COLUMNS, keep="first")
    n_identical = len(latest) - len(latest_unique)
    record("2b", "Named pairs: collapse identical tied latest reviews to one",
           before - int(older.sum()), n_identical,
           "plan.md: if tied latest records are identical, keep one.")

    # 2c. Ties for the latest time that differ: drop all tied records of that pair.
    per_pair = latest_unique.groupby(PAIR)["review_time"].transform("size")
    conflict = per_pair > 1
    conflict_pairs = latest_unique.loc[conflict, PAIR].drop_duplicates()
    named_kept = latest_unique[~conflict]
    record("2c", "Named pairs: drop conflicting tied latest reviews (no older substitute)",
           before - int(older.sum()) - n_identical, int(conflict.sum()),
           f"plan.md: conflicting tied latest records excluded; "
           f"{len(conflict_pairs):,} pair(s) affected.")

    # ---- Step 3: anonymous reviews kept, each as its own review --------------
    df = pd.concat([named_kept, anon]).sort_index()  # restore raw row order
    record("3", "Anonymous reviews: keep each as a separate review", len(df), 0,
           f"{len(anon):,} rows with no reviewer name; never grouped or deduplicated.")

    # ---- Step 4: ratings present and within 0-5 ------------------------------
    r = df[RATINGS]
    valid = (r.notna() & r.ge(0) & r.le(5)).all(axis=1)
    before = len(df)
    df = df[valid]
    record("4", "Require all five ratings present and between 0 and 5 inclusive",
           before, int((~valid).sum()), "plan.md; zero ratings are kept on purpose.")

    # ---- Step 5: ABV investigation (flag only) -------------------------------
    flagged = df[(df["beer_abv"] <= ABV_LOW_FLAG) | (df["beer_abv"] > ABV_HIGH_FLAG)]
    flags = (
        flagged.groupby("beer_beerid")
        .agg(beer_name=("beer_name", "first"), brewery_name=("brewery_name", "first"),
             beer_style=("beer_style", "first"), beer_abv=("beer_abv", "first"),
             n_reviews=("beer_name", "size"))
        .reset_index()
    )
    flags.insert(0, "flag", flags["beer_abv"].map(
        lambda a: f"ABV <= {ABV_LOW_FLAG}%" if a <= ABV_LOW_FLAG else f"ABV > {ABV_HIGH_FLAG}%"))
    flags = flags.sort_values(["beer_abv", "beer_beerid"]).reset_index(drop=True)
    record("5", "ABV investigation: flag unusual values, remove nothing", len(df), 0,
           f"{len(flags):,} beers flagged ({len(flagged):,} reviews); see 01_clean_abv_flags.csv.")

    # ---- Checks: stop with an error if cleaning did not do what the plan says --
    total_removed = sum(e["rows_removed"] for e in log)
    assert n_raw - total_removed == len(df), "Row accounting does not add up"
    assert df[REQUIRED_BEER_FIELDS].notna().all().all(), "Missing required beer fields remain"
    assert (df[RATINGS].notna() & df[RATINGS].ge(0) & df[RATINGS].le(5)).all().all(), \
        "Invalid ratings remain"
    named_out = df[df["review_profilename"].notna()]
    assert not named_out.duplicated(subset=PAIR).any(), "A named reviewer-beer pair appears twice"
    raw_named = raw[raw["review_profilename"].notna()]
    raw_max = raw_named.groupby(PAIR)["review_time"].max().rename("raw_max").reset_index()
    chk = named_out.merge(raw_max, on=PAIR, how="left")
    assert (chk["review_time"] == chk["raw_max"]).all(), "An older review was substituted"
    leftover = named_out.merge(conflict_pairs, on=PAIR, how="inner")
    assert leftover.empty, "A pair dropped for a conflicting tie still has rows"
    raw_ok = raw[~step1_drop]
    raw_ok = raw_ok[(raw_ok[RATINGS].notna() & raw_ok[RATINGS].ge(0)
                     & raw_ok[RATINGS].le(5)).all(axis=1)]
    anon_expected = raw_ok.index[raw_ok["review_profilename"].isna()]
    assert anon_expected.isin(df.index).all(), "An anonymous review was lost"
    for col in ["beer_name", "beer_style", "beer_abv", "brewery_id"]:
        assert (df.groupby("beer_beerid")[col].nunique() == 1).all(), \
            f"beer_beerid maps to several {col}"

    # ---- Step 6: write outputs -----------------------------------------------
    df = df.reset_index(drop=True)
    df["review_date"] = pd.to_datetime(df["review_time"], unit="s", utc=True)
    for p in (out_clean, out_log, out_flags):
        p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_clean, index=False)
    pd.DataFrame(log).to_csv(out_log, index=False)
    flags.to_csv(out_flags, index=False)

    assert sha256(RAW) == sha_before, "Raw file changed during the run"
    print(f"All checks passed. {n_raw:,} raw rows -> {len(df):,} clean rows "
          f"({total_removed:,} removed).")
    print(f"Wrote {out_clean}, {out_log}, {out_flags}")


if __name__ == "__main__":
    main()
