"""Select five audit cases from the RAW data only (read-only). Prints raw rows.

Does NOT read the cleaned dataset. Reviewer usernames are replaced by labels.
Selection is random among eligible candidates, with a fixed seed.
"""
import sys
import numpy as np
import pandas as pd

RAW = sys.argv[1]
SEED = 20261129
rng = np.random.default_rng(SEED)
RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]

df = pd.read_csv(RAW)
df["raw_index"] = df.index            # 0-based pandas row
df["file_line"] = df.index + 2        # line in the CSV file (line 1 = header)
df["review_time_utc"] = pd.to_datetime(df["review_time"], unit="s", utc=True).dt.strftime("%Y-%m-%d %H:%M:%S")

named = df[df["review_profilename"].notna()]
key = ["review_profilename", "beer_beerid"]
g = named.groupby(key)

# Case 1: named pair, recorded ABV, 2-3 reviews, all at different timestamps
c1 = g.filter(lambda x: 2 <= len(x) <= 3 and x["review_time"].nunique() == len(x) and x["beer_abv"].notna().all())
p1 = c1[key].drop_duplicates().iloc[rng.integers(len(c1[key].drop_duplicates()))]

# Case 2: pair whose latest timestamp is shared by >1 rows that differ; prefer pairs that also have older reviews
def conflicting_tie(x):
    latest = x[x["review_time"] == x["review_time"].max()]
    return len(latest) > 1 and len(latest.drop_duplicates(subset=[c for c in df.columns if c not in ("raw_index", "file_line")])) > 1
cand2 = [k for k, x in g if conflicting_tie(x) and x["beer_abv"].notna().all()]
with_older = [k for k in cand2 if (g.get_group(k)["review_time"] < g.get_group(k)["review_time"].max()).any()]
pool2 = with_older or cand2
p2 = pool2[rng.integers(len(pool2))]

# Case 3: beer with 2+ anonymous reviews
anon = df[df["review_profilename"].isna()]
beers3 = anon.groupby("beer_beerid").size()
beers3 = beers3[beers3 >= 2].index
b3 = beers3[rng.integers(len(beers3))]

# Case 4: a row with missing ABV
miss = df[df["beer_abv"].isna()]
r4 = miss.iloc[rng.integers(len(miss))]

# Case 5: a zero rating, other required fields present, named, and the only review of its pair
zero = df[(df[RATINGS] == 0).any(axis=1) & df[["beer_abv", "beer_style", "beer_name", "beer_beerid"]].notna().all(axis=1)
          & df["review_profilename"].notna()]
pair_size = named.groupby(key).size()
zero = zero[zero.set_index(key).index.map(pair_size).to_numpy() == 1]
r5 = zero.iloc[rng.integers(len(zero))]

labels = {}
def label(u):
    if pd.isna(u):
        return "(no name: anonymous)"
    return labels.setdefault(u, f"Reviewer {chr(65 + len(labels))}")

cols = ["file_line", "raw_index", "reviewer", "beer_beerid", "beer_name", "beer_style", "brewery_id",
        "beer_abv", "review_time", "review_time_utc"] + RATINGS
def show(title, rows, note=""):
    rows = rows.sort_values(["review_time", "raw_index"]).assign(reviewer=rows["review_profilename"].map(label))
    print(f"\n### {title}\n")
    if note:
        print(note + "\n")
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for _, r in rows[cols].iterrows():
        print("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.to_list()) + " |")
    pair_counts = None
    return rows["raw_index"].tolist()

sel = {}
sel[1] = show("Case 1", named[(named[key[0]] == p1[key[0]]) & (named[key[1]] == p1[key[1]])],
              "All raw rows for this reviewer and this beer.")
sel[2] = show("Case 2", named[(named[key[0]] == p2[0]) & (named[key[1]] == p2[1])],
              "All raw rows for this reviewer and this beer." + ("" if with_older else " (No such pair also had older reviews.)"))
sel[3] = show("Case 3", anon[anon["beer_beerid"] == b3], "All raw rows for this beer that have no reviewer name.")
sel[4] = show("Case 4", df.loc[[r4.name]], "One raw row.")
sel[5] = show("Case 5", df.loc[[r5.name]], "One raw row. This reviewer has no other raw row for this beer.")
print("\nSELECTED raw_index:", sel)
print("candidates: case1", len(c1[key].drop_duplicates()), "| case2", len(cand2), "(with older:", len(with_older), ") | case3 beers", len(beers3),
      "| case4", len(miss), "| case5", len(zero))
