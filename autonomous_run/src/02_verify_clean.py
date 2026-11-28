"""Verify the cleaning step with a separate, independently written implementation.

Reads:
    data/raw/beer_reviews.csv
    data/derived/01_clean.parquet
    results/01_clean_log.csv
    results/01_clean_abv_flags.csv
Writes:
    results/02_verify_clean.csv   one row per check: kind, description, expected, observed, pass

Kinds of check:
  independent  - recomputed here with different code (plain Python loops over records,
                 not the pandas groupby/transform logic of 01_clean.py)
  consistency  - internal consistency of 01's own outputs
  robustness   - whether a reading of plan.md that is not fixed (order of steps) matters
No reviewer name is printed or written.
"""

import csv
import math
from itertools import groupby
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"
CLEAN = ROOT / "data" / "derived" / "01_clean.parquet"
LOG = ROOT / "results" / "01_clean_log.csv"
FLAGS = ROOT / "results" / "01_clean_abv_flags.csv"
OUT = ROOT / "results" / "02_verify_clean.csv"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
checks = []


def check(kind, desc, expected, observed, ok=None):
    ok = (expected == observed) if ok is None else ok
    checks.append({"kind": kind, "check": desc, "expected": expected, "observed": observed, "pass": bool(ok)})


def is_missing(v: str) -> bool:
    return v == ""


def independent_clean(rows: list[dict], exclude_first: bool = True) -> set[int]:
    """Return the set of raw row numbers retained, using plain Python."""

    def valid(r):
        if any(is_missing(r[c]) for c in ["beer_abv", "beer_style", "beer_name", "beer_beerid"]):
            return False
        for c in RATINGS:
            if is_missing(r[c]):
                return False
            x = float(r[c])
            if not (0 <= x <= 5):
                return False
        return True

    def dedup(rs):
        keep = [r["_row"] for r in rs if is_missing(r["review_profilename"])]
        named = sorted((r for r in rs if not is_missing(r["review_profilename"])),
                       key=lambda r: (r["review_profilename"], int(r["beer_beerid"]), -int(r["review_time"])))
        for _, grp in groupby(named, key=lambda r: (r["review_profilename"], int(r["beer_beerid"]))):
            grp = list(grp)
            t_max = int(grp[0]["review_time"])
            tied = [r for r in grp if int(r["review_time"]) == t_max]
            if len(tied) == 1:
                keep.append(tied[0]["_row"])
            else:
                contents = {tuple(v for k, v in r.items() if k != "_row") for r in tied}
                if len(contents) == 1:
                    keep.append(min(r["_row"] for r in tied))
                # conflicting ties: keep none
        return keep

    if exclude_first:
        return set(dedup([r for r in rows if valid(r)]))
    kept = set(dedup(rows))
    return {r["_row"] for r in rows if r["_row"] in kept and valid(r)}


def main() -> None:
    with open(RAW, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for i, r in enumerate(reader):
            r["_row"] = i
            rows.append(r)
    clean = pd.read_parquet(CLEAN)
    log = pd.read_csv(LOG)

    check("independent", "raw rows read with the csv module", 1586614, len(rows))
    kept = independent_clean(rows, exclude_first=True)
    check("independent", "retained reviews (plain-Python reimplementation)", len(kept), len(clean))
    check("independent", "retained raw row numbers identical to 01_clean.parquet", True,
          kept == set(clean["raw_row"].tolist()))

    n_abv_missing = sum(is_missing(r["beer_abv"]) for r in rows)
    check("independent", "rows removed for missing ABV", n_abv_missing,
          int(log.loc[log.step == "1_beer_abv", "rows_removed"].iloc[0]))
    n_zero = sum(any(not is_missing(r[c]) and float(r[c]) == 0 for c in RATINGS) and not is_missing(r["beer_abv"])
                 for r in rows)
    check("independent", "rows with a zero rating retained in the cleaned sample", n_zero,
          int((clean[RATINGS] == 0).any(axis=1).sum()))

    alt = independent_clean(rows, exclude_first=False)
    check("robustness", "same sample if repeat reviews are resolved BEFORE the row exclusions", True, alt == kept)

    # Consistency of the log
    chain_ok = all(log["rows_before"] - log["rows_removed"] == log["rows_after"])
    chain_ok &= all(log["rows_after"].iloc[:-1].to_numpy() == log["rows_before"].iloc[1:].to_numpy())
    check("consistency", "log: before - removed = after, and each step starts where the last ended", True, chain_ok)
    check("consistency", "log: total removed = raw - final", 1586614 - len(clean), int(log["rows_removed"].sum()))
    check("consistency", "log final row count = parquet rows", len(clean), int(log["rows_after"].iloc[-1]))

    # Duplicates and anonymous reviews
    named = clean[~clean["is_anonymous"]]
    check("consistency", "no named reviewer-beer pair appears twice", 0,
          int(named.duplicated(["review_profilename", "beer_beerid"]).sum()))
    n_anon_raw = sum(is_missing(r["review_profilename"]) and not is_missing(r["beer_abv"]) for r in rows)
    check("independent", "anonymous reviews with ABV in raw = anonymous reviews retained", n_anon_raw,
          int(clean["is_anonymous"].sum()))
    check("consistency", "every anonymous review has its own reviewer_key", int(clean["is_anonymous"].sum()),
          clean.loc[clean["is_anonymous"], "reviewer_key"].nunique())
    check("consistency", "anonymous reviewer_keys do not collide with named ones", True,
          set(clean.loc[clean["is_anonymous"], "reviewer_key"]).isdisjoint(named["reviewer_key"]))
    check("consistency", "one reviewer_key per named reviewer", named["review_profilename"].nunique(),
          named["reviewer_key"].nunique())
    # Most recent kept: no retained named review has a later raw review of the same pair
    latest = {}
    for r in rows:
        if is_missing(r["review_profilename"]) or is_missing(r["beer_abv"]):
            continue
        k = (r["review_profilename"], int(r["beer_beerid"]))
        latest[k] = max(latest.get(k, -math.inf), int(r["review_time"]))
    later = sum(latest[(p, b)] != t for p, b, t in
                zip(named["review_profilename"], named["beer_beerid"], named["review_time"]))
    check("independent", "retained named reviews that are not the latest of their pair", 0, later)
    # Conflicting ties: pairs whose latest reviews conflict have no retained review at all
    tie_groups = {}
    for r in rows:
        if is_missing(r["review_profilename"]) or is_missing(r["beer_abv"]):
            continue
        k = (r["review_profilename"], int(r["beer_beerid"]))
        if int(r["review_time"]) == latest[k]:
            tie_groups.setdefault(k, []).append(tuple(v for kk, v in r.items() if kk != "_row"))
    conflict = {k for k, v in tie_groups.items() if len(v) > 1 and len(set(v)) > 1}
    identical = {k for k, v in tie_groups.items() if len(v) > 1 and len(set(v)) == 1}
    kept_pairs = set(zip(named["review_profilename"], named["beer_beerid"]))
    check("independent", "pairs with conflicting tied latest reviews (log note vs recount)",
          int(log.loc[log.step == "4c_tied_conflicting", "note"].iloc[0].split()[0]), len(conflict))
    check("independent", "conflicting-tie pairs with any review retained (older substitutes)", 0,
          len(conflict & kept_pairs))
    check("independent", "pairs with identical tied latest reviews", int(
        log.loc[log.step == "4b_tied_identical", "note"].iloc[0].split()[0]), len(identical))

    # ABV flags
    flags = pd.read_csv(FLAGS)
    beer_abv = {int(r["beer_beerid"]): float(r["beer_abv"]) for r in rows if int(r["_row"]) in kept}
    n_flag = sum(1 for a in beer_abv.values() if a <= 0.5 or a > 20)
    check("independent", "beers flagged for ABV <= 0.5% or > 20%", n_flag, len(flags))
    check("independent", "flagged beers still in the cleaned sample (flagged, not removed)", len(flags),
          int(flags["beer_beerid"].isin(clean["beer_beerid"]).sum()))
    check("independent", "beers in cleaned sample", len(beer_abv), clean["beer_beerid"].nunique())

    out = pd.DataFrame(checks)
    out.to_csv(OUT, index=False)
    print(out.to_string(index=False))
    print(f"\n{out['pass'].sum()} of {len(out)} checks passed")


if __name__ == "__main__":
    main()
