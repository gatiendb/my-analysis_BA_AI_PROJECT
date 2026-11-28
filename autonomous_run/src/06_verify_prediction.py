"""Verify the prediction analysis (src/04_prediction.py) with separately written code.

Reads:
    data/derived/01_clean.parquet
    data/derived/04_prediction_test_predictions.parquet
    data/derived/04_prediction_bootstrap.parquet
    results/04_prediction_sample.csv
    results/04_prediction_split.csv
    results/04_prediction_coefficients.csv
    results/04_prediction_mae.csv
Writes:
    results/06_verify_prediction.csv   one row per check: kind, check, value_04, value_06, pass

Kinds of check:
  independent  - recomputed here with different code (Python counters, a within-style
                 demeaning least-squares fit instead of statsmodels with dummies, explicit
                 review-level resampling instead of beer-level weights)
  rerun        - the split itself: plan.md fixes the algorithm and seed, so the only way
                 to check it is to run the same procedure again (coded separately here)
  consistency  - structural properties of 04's outputs
Training-only: every fitted quantity is recomputed here from TRAINING rows only; if 04
had used test rows anywhere, these would not match.
"""

import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "derived" / "01_clean.parquet"
PRED = ROOT / "data" / "derived" / "04_prediction_test_predictions.parquet"
BOOT = ROOT / "data" / "derived" / "04_prediction_bootstrap.parquet"
SAMPLE = ROOT / "results" / "04_prediction_sample.csv"
SPLIT = ROOT / "results" / "04_prediction_split.csv"
COEF = ROOT / "results" / "04_prediction_coefficients.csv"
MAE = ROOT / "results" / "04_prediction_mae.csv"
OUT = ROOT / "results" / "06_verify_prediction.csv"

SEED = 20261113
rows = []


def add(kind, check, v04, v06, tol=1e-9, exact=False):
    if exact:
        ok = v04 == v06
    else:
        ok = abs(float(v04) - float(v06)) <= tol * max(1.0, abs(float(v04)))
    rows.append({"kind": kind, "check": check, "value_04": v04, "value_06": v06, "pass": bool(ok)})


def main() -> None:
    clean = pd.read_parquet(CLEAN, columns=["beer_beerid", "beer_style", "beer_abv", "review_overall"])
    split = pd.read_csv(SPLIT)
    coef = pd.read_csv(COEF)
    pred = pd.read_parquet(PRED)
    boot = pd.read_parquet(BOOT)
    mae = pd.read_csv(MAE).set_index("quantity")
    sample = pd.read_csv(SAMPLE).set_index("step")

    # --- eligibility (independent counters) ---
    n_rev = Counter(clean["beer_beerid"].tolist())
    style_of = dict(zip(clean["beer_beerid"], clean["beer_style"]))
    abv_of = dict(zip(clean["beer_beerid"], clean["beer_abv"]))
    elig1 = {b for b, k in n_rev.items() if k > 5}
    beers_in_style = Counter(style_of[b] for b in elig1)
    elig = {b for b in elig1 if beers_in_style[style_of[b]] > 10}
    add("independent", "beers with more than 5 reviews", sample.loc["beers with more than 5 reviews", "beers"], len(elig1))
    add("independent", "eligible beers", sample.loc["styles with more than 10 eligible beers", "beers"], len(elig))
    add("independent", "eligible reviews", sample.loc["styles with more than 10 eligible beers", "reviews"],
        sum(n_rev[b] for b in elig))
    add("independent", "eligible styles", sample.loc["styles with more than 10 eligible beers", "styles"],
        len({style_of[b] for b in elig}))
    add("independent", "split file lists exactly the eligible beers, once each", True,
        set(split["beer_beerid"]) == elig and split["beer_beerid"].is_unique, exact=True)
    add("independent", "every eligible beer has more than 5 reviews in the cleaned data", True,
        bool((split["n_reviews"] > 5).all()) and all(n_rev[b] == k for b, k in zip(split["beer_beerid"], split["n_reviews"])),
        exact=True)

    # --- split ---
    train_ids = set(split.loc[split["set"] == "train", "beer_beerid"])
    test_ids = set(split.loc[split["set"] == "test", "beer_beerid"])
    add("consistency", "train and test beers are disjoint", True, train_ids.isdisjoint(test_ids), exact=True)
    add("consistency", "no test review belongs to a training beer", True,
        set(pred["beer_beerid"]).isdisjoint(train_ids), exact=True)
    add("consistency", "test reviews cover exactly the test beers", True, set(pred["beer_beerid"]) == test_ids, exact=True)
    by_style = defaultdict(list)
    for b in elig:
        by_style[style_of[b]].append(b)
    size_ok = all(sum(b in test_ids for b in bs) == math.floor(0.2 * len(bs) + 0.5) for bs in by_style.values())
    add("independent", "per-style test count = floor(0.2 n + 0.5) for every style", True, size_ok, exact=True)
    add("independent", "every test style has training beers", True,
        all(any(b in train_ids for b in by_style[style_of[t]]) for t in test_ids), exact=True)
    rng = np.random.default_rng(np.random.SeedSequence(SEED).spawn(2)[0])
    re_test = set()
    for s in sorted(by_style):
        ids = sorted(by_style[s])
        k = math.floor(0.2 * len(ids) + 0.5)
        order = rng.permutation(len(ids))
        re_test.update(ids[i] for i in order[:k])
    add("rerun", "split regenerated from seed 20261113 (stream 1) matches the saved split", True,
        re_test == test_ids, exact=True)

    # --- training-only fitted quantities, recomputed from training rows only ---
    tr = clean[clean["beer_beerid"].isin(train_ids)]
    te = clean[clean["beer_beerid"].isin(test_ids)]
    add("independent", "training reviews", sample.loc["train set", "reviews"], len(tr))
    add("independent", "test reviews", sample.loc["test set", "reviews"], len(te))
    abv_sum, abv_n = defaultdict(float), Counter()
    for b in train_ids:
        abv_sum[style_of[b]] += abv_of[b]
        abv_n[style_of[b]] += 1
    smean = {s: abv_sum[s] / abv_n[s] for s in abv_sum}
    cst = coef[coef["term"].str.startswith("style: ")].copy()
    cst["style"] = cst["term"].str.slice(7)
    add("independent", "max |training style mean ABV (04) - recomputed from training beers|", 0.0,
        max(abs(r.training_style_mean_abv - smean[r.style]) for r in cst.itertuples()), tol=1e-9)

    c_tr = tr["beer_abv"].to_numpy() - tr["beer_style"].map(smean).to_numpy()
    X = pd.DataFrame({"c": c_tr, "c2": c_tr**2, "y": tr["review_overall"].to_numpy(), "s": tr["beer_style"].to_numpy()})
    dm = X[["c", "c2", "y"]] - X.groupby("s")[["c", "c2", "y"]].transform("mean")
    b, *_ = np.linalg.lstsq(dm[["c", "c2"]].to_numpy(), dm["y"].to_numpy(), rcond=None)
    X["r"] = X["y"] - b[0] * X["c"] - b[1] * X["c2"]
    alpha = X.groupby("s")["r"].mean()
    coef_i = coef.set_index("term")["estimate"]
    add("independent", "b1 (c) refit on training rows by within-style demeaning", coef_i["c"], b[0], tol=1e-8)
    add("independent", "b2 (c^2) refit on training rows by within-style demeaning", coef_i["c_squared"], b[1], tol=1e-8)
    add("independent", "max |style intercept (04) - refit|", 0.0,
        max(abs(coef_i[f"style: {s}"] - alpha[s]) for s in alpha.index), tol=1e-8)

    grand = tr["review_overall"].mean()
    style_rating = tr.groupby("beer_style")["review_overall"].mean()
    te = te.sort_values(["beer_beerid"]).reset_index(drop=True)
    p = pred.sort_values(["beer_beerid"]).reset_index(drop=True)
    # align reviews: compare per-beer sums (review order within a beer is irrelevant)
    c_te = te["beer_abv"].to_numpy() - te["beer_style"].map(smean).to_numpy()
    te["m"] = te["beer_style"].map(alpha).to_numpy() + b[0] * c_te + b[1] * c_te**2
    te["g"] = grand
    te["s"] = te["beer_style"].map(style_rating)
    add("independent", "training grand mean baseline", p["pred_grand_mean"].iloc[0], grand)
    for col04, col06, lab in [("pred_model", "m", "model"), ("pred_style_mean", "s", "style-mean baseline")]:
        d = (p.groupby("beer_beerid")[col04].first() - te.groupby("beer_beerid")[col06].first()).abs().max()
        add("independent", f"max |test prediction (04) - recomputed| for {lab}", 0.0, d, tol=1e-8)
    add("consistency", "model predictions constant within a beer", True,
        bool((p.groupby("beer_beerid")["pred_model"].nunique() == 1).all()), exact=True)

    # --- MAE ---
    y = te["review_overall"].to_numpy()
    mae_i = {k: float(np.mean(np.abs(y - te[k].to_numpy()))) for k in ["m", "g", "s"]}
    add("independent", "test MAE, model", mae.loc["MAE model: centred ABV + ABV^2 + style", "estimate"], mae_i["m"], tol=1e-8)
    add("independent", "test MAE, training-mean baseline", mae.loc["MAE baseline: training mean", "estimate"], mae_i["g"])
    add("independent", "test MAE, training style-mean baseline", mae.loc["MAE baseline: training style mean", "estimate"],
        mae_i["s"])
    n_out = int(((te["m"] < 0) | (te["m"] > 5)).sum())
    add("independent", "model predictions outside 0-5",
        mae.loc["test reviews with a model prediction outside 0-5", "estimate"], n_out)

    # --- paired bootstrap, explicit review-level resampling ---
    beer_ids = np.array(sorted(test_ids))
    err = {k: np.abs(y - te[k].to_numpy()) for k in ["m", "g", "s"]}
    pos = te.groupby("beer_beerid").indices
    review_idx = [pos[bid] for bid in beer_ids]
    rng_b = np.random.default_rng(np.random.SeedSequence(SEED).spawn(2)[1])
    nb = len(beer_ids)
    B = len(boot)
    out = np.empty((B, 3))
    for r in range(B):
        draw = rng_b.integers(0, nb, nb)
        idx = np.concatenate([review_idx[j] for j in draw])
        out[r] = [err[k][idx].mean() for k in ["m", "g", "s"]]
    add("independent", "bootstrap repetitions", 2000, B, exact=True)
    add("independent", "max |bootstrap MAE (04, weights) - (06, explicit resampling)| over 2,000 reps x 3", 0.0,
        float(np.max(np.abs(out - boot[["mae_model", "mae_grand_mean", "mae_style_mean"]].to_numpy()))), tol=1e-9)

    def pct(x, q):
        s = np.sort(x)
        h = (len(s) - 1) * q
        lo = int(math.floor(h))
        return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])

    checks = [("MAE model: centred ABV + ABV^2 + style", out[:, 0]),
              ("MAE baseline: training mean", out[:, 1]),
              ("MAE baseline: training style mean", out[:, 2]),
              ("improvement over training mean (baseline MAE - model MAE)", out[:, 1] - out[:, 0]),
              ("improvement over training style mean (baseline MAE - model MAE)", out[:, 2] - out[:, 0])]
    for q, x in checks:
        add("independent", f"95% CI lower, {q}", mae.loc[q, "ci_lo"], pct(x, 0.025), tol=1e-9)
        add("independent", f"95% CI upper, {q}", mae.loc[q, "ci_hi"], pct(x, 0.975), tol=1e-9)

    # --- verdicts re-derived ---
    m, lo, hi = mae_i["m"], pct(out[:, 0], 0.025), pct(out[:, 0], 0.975)
    v = ("acceptable (<= 0.5)" if m <= 0.5 else "limited accuracy (> 0.5)") + (
        "; 95% CI includes 0.5, so the classification is uncertain" if lo <= 0.5 <= hi else "")
    add("independent", "accuracy verdict", mae.loc["MAE model: centred ABV + ABV^2 + style", "verdict"], v, exact=True)
    for q, x in checks[3:]:
        l, h = pct(x, 0.025), pct(x, 0.975)
        v = ("supports improvement by the model" if l > 0 else "supports better performance by the baseline" if h < 0
             else "difference uncertain (not evidence of equal performance)")
        add("independent", f"verdict, {q}", mae.loc[q, "verdict"], v, exact=True)

    res = pd.DataFrame(rows)
    res.to_csv(OUT, index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 90)
    print(res.to_string(index=False))
    print(f"\n{res['pass'].sum()} of {len(res)} checks passed")


if __name__ == "__main__":
    main()
