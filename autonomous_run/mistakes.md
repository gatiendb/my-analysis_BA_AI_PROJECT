# Mistakes

Where the agent went wrong, and how it was found. Newest at the bottom. Never delete entries.

<!--
## YYYY-MM-DD — short title

- **What went wrong:**
- **How it was found:** (who noticed, and what gave it away)
- **Impact:** (which scripts or results were affected)
- **Fix:**
-->

## 2026-11-05 — Number formatting in the data report showed years and IDs with thousands separators

- **What went wrong:** In `src/00_exploratory_data_report.py`, the number formatter added thousands separators to every integer. Years appeared as "1,996" and beer IDs as "2,093". Scores were also shown as "1.50" instead of "1.5", and very small shares were rounded to "0.00%".
- **How it was found:** The agent read the generated `results/00_exploratory_data_report.md` from start to finish after the first run.
- **Impact:** Display only, in `results/00_exploratory_data_report.md`. No computed number was wrong.
- **Fix:** Pass years and IDs to the table as plain text, trim trailing zeros on decimals, and show tiny percentages as "<0.01%".

## 2026-11-13 — Wrongly said the high-ABV beers drove the sensitivity result

- **What went wrong:** When reporting the exploratory sensitivity check from `src/03_association.py`, the agent said that "a handful of extreme beers flatten the curve at the strong end". That blames the high-ABV beers only. But the check removed **both** groups at once: 98 beers with ABV ≤ 0.5% (1,020 reviews) and 18 beers with ABV > 20% (742 reviews). With both removed together, the check cannot tell which group, or the combination, caused the change. That claim was not supported by the analysis.
- **How it was found:** Noticed by the human when reviewing the report, before committing.
- **Impact:** The chat summary of the association results only. No number, file or verdict was wrong. `plan.md` and the result files describe the check correctly, as removing all 116 flagged beers. The claim was not written into any project file.
- **Fix:** Corrected the report. The sensitivity result is now described as "removing the 116 flagged beers (both the lowest and the highest ABV)", with no attribution to either group. Separating the two groups would need new exploratory checks, which have to be agreed with the human first (AGENTS.md rule 6).

## 2026-11-24 — Verification script read a column from the wrong result file (autonomous run)

- **What went wrong:** In the first version of `src/05_verify_association.py`, a consistency check read `b2_lo`/`b2_hi` from `results/03_association_peaks.csv`, but `src/03_association.py` writes those columns to `results/03_association_coefficients.csv`.
- **How it was found:** The agent's first run of `src/05_verify_association.py` stopped with `KeyError: 'b2_hi'`.
- **Impact:** None on any result. The script crashed before writing `results/05_verify_association.csv`; no analysis output was affected.
- **Fix:** The check now reads the interval columns from `results/03_association_coefficients.csv`.
