"""Compare the human's recorded cleaning decisions with the GUIDED run's cleaned dataset.

Verification only; this is not part of the analysis pipeline. No randomness.

Reads:  data/raw/beer_reviews.csv                (read-only)
        data/derived/01_clean_reviews.parquet    (guided run, made by src/01_clean.py)
Writes: verification/cleaning_audit_comparison.csv
Prints the comparison. Reviewer usernames are never printed or written.

How raw rows are matched to cleaned records:
  The cleaned dataset's index was reset (0, 1, 2, ...) when it was written, and it has
  no column holding the raw row number. So its index is NOT the raw_index and is never
  used here. Instead, each audited raw row is matched by CONTENT: all 13 original
  columns must be equal, treating missing values as equal to missing values.
  `src/01_clean.py` keeps those 13 columns unchanged and only adds `review_date`.
  The script first checks that each audited raw row's 13-column content occurs
  exactly once in the raw file. A content match therefore identifies exactly one raw
  row. A row is "retained" if its content occurs in the cleaned data, and
  "excluded" if it does not.

Run from the repository root:  uv run python verification/audit_compare.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"
CLEAN = ROOT / "data" / "derived" / "01_clean_reviews.parquet"
OUT = ROOT / "verification" / "cleaning_audit_comparison.csv"

# The human's judgments, recorded before the cleaned data were inspected (2026-11-29).
# Transcribed verbatim from the human's message; do not edit.
HUMAN = {
    1532848: "exclude", 1533523: "keep",      # case 1
    713517: "exclude", 713528: "exclude",     # case 2
    33678: "keep", 33500: "keep",             # case 3
    326047: "exclude",                        # case 4
    39667: "keep",                            # case 5
}
CASE = {1532848: 1, 1533523: 1, 713517: 2, 713528: 2, 33678: 3, 33500: 3, 326047: 4, 39667: 5}

COLS = ["brewery_id", "brewery_name", "review_time", "review_overall", "review_aroma",
        "review_appearance", "review_profilename", "beer_style", "review_palate",
        "review_taste", "beer_name", "beer_abv", "beer_beerid"]
MISSING = "\x00<missing>\x00"


def keyed(df: pd.DataFrame) -> pd.Series:
    """One hashable key per row from the 13 original columns; missing == missing."""
    k = df[COLS].astype(object).where(df[COLS].notna(), MISSING)
    return pd.Series(list(map(tuple, k.to_numpy())), index=df.index)


def main() -> None:
    raw = pd.read_csv(RAW)
    clean = pd.read_parquet(CLEAN)
    assert list(clean.columns[:13]) == COLS, "Cleaned columns differ from the 13 raw columns"

    raw_keys = keyed(raw)
    raw_counts = raw_keys.value_counts()
    clean_counts = keyed(clean).value_counts()

    rows = []
    for i, decision in HUMAN.items():
        k = raw_keys.loc[i]
        assert raw_counts[k] == 1, f"raw_index {i}: content not unique in raw, cannot match"
        n_clean = int(clean_counts.get(k, 0))
        assert n_clean <= 1, f"raw_index {i}: content appears {n_clean} times in cleaned data"
        actual = "keep" if n_clean == 1 else "exclude"
        rows.append({
            "case": CASE[i], "raw_index": i, "file_line": i + 2,
            "human_decision": decision, "guided_cleaned_status": actual,
            "agree": decision == actual,
            "content_matches_in_raw": int(raw_counts[k]),
            "content_matches_in_cleaned": n_clean,
        })
    out = pd.DataFrame(rows)
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False)
    print(out.to_string(index=False))
    print(f"\nCleaned data: {len(clean):,} rows (index is reset 0..{len(clean) - 1}; not used).")
    print(f"Agreements: {int(out['agree'].sum())} of {len(out)}. Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
