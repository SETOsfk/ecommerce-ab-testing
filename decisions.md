# Decisions

One line each: date · decision · rejected alternative · why.

- 2026-12-04 · Data from UCI #502 (`online+retail+ii.zip`, SHA-256 `572e3627…7bfb`; `online_retail_II.xlsx` `bcbe73b3…e980`), downloaded in Sertan's Chrome · rejected: GitHub or Kaggle copies · the build environment cannot reach UCI, and the file must be the one behind the DOI.
- 2026-12-04 · Online Retail II rather than Google's GA4 sample (`ga4_obfuscated_sample_ecommerce`) · the GA4 sample needs a Google Cloud project, states no licence, and Google describes it as obfuscated with placeholder values and limited internal consistency; Online Retail II is CC BY 4.0 and has two years of repeat customers, which CUPED needs.
- 2026-12-04 · No real experiment is claimed: A/A splits of real customers plus labelled injected effects · rejected: a public "A/B test" CSV (Cookie Cats, landing pages) · unclear licence or synthetic, and the most common portfolio item.
- 2026-12-04 · Eligibility = a purchase in the previous 182 days · rejected: 365 days · the data starts 2009-12-01, so a 365-day look-back would leave no 2010 starts for the development set.
- 2026-12-04 · Development = weekly starts June–December 2010; 2011 starts frozen until every design choice is fixed · rejected: choosing on all starts · same discipline as P1's frozen hold-out.
- 2026-12-04 · Read the workbook with the calamine engine · rejected: openpyxl · same cells, ~11 s instead of minutes; SHA-256 and the 1,067,371-row count are asserted in `prepare.py`.
- 2026-12-04 · The two yearly sheets overlap on 1–9 December 2010: all 22,523 lines of those days appear in both, identical on invoice, stock code, quantity, time and price → counted once · rejected: concatenating the sheets · it double-counts £377,488 of revenue.
- 2026-12-04 · Revenue metrics use product lines only (stock code starts with five digits) · rejected: all lines · postage (DOT, POST, C2), Amazon fees, bank charges, manual adjustments and bad-debt write-offs are not purchases; 6,093 lines.
- 2026-12-04 · Net revenue in the window = purchases minus cancellations dated in it · rejected: gross purchases · the two largest lines in the data (80,995 and 74,215 units) were cancelled 12 and 16 minutes later; gross revenue would count them. Cost: 1.9% of customer-windows are negative (median of development starts).
- 2026-12-04 · 11,812 exact repeats of a line inside the same invoice kept · rejected: dropping them · a second scan of the same item is plausible; sensitivity check in W50.
- 2026-12-04 · CUPED covariate = net revenue in the 182 days before the start · rejected: 28 or 91 days, order count · median ρ² on the 30 development starts 0.556 vs 0.497 (91 d), 0.342 (28 d), 0.250 (orders).

## Frozen design (2026-12-04, before any 2011 start was read)

Chosen on the 30 development starts (June–December 2010); numbers are medians across starts, rates pooled over 12,000 A/A splits.

- 2026-12-04 · CUPED with one covariate (182-day pre-period net revenue) · rejected: regression on four pre-period covariates · R² 0.582 vs ρ² 0.556 shrinks the MDE by only ~3%, not worth a model to explain.
- 2026-12-04 · Decision metric = 28-day net revenue winsorised at the test's own pooled 1st/99th percentiles, CUPED on the covariate winsorised the same way · rejected: no cap (MDE 33.1% with CUPED), 99.9th (26.9%), 95th (19.0%) · at the 99th the MDE is 21.8% and power at an injected 30% lift rises from 53% (CUPED only) to 81%; going to the 95th caps five times as many customers for a further 13% MDE gain. A/A false-positive rate 4.9%.
- 2026-12-04 · The capped metric decides, the uncapped CUPED estimate reports the size · capping hides part of a real lift: it recovers 0.83 of an injected lift, the uncapped CUPED estimate 1.02.
- 2026-12-04 · Weekly looks with O'Brien–Fleming boundaries (|z| > 4.048, 2.862, 2.337, 2.024 at days 7, 14, 21, 28) · rejected: checking p < 0.05 daily (A/A false positives 18.8% raw, 23.3% CUPED) or weekly (9.1% / 11.2% / 12.5% capped) · the boundaries keep A/A at 4.9% with almost no power loss (80% vs 81% at a 30% lift) and stop on average at day 22.7 instead of 28 when the lift is 30%.
- 2026-12-04 · Purchase rate is reported as the secondary metric, CUPED on 182-day order count · ρ² is only 0.098, MDE 18.0% → 17.2%.
- 2026-12-04 · Exact repeats stay in · dropping the 12,133 repeated lines moves the median MDE from 50.6% to 50.8% and ρ² not at all.
- 2026-12-04 · Analytic MDE is not the reported "detectable lift" · injected multiplicative lifts show the formula is optimistic on this data (it promises 80% power at 21.8%, simulation gives ~55% there), because a multiplicative lift also widens the treated group's spread and capping absorbs part of it. The README reports the simulated 80%-power lift.

## After the frozen run

- 2026-12-04 · `evaluate.py` ran on the 2011 starts five times with the same design and seeds; the A/A, power and MDE numbers were identical each time. Changes after the first run touched reporting only: the example readout now reads every metric at the look where the test stopped (it had used day-28 data for a test that stopped at day 14, which understated the overstatement: +40% instead of +77% for a true +30%), and the size reported by significant tests was added.
