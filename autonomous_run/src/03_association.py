"""Association between within-style centred ABV and each of the five ratings (plan.md).

Reads:
    data/derived/01_clean.parquet
    results/01_clean_abv_flags.csv      (for the exploratory sensitivity check)
Writes:
    data/derived/03_association_sample.parquet       review-level centred ABV used by the models
    results/03_association_coefficients.csv           b1, b2 with two-way clustered SEs, all five ratings
    results/03_association_peaks.csv                  peak, end slopes, coverage and the planned verdict
    results/03_association_coverage.csv               data coverage supporting the fits
    results/03_association_curves.png                 fitted within-style curves with 95% bands
    results/03_association_exploratory_sensitivity.csv  EXPLORATORY: same models without the flagged beers

Model, for each rating y (plan.md, amendment 2026-11-13):
    y = style intercepts + b1 * c + b2 * c^2 + error
    c = beer ABV - mean ABV of the distinct beers in its style (each beer counted once)
OLS with one indicator per style (no global intercept). Standard errors are two-way
clustered by beer and by reviewer (statsmodels, Cameron-Gelbach-Miller), with every
anonymous review its own reviewer cluster. 95% intervals use the normal critical value
1.959964. Peak = -b1 / (2 b2), interval by the delta method. Observed range = 1st-99th
percentile of c across reviews.

Verdict rules (overall rating is the primary test; the other four are exploratory):
  supports inverted U: b2 < 0 with CI excluding 0, AND peak CI inside [P1, P99],
                       AND >= 5% of reviews on each side of the peak
  contradicts (U):     b2 > 0 with CI excluding 0
  contradicts (increasing/decreasing): otherwise, if the slope b1 + 2 b2 x has a CI
                       excluding 0 with the same sign at both x = P1 and x = P99
  inconclusive:        anything else
No random numbers are used.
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
IN_FLAGS = ROOT / "results" / "01_clean_abv_flags.csv"
OUT_SAMPLE = ROOT / "data" / "derived" / "03_association_sample.parquet"
OUT_COEF = ROOT / "results" / "03_association_coefficients.csv"
OUT_PEAKS = ROOT / "results" / "03_association_peaks.csv"
OUT_COV = ROOT / "results" / "03_association_coverage.csv"
OUT_FIG = ROOT / "results" / "03_association_curves.png"
OUT_SENS = ROOT / "results" / "03_association_exploratory_sensitivity.csv"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
PRIMARY = "review_overall"
Z = 1.959963984540054  # 97.5th percentile of the standard normal


def centre(df: pd.DataFrame) -> pd.DataFrame:
    """Add style_mean_abv (mean over distinct beers) and centred ABV c."""
    beers = df.drop_duplicates("beer_beerid")[["beer_beerid", "beer_style", "beer_abv"]]
    style_mean = beers.groupby("beer_style")["beer_abv"].mean().rename("style_mean_abv")
    out = df.join(style_mean, on="beer_style")
    out["c"] = out["beer_abv"] - out["style_mean_abv"]
    return out


def fit_all(df: pd.DataFrame) -> list[dict]:
    """Fit the five models; return estimates, covariance of (b1, b2) and verdict inputs."""
    styles = pd.Categorical(df["beer_style"])
    D = pd.get_dummies(styles, dtype=float).to_numpy()
    c = df["c"].to_numpy()
    X = np.column_stack([c, c**2, D])
    groups = np.column_stack([df["beer_beerid"].to_numpy(), df["reviewer_key"].to_numpy()])
    p1, p99 = np.percentile(c, [1, 99])
    out = []
    for y_name in RATINGS:
        y = df[y_name].to_numpy(dtype=float)
        res = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups})
        b = res.params[:2]
        V = np.asarray(res.cov_params())[:2, :2]
        min_eig = float(np.linalg.eigvalsh(V).min())
        out.append(summarise(y_name, b, V, c, p1, p99, len(y), min_eig, res.nobs))
    return out


def summarise(y_name, b, V, c, p1, p99, n, min_eig, nobs) -> dict:
    b1, b2 = b
    se1, se2 = np.sqrt(np.diag(V))
    peak = -b1 / (2 * b2)
    grad = np.array([-1 / (2 * b2), b1 / (2 * b2**2)])
    se_peak = float(np.sqrt(grad @ V @ grad))
    row = {
        "rating": y_name,
        "role": "primary" if y_name == PRIMARY else "exploratory",
        "n_reviews": n,
        "b1": b1, "b1_se": se1, "b1_lo": b1 - Z * se1, "b1_hi": b1 + Z * se1,
        "b2": b2, "b2_se": se2, "b2_lo": b2 - Z * se2, "b2_hi": b2 + Z * se2,
        "cov_b1_b2": V[0, 1],
        "min_eigenvalue_V_b1b2": min_eig,
        "p1_centred_abv": p1, "p99_centred_abv": p99,
        "peak": peak, "peak_se": se_peak, "peak_lo": peak - Z * se_peak, "peak_hi": peak + Z * se_peak,
        "share_below_peak": float(np.mean(c < peak)), "share_above_peak": float(np.mean(c > peak)),
    }
    for tag, x in [("p1", p1), ("p99", p99)]:
        s = b1 + 2 * b2 * x
        se = float(np.sqrt(V[0, 0] + 4 * x**2 * V[1, 1] + 4 * x * V[0, 1]))
        row.update({f"slope_at_{tag}": s, f"slope_at_{tag}_se": se,
                    f"slope_at_{tag}_lo": s - Z * se, f"slope_at_{tag}_hi": s + Z * se})
    row.update(verdict(row))
    return row


def verdict(r: dict) -> dict:
    c_b2_neg = r["b2_hi"] < 0
    c_peak_in = (r["peak_lo"] >= r["p1_centred_abv"]) and (r["peak_hi"] <= r["p99_centred_abv"])
    c_sides = (r["share_below_peak"] >= 0.05) and (r["share_above_peak"] >= 0.05)
    c_b2_pos = r["b2_lo"] > 0
    inc = r["slope_at_p1_lo"] > 0 and r["slope_at_p99_lo"] > 0
    dec = r["slope_at_p1_hi"] < 0 and r["slope_at_p99_hi"] < 0
    if c_b2_neg and c_peak_in and c_sides:
        v = "supports inverted U"
    elif c_b2_pos:
        v = "contradicts: U-shaped"
    elif inc:
        v = "contradicts: increasing"
    elif dec:
        v = "contradicts: decreasing"
    else:
        v = "inconclusive"
    return {"crit_b2_negative_ci_excludes_0": c_b2_neg, "crit_peak_ci_inside_p1_p99": c_peak_in,
            "crit_5pct_each_side": c_sides, "crit_b2_positive_ci_excludes_0": c_b2_pos,
            "crit_slope_clearly_positive_both_ends": inc, "crit_slope_clearly_negative_both_ends": dec,
            "verdict": v}


def coverage(df: pd.DataFrame, label: str) -> list[dict]:
    c = df["c"]
    beers = df.drop_duplicates("beer_beerid")
    per_style = beers.groupby("beer_style").size()
    rows = [
        ("reviews", len(df)), ("beers", df["beer_beerid"].nunique()), ("styles", df["beer_style"].nunique()),
        ("named reviewers", df.loc[~df["is_anonymous"], "reviewer_key"].nunique()),
        ("anonymous reviews (own cluster each)", int(df["is_anonymous"].sum())),
        ("reviewer clusters", df["reviewer_key"].nunique()),
        ("styles with a single beer (c = 0 for all its reviews)", int((per_style == 1).sum())),
        ("reviews with c exactly 0", int((c == 0).sum())),
        ("ABV min (review level)", df["beer_abv"].min()), ("ABV max (review level)", df["beer_abv"].max()),
    ]
    for q in [0, 1, 5, 25, 50, 75, 95, 99, 100]:
        rows.append((f"centred ABV percentile {q} (reviews)", float(np.percentile(c, q))))
    rows.append(("centred ABV sd (reviews)", float(c.std())))
    rows.append(("reviews with c < P1 or c > P99", int(((c < np.percentile(c, 1)) | (c > np.percentile(c, 99))).sum())))
    bins = [-np.inf, -3, -2, -1, 0, 1, 2, 3, np.inf]
    labels = ["c < -3", "-3 <= c < -2", "-2 <= c < -1", "-1 <= c < 0", "0 <= c < 1", "1 <= c < 2", "2 <= c < 3", "c >= 3"]
    cut = pd.cut(c, bins=bins, labels=labels, right=False)
    for lab, k in cut.value_counts().reindex(labels).items():
        rows.append((f"reviews with {lab}", int(k)))
    beer_cut = pd.cut(beers["c"], bins=bins, labels=labels, right=False)
    for lab, k in beer_cut.value_counts().reindex(labels).items():
        rows.append((f"beers with {lab}", int(k)))
    return [{"sample": label, "quantity": q, "value": v} for q, v in rows]


def plot(results: list[dict], df: pd.DataFrame) -> None:
    c = df["c"].to_numpy()
    p1, p99 = np.percentile(c, [1, 99])
    x = np.linspace(p1, p99, 200)
    fig, axes = plt.subplots(1, 5, figsize=(17, 3.8), sharey=True)
    for ax, r in zip(axes, results):
        V = np.array([[r["b1_se"] ** 2, r["cov_b1_b2"]], [r["cov_b1_b2"], r["b2_se"] ** 2]])
        f = r["b1"] * x + r["b2"] * x**2
        G = np.column_stack([x, x**2])
        se = np.sqrt(np.einsum("ij,jk,ik->i", G, V, G))
        ax.fill_between(x, f - Z * se, f + Z * se, color="#9bb7d4", alpha=0.6, lw=0, label="95% CI")
        ax.plot(x, f, color="#1f4e79", lw=2, label="fitted")
        ax.axhline(0, color="grey", lw=0.6)
        ax.axvline(0, color="grey", lw=0.6, ls=":")
        title = r["rating"].replace("review_", "")
        ax.set_title(f"{title} ({r['role']})\n{r['verdict']}", fontsize=9)
        ax.set_xlabel("ABV minus style mean (percentage points)")
    axes[0].set_ylabel("Fitted rating relative to style mean ABV")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Within-style association between ABV and ratings (range: 1st-99th percentile of centred ABV; "
                 "two-way clustered 95% CIs)", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT_FIG, dpi=130, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    raw = pd.read_parquet(IN_DATA)
    df = centre(raw)
    df[["raw_row", "beer_beerid", "beer_style", "beer_abv", "style_mean_abv", "c", "reviewer_key",
        "is_anonymous"] + RATINGS].to_parquet(OUT_SAMPLE, index=False)

    main_res = fit_all(df)
    coef_cols = ["rating", "role", "n_reviews", "b1", "b1_se", "b1_lo", "b1_hi",
                 "b2", "b2_se", "b2_lo", "b2_hi", "cov_b1_b2", "min_eigenvalue_V_b1b2"]
    pd.DataFrame(main_res)[coef_cols].to_csv(OUT_COEF, index=False)
    peak_cols = ["rating", "role", "p1_centred_abv", "p99_centred_abv", "peak", "peak_se", "peak_lo", "peak_hi",
                 "share_below_peak", "share_above_peak",
                 "slope_at_p1", "slope_at_p1_se", "slope_at_p1_lo", "slope_at_p1_hi",
                 "slope_at_p99", "slope_at_p99_se", "slope_at_p99_lo", "slope_at_p99_hi",
                 "crit_b2_negative_ci_excludes_0", "crit_peak_ci_inside_p1_p99", "crit_5pct_each_side",
                 "crit_b2_positive_ci_excludes_0", "crit_slope_clearly_positive_both_ends",
                 "crit_slope_clearly_negative_both_ends", "verdict"]
    pd.DataFrame(main_res)[peak_cols].to_csv(OUT_PEAKS, index=False)

    # EXPLORATORY sensitivity check: drop the flagged beers, recompute style means, refit
    flags = pd.read_csv(IN_FLAGS)
    sens = centre(raw[~raw["beer_beerid"].isin(flags["beer_beerid"])])
    sens_res = fit_all(sens)
    sens_df = pd.DataFrame(sens_res)[["rating", "n_reviews"] + coef_cols[3:] + peak_cols[2:]]
    sens_df.insert(1, "analysis", f"EXPLORATORY: without the {len(flags)} flagged unusual-ABV beers")
    sens_df.to_csv(OUT_SENS, index=False)

    pd.DataFrame(coverage(df, "main") + coverage(sens, "exploratory sensitivity")).to_csv(OUT_COV, index=False)
    plot(main_res, df)

    show = ["rating", "b1", "b1_lo", "b1_hi", "b2", "b2_lo", "b2_hi", "peak", "peak_lo", "peak_hi", "verdict"]
    print(pd.DataFrame(main_res)[show].to_string(index=False))
    print("\nEXPLORATORY sensitivity:")
    print(sens_df[show].to_string(index=False))


if __name__ == "__main__":
    main()
