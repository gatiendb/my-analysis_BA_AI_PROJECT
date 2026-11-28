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

## 2026-11-13 (logged late, on 2026-11-28) — Prediction proposal departed from the plan's decision rules

- **What went wrong:** The agent's first proposal for the prediction analysis included two decision rules that did not match `plan.md`:
  - **Accuracy:** it proposed classifying MAE by its 95% interval ("acceptable" only if the upper end was ≤ 0.5). The plan applies the 0.5 threshold to the measured test MAE.
  - **Baselines:** it proposed that an improvement interval including zero means the baseline "does equally well or better". An interval including zero only shows that the difference is uncertain; it is not evidence of equal performance.
- **How it was found:** The human reviewed the proposal and sent written corrections on 2026-11-13, before any prediction code was written or run. The request said to keep the agreed threshold, report the interval separately, and "Correct the baseline verdicts".
- **Impact:** None on any script, result or verdict. The corrected rules were written into `plan.md` (change log, 2026-11-13, prediction) and implemented in `src/04_prediction.py`.
- **Fix:** The rules were replaced with the plan's threshold on the measured MAE, plus a separate note when the interval includes 0.5. Improvement verdicts became three-way: above 0, below 0, or uncertain.
- **Logging note:** This entry should have been made on 2026-11-13, when the error was found (AGENTS.md rule 8). It was added on 2026-11-28, after `error_analysis.md` identified the gap.

## 2026-11-28 — Guided data report showed real reviewer usernames

- **What went wrong:** `src/00_exploratory_data_report.py` (guided run, written 2026-11-05) copied real reviewer usernames into `results/00_exploratory_data_report.md` in three places:
  - the full first raw row, under "What one row is";
  - the example value in the column table;
  - a worked example of one reviewer's repeated reviews of one beer, with dates and scores.

  Two distinct usernames were exposed.
- **How it was found:** A final review of the submission flagged reviewer usernames in generated reports. The agent then searched every tracked text file for tokens equal to a username in the raw data. Only this report contained real usernames; the other matches were ordinary words, or beer and style names that are also usernames.
- **Impact:** Presentation and privacy only, in `results/00_exploratory_data_report.md`. No cleaning, model, sample or statistical result uses the report. The raw data and the identifiers used for deduplication and clustering are unchanged.
- **Fix:** The script no longer prints the first raw row or a per-reviewer example, and shows no example value for `review_profilename`. The repeated-review section reports counts only. The report was regenerated by rerunning `src/00_exploratory_data_report.py` alone.
