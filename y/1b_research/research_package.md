(research model)
Units: statement figures in TWD_bn; per-share figures in TWD.

Annual figures:
- FY2025 (actual): revenue 9.1, operating profit 4.7, margin 51.3%, net profit 3.9, EPS period_end_net 94.5, EPS diluted_average 94.5, EPS full_conversion 94.5
- FY2026 (forecast): revenue 18.8, operating profit 9.9, margin 52.7%, net profit 8.3, EPS period_end_net 199.1, EPS diluted_average 202.8, EPS full_conversion 199.1
- FY2027 (forecast): revenue 31.0, operating profit 17.4, margin 56.0%, net profit 14.3, EPS period_end_net 342.9, EPS diluted_average 342.9, EPS full_conversion 342.9
- FY2028 (forecast): revenue 41.2, operating profit 23.5, margin 57.1%, net profit 19.1, EPS period_end_net 459.3, EPS diluted_average 459.3, EPS full_conversion 459.3

Benchmark: company-issued guidance for the guided period; the model's forecast is an agent forecast (AGENT_FORECAST), not company guidance. External consensus is an external estimate (EXTERNAL_ESTIMATE), not company guidance. The Q3/Q4 allocation is internally modelled (AGENT_FORECAST), not company guidance.

Derived metrics (computed in code; quote these, do not recompute):
| Period | Revenue growth | Operating-profit growth | Incremental operating margin |
|---|---|---|---|
| FY2026 (vs FY2025) | +107.0% | +112.8% | +54.1% |
| FY2027 (vs FY2026) | +64.9% | +75.1% | +61.0% |
| FY2028 (vs FY2027) | +32.9% | +35.6% | +60.6% |

Computed facts (computed in code; quote these, do not recompute):
| Metric | Value | Basis |
|---|---|---|
| EBITDA | 17.9 TWD_bn | FY2027 operating profit + depreciation |
| EBITDA margin | 57.8% | FY2027 EBITDA / revenue |
| Quarterly revenue | sum 18.5 vs model 18.8 (difference -0.3; quarterly allocation, sums to guidance 18.5) | quarterly allocation, sums to guidance 18.5 |
| Quarterly operating profit | sum 9.7 vs model 9.9 (difference -0.3; quarterly allocation, sums to guidance 9.7) | quarterly allocation, sums to guidance 9.7 |
| Quarterly net profit | sum 8.1 vs model 8.3 (difference -0.2; quarterly allocation, sums to guidance 8.1) | quarterly allocation, sums to guidance 8.1 |

Capacity schedule: NOT ESTABLISHED. A bridge line names a capacity source, but no capacity row states its basis; do not quote an average.

Management guidance versus the model (guidance is management's number, kept for reference — the model forecasts independently):
  Period | Metric | Guidance | Model | Variance
  FY2026 | Revenue | 18.5 | 18.8 | +1.6%
  FY2026 | Operating profit | 9.7 | 9.9 | +2.6%
  FY2026 | Net profit | 8.1 | 8.3 | +2.9%

Management-guidance quarterly allocation (sums to guidance; the annual row above is the model's own forecast):
- Q1 FY2026: revenue 3.1, operating profit 1.7, net profit 1.4
- Q2 FY2026: revenue 3.9, operating profit 2.1, net profit 1.8
- Q3 FY2026: revenue 4.7, operating profit 2.4, net profit 2.0
- Q4 FY2026: revenue 6.8, operating profit 3.5, net profit 2.9

External consensus (Bloomberg consensus file (ASPEED Bloomberg consensus file)), model versus consensus:
  Period | Metric | Consensus | Model | Variance
  FY2026 | Revenue | 18.3 | 18.8 | +2.6%
  FY2026 | Operating profit | 9.9 | 9.9 | +0.0%
  FY2026 | Net profit | 8.3 | 8.3 | +0.0%
  FY2027 | Revenue | 30.7 | 31.0 | +1.1%
  FY2027 | Operating profit | 17.2 | 17.4 | +1.1%
  FY2027 | Net profit | 14.2 | 14.3 | +0.5%
  FY2028 | Revenue | 41.2 | 41.2 | -0.0%
  FY2028 | Operating profit | 23.5 | 23.5 | +0.0%
  FY2028 | Net profit | 19.5 | 19.1 | -1.9%
Note: the external consensus has no FY2025 row, so that year was not checked against it. Where the model has a reported figure for the year (a filing, or the vendor's annual statement) that figure is used; a derived one is not independently verified.

Source variances (record only: the model's figure is the one published):
| Period | Metric | Guidance | Consensus | Model |
|---|---|---|---|---|
| FY2026 | revenue | 18.504 | 18.336 | 18.804 |
| FY2026 | operating profit | 9.664 | 9.915 | 9.916 |
| FY2026 | net profit | 8.05 | 8.281 | 8.281 |
| FY2027 | revenue | — | 30.662 | 31.0 |
| FY2027 | operating profit | — | 17.176 | 17.36 |
| FY2027 | net profit | — | 14.188 | 14.260000000000002 |
| FY2028 | net profit | — | 19.465 | 19.1 |

Revenue bridge FY2026 → FY2027: base 18.804 (base kind: model forecast)
  +6.5 AST2700 ramp and ~50% ASP uplift [derived] (10mn+ AST2700 units in 2027 vs 1.5mn in 2026; ~50% ASP uplift; incremental revenue ~NT$6.5bn)
  +2 December 2026 ~20% price increase carryover [derived] (~20% price increase across BMC lines in Dec 2026; applied to roughly half of FY2027 base volume)
  +2.7 BMC core volume growth from AI and general servers [derived] (2027F AI-server shipments 5,043k vs 3,302k (+53%) and general-server 19,040k vs 17,025k (+12%); BMC content per server and networking/power/cooling adoption)
  +0.996 New products: PFR, I/O expander, mini BMC AST1040/1080/1840 [derived] [RESIDUAL PLUG] (Residual to FY2027 revenue 31.0; new products AST1080/1040/1840, PFR and I/O expander)
  = 31

Operating Profit bridge FY2026 → FY2027: base 9.916 (base kind: model forecast)
  +8.415 Gross profit on incremental revenue at ~69% GM [derived] (12.196 revenue delta x 69.0% gross margin)
  -0.971 Operating expense growth and CSU/R&D costs [derived] (Target OP 17.360 - (base OP 9.916 + incremental gross profit 8.415))
  = 17.36
  A line's percentage above is that line's flow-through; the total incremental operating margin is in the derived metrics table.

Net Profit bridge FY2026 → FY2027: base 8.281 (base kind: model forecast)
  +7.444 Operating profit increase [derived] (FY2027 OP 17.360 - FY2026 OP 9.916)
  -1.465 Tax and non-operating items [derived] (Net delta 5.979 - OP delta 7.444)
  = 14.26

Revenue bridge FY2027 → FY2028: base 31 (base kind: model forecast)
  +5.5 AST2700 penetration rises to 43% [derived] (AST2700 penetration rises from 18% in 2027 to 43% in 2028; ASP uplift and volume)
  +2.7 New products: AST2705, AST2800 sampling, AST1080/1040/1840 [derived] (AST2705 before 2800, AST2800 sampling 2028, AST1080/1040/1840 mass production 2H27)
  +2 AI server and custom-ASIC demand [derived] (AI-server penetration 21% in 2027F and custom ASIC volume +77%; BMC content per accelerator)
  = 41.2

Operating Profit bridge FY2027 → FY2028: base 17.36 (base kind: model forecast)
  +7.038 Gross profit on incremental revenue at ~69% GM [derived] (10.2 revenue delta x 69.0% gross margin)
  -0.858 Operating expense growth [derived] (Target OP 23.540 - (base OP 17.360 + incremental gross profit 7.038))
  = 23.54
  A line's percentage above is that line's flow-through; the total incremental operating margin is in the derived metrics table.

Net Profit bridge FY2027 → FY2028: base 14.26 (base kind: model forecast)
  +6.18 Operating profit increase [derived] (FY2028 OP 23.540 - FY2027 OP 17.360)
  -1.34 Tax and non-operating items [derived] (Net delta 4.840 - OP delta 6.180)
  = 19.1

Valuation: price 9,600 TWD (VERIFIED_CLOSE, as of 2026-11-27), FY2027 EPS 342.9 on diluted_average, P/E 28.0x, fair value 9,602-16,461 TWD.
CALCULATION_STATUS = VERIFIED; ASSUMPTION_STATUS = ANALYST_ASSUMPTION. Mechanically verified; valuation multiple is an analyst assumption.
Earnings: Derived from sourced inputs. Multiple: Analyst-assumed valuation multiple.
Scenarios: Bear 7,532 (-22%); Bull 19,392 (+102%)
Scenario multiples are analyst assumptions unless the scenario names an external source; no scenario is a verified valuation input.
Scenario multiple basis: Bear: Analyst-assumed valuation multiple; Base: Analyst-assumed valuation multiple; Bull: Analyst-assumed valuation multiple.
EV/EBITDA unavailable. ev_multiple: data unavailable - the model selected no EV/EBITDA multiple.

Model warnings:
- FY2026 annual guidance is not a single company-stated annual number: revenue is 9M26 actual NT$11.804bn plus 4Q26 guidance midpoint NT$6.7bn; OP, ordinary profit and net profit are derived from the guided 67-68% GM and 9M opex ratio because management did not guide annual profitability.
- Company-reported 2025 EPS NT$103.92 is pre-share-dividend; Bloomberg adjusted EPS NT$94.473 and this model's FY2026 EPS use the post-dividend share count, while FY2027-FY2028 EPS use 41.583m current net shares.
- H2 FY2026 split is not 50/50: Q3 is reported actual and Q4 is the forecast; quarterly_plan.h2_split shows the resulting proportions.
- FY2027 quarterly pattern is an assumption: Q1 carries the December 2026 price hike and supply catch-up, then revenue moderates; no company quarterly guidance exists for 2027.
- No segment revenue or operating profit is disclosed, so segments are omitted and segment reconciliation is INSUFFICIENT_DATA.
- EV/EBITDA multiple is left null because no document states a peer or historical EV/EBITDA multiple.
- FY2026 forecast differs from derived guidance because we use 4Q26 revenue NT$7.0bn (HSBC estimate) vs the guidance midpoint NT$6.7bn, and a slightly higher OP margin.
- Quarterly plan has no H1 guidance row: H1 rebuilt from reported Q1 FY2026 + Q2 FY2026, so the Q2 line is definitional; H2 = FY2026 guidance - H1 still checks the reported Q3/Q4.
- capacity is a bridge driver but capacity_schedule is missing: the average basis is not established
- FY2026 quarters follow management guidance (18.504 revenue) while the annual row is the model's own forecast (18.804): they are meant to differ.
- FY2026 quarters follow management guidance (9.664 operating_profit) while the annual row is the model's own forecast (9.916): they are meant to differ.
- FY2026 quarters follow management guidance (8.05 net_profit) while the annual row is the model's own forecast (8.281): they are meant to differ.
- The exchange session had not closed when this run priced the valuation; the valuation uses the last completed close of 9,600 TWD (2026-11-27). The intraday print of 10,235 is timing evidence only. session COMPLETE_OFFICIAL_CLOSE


Ranked sensitivities (verified model, largest fair-value impact first):
| ID | Driver | Base | Alternative | Δ revenue | Δ operating profit | Δ net profit | Δ EPS | Δ fair value | Status |
|---|---|---|---|---|---|---|---|---|---|
| revenue_fy2027_ast2700_ramp | AST2700 volume and ASP | +6.50 | +5.00 | -1.50 | -0.92 | -0.75 | -18.00 | -684.10 | VERIFIED |
| net_profit_fy2027_op_to_net | Operating leverage | +7.44 | +6.80 | +0.00 | +0.00 | -0.64 | -15.49 | -588.51 | VERIFIED |
| operating_profit_fy2027_incremental_gross_profit | Incremental gross margin | +8.41 | +7.80 | +0.00 | -0.61 | -0.50 | -12.09 | -459.53 | VERIFIED |
| revenue_fy2027_bmc_core_volume | AI/general server unit growth | +2.70 | +1.80 | -0.90 | -0.55 | -0.45 | -10.80 | -410.46 | VERIFIED |
| revenue_fy2027_bmc_price_hike | BMC price hike | +2.00 | +1.20 | -0.80 | -0.49 | -0.40 | -9.60 | -364.85 | VERIFIED |
| operating_profit_fy2027_opex_growth | Operating expense growth | -0.97 | -1.30 | +0.00 | -0.33 | -0.27 | -6.47 | -245.83 | VERIFIED |
| net_profit_fy2027_tax_nonop | Tax rate and interest income | -1.47 | -1.20 | +0.00 | +0.00 | +0.26 | +6.37 | +242.17 | VERIFIED |
| revenue_fy2027_new_product_content | New product content | +1.00 | +0.50 | -0.50 | -0.30 | -0.25 | -5.95 | -226.21 | VERIFIED |
| net_profit_fy2028_op_to_net_2028 | Operating leverage | +6.18 | +5.60 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| net_profit_fy2028_tax_nonop_2028 | Tax rate and interest income | -1.34 | -1.10 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| operating_profit_fy2028_incremental_gross_profit_2028 | Incremental gross margin | +7.04 | +6.50 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| operating_profit_fy2028_opex_growth_2028 | Operating expense growth | -0.86 | -1.10 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| revenue_fy2028_ai_server_2028 | AI server and ASIC demand | +2.00 | +1.50 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| revenue_fy2028_ast2700_penetration_2028 | AST2700 penetration | +5.50 | +4.50 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
| revenue_fy2028_new_product_2028 | New product portfolio | +2.70 | +1.80 | unavailable | unavailable | unavailable | unavailable | unavailable | UNVERIFIED |
These are the model's own assumptions shocked one at a time. A driver with no explicit assumption in the model has no sensitivity, and is reported as a research gap rather than estimated.

Research gaps (no explicit model assumption): SENSITIVITY_PROPAGATION_FAILED: AST2700 penetration: the shock produced no operating-profit effect, SENSITIVITY_PROPAGATION_FAILED: New product portfolio: the shock produced no operating-profit effect, SENSITIVITY_PROPAGATION_FAILED: AI server and ASIC demand: the shock produced no operating-profit effect.