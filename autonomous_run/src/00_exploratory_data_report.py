"""Describe and inspect the raw beer-review file before any cleaning.

Reads:
    data/raw/beer_reviews.csv
Writes:
    results/00_exploratory_data_report.md

Descriptive only: nothing is removed or changed. Reviewer usernames are used
only to count reviewers; none is printed or written.
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "beer_reviews.csv"
OUT = ROOT / "results" / "00_exploratory_data_report.md"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt_int(x) -> str:
    return f"{int(x):,}"


def fmt_pct(x: float) -> str:
    if 0 < x < 0.0001:
        return "<0.01%"
    return f"{100 * x:.2f}%"


def table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.values) + " |")
    return "\n".join(lines)


def main() -> None:
    df = pd.read_csv(RAW)  # read only
    n = len(df)
    lines: list[str] = []
    add = lines.append

    add("# Exploratory data report (raw file, before cleaning)")
    add("")
    add("Made by `src/00_exploratory_data_report.py`. Descriptive only; no rows are removed.")
    add("Reviewer usernames are counted but never shown.")
    add("")
    add("## File")
    add("")
    add(f"- Path: `data/raw/beer_reviews.csv`")
    add(f"- Size: {fmt_int(RAW.stat().st_size)} bytes")
    add(f"- SHA-256: `{sha256(RAW)}`")
    add(f"- Rows: {fmt_int(n)}; columns: {df.shape[1]}")
    add("")

    add("## Columns")
    add("")
    col_rows = []
    for c in df.columns:
        miss = int(df[c].isna().sum())
        col_rows.append(
            {
                "column": f"`{c}`",
                "dtype": str(df[c].dtype),
                "missing": fmt_int(miss),
                "missing share": fmt_pct(miss / n),
                "distinct (non-missing)": fmt_int(df[c].nunique(dropna=True)),
            }
        )
    add(table(pd.DataFrame(col_rows)))
    add("")

    add("## Coverage")
    add("")
    t = pd.to_datetime(df["review_time"], unit="s", utc=True)
    add(f"- Review dates: {t.min().date()} to {t.max().date()}")
    years = t.dt.year.value_counts().sort_index()
    add("- Reviews per year: " + ", ".join(f"{y}: {fmt_int(c)}" for y, c in years.items()))
    add(f"- Beers (`beer_beerid`): {fmt_int(df['beer_beerid'].nunique())}")
    add(f"- Breweries (`brewery_id`): {fmt_int(df['brewery_id'].nunique())}")
    add(f"- Named reviewers: {fmt_int(df['review_profilename'].nunique(dropna=True))}")
    add(f"- Styles: {fmt_int(df['beer_style'].nunique())}")
    add("")

    per_beer = df.groupby("beer_beerid").size()
    per_rev = df.groupby("review_profilename").size().sort_values(ascending=False)
    top1 = per_rev.iloc[: max(1, int(np.ceil(0.01 * len(per_rev))))].sum()
    add("### Reviews per beer")
    add("")
    q = per_beer.quantile([0.25, 0.5, 0.75, 0.9, 0.99])
    add(
        f"- min {per_beer.min()}, quartiles {q[0.25]:g} / {q[0.5]:g} / {q[0.75]:g}, "
        f"90th {q[0.9]:g}, 99th {q[0.99]:g}, max {per_beer.max()}"
    )
    add(f"- Beers with exactly one review: {fmt_int((per_beer == 1).sum())} ({fmt_pct((per_beer == 1).mean())})")
    add(f"- Beers with more than five reviews: {fmt_int((per_beer > 5).sum())}")
    add("")
    add("### Reviews per named reviewer")
    add("")
    q = per_rev.quantile([0.25, 0.5, 0.75, 0.9, 0.99])
    add(
        f"- min {per_rev.min()}, quartiles {q[0.25]:g} / {q[0.5]:g} / {q[0.75]:g}, "
        f"90th {q[0.9]:g}, 99th {q[0.99]:g}, max {per_rev.max()}"
    )
    add(f"- Share of named-reviewer reviews written by the most active 1% of reviewers: {fmt_pct(top1 / per_rev.sum())}")
    add("")

    add("## Ratings")
    add("")
    rows = []
    for c in RATINGS:
        s = df[c]
        rows.append(
            {
                "rating": f"`{c}`",
                "mean": f"{s.mean():.3f}",
                "sd": f"{s.std():.3f}",
                "min": f"{s.min():g}",
                "max": f"{s.max():g}",
                "rows = 0": fmt_int((s == 0).sum()),
                "rows < 0 or > 5": fmt_int(((s < 0) | (s > 5)).sum()),
                "not a 0.5 step": fmt_int(((s * 2) % 1 != 0).sum()),
            }
        )
    add(table(pd.DataFrame(rows)))
    add("")
    add("Distribution of `review_overall`:")
    add("")
    vc = df["review_overall"].value_counts().sort_index()
    add(table(pd.DataFrame({"score": [f"{v:g}" for v in vc.index], "rows": [fmt_int(c) for c in vc.values],
                            "share": [fmt_pct(c / n) for c in vc.values]})))
    add("")
    add("Correlations between the five ratings (Pearson, all rows):")
    add("")
    corr = df[RATINGS].corr().round(3)
    corr.insert(0, "", [f"`{c}`" for c in corr.index])
    corr.columns = [""] + [f"`{c}`" for c in RATINGS]
    add(table(corr))
    add("")

    add("## ABV")
    add("")
    abv = df["beer_abv"]
    beer_abv = df.drop_duplicates("beer_beerid")["beer_abv"]
    add(f"- Missing in {fmt_int(abv.isna().sum())} rows ({fmt_pct(abv.isna().mean())}), "
        f"covering {fmt_int(df.loc[abv.isna(), 'beer_beerid'].nunique())} beers")
    qa = abv.quantile([0.01, 0.25, 0.5, 0.75, 0.99])
    add(f"- Review level: min {abv.min():g}, 1st pct {qa[0.01]:g}, quartiles {qa[0.25]:g} / {qa[0.5]:g} / {qa[0.75]:g}, "
        f"99th pct {qa[0.99]:g}, max {abv.max():g}")
    add(f"- Beer level (one row per beer, non-missing): {fmt_int(beer_abv.notna().sum())} beers, median {beer_abv.median():g}")
    add(f"- Rows with ABV <= 0: {fmt_int((abv <= 0).sum())}; ABV <= 0.5: {fmt_int((abv <= 0.5).sum())}; "
        f"ABV > 20: {fmt_int((abv > 20).sum())}; ABV > 100: {fmt_int((abv > 100).sum())}")
    add(f"- Beers with ABV <= 0.5 or > 20: {fmt_int(df.loc[(abv <= 0.5) | (abv > 20), 'beer_beerid'].nunique())}")
    add("")

    add("## Consistency of identifiers")
    add("")
    for col in ["beer_name", "beer_style", "beer_abv", "brewery_id"]:
        k = df.groupby("beer_beerid")[col].nunique(dropna=False)
        add(f"- Beers with more than one `{col}` value: {fmt_int((k > 1).sum())}")
    k = df.groupby("brewery_id")["brewery_name"].nunique(dropna=False)
    add(f"- Breweries with more than one `brewery_name` value: {fmt_int((k > 1).sum())}")
    names = df.drop_duplicates("beer_beerid").groupby("beer_name")["beer_beerid"].nunique()
    add(f"- Beer names shared by more than one beer ID: {fmt_int((names > 1).sum())}")
    add("")

    add("## Duplicates and repeat reviews")
    add("")
    add(f"- Exact duplicate rows (all 13 columns): {fmt_int(df.duplicated().sum())}")
    named = df[df["review_profilename"].notna()]
    rep = named.duplicated(["review_profilename", "beer_beerid"]).sum()
    pairs = named.groupby(["review_profilename", "beer_beerid"]).size()
    add(f"- Named reviewer-beer pairs: {fmt_int(len(pairs))}; pairs with more than one review: {fmt_int((pairs > 1).sum())}")
    add(f"- Rows that are a second or later review of the same pair: {fmt_int(rep)}")
    same_t = named.duplicated(["review_profilename", "beer_beerid", "review_time"]).sum()
    add(f"- Of those, rows sharing the exact timestamp of another review of the pair: {fmt_int(same_t)}")
    add(f"- Rows with a missing reviewer name: {fmt_int(df['review_profilename'].isna().sum())}")
    add("")

    add("## Styles")
    add("")
    st = df.groupby("beer_style").agg(reviews=("beer_beerid", "size"), beers=("beer_beerid", "nunique"))
    add(f"- {len(st)} styles. Reviews per style: min {st.reviews.min():,}, median {st.reviews.median():,.0f}, "
        f"max {st.reviews.max():,}. Beers per style: min {st.beers.min():,}, median {st.beers.median():,.0f}, max {st.beers.max():,}.")
    add("")
    st = st.sort_values("reviews", ascending=False).reset_index()
    st["reviews"] = st["reviews"].map(fmt_int)
    st["beers"] = st["beers"].map(fmt_int)
    add(table(st))
    add("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
