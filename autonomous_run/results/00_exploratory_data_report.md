# Exploratory data report (raw file, before cleaning)

Made by `src/00_exploratory_data_report.py`. Descriptive only; no rows are removed.
Reviewer usernames are counted but never shown.

## File

- Path: `data/raw/beer_reviews.csv`
- Size: 180,174,429 bytes
- SHA-256: `951e688265643b7265d62f0b522f45aae80b10cfdba4016972231a0adb9afe26`
- Rows: 1,586,614; columns: 13

## Columns

| column | dtype | missing | missing share | distinct (non-missing) |
|---|---|---|---|---|
| `brewery_id` | int64 | 0 | 0.00% | 5,840 |
| `brewery_name` | str | 15 | <0.01% | 5,742 |
| `review_time` | int64 | 0 | 0.00% | 1,577,960 |
| `review_overall` | float64 | 0 | 0.00% | 10 |
| `review_aroma` | float64 | 0 | 0.00% | 9 |
| `review_appearance` | float64 | 0 | 0.00% | 10 |
| `review_profilename` | str | 348 | 0.02% | 33,387 |
| `beer_style` | str | 0 | 0.00% | 104 |
| `review_palate` | float64 | 0 | 0.00% | 9 |
| `review_taste` | float64 | 0 | 0.00% | 9 |
| `beer_name` | str | 0 | 0.00% | 56,857 |
| `beer_abv` | float64 | 67,785 | 4.27% | 530 |
| `beer_beerid` | int64 | 0 | 0.00% | 66,055 |

## Coverage

- Review dates: 1996-08-22 to 2012-01-11
- Reviews per year: 1996: 1, 1998: 133, 1999: 86, 2000: 119, 2001: 1,999, 2002: 23,140, 2003: 56,958, 2004: 69,701, 2005: 89,116, 2006: 129,648, 2007: 142,404, 2008: 210,099, 2009: 243,402, 2010: 277,072, 2011: 333,072, 2012: 9,664
- Beers (`beer_beerid`): 66,055
- Breweries (`brewery_id`): 5,840
- Named reviewers: 33,387
- Styles: 104

### Reviews per beer

- min 1, quartiles 1 / 2 / 7, 90th 34, 99th 461.46, max 3290
- Beers with exactly one review: 23,740 (35.94%)
- Beers with more than five reviews: 19,793

### Reviews per named reviewer

- min 1, quartiles 1 / 3 / 16, 90th 92, 99th 844, max 5817
- Share of named-reviewer reviews written by the most active 1% of reviewers: 30.76%

## Ratings

| rating | mean | sd | min | max | rows = 0 | rows < 0 or > 5 | not a 0.5 step |
|---|---|---|---|---|---|---|---|
| `review_overall` | 3.816 | 0.721 | 0 | 5 | 7 | 0 | 0 |
| `review_aroma` | 3.736 | 0.698 | 1 | 5 | 0 | 0 | 0 |
| `review_appearance` | 3.842 | 0.616 | 0 | 5 | 7 | 0 | 0 |
| `review_palate` | 3.744 | 0.682 | 1 | 5 | 0 | 0 | 0 |
| `review_taste` | 3.793 | 0.732 | 1 | 5 | 0 | 0 | 0 |

Distribution of `review_overall`:

| score | rows | share |
|---|---|---|
| 0 | 7 | <0.01% |
| 1 | 10,954 | 0.69% |
| 1.5 | 12,975 | 0.82% |
| 2 | 38,225 | 2.41% |
| 2.5 | 58,523 | 3.69% |
| 3 | 165,644 | 10.44% |
| 3.5 | 301,817 | 19.02% |
| 4 | 582,764 | 36.73% |
| 4.5 | 324,385 | 20.45% |
| 5 | 91,320 | 5.76% |

Correlations between the five ratings (Pearson, all rows):

|  | `review_overall` | `review_aroma` | `review_appearance` | `review_palate` | `review_taste` |
|---|---|---|---|---|---|
| `review_overall` | 1.0 | 0.616 | 0.502 | 0.702 | 0.79 |
| `review_aroma` | 0.616 | 1.0 | 0.561 | 0.617 | 0.717 |
| `review_appearance` | 0.502 | 0.561 | 1.0 | 0.567 | 0.547 |
| `review_palate` | 0.702 | 0.617 | 0.567 | 1.0 | 0.734 |
| `review_taste` | 0.79 | 0.717 | 0.547 | 0.734 | 1.0 |

## ABV

- Missing in 67,785 rows (4.27%), covering 17,043 beers
- Review level: min 0.01, 1st pct 3.9, quartiles 5.2 / 6.5 / 8.5, 99th pct 14, max 57.7
- Beer level (one row per beer, non-missing): 49,012 beers, median 5.7
- Rows with ABV <= 0: 0; ABV <= 0.5: 1,023; ABV > 20: 744; ABV > 100: 0
- Beers with ABV <= 0.5 or > 20: 116

## Consistency of identifiers

- Beers with more than one `beer_name` value: 0
- Beers with more than one `beer_style` value: 0
- Beers with more than one `beer_abv` value: 0
- Beers with more than one `brewery_id` value: 0
- Breweries with more than one `brewery_name` value: 0
- Beer names shared by more than one beer ID: 2,705

## Duplicates and repeat reviews

- Exact duplicate rows (all 13 columns): 0
- Named reviewer-beer pairs: 1,571,480; pairs with more than one review: 14,274
- Rows that are a second or later review of the same pair: 14,786
- Of those, rows sharing the exact timestamp of another review of the pair: 7
- Rows with a missing reviewer name: 348

## Styles

- 104 styles. Reviews per style: min 241, median 9,978, max 117,586. Beers per style: min 19, median 476, max 3,611.

| beer_style | reviews | beers |
|---|---|---|
| American IPA | 117,586 | 3,611 |
| American Double / Imperial IPA | 85,977 | 1,549 |
| American Pale Ale (APA) | 63,469 | 3,349 |
| Russian Imperial Stout | 54,129 | 869 |
| American Double / Imperial Stout | 50,705 | 934 |
| American Porter | 50,477 | 2,198 |
| American Amber / Red Ale | 45,751 | 2,512 |
| Belgian Strong Dark Ale | 37,743 | 763 |
| Fruit / Vegetable Beer | 33,861 | 1,837 |
| American Strong Ale | 31,945 | 742 |
| Belgian Strong Pale Ale | 31,490 | 847 |
| Saison / Farmhouse Ale | 31,480 | 1,282 |
| American Adjunct Lager | 30,749 | 1,142 |
| Tripel | 30,328 | 799 |
| Witbier | 30,140 | 1,252 |
| Hefeweizen | 27,908 | 1,724 |
| American Barleywine | 26,728 | 832 |
| American Brown Ale | 25,297 | 1,079 |
| American Stout | 24,538 | 1,427 |
| American Pale Wheat Ale | 24,204 | 1,085 |
| Märzen / Oktoberfest | 23,523 | 1,139 |
| English Pale Ale | 23,402 | 1,138 |
| German Pilsener | 22,155 | 1,373 |
| Doppelbock | 21,699 | 690 |
| Winter Warmer | 20,661 | 636 |
| Dubbel | 19,983 | 557 |
| English Brown Ale | 19,532 | 877 |
| Belgian Pale Ale | 19,354 | 1,274 |
| Oatmeal Stout | 18,145 | 713 |
| Quadrupel (Quad) | 18,086 | 203 |
| Euro Pale Lager | 18,015 | 1,479 |
| American Wild Ale | 17,794 | 719 |
| Scotch Ale / Wee Heavy | 17,441 | 679 |
| Extra Special / Strong Bitter (ESB) | 17,212 | 1,016 |
| English India Pale Ale (IPA) | 15,959 | 573 |
| Pumpkin Ale | 15,550 | 452 |
| Old Ale | 14,703 | 349 |
| Light Lager | 14,311 | 629 |
| English Barleywine | 13,731 | 391 |
| Milk / Sweet Stout | 13,166 | 441 |
| Czech Pilsener | 12,740 | 811 |
| American Blonde Ale | 12,726 | 1,183 |
| Irish Dry Stout | 12,595 | 523 |
| Belgian IPA | 12,471 | 302 |
| Baltic Porter | 11,572 | 354 |
| Bock | 11,528 | 676 |
| American Black Ale | 11,446 | 455 |
| English Porter | 11,200 | 504 |
| Lambic - Fruit | 10,950 | 284 |
| Maibock / Helles Bock | 10,611 | 604 |
| Herbed / Spiced Beer | 10,337 | 762 |
| Rye Beer | 10,130 | 493 |
| Schwarzbier | 9,826 | 484 |
| Weizenbock | 9,412 | 311 |
| American Amber / Red Lager | 9,311 | 360 |
| Scottish Ale | 9,133 | 589 |
| American Pale Lager | 9,099 | 553 |
| Vienna Lager | 8,954 | 436 |
| English Bitter | 8,787 | 1,488 |
| Kölsch | 8,442 | 563 |
| Munich Dunkel Lager | 7,941 | 578 |
| Irish Red Ale | 7,877 | 468 |
| Munich Helles Lager | 7,870 | 523 |
| Altbier | 7,741 | 553 |
| Dunkelweizen | 7,122 | 501 |
| Bière de Garde | 6,729 | 250 |
| Flanders Red Ale | 6,664 | 145 |
| Belgian Dark Ale | 6,542 | 428 |
| Gueuze | 6,009 | 94 |
| Foreign / Export Stout | 5,972 | 202 |
| American Double / Imperial Pilsner | 5,435 | 151 |
| Cream Ale | 5,138 | 355 |
| Flanders Oud Bruin | 4,995 | 144 |
| English Strong Ale | 4,799 | 307 |
| Euro Dark Lager | 4,657 | 320 |
| Dortmunder / Export Lager | 4,440 | 324 |
| California Common / Steam Beer | 4,038 | 241 |
| Rauchbier | 3,962 | 181 |
| American Malt Liquor | 3,925 | 146 |
| Wheatwine | 3,714 | 123 |
| Berliner Weissbier | 3,475 | 114 |
| English Stout | 3,018 | 361 |
| Smoked Beer | 2,986 | 250 |
| Scottish Gruit / Ancient Herbed Ale | 2,751 | 86 |
| Euro Strong Lager | 2,724 | 275 |
| Eisbock | 2,663 | 69 |
| Keller Bier / Zwickel Bier | 2,591 | 314 |
| Black & Tan | 2,358 | 77 |
| English Dark Mild Ale | 2,314 | 418 |
| Chile Beer | 2,286 | 133 |
| Kristalweizen | 2,204 | 126 |
| Japanese Rice Lager | 1,546 | 55 |
| American Dark Wheat Ale | 1,470 | 116 |
| Low Alcohol Beer | 1,201 | 162 |
| Lambic - Unblended | 1,114 | 71 |
| Sahti | 1,061 | 28 |
| Bière de Champagne / Bière Brut | 1,046 | 20 |
| Braggot | 1,040 | 66 |
| English Pale Mild Ale | 700 | 146 |
| Gose | 686 | 33 |
| Faro | 609 | 19 |
| Roggenbier | 466 | 71 |
| Kvass | 297 | 44 |
| Happoshu | 241 | 71 |

