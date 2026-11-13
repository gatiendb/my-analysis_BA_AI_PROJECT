"""Association test: ABV vs each of the five ratings, within beer style (plan.md).

Model, one per rating:  rating = style effect + b1 * cABV + b2 * cABV^2 + error
  cABV = beer ABV minus its style's mean ABV, the mean taken over DISTINCT beers.
  Style effects are absorbed by subtracting each style's mean from the rating, cABV
  and cABV^2 (within-style transformation). This gives exactly the same b1 and b2 as
  using style dummies; a check below confirms it for the primary model.
  Uncertainty: two-way clustered by beer and reviewer; each anonymous review is its
  own reviewer. The 95% level uses the normal approximation (z = 1.96).
Overall rating = PRIMARY test. Aroma, appearance, palate, taste = EXPLORATORY.
Verdict rules: plan.md, change log entry dated 2026-11-13.
Sensitivity check (EXPLORATORY): the same models without the beers flagged in
results/01_clean_abv_flags.csv, with style means recomputed.

Reads:  data/derived/01_clean_reviews.parquet   (from src/01_clean.py)
        results/01_clean_abv_flags.csv          (from src/01_clean.py)
Writes: results/03_association_coefficients.csv              main sample: b1, b2
        results/03_association_peaks.csv                     main sample: peak, slopes, verdict
        results/03_association_coverage.csv                  data behind each sample
        results/03_association_exploratory_sensitivity.csv   sensitivity: b1, b2, peak, verdict
        results/03_association_curves.png                    fitted curves + coverage

No randomness, so no seed is needed.
Run: uv run python src/03_association.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm  # scipy is installed with statsmodels

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "derived" / "01_clean_reviews.parquet"
FLAGS = ROOT / "results" / "01_clean_abv_flags.csv"
RES = ROOT / "results"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
PRIMARY = "review_overall"
Z = 1.959963984540054  # 95% two-sided, normal approximation
MIN_SIDE_SHARE = 0.05  # >= 5% of reviews on each side of the peak (plan.md, 2026-11-13)

# Chart colours: reference palette slots 1-2 plus neutral ink (dataviz skill).
C_MAIN, C_SENS = "#2a78d6", "#eb6834"
INK, MUTED, GRID, SURFACE = "#1f1f1e", "#898781", "#e1e0d9", "#fcfcfb"


def centre_abv(df: pd.DataFrame) -> pd.DataFrame:
    """Add cABV and cABV^2. Style means use distinct beers, each counted once."""
    beers = df.drop_duplicates("beer_beerid")[["beer_beerid", "beer_style", "beer_abv"]]
    style_mean = beers.groupby("beer_style")["beer_abv"].mean()
    out = df.copy()
    out["cabv"] = out["beer_abv"] - out["beer_style"].map(style_mean)
    out["cabv2"] = out["cabv"] ** 2
    # Check: across distinct beers, cABV averages 0 within every style.
    b = out.drop_duplicates("beer_beerid")
    assert b.groupby("beer_style")["cabv"].mean().abs().max() < 1e-9, "Centring failed"
    return out


def cluster_ids(df: pd.DataFrame) -> np.ndarray:
    beer = pd.factorize(df["beer_beerid"])[0]
    name = df["review_profilename"].astype("object")
    anon = name.isna()
    name = name.where(~anon, "__anon__" + df.index.astype(str))  # one cluster per anonymous review
    reviewer = pd.factorize(name)[0]
    return np.column_stack([beer, reviewer])


def fit_all(df: pd.DataFrame) -> tuple[list[dict], dict]:
    """Fit the five models on one sample. Returns one result dict per rating + coverage."""
    groups = cluster_ids(df)
    by_style = df.groupby("beer_style")
    X = np.column_stack([
        df["cabv"] - by_style["cabv"].transform("mean"),
        df["cabv2"] - by_style["cabv2"].transform("mean"),
    ])
    c = df["cabv"].to_numpy()
    p1, p99 = np.percentile(c, [1, 99])

    results = []
    for rating in RATINGS:
        y = (df[rating] - by_style[rating].transform("mean")).to_numpy()
        fit = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=False)
        b1, b2 = fit.params
        V = fit.cov_params()
        se1, se2 = np.sqrt(np.diag(V))

        # Peak = -b1/(2 b2); delta-method standard error.
        peak = -b1 / (2 * b2)
        g = np.array([-1 / (2 * b2), b1 / (2 * b2**2)])
        se_peak = float(np.sqrt(g @ V @ g))

        # Fitted slope b1 + 2 b2 x at the ends of the observed range.
        def slope(x: float) -> tuple[float, float]:
            v = V[0, 0] + 4 * x**2 * V[1, 1] + 4 * x * V[0, 1]
            return b1 + 2 * b2 * x, float(np.sqrt(v))

        s_lo, se_s_lo = slope(p1)
        s_hi, se_s_hi = slope(p99)
        left, right = float((c < peak).mean()), float((c > peak).mean())
        beers_left = df.loc[c < peak, "beer_beerid"].nunique()
        beers_right = df.loc[c > peak, "beer_beerid"].nunique()

        b2_lo, b2_hi = b2 - Z * se2, b2 + Z * se2
        pk_lo, pk_hi = peak - Z * se_peak, peak + Z * se_peak
        if (b2_hi < 0 and pk_lo >= p1 and pk_hi <= p99
                and left >= MIN_SIDE_SHARE and right >= MIN_SIDE_SHARE):
            verdict = "Supports inverted U"
        elif b2_lo > 0:
            verdict = "Contradicts: U-shaped"
        elif s_lo - Z * se_s_lo > 0 and s_hi - Z * se_s_hi > 0:
            verdict = "Contradicts: increasing"
        elif s_lo + Z * se_s_lo < 0 and s_hi + Z * se_s_hi < 0:
            verdict = "Contradicts: decreasing"
        else:
            verdict = "Inconclusive"

        results.append({
            "rating": rating, "role": "primary" if rating == PRIMARY else "exploratory",
            "b1": b1, "se_b1": se1, "b2": b2, "se_b2": se2, "V12": V[0, 1],
            "peak_cabv": peak, "peak_ci_lo": pk_lo, "peak_ci_hi": pk_hi,
            "range_p1": p1, "range_p99": p99,
            "share_reviews_left": left, "share_reviews_right": right,
            "beers_left": beers_left, "beers_right": beers_right,
            "slope_at_p1": s_lo, "slope_at_p1_ci_lo": s_lo - Z * se_s_lo,
            "slope_at_p1_ci_hi": s_lo + Z * se_s_lo,
            "slope_at_p99": s_hi, "slope_at_p99_ci_lo": s_hi - Z * se_s_hi,
            "slope_at_p99_ci_hi": s_hi + Z * se_s_hi,
            "verdict": verdict, "n_reviews": len(df),
        })

    q = np.percentile(c, [1, 5, 25, 50, 75, 95, 99])
    coverage = {
        "n_reviews": len(df), "n_beers": df["beer_beerid"].nunique(),
        "n_named_reviewers": df["review_profilename"].nunique(),
        "n_anonymous_reviews": int(df["review_profilename"].isna().sum()),
        "n_styles": df["beer_style"].nunique(),
        "abv_min": df["beer_abv"].min(), "abv_max": df["beer_abv"].max(),
        "cabv_min": c.min(), **{f"cabv_p{p}": v for p, v in zip([1, 5, 25, 50, 75, 95, 99], q)},
        "cabv_max": c.max(),
    }
    return results, coverage


def coef_table(results: list[dict], sample: str) -> pd.DataFrame:
    rows = []
    for r in results:
        for term, b, se in [("cABV", r["b1"], r["se_b1"]), ("cABV^2", r["b2"], r["se_b2"])]:
            zval = b / se
            p = float(2 * norm.sf(abs(zval)))
            rows.append({"sample": sample, "rating": r["rating"], "role": r["role"],
                         "term": term, "coef": b, "se_clustered": se,
                         "ci95_lo": b - Z * se, "ci95_hi": b + Z * se, "z": zval,
                         "p_value": p, "n_reviews": r["n_reviews"]})
    return pd.DataFrame(rows)


def main() -> None:
    clean = pd.read_parquet(CLEAN)
    flags = pd.read_csv(FLAGS)

    main_df = centre_abv(clean)
    sens_df = centre_abv(clean[~clean["beer_beerid"].isin(flags["beer_beerid"])])

    # Checks on sample sizes.
    assert len(main_df) == len(clean), "Rows lost in the main sample"
    assert len(sens_df) == len(clean) - int(flags["n_reviews"].sum()), "Sensitivity sample size wrong"

    main_res, main_cov = fit_all(main_df)
    sens_res, sens_cov = fit_all(sens_df)

    # Check: within-style transformation gives the same b1, b2 as explicit style dummies.
    dummies = pd.get_dummies(main_df["beer_style"], dtype=float).to_numpy()
    Xfull = np.column_stack([main_df["cabv"], main_df["cabv2"], dummies])
    beta = np.linalg.lstsq(Xfull, main_df[PRIMARY].to_numpy(), rcond=None)[0]
    del Xfull, dummies
    pm = main_res[0]
    assert np.allclose(beta[:2], [pm["b1"], pm["b2"]], rtol=1e-6, atol=1e-10), \
        f"Dummy check failed: {beta[:2]} vs {pm['b1'], pm['b2']}"

    # Check: the peak formula matches the fitted curve's maximum (when b2 < 0).
    for r in main_res + sens_res:
        if r["b2"] < 0:
            grid = np.linspace(r["peak_cabv"] - 1, r["peak_cabv"] + 1, 20001)
            top = grid[np.argmax(r["b1"] * grid + r["b2"] * grid**2)]
            assert abs(top - r["peak_cabv"]) < 1e-3, "Peak formula check failed"

    # ---- Write tables --------------------------------------------------------
    RES.mkdir(exist_ok=True)
    coef_table(main_res, "main").to_csv(RES / "03_association_coefficients.csv", index=False)
    peak_cols = ["rating", "role", "verdict", "b2", "se_b2", "peak_cabv", "peak_ci_lo",
                 "peak_ci_hi", "range_p1", "range_p99", "share_reviews_left",
                 "share_reviews_right", "beers_left", "beers_right", "slope_at_p1",
                 "slope_at_p1_ci_lo", "slope_at_p1_ci_hi", "slope_at_p99",
                 "slope_at_p99_ci_lo", "slope_at_p99_ci_hi", "n_reviews"]
    pd.DataFrame(main_res)[peak_cols].to_csv(RES / "03_association_peaks.csv", index=False)
    pd.DataFrame([{"sample": "main", **main_cov},
                  {"sample": "sensitivity_exploratory", **sens_cov}]).to_csv(
        RES / "03_association_coverage.csv", index=False)
    sens = pd.DataFrame(sens_res)[["rating", "role", "verdict", "b1", "se_b1"] + peak_cols[3:]]
    sens.insert(0, "sample", "sensitivity_exploratory (without 116 flagged-ABV beers)")
    sens.to_csv(RES / "03_association_exploratory_sensitivity.csv", index=False)

    # ---- Figure --------------------------------------------------------------
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK})
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.2), facecolor=SURFACE)
    lo, hi = main_res[0]["range_p1"], main_res[0]["range_p99"]
    x = np.linspace(lo, hi, 300)
    titles = {"review_overall": "Overall (primary)", "review_aroma": "Aroma (exploratory)",
              "review_appearance": "Appearance (exploratory)",
              "review_palate": "Palate (exploratory)", "review_taste": "Taste (exploratory)"}
    for ax, rm, rs in zip(axes.flat, main_res, sens_res):
        ax.set_facecolor(SURFACE)
        for r, col, ls, lab in [(rm, C_MAIN, "-", "All beers"),
                                (rs, C_SENS, "--", "Without flagged ABV (exploratory)")]:
            f = r["b1"] * x + r["b2"] * x**2
            ax.plot(x, f, color=col, lw=2, ls=ls, label=lab)
            if r is rm:
                v = x**2 * r["se_b1"]**2 + x**4 * r["se_b2"]**2 + 2 * x**3 * r["V12"]
                ax.fill_between(x, f - Z * np.sqrt(v), f + Z * np.sqrt(v),
                                color=col, alpha=0.15, lw=0)
        ax.axhline(0, color=GRID, lw=1, zorder=0)
        ax.axvline(0, color=GRID, lw=1, zorder=0)
        ax.set_title(f"{titles[rm['rating']]}\n{rm['verdict']}", fontsize=9.5, loc="left")
        ax.set_xlabel("ABV minus style average (points)")
        ax.grid(color=GRID, lw=0.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes.flat[0].set_ylabel("Rating vs. beer at its style's average ABV")
    axes.flat[3].set_ylabel("Rating vs. beer at its style's average ABV")
    axes.flat[0].legend(frameon=False, fontsize=8, loc="lower center")

    ax = axes.flat[5]
    ax.set_facecolor(SURFACE)
    c = main_df["cabv"].to_numpy()
    ax.hist(c[(c >= lo) & (c <= hi)], bins=60, color=C_MAIN, edgecolor=SURFACE, linewidth=0.5)
    ax.set_title("Where the data is: reviews by ABV\nminus style average (1st–99th pct.)",
                 fontsize=9.5, loc="left")
    ax.set_xlabel("ABV minus style average (points)")
    ax.set_ylabel("Reviews")
    ax.grid(axis="y", color=GRID, lw=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.suptitle("Within-style association between ABV and ratings "
                 "(95% bands, clustered by beer and reviewer)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(RES / "03_association_curves.png", dpi=150, facecolor=SURFACE)

    for r in main_res:
        print(f"{r['rating']:<18} {r['role']:<11} b1={r['b1']:+.4f} b2={r['b2']:+.5f} "
              f"peak={r['peak_cabv']:+.2f} -> {r['verdict']}")
    print("Sensitivity (exploratory):")
    for r in sens_res:
        print(f"{r['rating']:<18} b1={r['b1']:+.4f} b2={r['b2']:+.5f} "
              f"peak={r['peak_cabv']:+.2f} -> {r['verdict']}")


if __name__ == "__main__":
    main()
