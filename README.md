# What can a 4-week A/B test detect at a real online retailer?

An online retailer wants to test a change on its existing customers, say a reactivation email. With the ~3,000 customers it actually has, how large must the lift be before a 4-week test can see it, and how much do CUPED, capping extreme spenders and a proper stopping rule change that? Measured on two years of real orders with A/A splits and deliberately injected lifts.

**Interactive dashboard:** [setosfk.github.io/projects/ecommerce-ab-testing](https://setosfk.github.io/projects/ecommerce-ab-testing/) · **Example readouts:** [`reports/readout_example.md`](reports/readout_example.md) · **Data quality:** [`reports/data_quality.md`](reports/data_quality.md) · **Decisions:** [`decisions.md`](decisions.md)

> There is no experiment in this data. Every A/B number below comes from random 50/50 splits of real customers (A/A) or from lifts I injected on purpose and labelled as such.

## Result (frozen set: 45 weekly test starts in 2011, untouched until every design choice was fixed)

Each test: customers with an order in the previous 182 days (median 3,009, range 2,650–3,403), metric = 28-day net revenue per customer. 9,000 simulated tests per lift, 18,000 A/A tests.

| Design | Power at a true +30% lift | Lift seen with 80% power |
|---|---|---|
| Revenue per customer, plain t-test | 25% | not reached by +50% (51% power there) |
| + CUPED on 182-day pre-period revenue | 44% | not reached by +50% (77% power there) |
| + capping at the 1st/99th percentile (**chosen**) | 81% | **+29.7%** |
| chosen, weekly looks with O'Brien–Fleming boundaries | 80% | +30.0%, stops at day 22.7 on average |
| Purchase rate (secondary metric), relative lift | 98% | +19.5% |

| Stopping rule (A/A, nothing changed) | Tests that declared a winner |
|---|---|
| p < 0.05 checked once, day 28 | 4.2% (plain) · 4.9% (chosen) |
| p < 0.05 checked every week | 9.3% (plain) · 13.1% (chosen) |
| p < 0.05 checked every day | **18.9%** (plain) |
| weekly, O'Brien–Fleming boundaries | **5.0%** (chosen) |

- **Small lifts are invisible here.** The standard deviation of revenue per customer is 5.6 times its mean (wholesale buyers); even the best design needs a +30% lift for 80% power, and a plain t-test does not get there by +50%. Purchase rate is the metric this retailer can actually move a test on.
- **The textbook formula was optimistic.** For the chosen design it promised 80% power at +21.1%; injected lifts on real customers needed +29.7%, because a multiplicative lift also widens the treated group's spread and capping absorbs part of it. For purchase rate it held (18.3% vs 19.5%).
- **Peeking turns noise into winners.** Checking p < 0.05 every day declared a winner in 18.9% of tests where nothing changed. Weekly looks against O'Brien–Fleming boundaries (days 7/14/21/28) held the chosen design at 5.0%, where plain weekly checks of the same design gave 13.1%, at almost the same power (80% vs 81% at a +30% lift); a +30% lift stops at day 22.7 on average instead of 28.
- **Significant results exaggerate.** With a true +10% lift, the tests that came out significant reported +27.7% on average; with +30%, the ones that stopped at day 14 reported +53.9%. Report size with its interval and expect it to shrink.
- **Season matters more than test length.** By the formula, the detectable lift falls from 23.9% for January starts to 16.6% for November starts, as the 28-day purchase rate rises from 17.8% to 37.3%. Doubling a test from 28 to 56 days only moves it from 21.1% to 16.3%: the customers are already all in on day 1, only their outcome window grows.

**Recommendation for this retailer:** decide on purchase rate; read revenue with CUPED and 99th-percentile capping and report its uncapped CUPED estimate with the interval; look weekly with O'Brien–Fleming boundaries; fix the metric before the test starts.

## What did not work

- **CUPED alone was not enough.** The 182-day pre-period revenue explains half of the variance (ρ² 0.51), yet power at +50% stayed at 77%: the few heaviest spenders still decide the variance.
- **More covariates added almost nothing.** Four pre-period covariates explained 0.58 of the variance against 0.56 for one (development set); one was kept.
- **Capping hides part of a real lift.** The capped metric recovers 83% of an injected +30% lift, so it decides and the uncapped CUPED estimate (102%) reports the size.
- **A secondary metric "won" an A/A test.** In the example A/A readout purchase rate came out 3.6 pp higher (95% CI ±3.3 pp) although nothing changed: the reason only the pre-registered metric decides.
- **CUPED barely helps purchase rate.** Past order count explains 10% of it; the detectable lift moves from 18.3% to 17.2%.

## Data

UCI *Online Retail II*, Chen, D. (2012), [doi:10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), **CC BY 4.0**: all 1,067,371 invoice lines of a UK non-store online gift-ware retailer, 2009-12-01 → 2011-12-09; many customers are wholesalers. Not in this repo: `veri_indir.command` (macOS) downloads it from UCI, and `prepare.py` checks its SHA-256.

What the audit found before any modelling ([full table](reports/data_quality.md)):

- **The two yearly sheets overlap.** Every one of the 22,523 lines from 1–9 December 2010 is in both sheets, identical; stacking them counts £377,488 twice.
- 22.8% of lines have no customer ID and cannot enter a customer-level test; the 5,876 identified customers carry 86.5% of net product revenue.
- The two largest lines in the data (80,995 and 74,215 units) were cancelled 12 and 16 minutes later, so the metric is net revenue.
- 6,093 non-product lines (postage, Amazon fees, bank charges, manual adjustments, bad-debt write-offs) are excluded from revenue.

## Method

- **SQL layer in dbt (DuckDB):** `stg_invoice_lines` → `customer_day` → `experiment_panel` (one row per test start × eligible customer, with pre-period and in-test metrics), plus `cohort_retention` and `repeat_funnel`; 17 data tests. The same models run on BigQuery with a profile change.
- **Time split:** weekly starts June–December 2010 chose every design option ([`design.py`](design.py)); the 45 starts of 2011 were read once, by [`evaluate.py`](evaluate.py).
- **A/A:** 400 random 50/50 splits per start; z-tests on 28 daily cumulative paths for the peeking rules.
- **Injected lifts:** treated customers' revenue multiplied by 1.05–1.50; for purchase rate, non-buyers in the treated half turned into buyers until the rate rose by the stated share.
- **CUPED** with θ fitted on pooled data; **capping** at the test's own pooled 1st/99th percentiles (covariate capped the same way); **O'Brien–Fleming** boundaries 4.048 / 2.862 / 2.337 / 2.024 for four equally spaced looks, simulated and checked against the published values in `test_abtest.py`.

## Context: who these customers are

Of 4,305 customers whose first order fell between January 2010 and September 2011, 40.9% ordered again within 90 days and 16.2% a third time; in the median monthly cohort 20% order again the next month. The December 2009 cohort is left-censored (it holds everyone who bought before the data starts) and is shown separately on the dashboard.

## Run

```
pip install -r requirements.txt
./veri_indir.command                       # or download the zip from UCI into data/raw/ and unzip it
python prepare.py                          # workbook -> data/online_retail_ii.parquet (SHA-256 + row count checked)
dbt build --profiles-dir .                 # 5 models, 17 tests (one warns on purpose: lines without a customer ID)
python audit.py && python design.py && python evaluate.py && python context.py
pytest -q
```

`results.json` holds every number on this page and on the dashboard.

## Licence

Code: MIT. Data: CC BY 4.0, Chen (2012), UCI Machine Learning Repository.
