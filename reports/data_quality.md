# Data quality — Online Retail II

1,067,371 lines in the workbook (UCI states 1,067,371). Every count comes from `audit.py` on the dbt staging model.

| Sheet | Lines | First invoice | Last invoice |
|---|---|---|---|
| Year 2009-2010 | 525,461 | 2009-12-01 07:45:00 | 2010-12-09 20:01:00 |
| Year 2010-2011 | 541,910 | 2010-12-01 08:26:00 | 2011-12-09 12:50:00 |

| Issue | Lines | Share of lines | Revenue (£) | Decision |
|---|---|---|---|---|
| Line repeated in both yearly sheets (overlap) | 22,523 | 2.1% | 377,488 | counted once (2009-2010 copy kept) |
| No customer ID | 243,007 | 22.8% | 2,638,958 | out of the experiment population; share reported |
| Cancellation line (invoice starts with C) | 19,494 | 1.8% | -1,526,668 | kept: net revenue = orders minus cancellations |
| Bad-debt adjustment (invoice starts with A) | 6 | 0.0% | -147,614 | excluded (not a sale) |
| Non-product stock code (postage, fees, manual, samples...) | 6,093 | 0.6% | -95,225 | excluded from revenue metrics |
| Price = 0 | 6,202 | 0.6% | 0 | kept (no revenue effect) |
| Price < 0 | 5 | 0.0% | -158,676 | excluded (only bad-debt adjustments) |
| Negative quantity without a C invoice | 3,457 | 0.3% | 0 | no customer ID -> already outside the population |
| Missing description | 4,382 | 0.4% | 0 | kept (stock code is the key) |
| Exact repeat of a line within the same invoice | 11,812 | 1.1% | 54,228 | kept for now; sensitivity check (could be two scans of one item) |

Experiment population after the rules above: 5,876 customers, carrying 86.5% of net product revenue. 13 customer IDs appear with more than one country.

Largest single lines (absolute revenue):

| Invoice | Time | Customer | Stock code | Qty | Price | Revenue (£) |
|---|---|---|---|---|---|---|
| 581483 | 2011-12-09 09:15:00 | 16446 | 23843 | 80,995 | 2.08 | 168,470 |
| C581484 | 2011-12-09 09:27:00 | 16446 | 23843 | -80,995 | 2.08 | -168,470 |
| 541431 | 2011-01-18 10:01:00 | 12346 | 23166 | 74,215 | 1.04 | 77,184 |
| C541433 | 2011-01-18 10:17:00 | 12346 | 23166 | -74,215 | 1.04 | -77,184 |
| A506401 | 2010-04-29 13:36:00 | None | B | 1 | -53594.36 | -53,594 |
| A516228 | 2010-07-19 11:24:00 | None | B | 1 | -44031.79 | -44,032 |
