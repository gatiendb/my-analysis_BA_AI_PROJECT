# Data report: `beer_reviews.csv` (exploratory)

_Made by `src/00_exploratory_data_report.py` from `data/raw/beer_reviews.csv`. This report only describes the data. It does not clean, change or analyse it._

## 1. What one row is

**One row = one review**: one person scoring one beer at one moment. Each row includes the review (who, when, five scores) and information about the beer (name, style, alcohol %, brewery). The beer information is repeated on every review of that beer.

Here is the first row, shown as a list:

| column | value |
|---|---|
| brewery_id | 10325 |
| brewery_name | Vecchio Birraio |
| review_time | 1234817823 |
| review_overall | 1.5 |
| review_aroma | 2 |
| review_appearance | 2.5 |
| review_profilename | stcules |
| beer_style | Hefeweizen |
| review_palate | 1.5 |
| review_taste | 1.5 |
| beer_name | Sausa Weizen |
| beer_abv | 5 |
| beer_beerid | 47986 |

## 2. Table shape

- **Rows:** 1,586,614 (one per review)
- **Columns:** 13
- **File size on disk:** 180 MB
- **Memory used once loaded into pandas:** 541 MB

## 3. What each column means

*Type* is how pandas stores the column: `int64` = whole numbers, `float64` = numbers with decimals, `str`/`object` = text. *Distinct* = number of different values in the column.

| column | meaning | type | example | distinct | range |
|---|---|---|---|---|---|
| brewery_id | ID number of the brewery that makes the beer. A label, not a quantity. | int64 | 10325 | 5,840 | 1 to 28,003 |
| brewery_name | Name of the brewery. | str | Vecchio Birraio | 5,742 | (text) |
| review_time | When the review was posted, as a Unix timestamp (seconds since 1 Jan 1970). | int64 | 1234817823 | 1,577,960 | 840,672,001 to 1,326,285,348 |
| review_overall | Reviewer's overall score for the beer (0–5). | float64 | 1.5 | 10 | 0 to 5 |
| review_aroma | Score for how the beer smells (0–5). | float64 | 2 | 9 | 1 to 5 |
| review_appearance | Score for how the beer looks: colour, clarity, foam (0–5). | float64 | 2.5 | 10 | 0 to 5 |
| review_profilename | Username of the person who wrote the review. | str | stcules | 33,387 | (text) |
| beer_style | Style/category of beer, e.g. 'American IPA'. | str | Hefeweizen | 104 | (text) |
| review_palate | Score for mouthfeel: body, carbonation, texture (0–5). | float64 | 1.5 | 9 | 1 to 5 |
| review_taste | Score for how the beer tastes (0–5). | float64 | 1.5 | 9 | 1 to 5 |
| beer_name | Name of the beer. | str | Sausa Weizen | 56,857 | (text) |
| beer_abv | Alcohol by volume, in percent (e.g. 5 = 5% alcohol). | float64 | 5 | 530 | 0.01 to 57.7 |
| beer_beerid | ID number of the beer. A label, not a quantity. | int64 | 47986 | 66,055 | 3 to 77,317 |

### Notes on specific columns

- **`review_time`**: converted to dates, reviews run from **22 Aug 1996** to **11 Jan 2012**. Reviews per year:

| year | reviews |
|---|---|
| 1996 | 1 |
| 1998 | 133 |
| 1999 | 86 |
| 2000 | 119 |
| 2001 | 1,999 |
| 2002 | 23,140 |
| 2003 | 56,958 |
| 2004 | 69,701 |
| 2005 | 89,116 |
| 2006 | 129,648 |
| 2007 | 142,404 |
| 2008 | 210,099 |
| 2009 | 243,402 |
| 2010 | 277,072 |
| 2011 | 333,072 |
| 2012 | 9,664 |

- **The five scores** (`review_overall`, `review_aroma`, `review_appearance`, `review_palate`, `review_taste`) should be between 0 and 5 in steps of 0.5. How often each value appears:

| score | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|
| 0 | 7 | 0 | 7 | 0 | 0 |
| 1 | 10,954 | 6,873 | 3,323 | 6,874 | 9,991 |
| 1.5 | 12,975 | 12,524 | 6,147 | 11,045 | 15,128 |
| 2 | 38,225 | 42,566 | 25,414 | 38,333 | 41,992 |
| 2.5 | 58,523 | 66,359 | 39,493 | 62,842 | 66,534 |
| 3 | 165,644 | 200,030 | 166,009 | 206,932 | 166,860 |
| 3.5 | 301,817 | 365,312 | 318,529 | 338,585 | 324,541 |
| 4 | 582,764 | 557,383 | 674,186 | 606,711 | 541,429 |
| 4.5 | 324,385 | 271,450 | 288,108 | 253,102 | 336,162 |
| 5 | 91,320 | 64,117 | 65,398 | 62,190 | 83,977 |

  Values that are *not* on the 0–5 grid in 0.5 steps: `review_overall` = 0, `review_aroma` = 0, `review_appearance` = 0, `review_palate` = 0, `review_taste` = 0.
  Scores below 1: `review_overall` = 7, `review_aroma` = 0, `review_appearance` = 7, `review_palate` = 0, `review_taste` = 0. This matters if the site's lowest possible score was 1, because then a 0 would be suspicious. We don't know the scale for sure, so this is a question to settle before analysing.

- **`beer_abv`**: median 6.5%, middle half of reviews between 5.2% and 8.5%, lowest 0.01%, highest 57.7%. Reviews of beers above 20% ABV: 744. These are unusual but some really exist, so check them rather than assuming they are errors.

- **`beer_style`**: 104 different styles. Most reviewed: American IPA (117,586), American Double / Imperial IPA (85,977), American Pale Ale (APA) (63,469), Russian Imperial Stout (54,129), American Double / Imperial Stout (50,705).

## 4. Missing values

A *missing value* is an empty cell, shown in pandas as `NaN`. Many calculations skip missing values without warning, which can quietly change your results, so it helps to know where they are.

| column | missing | % of rows |
|---|---|---|
| brewery_id | 0 | 0.00% |
| brewery_name | 15 | <0.01% |
| review_time | 0 | 0.00% |
| review_overall | 0 | 0.00% |
| review_aroma | 0 | 0.00% |
| review_appearance | 0 | 0.00% |
| review_profilename | 348 | 0.02% |
| beer_style | 0 | 0.00% |
| review_palate | 0 | 0.00% |
| review_taste | 0 | 0.00% |
| beer_name | 0 | 0.00% |
| beer_abv | 67,785 | 4.27% |
| beer_beerid | 0 | 0.00% |

- Rows with **at least one** missing value: 68,136 (4.29%). Rows with nothing missing: 1,518,478.
- `beer_abv` is missing for 17,043 distinct beers. ABV belongs to the beer, not the review, so all reviews of such a beer have no ABV.

## 5. Duplicates

"Duplicate" can mean several things here. Some are normal and some may be problems, so each one is checked on its own.

### 5a. Exact duplicate rows

Rows where **every column** matches another row: **0**. Such a row would almost certainly be the same review stored twice, so there are none of these here.

### 5b. Many reviews of the same beer (normal)

There are **66,055 distinct beers** (by `beer_beerid`) among 1,586,614 reviews. Many reviews of one beer is expected, because many people review the same beer. It is not an error.

| min | median | mean | max |
|---|---|---|---|
| 1 | 2 | 24 | 3,290 |

- Beers with only **1** review: 23,740 (35.94% of beers). The mean is much higher than the median, which means a few very popular beers have a huge number of reviews while most beers have only a few.

The 10 most-reviewed beers:

| beer_beerid | beer_name | brewery_name | reviews |
|---|---|---|---|
| 2093 | 90 Minute IPA | Dogfish Head Brewery | 3,290 |
| 412 | Old Rasputin Russian Imperial Stout | North Coast Brewing Co. | 3,111 |
| 1904 | Sierra Nevada Celebration Ale | Sierra Nevada Brewing Co. | 3,000 |
| 1093 | Two Hearted Ale | Bell's Brewery, Inc. | 2,728 |
| 4083 | Stone Ruination IPA | Stone Brewing Co. | 2,704 |
| 92 | Arrogant Bastard Ale | Stone Brewing Co. | 2,704 |
| 276 | Sierra Nevada Pale Ale | Sierra Nevada Brewing Co. | 2,587 |
| 88 | Stone IPA (India Pale Ale) | Stone Brewing Co. | 2,575 |
| 7971 | Pliny The Elder | Russian River Brewing Company | 2,527 |
| 11757 | Founders Breakfast Stout | Founders Brewing Company | 2,502 |

### 5c. Same person reviewing the same beer more than once (possible problem)

- (reviewer, beer) pairs that appear more than once: **14,274**.
- Extra rows beyond the first review in each pair: **14,786** (0.93% of all rows).
- Why it matters: if one person rates a beer twice, that person counts twice in the beer's average. Before analysing, decide whether to keep both, keep the latest, or average them.

- Of those extra rows, 7 also share the same `review_time`. These look like true double entries rather than a re-review later.

Example (one reviewer, one beer, several rows):

| review_profilename | beer_name | date | review_overall | review_taste |
|---|---|---|---|---|
| johnmichaelsen | Sculpin India Pale Ale | 2009-06-15 | 5 | 5 |
| johnmichaelsen | Sculpin India Pale Ale | 2009-06-04 | 5 | 4.5 |
| johnmichaelsen | Sculpin India Pale Ale | 2008-10-06 | 5 | 4.5 |
| johnmichaelsen | Sculpin India Pale Ale | 2010-06-30 | 5 | 4.5 |

### 5d. Do the IDs line up with the names?

An ID should point to one thing. If one `beer_beerid` has two different names, either the data is inconsistent or the names were edited over time.

| check | IDs with more than one value | IDs checked |
|---|---|---|
| `beer_beerid` → `beer_name` | 0 | 66,055 |
| `beer_beerid` → `beer_style` | 0 | 66,055 |
| `beer_beerid` → `beer_abv` | 0 | 66,055 |
| `beer_beerid` → `brewery_id` | 0 | 66,055 |
| `brewery_id` → `brewery_name` | 0 | 5,840 |

- The other direction: 2,705 beer *names* are used by more than one `beer_beerid`. That is often fine, because different breweries can use the same name (e.g. many beers are called 'IPA'). It means **you should identify beers by `beer_beerid`, not by name**.

### 5e. Reviews per reviewer

There are **33,387 distinct reviewers**. Reviews per reviewer:

| min | median | mean | max |
|---|---|---|---|
| 1 | 3 | 47.5 | 5,817 |

- The most active 1% of reviewers (334 people) wrote 31% of all reviews. A small group of heavy reviewers can strongly shape averages.

## 6. Things to watch before analysing

These are facts from the numbers above. This report does not decide how to handle them. Those decisions belong in `plan.md` and `src/01_clean.py`.

- `brewery_name` has 15 missing values (<0.01%).
- `review_profilename` has 348 missing values (0.02%).
- `beer_abv` has 67,785 missing values (4.27%).
- 14,786 rows are a repeat review of the same beer by the same person.
- Some scores are below 1 (`review_overall`: 7, `review_appearance`: 7). Check whether these are valid.
- Reviews are very unevenly spread: median 2 review(s) per beer, but up to 3,290.
