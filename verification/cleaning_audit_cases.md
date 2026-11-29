# Cleaning audit: anonymised case extracts (raw data)

Produced by [`audit_select.py`](audit_select.py) from `data/raw/beer_reviews.csv` with seed 20261129. The tables below are the script's output, unedited.

**How to read them:**
- **Row references:**
  - `file_line` is the line in the raw CSV, where line 1 is the header.
  - `raw_index` is the 0-based pandas row, equal to `file_line − 2`.
- **Timestamps:**
  - `review_time` is a Unix timestamp, in seconds since 1970-01-01 00:00:00 UTC.
  - `review_time_utc` is the same instant as a UTC date and time.
- **Reviewers:** usernames are replaced by labels, one per person in this audit. "(no name: anonymous)" means the username cell is empty.
- **ABV:** an empty `beer_abv` cell means the value is missing in the raw file.

These extracts show only raw data. They say nothing about which rows the cleaning kept.

### Case 1

All raw rows for this reviewer and this beer.

| file_line | raw_index | reviewer | beer_beerid | beer_name | beer_style | brewery_id | beer_abv | review_time | review_time_utc | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1532850 | 1532848 | Reviewer A | 146 | Brooklyn Brown Ale | American Brown Ale | 45 | 5.6 | 1257652716 | 2009-11-08 03:58:36 | 4.5 | 3.5 | 4.0 | 4.0 | 2.0 |
| 1533525 | 1533523 | Reviewer A | 146 | Brooklyn Brown Ale | American Brown Ale | 45 | 5.6 | 1302964844 | 2011-04-16 14:40:44 | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 |

### Case 2

All raw rows for this reviewer and this beer. (No such pair also had older reviews.)

| file_line | raw_index | reviewer | beer_beerid | beer_name | beer_style | brewery_id | beer_abv | review_time | review_time_utc | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 713519 | 713517 | Reviewer B | 538 | Fenway Pale Ale | American Pale Ale (APA) | 9343 | 5.5 | 933033601 | 1999-07-27 00:00:01 | 4.0 | 4.0 | 3.0 | 4.0 | 4.0 |
| 713530 | 713528 | Reviewer B | 538 | Fenway Pale Ale | American Pale Ale (APA) | 9343 | 5.5 | 933033601 | 1999-07-27 00:00:01 | 4.5 | 3.5 | 4.0 | 4.5 | 4.5 |

### Case 3

All raw rows for this beer that have no reviewer name.

| file_line | raw_index | reviewer | beer_beerid | beer_name | beer_style | brewery_id | beer_abv | review_time | review_time_utc | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 33680 | 33678 | (no name: anonymous) | 19960 | Founders KBS (Kentucky Breakfast Stout) | American Double / Imperial Stout | 1199 | 11.2 | 1227224257 | 2008-11-20 23:37:37 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 |
| 33502 | 33500 | (no name: anonymous) | 19960 | Founders KBS (Kentucky Breakfast Stout) | American Double / Imperial Stout | 1199 | 11.2 | 1238871081 | 2009-04-04 18:51:21 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 |

### Case 4

One raw row.

| file_line | raw_index | reviewer | beer_beerid | beer_name | beer_style | brewery_id | beer_abv | review_time | review_time_utc | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 326049 | 326047 | Reviewer C | 1725 | Heileman's Special Export | Dortmunder / Export Lager | 447 |  | 1060699138 | 2003-08-12 14:38:58 | 3.5 | 2.5 | 2.0 | 2.5 | 3.0 |

### Case 5

One raw row. This reviewer has no other raw row for this beer.

| file_line | raw_index | reviewer | beer_beerid | beer_name | beer_style | brewery_id | beer_abv | review_time | review_time_utc | review_overall | review_aroma | review_appearance | review_palate | review_taste |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 39669 | 39667 | Reviewer D | 3810 | Utah Pale Ale | American Pale Ale (APA) | 1413 | 4.0 | 1030266889 | 2002-08-25 09:14:49 | 0.0 | 3.0 | 0.0 | 2.0 | 2.0 |

SELECTED raw_index: {1: [1532848, 1533523], 2: [713517, 713528], 3: [33678, 33500], 4: [326047], 5: [39667]}
candidates: case1 13910 | case2 6 (with older: 0 ) | case3 beers 20 | case4 67785 | case5 7
