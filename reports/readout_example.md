# Example readouts (frozen 2011 data)

Both readouts use real customers of one 2011 start. **The first is an A/A split (no change at all). In the second, revenue of the treated half was multiplied by 1.30 on purpose to show what a real 30% lift looks like.** No real experiment exists in this data.

### A/A split — nothing changed

Start 2011-06-06, 2,670 eligible customers: 1,334 treatment / 1,336 control (sample-ratio check p = 0.97).

| Look (day) | z (capped revenue, CUPED) | O'Brien–Fleming boundary | Stop? |
|---|---|---|---|
| 7 | +1.09 | ±4.05 | no |
| 14 | +1.55 | ±2.86 | no |
| 21 | +2.02 | ±2.34 | no |
| 28 | +1.66 | ±2.02 | no |

- **Decision:** Ran to day 28 without crossing a boundary: no detectable effect.
- **Revenue per customer to day 28 (uncapped, CUPED):** +25.4% (95% CI -28.7% to +79.4%); control mean £111
- **Purchase rate (secondary):** 28.0% vs 24.4% (difference +3.6%, 95% CI ±3.3%) — nominally significant although nothing changed: only the pre-registered decision metric decides
- **Guardrail, cancelled revenue per customer:** £5.22 vs £2.79 (z = +1.56)

### Injected +30% revenue lift (labelled simulation)

Start 2011-06-06, 2,670 eligible customers: 1,362 treatment / 1,308 control (sample-ratio check p = 0.30).

| Look (day) | z (capped revenue, CUPED) | O'Brien–Fleming boundary | Stop? |
|---|---|---|---|
| 7 | +2.40 | ±4.05 | no |
| 14 | +4.14 | ±2.86 | **yes** |

- **Decision:** Stopped at day 14: significant.
- **Revenue per customer to day 14 (uncapped, CUPED):** +77.2% (95% CI -6.0% to +160.4%); control mean £89
- **Purchase rate (secondary):** 18.3% vs 15.7% (difference +2.6%, 95% CI ±2.8%)
- **Guardrail, cancelled revenue per customer:** £1.98 vs £2.52 (z = -0.44)

