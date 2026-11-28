"""EXPLORATORY: beginner-friendly description of the raw beer reviews dataset.

Reads:  data/raw/beer_reviews.csv           (read-only; never modified)
Writes: results/00_exploratory_data_report.md

Purely descriptive: no cleaning, no modelling, no randomness (so no seed needed).
Run: uv run python src/00_exploratory_data_report.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"
OUT = ROOT / "results" / "00_exploratory_data_report.md"

SCORE_COLS = [
    "review_overall",
    "review_aroma",
    "review_appearance",
    "review_palate",
    "review_taste",
]

# Plain-English meaning of each column (written from the column names and values;
# the dataset came without a codebook, so these are our best reading).
MEANINGS = {
    "brewery_id": "ID number of the brewery that makes the beer. A label, not a quantity.",
    "brewery_name": "Name of the brewery.",
    "review_time": "When the review was posted, as a Unix timestamp (seconds since 1 Jan 1970).",
    "review_overall": "Reviewer's overall score for the beer (0–5).",
    "review_aroma": "Score for how the beer smells (0–5).",
    "review_appearance": "Score for how the beer looks: colour, clarity, foam (0–5).",
    "review_profilename": "Username of the person who wrote the review.",
    "beer_style": "Style/category of beer, e.g. 'American IPA'.",
    "review_palate": "Score for mouthfeel: body, carbonation, texture (0–5).",
    "review_taste": "Score for how the beer tastes (0–5).",
    "beer_name": "Name of the beer.",
    "beer_abv": "Alcohol by volume, in percent (e.g. 5 = 5% alcohol).",
    "beer_beerid": "ID number of the beer. A label, not a quantity.",
}


def fmt(n) -> str:
    """Format numbers for humans: thousands separators, sensible decimals."""
    if isinstance(n, float):
        if n.is_integer():
            return f"{int(n):,}"
        return f"{n:,.2f}".rstrip("0").rstrip(".")
    if isinstance(n, int):
        return f"{n:,}"
    return str(n)


def md_table(rows: list[list], header: list[str]) -> str:
    def cell(x) -> str:
        return fmt(x).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(cell(x) for x in r) + " |" for r in rows]
    return "\n".join(lines)


def pct(part: int, whole: int) -> str:
    if 0 < part and 100 * part / whole < 0.01:
        return "<0.01%"
    return f"{100 * part / whole:.2f}%"


def main() -> None:
    df = pd.read_csv(RAW)  # read-only: we never write back to data/raw/
    n_rows, n_cols = df.shape
    out: list[str] = []
    w = out.append

    w("# Data report: `beer_reviews.csv` (exploratory)\n")
    w(
        "_Made by `src/00_exploratory_data_report.py` from `data/raw/beer_reviews.csv`. "
        "This report only describes the data. It does not clean, change or analyse it._\n"
    )

    # 1. What one row is -------------------------------------------------------
    w("## 1. What one row is\n")
    w(
        "**One row = one review**: one person scoring one beer at one moment. "
        "Each row includes the review (who, when, five scores) and information "
        "about the beer (name, style, alcohol %, brewery). The beer information "
        "is repeated on every review of that beer.\n"
    )
    # Privacy (revised 2026-11-28): no raw row is printed, because a full row
    # (username, time, beer, scores) identifies a real reviewer. Column-level
    # examples are in section 3, without any username.
    w("The 13 columns are described in section 3. No individual review is "
      "reproduced here, to avoid exposing reviewer identities.\n")

    # 2. Shape -----------------------------------------------------------------
    w("## 2. Table shape\n")
    mem_mb = df.memory_usage(deep=True).sum() / 1e6
    file_mb = RAW.stat().st_size / 1e6
    w(f"- **Rows:** {n_rows:,} (one per review)")
    w(f"- **Columns:** {n_cols}")
    w(f"- **File size on disk:** {file_mb:,.0f} MB")
    w(f"- **Memory used once loaded into pandas:** {mem_mb:,.0f} MB\n")

    # 3. Columns ---------------------------------------------------------------
    w("## 3. What each column means\n")
    w(
        "*Type* is how pandas stores the column: `int64` = whole numbers, `float64` = "
        "numbers with decimals, `str`/`object` = text. *Distinct* = number of "
        "different values in the column.\n"
    )
    rows = []
    for c in df.columns:
        s = df[c]
        ex = s.dropna().iloc[0] if s.notna().any() else ""
        if c == "review_profilename":
            ex = "(not shown: username)"  # privacy, revised 2026-11-28
        if pd.api.types.is_numeric_dtype(s):
            rng = f"{fmt(float(s.min()))} to {fmt(float(s.max()))}"
        else:
            rng = "(text)"
        rows.append([c, MEANINGS.get(c, "?"), str(s.dtype), ex, int(s.nunique()), rng])
    w(md_table(rows, ["column", "meaning", "type", "example", "distinct", "range"]))
    w("")

    t = pd.to_datetime(df["review_time"], unit="s")
    w("### Notes on specific columns\n")
    w(
        f"- **`review_time`**: converted to dates, reviews run from **{t.min():%d %b %Y}** "
        f"to **{t.max():%d %b %Y}**. Reviews per year:\n"
    )
    per_year = t.dt.year.value_counts().sort_index()
    w(md_table([[str(y), int(n)] for y, n in per_year.items()], ["year", "reviews"]))
    w("")

    w(
        "- **The five scores** (`review_overall`, `review_aroma`, `review_appearance`, "
        "`review_palate`, `review_taste`) should be between 0 and 5 in steps of 0.5. "
        "How often each value appears:\n"
    )
    vals = sorted(set().union(*[set(df[c].dropna().unique()) for c in SCORE_COLS]))
    score_rows = [[v] + [int((df[c] == v).sum()) for c in SCORE_COLS] for v in vals]
    w(md_table(score_rows, ["score"] + SCORE_COLS))
    w("")
    off_grid = {
        c: int((~df[c].dropna().mul(2).apply(float.is_integer)
                | (df[c] < 0) | (df[c] > 5)).sum())
        for c in SCORE_COLS
    }
    lowest_allowed = {c: int((df[c] < 1).sum()) for c in SCORE_COLS}
    w(
        "  Values that are *not* on the 0–5 grid in 0.5 steps: "
        + ", ".join(f"`{c}` = {n:,}" for c, n in off_grid.items())
        + "."
    )
    w(
        "  Scores below 1: "
        + ", ".join(f"`{c}` = {n:,}" for c, n in lowest_allowed.items())
        + ". This matters if the site's lowest possible score was 1, because then a 0 "
        "would be suspicious. We don't know the scale for sure, so this is a "
        "question to settle before analysing.\n"
    )

    abv = df["beer_abv"].dropna()
    w(
        f"- **`beer_abv`**: median {abv.median():.1f}%, middle half of reviews between "
        f"{abv.quantile(0.25):.1f}% and {abv.quantile(0.75):.1f}%, lowest "
        f"{abv.min():.2f}%, highest {abv.max():.1f}%. "
        f"Reviews of beers above 20% ABV: {int((abv > 20).sum()):,}. These are unusual "
        "but some really exist, so check them rather than assuming they are errors.\n"
    )
    w(
        f"- **`beer_style`**: {df['beer_style'].nunique():,} different styles. "
        f"Most reviewed: "
        + ", ".join(
            f"{s} ({n:,})" for s, n in df["beer_style"].value_counts().head(5).items()
        )
        + ".\n"
    )

    # 4. Missing values --------------------------------------------------------
    w("## 4. Missing values\n")
    w(
        "A *missing value* is an empty cell, shown in pandas as `NaN`. Many "
        "calculations skip missing values without warning, which can quietly "
        "change your results, so it helps to know where they are.\n"
    )
    miss = df.isna().sum()
    w(md_table(
        [[c, int(miss[c]), pct(int(miss[c]), n_rows)] for c in df.columns],
        ["column", "missing", "% of rows"],
    ))
    w("")
    any_missing = int(df.isna().any(axis=1).sum())
    w(
        f"- Rows with **at least one** missing value: {any_missing:,} "
        f"({pct(any_missing, n_rows)}). Rows with nothing missing: "
        f"{n_rows - any_missing:,}."
    )
    no_abv_beers = df.loc[df["beer_abv"].isna(), "beer_beerid"].nunique()
    w(
        f"- `beer_abv` is missing for {no_abv_beers:,} distinct beers. ABV belongs "
        "to the beer, not the review, so all reviews of such a beer have no ABV.\n"
    )

    # 5. Duplicates ------------------------------------------------------------
    w("## 5. Duplicates\n")
    w(
        "\"Duplicate\" can mean several things here. Some are normal and some may "
        "be problems, so each one is checked on its own.\n"
    )

    exact = int(df.duplicated().sum())
    w("### 5a. Exact duplicate rows\n")
    w(
        f"Rows where **every column** matches another row: **{exact:,}**. Such a row "
        "would almost certainly be the same review stored twice"
        + (", so there are none of these here.\n" if exact == 0 else ".\n")
    )

    w("### 5b. Many reviews of the same beer (normal)\n")
    per_beer = df.groupby("beer_beerid").size()
    w(
        f"There are **{per_beer.size:,} distinct beers** (by `beer_beerid`) among "
        f"{n_rows:,} reviews. Many reviews of one beer is expected, because many "
        "people review the same beer. It is not an error.\n"
    )
    w(md_table(
        [[
            int(per_beer.min()), float(per_beer.median()),
            round(float(per_beer.mean()), 1), int(per_beer.max()),
        ]],
        ["min", "median", "mean", "max"],
    ))
    w("")
    one = int((per_beer == 1).sum())
    w(
        f"- Beers with only **1** review: {one:,} ({pct(one, per_beer.size)} of beers). "
        "The mean is much higher than the median, which means a few very popular beers "
        "have a huge number of reviews while most beers have only a few.\n"
    )
    w("The 10 most-reviewed beers:\n")
    top = per_beer.sort_values(ascending=False).head(10)
    names = df.drop_duplicates("beer_beerid").set_index("beer_beerid")
    w(md_table(
        [[str(b), names.at[b, "beer_name"], names.at[b, "brewery_name"], int(n)]
         for b, n in top.items()],
        ["beer_beerid", "beer_name", "brewery_name", "reviews"],
    ))
    w("")

    w("### 5c. Same person reviewing the same beer more than once (possible problem)\n")
    key = ["review_profilename", "beer_beerid"]
    has_user = df["review_profilename"].notna()
    dup_mask = df[has_user].duplicated(subset=key, keep=False)
    dup_rows = df[has_user][dup_mask]
    n_pairs = dup_rows.groupby(key).ngroups
    extra = int(df[has_user].duplicated(subset=key).sum())
    w(
        f"- (reviewer, beer) pairs that appear more than once: **{n_pairs:,}**."
    )
    w(
        f"- Extra rows beyond the first review in each pair: **{extra:,}** "
        f"({pct(extra, n_rows)} of all rows)."
    )
    w(
        "- Why it matters: if one person rates a beer twice, that person counts "
        "twice in the beer's average. Before analysing, decide whether to keep "
        "both, keep the latest, or average them.\n"
    )
    if n_pairs:
        same_time = int(dup_rows.duplicated(subset=key + ["review_time"]).sum())
        w(
            f"- Of those extra rows, {same_time:,} also share the same `review_time`. "
            "These look like true double entries rather than a re-review later.\n"
        )
        # Privacy (revised 2026-11-28): counts only, no per-reviewer example rows.
        sizes = dup_rows.groupby(key).size().value_counts().sort_index()
        w("How many reviews each repeated (reviewer, beer) pair has "
          "(counts only; no individual reviewer is shown):\n")
        w(md_table([[str(k), int(v)] for k, v in sizes.items()],
                   ["reviews of the same beer by the same person", "pairs"]))
        w("")

    w("### 5d. Do the IDs line up with the names?\n")
    w(
        "An ID should point to one thing. If one `beer_beerid` has two different "
        "names, either the data is inconsistent or the names were edited over time.\n"
    )
    checks = [
        ("beer_beerid", "beer_name"),
        ("beer_beerid", "beer_style"),
        ("beer_beerid", "beer_abv"),
        ("beer_beerid", "brewery_id"),
        ("brewery_id", "brewery_name"),
    ]
    rows = []
    for idc, col in checks:
        k = df.groupby(idc)[col].nunique(dropna=False)
        rows.append([f"`{idc}` → `{col}`", int((k > 1).sum()), int(k.size)])
    w(md_table(rows, ["check", "IDs with more than one value", "IDs checked"]))
    w("")
    name_to_ids = df.groupby("beer_name")["beer_beerid"].nunique()
    shared = int((name_to_ids > 1).sum())
    w(
        f"- The other direction: {shared:,} beer *names* are used by more than one "
        "`beer_beerid`. That is often fine, because different breweries can use the "
        "same name (e.g. many beers are called 'IPA'). It means **you should "
        "identify beers by `beer_beerid`, not by name**.\n"
    )

    w("### 5e. Reviews per reviewer\n")
    per_user = df.groupby("review_profilename").size()
    w(
        f"There are **{per_user.size:,} distinct reviewers**. Reviews per reviewer:\n"
    )
    w(md_table(
        [[int(per_user.min()), float(per_user.median()),
          round(float(per_user.mean()), 1), int(per_user.max())]],
        ["min", "median", "mean", "max"],
    ))
    w("")
    top_share = per_user.sort_values(ascending=False)
    top1pct = int(round(per_user.size * 0.01))
    share = top_share.head(top1pct).sum() / per_user.sum()
    w(
        f"- The most active 1% of reviewers ({top1pct:,} people) wrote "
        f"{share:.0%} of all reviews. A small group of heavy reviewers can "
        "strongly shape averages.\n"
    )

    # 6. Watch list ------------------------------------------------------------
    w("## 6. Things to watch before analysing\n")
    w(
        "These are facts from the numbers above. This report does not decide how "
        "to handle them. Those decisions belong in `plan.md` and `src/01_clean.py`.\n"
    )
    watch = []
    for c in df.columns:
        if miss[c]:
            watch.append(f"`{c}` has {int(miss[c]):,} missing values ({pct(int(miss[c]), n_rows)}).")
    if exact:
        watch.append(f"{exact:,} rows are exact duplicates of another row.")
    if extra:
        watch.append(
            f"{extra:,} rows are a repeat review of the same beer by the same person."
        )
    zero_scores = {c: n for c, n in lowest_allowed.items() if n}
    if zero_scores:
        watch.append(
            "Some scores are below 1 ("
            + ", ".join(f"`{c}`: {n:,}" for c, n in zero_scores.items())
            + "). Check whether these are valid."
        )
    for (idc, col), r in zip(checks, rows):
        if r[1]:
            watch.append(f"{r[1]:,} `{idc}` values map to more than one `{col}`.")
    watch.append(
        f"Reviews are very unevenly spread: median {fmt(float(per_beer.median()))} "
        f"review(s) per beer, but up to {int(per_beer.max()):,}."
    )
    w("\n".join(f"- {x}" for x in watch))
    w("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({n_rows:,} rows, {n_cols} columns)")


if __name__ == "__main__":
    main()
