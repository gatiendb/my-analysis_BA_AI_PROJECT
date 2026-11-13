"""Prediction test: how well do ABV and style predict the overall rating? (plan.md)

Follows plan.md "Prediction analysis" and its change-log entry dated 2026-11-13.

Model:  overall = style indicators + b1 * cABV + b2 * cABV^2, OLS on training reviews.
  cABV = beer ABV minus its style's mean ABV over DISTINCT TRAINING beers.
  MODELLING CHOICE: within-style centred ABV can give different predictions from raw
  ABV and raw ABV^2 with style indicators (raw ABV forces one common linear slope
  across styles; centring lets each style's curve sit around its own average).
Baselines: training mean overall rating; each style's training mean overall rating.
Metric: MAE on test reviews (rating points). Predictions are not clipped.
Uncertainty: paired bootstrap over test beers, 2,000 repetitions, review-weighted MAE,
  model and baselines fixed, 95% percentile intervals. These intervals do not include
  retraining variability and do not fully account for dependence between different
  beers reviewed by the same people.

Seed: 20261113, split into two independent streams with
  numpy.random.SeedSequence(20261113).spawn(2): stream 1 = split, stream 2 = bootstrap.

Reads:  data/derived/01_clean_reviews.parquet   (from src/01_clean.py)
Writes: results/04_prediction_sample.csv        eligibility counts, train/test sizes
        results/04_prediction_split.csv         one row per eligible beer: train or test
        results/04_prediction_coefficients.csv  b1, b2 from the training fit
        results/04_prediction_mae.csv           MAEs, improvements, intervals, verdicts
        results/04_prediction_mae.png           MAEs with 95% intervals

Run: uv run python src/04_prediction.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "derived" / "01_clean_reviews.parquet"
RES = ROOT / "results"

SEED = 20261113
N_BOOT = 2000
MIN_REVIEWS = 5        # keep beers with MORE than 5 reviews
MIN_BEERS = 10         # then keep styles with MORE than 10 eligible beers
MAE_THRESHOLD = 0.5    # plan.md: <= 0.5 acceptable, > 0.5 limited accuracy
Y = "review_overall"

C_MAIN, INK, MUTED, GRID, SURFACE = "#2a78d6", "#1f1f1e", "#898781", "#e1e0d9", "#fcfcfb"


def n_test_for(n: int) -> int:
    """floor(0.2 * n + 0.5), in integer arithmetic."""
    return (2 * n + 5) // 10


def fit(train: pd.DataFrame) -> dict:
    """Everything learned from training rows only: style ABV means, model, baselines."""
    beers = train.drop_duplicates("beer_beerid")
    abv_mean = beers.groupby("beer_style")["beer_abv"].mean()
    c = train["beer_abv"] - train["beer_style"].map(abv_mean)
    c2 = c**2
    g = train["beer_style"]
    # Style indicators absorbed by within-style demeaning (same b1, b2 as dummies).
    X = np.column_stack([c - c.groupby(g).transform("mean"), c2 - c2.groupby(g).transform("mean")])
    yd = train[Y] - train[Y].groupby(g).transform("mean")
    b1, b2 = np.linalg.lstsq(X, yd.to_numpy(), rcond=None)[0]
    intercept = train[Y].groupby(g).mean() - b1 * c.groupby(g).mean() - b2 * c2.groupby(g).mean()
    return {"abv_mean": abv_mean, "b1": b1, "b2": b2, "intercept": intercept,
            "base_mean": train[Y].mean(), "base_style": train[Y].groupby(g).mean()}


def predict(m: dict, df: pd.DataFrame) -> pd.DataFrame:
    c = df["beer_abv"] - df["beer_style"].map(m["abv_mean"])
    return pd.DataFrame({
        "model": df["beer_style"].map(m["intercept"]) + m["b1"] * c + m["b2"] * c**2,
        "baseline_mean": m["base_mean"],
        "baseline_style": df["beer_style"].map(m["base_style"]),
    }, index=df.index)


def main() -> None:
    clean = pd.read_parquet(CLEAN)
    sample_rows = [{"stage": "Cleaned data", "n_reviews": len(clean),
                    "n_beers": clean["beer_beerid"].nunique(),
                    "n_styles": clean["beer_style"].nunique()}]

    # ---- Step 1: eligibility -------------------------------------------------
    per_beer = clean.groupby("beer_beerid").size()
    df = clean[clean["beer_beerid"].isin(per_beer.index[per_beer > MIN_REVIEWS])]
    sample_rows.append({"stage": f"Beers with more than {MIN_REVIEWS} reviews",
                        "n_reviews": len(df), "n_beers": df["beer_beerid"].nunique(),
                        "n_styles": df["beer_style"].nunique()})
    beers_per_style = df.drop_duplicates("beer_beerid").groupby("beer_style").size()
    df = df[df["beer_style"].isin(beers_per_style.index[beers_per_style > MIN_BEERS])].copy()
    sample_rows.append({"stage": f"Styles with more than {MIN_BEERS} eligible beers",
                        "n_reviews": len(df), "n_beers": df["beer_beerid"].nunique(),
                        "n_styles": df["beer_style"].nunique()})

    # ---- Step 2: stratified beer-level split ---------------------------------
    rng_split, rng_boot = (np.random.default_rng(s)
                           for s in np.random.SeedSequence(SEED).spawn(2))
    beers = (df.drop_duplicates("beer_beerid")[["beer_beerid", "beer_style"]]
             .sort_values(["beer_style", "beer_beerid"]).reset_index(drop=True))
    test_ids = []
    for style in sorted(beers["beer_style"].unique()):
        ids = beers.loc[beers["beer_style"] == style, "beer_beerid"].to_numpy()  # sorted
        perm = rng_split.permutation(ids)
        test_ids.extend(perm[: n_test_for(len(ids))])
    beers["set"] = np.where(beers["beer_beerid"].isin(test_ids), "test", "train")
    df["set"] = df["beer_beerid"].map(beers.set_index("beer_beerid")["set"])
    train, test = df[df["set"] == "train"], df[df["set"] == "test"]
    for name, part in [("Training", train), ("Test", test)]:
        sample_rows.append({"stage": f"{name} set", "n_reviews": len(part),
                            "n_beers": part["beer_beerid"].nunique(),
                            "n_styles": part["beer_style"].nunique()})

    # ---- Steps 3-5: fit on training rows only --------------------------------
    m = fit(train)

    # ---- Step 6: point estimates on the full test set ------------------------
    pred = predict(m, test)
    err = pred.sub(test[Y], axis=0).abs()
    mae = err.mean()
    out_of_range = int(((pred["model"] < 0) | (pred["model"] > 5)).sum())

    # ---- Step 7: paired bootstrap over test beers ----------------------------
    by_beer = err.groupby(test["beer_beerid"]).sum()
    n_rev = test.groupby("beer_beerid").size().reindex(by_beer.index).to_numpy()
    S = by_beer.to_numpy()  # beers x 3 (model, baseline_mean, baseline_style)
    B = len(by_beer)

    def boot_mae(counts: np.ndarray) -> np.ndarray:
        return (counts @ S) / (counts @ n_rev)

    boot = np.empty((N_BOOT, 3))
    for i in range(N_BOOT):
        counts = np.bincount(rng_boot.integers(0, B, size=B), minlength=B).astype(float)
        boot[i] = boot_mae(counts)
    boot = pd.DataFrame(boot, columns=err.columns)

    # ---- Checks --------------------------------------------------------------
    assert not set(train["beer_beerid"]) & set(test["beer_beerid"]), "Beer in both sets"
    assert len(beers) == beers["beer_beerid"].nunique() == df["beer_beerid"].nunique()
    counts_by_style = beers.groupby("beer_style")["set"].value_counts().unstack(fill_value=0)
    assert (counts_by_style["train"] > 0).all(), "A test style has no training beers"
    n_style = counts_by_style.sum(axis=1)
    assert (counts_by_style["test"] == n_style.map(n_test_for)).all(), "Rounding rule broken"
    # Training-only: refit on a separate copy with every test row deleted.
    train_only = df[df["set"] == "train"].drop(columns="set").copy().reset_index(drop=True)
    m2 = fit(train_only)
    assert np.isclose(m["b1"], m2["b1"], rtol=0, atol=1e-12) and \
        np.isclose(m["b2"], m2["b2"], rtol=0, atol=1e-12), "Model used test data"
    for k in ("abv_mean", "intercept", "base_style"):
        assert np.allclose(m[k].sort_index(), m2[k].sort_index(), rtol=0, atol=1e-12), k
    assert m["base_mean"] == m2["base_mean"], "Mean baseline used test data"
    # Same b1, b2 as explicit style dummies on the training rows.
    c = train["beer_abv"] - train["beer_style"].map(m["abv_mean"])
    D = pd.get_dummies(train["beer_style"], dtype=float).to_numpy()
    beta = np.linalg.lstsq(np.column_stack([c, c**2, D]), train[Y].to_numpy(), rcond=None)[0]
    del D
    assert np.allclose(beta[:2], [m["b1"], m["b2"]], rtol=1e-6, atol=1e-10), "Dummy check failed"
    # Independent MAE: plain formula.
    y = test[Y].to_numpy()
    for k in err.columns:
        assert np.isclose(np.mean(np.abs(y - pred[k].to_numpy())), mae[k], rtol=0, atol=1e-12), k
    # Bootstrap sanity: every beer drawn exactly once reproduces the point MAEs.
    assert np.allclose(boot_mae(np.ones(B)), mae.to_numpy(), rtol=0, atol=1e-12)

    # ---- Step 8: verdicts and tables -----------------------------------------
    def ci(s: pd.Series) -> tuple[float, float]:
        return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))

    rows = []
    for k, label in [("model", "Model: style + cABV + cABV^2"),
                     ("baseline_mean", "Baseline: training mean"),
                     ("baseline_style", "Baseline: style training mean")]:
        lo, hi = ci(boot[k])
        verdict = note = ""
        if k == "model":
            verdict = "Acceptable (<= 0.5)" if mae[k] <= MAE_THRESHOLD else "Limited accuracy (> 0.5)"
            if lo <= MAE_THRESHOLD <= hi:
                note = "95% interval includes 0.5, so the classification is uncertain"
        rows.append({"quantity": "MAE", "method": label, "value": mae[k],
                     "ci95_lo": lo, "ci95_hi": hi, "verdict": verdict, "note": note})
    for k, label in [("baseline_mean", "Improvement over training-mean baseline"),
                     ("baseline_style", "Improvement over style-mean baseline")]:
        diff = boot[k] - boot["model"]
        lo, hi = ci(diff)
        if lo > 0:
            verdict = "Supports improvement by the model"
        elif hi < 0:
            verdict = "Supports better performance by the baseline"
        else:
            verdict = "Difference uncertain (interval includes 0)"
        rows.append({"quantity": "Improvement (baseline MAE - model MAE)", "method": label,
                     "value": mae[k] - mae["model"], "ci95_lo": lo, "ci95_hi": hi,
                     "verdict": verdict, "note": "rating points; positive = model better"})
    rows.append({"quantity": "Model predictions outside 0-5", "method": "model",
                 "value": out_of_range, "ci95_lo": np.nan, "ci95_hi": np.nan,
                 "verdict": "", "note": f"out of {len(test):,} test reviews; not clipped"})
    table = pd.DataFrame(rows)

    RES.mkdir(exist_ok=True)
    pd.DataFrame(sample_rows).to_csv(RES / "04_prediction_sample.csv", index=False)
    beers[["beer_beerid", "beer_style", "set"]].to_csv(RES / "04_prediction_split.csv", index=False)
    pd.DataFrame([{"term": "cABV", "coef": m["b1"]}, {"term": "cABV^2", "coef": m["b2"]}]
                 ).assign(n_train_reviews=len(train), n_styles=len(m["intercept"])).to_csv(
        RES / "04_prediction_coefficients.csv", index=False)
    table.to_csv(RES / "04_prediction_mae.csv", index=False)

    # ---- Figure --------------------------------------------------------------
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "xtick.color": MUTED,
                         "ytick.color": MUTED, "text.color": INK, "axes.labelcolor": INK})
    fig, ax = plt.subplots(figsize=(7.5, 2.8), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    t = table[table["quantity"] == "MAE"].iloc[::-1]
    yy = np.arange(len(t))
    ax.errorbar(t["value"], yy, xerr=[t["value"] - t["ci95_lo"], t["ci95_hi"] - t["value"]],
                fmt="o", ms=8, color=C_MAIN, ecolor=C_MAIN, elinewidth=2, capsize=0)
    for yi, v in zip(yy, t["value"]):
        ax.annotate(f"{v:.3f}", (v, yi), xytext=(0, 9), textcoords="offset points",
                    ha="center", fontsize=8.5, color=INK)
    ax.axvline(MAE_THRESHOLD, color=MUTED, lw=1, ls=":")
    ax.annotate("0.5 threshold", (MAE_THRESHOLD, len(t) - 0.5), ha="center", fontsize=8, color=MUTED)
    ax.set_yticks(yy, t["method"])
    ax.set_ylim(-0.6, len(t) - 0.3)
    ax.set_xlabel("Test MAE (rating points), 95% paired-bootstrap interval")
    ax.grid(axis="x", color=GRID, lw=0.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.suptitle("Predicting overall rating on held-out beers", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(RES / "04_prediction_mae.png", dpi=150, facecolor=SURFACE)

    print(pd.DataFrame(sample_rows).to_string(index=False))
    print(f"b1={m['b1']:+.5f} b2={m['b2']:+.6f}")
    print(table.drop(columns="note").to_string(index=False))


if __name__ == "__main__":
    main()
