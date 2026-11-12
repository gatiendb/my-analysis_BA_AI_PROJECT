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
