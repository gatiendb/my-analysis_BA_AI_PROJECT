"""Predict individual overall ratings from ABV, ABV^2 and style; test MAE vs two baselines (plan.md).

Reads:
    data/derived/01_clean.parquet
Writes:
    data/derived/04_prediction_test_predictions.parquet  test reviews with model and baseline predictions
    data/derived/04_prediction_bootstrap.parquet         the 2,000 bootstrap MAEs (for checking)
    results/04_prediction_sample.csv        eligibility steps and split sizes
    results/04_prediction_split.csv         beer-level train/test assignment
    results/04_prediction_coefficients.csv  fitted coefficients (training data only)
    results/04_prediction_mae.csv           MAEs, improvements over baselines, 95% CIs, verdicts
    results/04_prediction_mae.png           MAE of model and baselines with 95% CIs

Design (plan.md, amendment 2026-11-13):
  Eligibility: cleaned beers with more than 5 reviews; then styles with more than 10
    distinct eligible beers.
  Split: per style, n_test = floor(0.2 n + 0.5). Styles in alphabetical order (Python
    sorted() on the style string), beers within a style sorted by beer_beerid, one
    rng.permutation(n) per style; its first n_test beers are test.
  Seed: SeedSequence(20261113).spawn(2); stream 1 -> split, stream 2 -> bootstrap,
    each used through numpy.random.default_rng (PCG64).
  Model: OLS of review_overall on c, c^2 and one indicator per style (no global
    intercept). c = ABV - mean ABV of the distinct TRAINING beers in the style.
  Baselines: training mean overall rating (over training reviews); each style's training
    mean overall rating (over its training reviews).
  MAE: review-weighted, rating points. Predictions are not clipped.
  Bootstrap: 2,000 paired resamples of test beers (sorted by beer_beerid) with
    replacement, rng.integers(0, n_beers, n_beers) per repetition; all reviews of each
    sampled beer kept with its multiplicity. Model and baselines stay fixed. 95%
    percentile intervals (numpy default linear interpolation).
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
IN_DATA = ROOT / "data" / "derived" / "01_clean.parquet"
OUT_PRED = ROOT / "data" / "derived" / "04_prediction_test_predictions.parquet"
OUT_BOOT = ROOT / "data" / "derived" / "04_prediction_bootstrap.parquet"
OUT_SAMPLE = ROOT / "results" / "04_prediction_sample.csv"
OUT_SPLIT = ROOT / "results" / "04_prediction_split.csv"
OUT_COEF = ROOT / "results" / "04_prediction_coefficients.csv"
OUT_MAE = ROOT / "results" / "04_prediction_mae.csv"
OUT_FIG = ROOT / "results" / "04_prediction_mae.png"

SEED = 20261113
N_BOOT = 2000
MIN_REVIEWS = 5   # keep beers with MORE than this many reviews
MIN_BEERS = 10    # keep styles with MORE than this many eligible beers
THRESHOLD = 0.5


def main() -> None:
    df = pd.read_parquet(IN_DATA, columns=["beer_beerid", "beer_style", "beer_abv", "review_overall"])
    sample_log = [{"step": "cleaned reviews", "reviews": len(df), "beers": df["beer_beerid"].nunique(),
                   "styles": df["beer_style"].nunique()}]

    n_per_beer = df.groupby("beer_beerid").size()
    df = df[df["beer_beerid"].isin(n_per_beer[n_per_beer > MIN_REVIEWS].index)]
    sample_log.append({"step": f"beers with more than {MIN_REVIEWS} reviews", "reviews": len(df),
                       "beers": df["beer_beerid"].nunique(), "styles": df["beer_style"].nunique()})
    beers_per_style = df.groupby("beer_style")["beer_beerid"].nunique()
    df = df[df["beer_style"].isin(beers_per_style[beers_per_style > MIN_BEERS].index)]
    sample_log.append({"step": f"styles with more than {MIN_BEERS} eligible beers", "reviews": len(df),
                       "beers": df["beer_beerid"].nunique(), "styles": df["beer_style"].nunique()})

    # --- split (stream 1) ---
    split_ss, boot_ss = np.random.SeedSequence(SEED).spawn(2)
    rng_split = np.random.default_rng(split_ss)
    beers = df.drop_duplicates("beer_beerid")[["beer_beerid", "beer_style", "beer_abv"]]
    test_ids = []
    for style in sorted(beers["beer_style"].unique()):
        ids = np.sort(beers.loc[beers["beer_style"] == style, "beer_beerid"].to_numpy())
        n = len(ids)
        n_test = int(np.floor(0.2 * n + 0.5))
        perm = rng_split.permutation(n)
        test_ids.extend(ids[perm[:n_test]].tolist())
    beers = beers.assign(set=np.where(beers["beer_beerid"].isin(test_ids), "test", "train"))
    beers = beers.join(n_per_beer.rename("n_reviews"), on="beer_beerid")
    beers.sort_values(["beer_style", "beer_beerid"])[["beer_beerid", "beer_style", "set", "n_reviews"]].to_csv(
        OUT_SPLIT, index=False)
    df = df.merge(beers[["beer_beerid", "set"]], on="beer_beerid", how="left", validate="many_to_one")
    train = df[df["set"] == "train"].copy()
    test = df[df["set"] == "test"].copy()
    assert set(train["beer_beerid"]).isdisjoint(test["beer_beerid"])
    assert set(test["beer_style"]) <= set(train["beer_style"])
    for name, part in [("train", train), ("test", test)]:
        sample_log.append({"step": f"{name} set", "reviews": len(part), "beers": part["beer_beerid"].nunique(),
                           "styles": part["beer_style"].nunique()})

    # --- training-only quantities ---
    style_mean_abv = (train.drop_duplicates("beer_beerid").groupby("beer_style")["beer_abv"].mean()
                      .rename("style_mean_abv_train"))
    styles = sorted(train["beer_style"].unique())

    def design(part: pd.DataFrame) -> np.ndarray:
        c = (part["beer_abv"] - part["beer_style"].map(style_mean_abv)).to_numpy()
        D = pd.get_dummies(pd.Categorical(part["beer_style"], categories=styles), dtype=float).to_numpy()
        return np.column_stack([c, c**2, D])

    X_tr = design(train)
    fit = sm.OLS(train["review_overall"].to_numpy(), X_tr).fit()
    names = ["c", "c_squared"] + [f"style: {s}" for s in styles]
    pd.DataFrame({"term": names, "estimate": fit.params,
                  "training_style_mean_abv": [np.nan, np.nan] + [style_mean_abv[s] for s in styles]}
                 ).to_csv(OUT_COEF, index=False)

    grand_mean = train["review_overall"].mean()
    style_mean_rating = train.groupby("beer_style")["review_overall"].mean()

    # --- test predictions ---
    test["pred_model"] = design(test) @ fit.params
    test["pred_grand_mean"] = grand_mean
    test["pred_style_mean"] = test["beer_style"].map(style_mean_rating)
    for k in ["model", "grand_mean", "style_mean"]:
        test[f"abs_err_{k}"] = (test["review_overall"] - test[f"pred_{k}"]).abs()
    test.to_parquet(OUT_PRED, index=False)
    n_out = int(((test["pred_model"] < 0) | (test["pred_model"] > 5)).sum())

    mae = {k: test[f"abs_err_{k}"].mean() for k in ["model", "grand_mean", "style_mean"]}

    # --- paired bootstrap over test beers (stream 2) ---
    rng_boot = np.random.default_rng(boot_ss)
    per_beer = test.groupby("beer_beerid").agg(
        n=("review_overall", "size"), e_model=("abs_err_model", "sum"),
        e_grand=("abs_err_grand_mean", "sum"), e_style=("abs_err_style_mean", "sum")).sort_index()
    nb = len(per_beer)
    n_arr = per_beer["n"].to_numpy(dtype=float)
    E = per_beer[["e_model", "e_grand", "e_style"]].to_numpy()
    boot = np.empty((N_BOOT, 3))
    for b in range(N_BOOT):
        w = np.bincount(rng_boot.integers(0, nb, nb), minlength=nb).astype(float)
        boot[b] = (w @ E) / (w @ n_arr)
    boot_df = pd.DataFrame(boot, columns=["mae_model", "mae_grand_mean", "mae_style_mean"])
    boot_df.to_parquet(OUT_BOOT, index=False)

    def ci(x):
        lo, hi = np.percentile(x, [2.5, 97.5])
        return lo, hi

    rows = []
    for key, label in [("model", "model: centred ABV + ABV^2 + style"),
                       ("grand_mean", "baseline: training mean"), ("style_mean", "baseline: training style mean")]:
        lo, hi = ci(boot_df[f"mae_{key}"])
        row = {"quantity": f"MAE {label}", "estimate": mae[key], "ci_lo": lo, "ci_hi": hi}
        if key == "model":
            v = "acceptable (<= 0.5)" if mae[key] <= THRESHOLD else "limited accuracy (> 0.5)"
            if lo <= THRESHOLD <= hi:
                v += "; 95% CI includes 0.5, so the classification is uncertain"
            row["verdict"] = v
        rows.append(row)
    for key, label in [("grand_mean", "training mean"), ("style_mean", "training style mean")]:
        d = boot_df[f"mae_{key}"] - boot_df["mae_model"]
        lo, hi = ci(d)
        est = mae[key] - mae["model"]
        if lo > 0:
            v = "supports improvement by the model"
        elif hi < 0:
            v = "supports better performance by the baseline"
        else:
            v = "difference uncertain (not evidence of equal performance)"
        rows.append({"quantity": f"improvement over {label} (baseline MAE - model MAE)", "estimate": est,
                     "ci_lo": lo, "ci_hi": hi, "verdict": v})
    rows.append({"quantity": "test reviews with a model prediction outside 0-5", "estimate": n_out})
    rows.append({"quantity": "test reviews", "estimate": len(test)})
    rows.append({"quantity": "test beers (bootstrap units)", "estimate": nb})
    rows.append({"quantity": "bootstrap repetitions", "estimate": N_BOOT})
    rows.append({"quantity": "model prediction range on test (min)", "estimate": test["pred_model"].min()})
    rows.append({"quantity": "model prediction range on test (max)", "estimate": test["pred_model"].max()})
    out = pd.DataFrame(rows)
    out.to_csv(OUT_MAE, index=False)
    pd.DataFrame(sample_log).to_csv(OUT_SAMPLE, index=False)

    # --- figure ---
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.8))
    labs = ["Model", "Training mean", "Training style mean"]
    est = [mae["model"], mae["grand_mean"], mae["style_mean"]]
    cis = [ci(boot_df[c]) for c in ["mae_model", "mae_grand_mean", "mae_style_mean"]]
    y = np.arange(3)[::-1]
    a1.errorbar(est, y, xerr=[[e - c[0] for e, c in zip(est, cis)], [c[1] - e for e, c in zip(est, cis)]],
                fmt="o", color="#1f4e79", capsize=4)
    a1.axvline(THRESHOLD, color="#b03a2e", ls="--", lw=1, label="0.5 threshold")
    a1.set_yticks(y, labs)
    a1.set_xlabel("Test MAE (rating points), 95% bootstrap CI")
    a1.legend(fontsize=8)
    diffs = [mae["grand_mean"] - mae["model"], mae["style_mean"] - mae["model"]]
    dcis = [ci(boot_df["mae_grand_mean"] - boot_df["mae_model"]), ci(boot_df["mae_style_mean"] - boot_df["mae_model"])]
    y2 = np.arange(2)[::-1]
    a2.errorbar(diffs, y2, xerr=[[d - c[0] for d, c in zip(diffs, dcis)], [c[1] - d for d, c in zip(diffs, dcis)]],
                fmt="o", color="#1f4e79", capsize=4)
    a2.axvline(0, color="grey", lw=1)
    a2.set_yticks(y2, ["vs training mean", "vs training style mean"])
    a2.set_xlabel("Improvement = baseline MAE - model MAE, 95% CI")
    fig.suptitle(f"Prediction of overall rating on held-out beers ({nb:,} test beers, {len(test):,} reviews)",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT_FIG, dpi=130, metadata={"Software": None})
    plt.close(fig)

    print(pd.DataFrame(sample_log).to_string(index=False))
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
