# P2 — A/B testing on real e-commerce transactions

Started 2026-12-04. Repo: `~/Desktop/Sertan/Sertan_Safak_CV/Projeler/ecommerce-ab-testing/`; a copy of this plan sits in `İş-CV/Projeler/ecommerce-ab-testing/`.

## Why this project (market check, 2026-12-04)

- Turkish data postings, last 30 days (own count, 2026-11-30, `17_ik_gozunden.md` §3): e-commerce/retail 21%, banking/finance 28%. P1 covers banking; nothing in the portfolio covers e-commerce.
- The roles within reach at ~9 months of full-time experience are analyst and product-analyst roles. Trendyol's data-analyst postings (product analytics, marketplace, data science; some marked junior) ask for A/B test design or analysis, success metrics, funnel and segmentation work, Looker/Tableau dashboards and advanced SQL with statistics. Junior gaming analyst roles (Good Job Games) ask for A/B testing methodology and segmentation; Peak's stack lists dbt and Looker.
- The CV has no A/B test, no product-metric work and no dbt. A hiring manager's question is "has this person done our work?", so the project has to look like the job: business question → metric definition → SQL model → experiment design and readout → dashboard → decision.
- Not another analysis of a ready-made A/B result (Cookie Cats, landing-page CSVs): the most common portfolio item, usually synthetic or of unclear licence.

## Question

An online retailer wants to test a change on its existing customers (for example a reactivation email). With the customers it actually has, what is the smallest lift a 4-week test can detect, and how much do CUPED (pre-period spend), capping extreme spenders and a sequential stopping rule change that?

## Data

UCI *Online Retail II* — Chen, D. (2012), https://doi.org/10.24432/C5CG6D · **CC BY 4.0** (checked on the UCI page 2026-12-04). 1,067,371 invoice lines, 2009-12-01 → 2011-12-09, a UK non-store online gift-ware retailer whose customers are largely wholesalers. Downloaded from UCI in Sertan's Chrome; SHA-256 in `decisions.md`.

Known limits, stated up front:
- **There is no experiment in this data.** Every A/B number comes from A/A splits of real customers or from effects injected on purpose and labelled as such. No causal claim about any real change.
- Transactions only, no web sessions: no click funnel. The funnel here is the purchase lifecycle (first → second → third order).
- Lines without a customer ID cannot be randomised by customer; their share is reported and they stay out of the experiment population.

## Design

1. **Data quality first** (dbt tests + `reports/data_quality.md`): cancellations, missing customer IDs, non-product codes (postage, fees, manual adjustments), zero and negative prices, exact duplicate lines, overlap between the two yearly sheets, extreme orders and their reversals.
2. **SQL layer in dbt** (DuckDB locally; the same models can target BigQuery): staging → customer-day → experiment panel (one row per customer × test start, pre-period and in-test metrics).
3. **Metrics:** primary = net product revenue per eligible customer over 28 days (zeros included); secondary = 28-day purchase rate; guardrail = cancellation share. Eligible = at least one purchase in the 182 days before the start.
4. **Time split for design choices:** weekly test starts from June to December 2010 are the development set; every choice (covariate window, cap, look schedule) is made there. Starts in 2011 stay frozen until the end and are used once.
5. **Measurements:** minimum detectable effect at 80% power for 2-, 4- and 8-week tests by start month · CUPED variance reduction (1 − ρ²) and the MDE it buys · capping at high percentiles: variance saved vs bias under injected effects · A/A false-positive rate for one look vs daily peeking vs an O'Brien–Fleming boundary · empirical power with injected 5/10/20% lifts vs the analytic formula.
6. **Readout template:** sample-ratio check, CUPED-adjusted effect with CI, decision rule — applied to one A/A and one labelled injected-effect test.
7. **Dashboard context:** monthly cohort retention, repeat-purchase funnel, seasonality (why a November test is not a February test).

## Deliverables

- Repo `ecommerce-ab-testing` (English README, results table on the first screen, negative results under their own heading) with the dbt project and its tests
- Interactive dashboard embedded in the portfolio (rule 26): a test-planning calculator on the measured variances + a peeking simulation
- `BILMEN_GEREKENLER.md` (Turkish, 5 interview questions) · portfolio card · 2 LinkedIn drafts
- CV line **only after measurement**
- Optional, needs Sertan's Google account: the same dbt models on a BigQuery sandbox and one Looker Studio page

## Tests (pytest, minimal)

A/A on simulated normal data rejects ~5% · CUPED with an independent covariate leaves the variance unchanged · the MDE formula matches a simulation · dbt: keys unique and not null, accepted values.

## Timeline

- W49: setup, data, quality audit, panel, first development numbers
- W50: CUPED, capping, sequential rule on development starts; freeze; final numbers on 2011
- W51: readout, dashboard, README, BILMEN, LinkedIn drafts

Decisions go to `decisions.md`, one line each: date · decision · rejected alternative · why.

## Sources for the market check

- Trendyol, Data Analyst (Product Analytics / Product Data Intelligence): https://jobs.lever.co/trendyol/c4a3b099-79c9-4e53-815b-13897187f3c7 · Marketplace Data Analyst: https://jobs.lever.co/trendyol/e1b30a15-e0e4-41ef-83b1-9d0766f83879 · Data Analyst (Data Science): https://builtin.com/job/data-analyst-data-science-istanbul-ankara-izmir/2989867
- Good Job Games, Data & Monetization Analyst (junior): https://builtin.com/job/data-monetization-analyst/8715634 · Peak, Data Scientist (stack): https://www.techcareer.net/jobs/detail/data-scientist-1
- Own count of 126 postings: `İş-CV/17_ik_gozunden.md` §3

## Run

```
python prepare.py                 # workbook -> data/online_retail_ii.parquet (checks SHA-256 and row count)
dbt build --profiles-dir .        # stg_invoice_lines, customer_day, experiment_panel + 12 tests
python audit.py                   # reports/data_quality.md, audit.json
python design.py                  # development-set design numbers -> results.json (2011 starts refused)
pytest -q
```
