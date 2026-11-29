# The data

All numbers below describe the **raw** file, before any cleaning. They come from [`results/00_exploratory_data_report.md`](../results/00_exploratory_data_report.md), which has the full details.

## Source

- **Dataset:** [`Kaggle_Beer_Reviews`](https://huggingface.co/datasets/SWilliams20/Kaggle_Beer_Reviews) by user SWilliams20 on Hugging Face
- **Downloaded:** 5 November 2026
- **File:** `raw/beer_reviews.csv`, 180,174,429 bytes (172 MB)
- **SHA-256:** `951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26`

The dataset came without a codebook, so the column meanings below are our reading of the names and values.

## Getting the file

The CSV is **not in git**: it is too large for GitHub and is listed in `.gitignore`.

**Recommended:** from the repository root, run:

```bash
python3 prepare_data.py
```

It downloads the file from the pinned Hugging Face revision `4859277f4c62e592049b360cf1c593b11fadbc2e` and verifies the SHA-256 above. It places the file here and in `autonomous_run/data/raw/`, and it never overwrites an existing file. If Python's own HTTPS download fails to connect, for example because CA certificates are missing, it retries with the system's `curl`, and applies the same checksum check. See the main [`README.md`](../README.md#getting-the-data).

**By hand:**
1. Download `beer_reviews.csv` from the link above.
2. Put it at `data/raw/beer_reviews.csv`. Don't rename or edit it.
3. Check that it is the same file:

```bash
shasum -a 256 data/raw/beer_reviews.csv
```

The output should match the SHA-256 above. If it doesn't, the file has changed since 5 November 2026, and the results may differ.

## The folders

| Folder | What lives there | Rule |
|---|---|---|
| `raw/` | The file exactly as downloaded | Read only. Never edit, rename, move or overwrite. |
| `derived/` | Everything the scripts in `src/` make from the raw file | Only scripts write here. Safe to delete and rebuild. |

## What one row is

**One row = one review**: one person scoring one beer at one moment.

- **Size:** 1,586,614 rows, 13 columns
- **Reviews:** posted from 22 Aug 1996 to 11 Jan 2012, most of them in 2008–2011
- **Coverage:** 66,055 beers, 5,840 breweries, 33,387 reviewers, 104 styles

The beer and brewery details are repeated on every review of that beer. The columns describe three things, nested like boxes: a **brewery** makes many **beers**, and each beer gets many **reviews**.

## Columns

| Group | Column | Meaning | Type |
|---|---|---|---|
| Brewery | `brewery_id` | Brewery ID. A label, not a quantity. | integer |
| Brewery | `brewery_name` | Brewery name | text |
| Beer | `beer_beerid` | Beer ID. A label, not a quantity. Use this, not the name, to identify a beer. | integer |
| Beer | `beer_name` | Beer name. Not unique: 2,705 names are shared by different beers. | text |
| Beer | `beer_style` | Style of beer, e.g. "American IPA" | text |
| Beer | `beer_abv` | Alcohol by volume, in % | decimal |
| Review | `review_profilename` | Reviewer's username | text |
| Review | `review_time` | When posted, as a Unix timestamp (seconds since 1 Jan 1970, UTC) | integer |
| Review | `review_overall` | Overall score | 0–5, in 0.5 steps |
| Review | `review_aroma` | Smell | 0–5, in 0.5 steps |
| Review | `review_appearance` | Look: colour, clarity, foam | 0–5, in 0.5 steps |
| Review | `review_palate` | Mouthfeel: body, carbonation, texture | 0–5, in 0.5 steps |
| Review | `review_taste` | Taste | 0–5, in 0.5 steps |

## Known issues in the raw file

These are recorded here, not fixed: fixes happen in `src/`, as `plan.md` describes.

- **Missing values:** `beer_abv` is missing in 67,785 rows (4.27%), covering 17,043 beers. `review_profilename` is missing in 348 rows and `brewery_name` in 15. Every other column is complete.
- **Zero scores:** 7 rows have `review_overall` = 0 and 7 have `review_appearance` = 0. No other score goes below 1, so whether 0 is a valid score is unconfirmed.
- **Repeat reviews:** 14,786 rows are a second or later review of the same beer by the same person. Only 7 of them share the exact same timestamp.
- **Exact duplicate rows:** none.
- **Unusual ABV:** values range from 0.01% to 57.7%. 744 reviews are of beers above 20%.
- **Uneven coverage:** the median beer has 2 reviews, the maximum 3,290. 36% of beers have only one review. The most active 1% of reviewers wrote 31% of all reviews.
- **Unusual ABV values (found during cleaning):** 116 beers have ABV ≤ 0.5% or > 20%. They are listed in `results/01_clean_abv_flags.csv` and kept. Most look genuine: non-alcoholic beers, kvass, and known extreme beers such as Samuel Adams Utopias and the BrewDog and Schorschbräu record beers. One looks doubtful: Lindemans Chello (Lambic - Fruit) at 0.01%.
- **HTML codes in names (found during cleaning):** some text is stored as web codes, e.g. `&#279;` instead of `ė`, and `&amp;` instead of `&`. This affects 113 beer names (249 cleaned reviews) and 38 brewery names. It is left as is, because beers are identified by ID, not name.
- **IDs are consistent:** each `beer_beerid` always has the same name, style, ABV and brewery, and each `brewery_id` always has the same name.
