"""Verify the association analysis (src/03_association.py) with a separate implementation.

Reads:
    data/derived/01_clean.parquet
    data/derived/03_association_sample.parquet
    results/01_clean_abv_flags.csv
    results/03_association_coefficients.csv
    results/03_association_peaks.csv
    results/03_association_exploratory_sensitivity.csv
Writes:
    results/05_verify_association.csv   one row per check: kind, sample, rating, check, value_03, value_05, abs_diff, pass

Independent calculations (different code paths from 03):
  * Style mean ABV and centred ABV recomputed with plain-Python sums over distinct beers.
  * b1, b2 by Frisch-Waugh-Lovell: ratings and (c, c^2) demeaned within style, then a
    2-parameter least-squares fit with numpy (03 uses statsmodels with 104 style dummies).
  * Two-way clustered covariance written out by hand (Cameron-Gelbach-Miller):
    V = V_beer + V_reviewer - V_beer-x-reviewer, each with the small-sample factor
    G/(G-1) * (N-1)/(N-K), K = 2 + number of styles (the factor statsmodels documents).
  * Percentiles by explicit sorting and linear interpolation; peak standard error by a
    numerical (finite-difference) gradient instead of the analytic one.
  * Verdicts re-derived with separately written rule code and compared to 03.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "derived" / "01_clean.parquet"
SAMPLE = ROOT / "data" / "derived" / "03_association_sample.parquet"
FLAGS = ROOT / "results" / "01_clean_abv_flags.csv"
COEF = ROOT / "results" / "03_association_coefficients.csv"
PEAKS = ROOT / "results" / "03_association_peaks.csv"
SENS = ROOT / "results" / "03_association_exploratory_sensitivity.csv"
OUT = ROOT / "results" / "05_verify_association.csv"

RATINGS = ["review_overall", "review_aroma", "review_appearance", "review_palate", "review_taste"]
Z = 1.959963984540054
REL_TOL = 1e-6
rows = []


def add(kind, sample, rating, check, v03, v05, tol=REL_TOL, exact=False):
    if exact:
        ok = v03 == v05
        diff = None
    else:
        diff = abs(float(v03) - float(v05))
        ok = diff <= tol * max(1.0, abs(float(v03)))
    rows.append({"kind": kind, "sample": sample, "rating": rating, "check": check,
                 "value_03": v03, "value_05": v05, "abs_diff": diff, "pass": bool(ok)})


def py_centre(df: pd.DataFrame) -> np.ndarray:
    sums, counts, seen = {}, {}, set()
    for b, s, a in zip(df["beer_beerid"], df["beer_style"], df["beer_abv"]):
        if b in seen:
            continue
        seen.add(b)
        sums.setdefault(s, []).append(a)
        counts[s] = counts.get(s, 0) + 1
    mean = {s: math.fsum(v) / counts[s] for s, v in sums.items()}
    return np.array([a - mean[s] for s, a in zip(df["beer_style"], df["beer_abv"])])


def percentile(x: np.ndarray, q: float) -> float:
    s = np.sort(x)
    h = (len(s) - 1) * q / 100
    lo = int(math.floor(h))
    return float(s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo]))


def cluster_meat(U: np.ndarray, g: np.ndarray) -> tuple[np.ndarray, int]:
    _, codes = np.unique(g, return_inverse=True)
    G = codes.max() + 1
    S = np.zeros((G, U.shape[1]))
    for j in range(U.shape[1]):
        S[:, j] = np.bincount(codes, weights=U[:, j], minlength=G)
    return S.T @ S, G


def fwl_twoway(df: pd.DataFrame, c: np.ndarray, y_name: str, n_styles: int):
    style = df["beer_style"].to_numpy()
    X = pd.DataFrame({"c": c, "c2": c**2, "y": df[y_name].to_numpy(dtype=float), "s": style})
    dm = X[["c", "c2", "y"]] - X.groupby("s")[["c", "c2", "y"]].transform("mean")
    Xt = dm[["c", "c2"]].to_numpy()
    yt = dm["y"].to_numpy()
    b, *_ = np.linalg.lstsq(Xt, yt, rcond=None)
    e = yt - Xt @ b
    U = Xt * e[:, None]
    bread = np.linalg.inv(Xt.T @ Xt)
    N, K = len(yt), 2 + n_styles
    beer = df["beer_beerid"].to_numpy()
    rev = df["reviewer_key"].to_numpy()
    inter = beer.astype(np.int64) * (int(rev.max()) + 1) + rev.astype(np.int64)
    V = np.zeros((2, 2))
    for g, sign in [(beer, 1), (rev, 1), (inter, -1)]:
        M, G = cluster_meat(U, g)
        V += sign * (G / (G - 1)) * ((N - 1) / (N - K)) * (bread @ M @ bread)
    return b, V


def peak_se_numeric(b, V, h=1e-6):
    f = lambda b1, b2: -b1 / (2 * b2)
    g = np.array([(f(b[0] + h, b[1]) - f(b[0] - h, b[1])) / (2 * h),
                  (f(b[0], b[1] + h * abs(b[1])) - f(b[0], b[1] - h * abs(b[1]))) / (2 * h * abs(b[1]))])
    return float(np.sqrt(g @ V @ g))


def rule(b, V, c, p1, p99):
    se = np.sqrt(np.diag(V))
    b2_lo, b2_hi = b[1] - Z * se[1], b[1] + Z * se[1]
    peak = -b[0] / (2 * b[1])
    ps = peak_se_numeric(b, V)
    inside = p1 <= peak - Z * ps and peak + Z * ps <= p99
    sides = (c < peak).mean() >= 0.05 and (c > peak).mean() >= 0.05
    signs = []
    for x in (p1, p99):
        g = np.array([1.0, 2 * x])
        s, sse = g @ b, math.sqrt(g @ V @ g)
        signs.append(1 if s - Z * sse > 0 else (-1 if s + Z * sse < 0 else 0))
    if b2_hi < 0 and inside and sides:
        return "supports inverted U", peak, ps
    if b2_lo > 0:
        return "contradicts: U-shaped", peak, ps
    if signs == [1, 1]:
        return "contradicts: increasing", peak, ps
    if signs == [-1, -1]:
        return "contradicts: decreasing", peak, ps
    return "inconclusive", peak, ps


def verify(label: str, df: pd.DataFrame, coef: pd.DataFrame, peaks: pd.DataFrame, c_03: np.ndarray | None):
    c = py_centre(df)
    if c_03 is not None:
        add("independent", label, "all", "max |centred ABV (03) - centred ABV (plain Python)|", 0.0,
            float(np.max(np.abs(c_03 - c))), tol=1e-9)
        beer_level = pd.DataFrame({"s": df["beer_style"], "b": df["beer_beerid"], "c": c}).drop_duplicates("b")
        add("independent", label, "all", "max |mean of centred ABV over distinct beers within style|", 0.0,
            float(beer_level.groupby("s")["c"].mean().abs().max()), tol=1e-9)
    p1, p99 = percentile(c, 1), percentile(c, 99)
    add("independent", label, "all", "P1 of centred ABV", peaks["p1_centred_abv"].iloc[0], p1)
    add("independent", label, "all", "P99 of centred ABV", peaks["p99_centred_abv"].iloc[0], p99)
    n_styles = df["beer_style"].nunique()
    for y in RATINGS:
        b, V = fwl_twoway(df, c, y, n_styles)
        cr = coef[coef["rating"] == y].iloc[0]
        pr = peaks[peaks["rating"] == y].iloc[0]
        add("independent", label, y, "b1", cr["b1"], b[0])
        add("independent", label, y, "b2", cr["b2"], b[1])
        add("independent", label, y, "SE(b1), two-way clustered", cr["b1_se"], math.sqrt(V[0, 0]))
        add("independent", label, y, "SE(b2), two-way clustered", cr["b2_se"], math.sqrt(V[1, 1]))
        add("independent", label, y, "Cov(b1, b2)", cr["cov_b1_b2"], V[0, 1], tol=1e-5)
        v, peak, ps = rule(b, V, c, p1, p99)
        add("independent", label, y, "peak", pr["peak"], peak)
        add("independent", label, y, "SE(peak), numerical gradient", pr["peak_se"], ps, tol=1e-4)
        add("independent", label, y, "verdict re-derived from the plan.md rules", pr["verdict"], v, exact=True)


def main() -> None:
    sample = pd.read_parquet(SAMPLE)
    coef = pd.read_csv(COEF)
    peaks = pd.read_csv(PEAKS)
    verify("main", sample, coef, peaks, sample["c"].to_numpy())

    # Sensitivity: rebuild its sample from the cleaned data independently of 03
    clean = pd.read_parquet(CLEAN)
    flags = pd.read_csv(FLAGS)
    sens_df = clean[~clean["beer_beerid"].isin(set(flags["beer_beerid"]))].reset_index(drop=True)
    sens = pd.read_csv(SENS)
    add("consistency", "exploratory sensitivity", "all", "reviews after removing flagged beers",
        int(sens["n_reviews"].iloc[0]), len(sens_df), exact=True)
    verify("exploratory sensitivity", sens_df, sens, sens, None)

    # Consistency: verdict flags in 03 agree with the CI columns 03 wrote
    for _, cr in coef.iterrows():
        add("consistency", "main", cr["rating"], "b2 CI width = 2 x 1.96 x SE(b2)", cr["b2_hi"] - cr["b2_lo"],
            2 * Z * cr["b2_se"])
    for _, r in peaks.iterrows():
        add("consistency", "main", r["rating"], "share below + share above peak (no review exactly at peak)",
            1.0, r["share_below_peak"] + r["share_above_peak"])

    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    pd.set_option("display.width", 220)
    print(out.to_string(index=False))
    print(f"\n{out['pass'].sum()} of {len(out)} checks passed")


if __name__ == "__main__":
    main()
