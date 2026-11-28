"""Clean the raw reviews following the "Sample and cleaning" section of plan.md.

Reads:
    data/raw/beer_reviews.csv
Writes:
    data/derived/01_clean.parquet   one row per retained review (all raw columns, plus
                                    raw_row, is_anonymous and reviewer_key)
    results/01_clean_log.csv        rows removed and the reason, at every step
    results/01_clean_abv_flags.csv  beers with unusual ABV (<= 0.5% or > 20%), kept

Steps, in the order plan.md lists them:
  1. Exclude rows missing ABV, beer style, beer name or beer ID.
  2. Require all five ratings present and in [0, 5]. Zero ratings are retained.
  3. Investigate unusual ABV values: flag beers with ABV <= 0.5% or > 20% (the rule
     named in the 2026-11-13 amendment). Nothing is excluded for being unusual.
  4. For each named reviewer-beer pair, keep the most recent review.
     If several reviews share the latest timestamp: keep one if they are identical in
     every column, otherwise exclude all of the tied latest reviews (no older review is
     substituted).
  5. Reviews with a missing reviewer name are each kept as a separate anonymous review.

reviewer_key is an integer used for clustering: one value per named reviewer and a
distinct value for every anonymous review. Usernames are kept in the parquet file
(local only, git-ignored) but never printed or written to results/.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"
DERIVED = ROOT / "data" / "derived"
RESULTS = ROOT / "results"
OUT_DATA = DERIVED / "01_clean.parquet"
OUT_LOG = RESULTS / "01_clean_log.csv"
OUT_FLAGS = RESULTS / "01_clean_abv_flags.csv"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
ABV_LOW, ABV_HIGH = 0.5, 20.0


def main() -> None:
    DERIVED.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW)  # read only; never written back
    df.insert(0, "raw_row", range(len(df)))
    log = []

    def record(step: str, reason: str, before: int, after: int, note: str = "") -> None:
        log.append({"step": step, "reason": reason, "rows_before": before,
                    "rows_removed": before - after, "rows_after": after, "note": note})

    record("0_raw", "Raw file", len(df), len(df))

    # 1. Missing ABV, style, name or ID (in that order, each counted separately)
    for col, label in [("beer_abv", "Missing ABV"), ("beer_style", "Missing beer style"),
                       ("beer_name", "Missing beer name"), ("beer_beerid", "Missing beer ID")]:
        before = len(df)
        df = df[df[col].notna()]
        record(f"1_{col}", label, before, len(df))

    # 2. All five ratings present and within [0, 5]
    before = len(df)
    ok = df[RATINGS].notna().all(axis=1) & df[RATINGS].ge(0).all(axis=1) & df[RATINGS].le(5).all(axis=1)
    n_zero = int((df[RATINGS] == 0).any(axis=1).sum())
    df = df[ok]
    record("2_ratings", "A rating missing or outside 0-5", before, len(df),
           f"{n_zero} rows with at least one rating equal to 0 retained (plan.md)")

    # 3. Unusual ABV: investigate and flag, exclude nothing
    flagged = (df["beer_abv"] <= ABV_LOW) | (df["beer_abv"] > ABV_HIGH)
    impossible = (df["beer_abv"] <= 0) | (df["beer_abv"] >= 100)
    if impossible.any():
        raise SystemExit("ABV <= 0 or >= 100 found; plan.md requires an exclusion rule to be agreed first.")
    record("3_abv_check", "Unusual ABV (<= 0.5% or > 20%) flagged, not removed", len(df), len(df),
           f"{int(flagged.sum())} rows in {df.loc[flagged, 'beer_beerid'].nunique()} beers flagged; "
           "no ABV <= 0 or >= 100")

    # 4. Repeat reviews of named reviewer-beer pairs
    named = df["review_profilename"].notna()
    anon = df[~named]
    nm = df[named]
    latest = nm.groupby(["review_profilename", "beer_beerid"])["review_time"].transform("max")
    before = len(df)
    nm = nm[nm["review_time"] == latest]
    record("4a_not_latest", "Older review of a named reviewer-beer pair", before, len(nm) + len(anon))

    data_cols = [c for c in nm.columns if c != "raw_row"]
    tie_size = nm.groupby(["review_profilename", "beer_beerid"])["review_time"].transform("size")
    ties = nm[tie_size > 1]
    singles = nm[tie_size == 1]
    n_distinct = ties.drop_duplicates(data_cols).groupby(["review_profilename", "beer_beerid"]).size()
    identical_pairs = n_distinct[n_distinct == 1].index
    conflict_pairs = n_distinct[n_distinct > 1].index
    key = pd.MultiIndex.from_frame(ties[["review_profilename", "beer_beerid"]])
    tie_ident = ties[key.isin(identical_pairs)]
    tie_conf = ties[key.isin(conflict_pairs)]
    kept_ident = tie_ident.sort_values("raw_row").drop_duplicates(["review_profilename", "beer_beerid"])

    before = len(singles) + len(ties) + len(anon)
    after = len(singles) + len(kept_ident) + len(tie_conf) + len(anon)
    record("4b_tied_identical", "Identical copy of a tied latest review (one copy kept)", before, after,
           f"{len(identical_pairs)} pairs")
    before = after
    after = len(singles) + len(kept_ident) + len(anon)
    record("4c_tied_conflicting", "Tied latest reviews that conflict (all excluded, no older substitute)",
           before, after, f"{len(conflict_pairs)} pairs")

    # 5. Anonymous reviews kept, each as its own reviewer
    df = pd.concat([singles, kept_ident, anon]).sort_values("raw_row").reset_index(drop=True)
    df["is_anonymous"] = df["review_profilename"].isna()
    codes, _ = pd.factorize(df["review_profilename"], sort=True)  # -1 for missing
    n_named = codes.max() + 1
    codes = pd.Series(codes, index=df.index)
    codes[df["is_anonymous"]] = n_named + pd.RangeIndex(int(df["is_anonymous"].sum()))
    df["reviewer_key"] = codes.astype("int64")
    record("5_anonymous", "Anonymous reviews kept, one reviewer each", len(df), len(df),
           f"{int(df['is_anonymous'].sum())} anonymous reviews")
    record("6_final", "Cleaned sample", len(df), len(df),
           f"{df['beer_beerid'].nunique()} beers; {df['beer_style'].nunique()} styles; "
           f"{n_named} named reviewers")

    df.to_parquet(OUT_DATA, index=False)
    pd.DataFrame(log).to_csv(OUT_LOG, index=False)

    # ABV flags on the cleaned sample, one row per beer
    beers = df.groupby("beer_beerid").agg(
        beer_name=("beer_name", "first"), brewery_name=("brewery_name", "first"),
        beer_style=("beer_style", "first"), beer_abv=("beer_abv", "first"),
        n_reviews=("raw_row", "size")).reset_index()
    style_median = beers.groupby("beer_style")["beer_abv"].median().rename("style_median_abv_beers")
    flags = beers[(beers["beer_abv"] <= ABV_LOW) | (beers["beer_abv"] > ABV_HIGH)].join(style_median, on="beer_style")
    flags["flag"] = flags["beer_abv"].map(lambda a: "low (<= 0.5%)" if a <= ABV_LOW else "high (> 20%)")
    flags.sort_values(["flag", "beer_abv", "beer_beerid"]).to_csv(OUT_FLAGS, index=False)

    print(pd.DataFrame(log)[["step", "rows_removed", "rows_after", "note"]].to_string(index=False))
    print(f"Flagged beers: {len(flags)} ({flags['flag'].value_counts().to_dict()})")


if __name__ == "__main__":
    main()
