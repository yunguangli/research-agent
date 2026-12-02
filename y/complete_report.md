> REPORT VALIDATION QUALIFICATIONS
> - unresolved placeholder 'not stated' at line 47: "Fair value**: 9,602–16,461 (base not stated) **Time horizon**: 3-6 months (to end-May 2027) --- **';"
> - auto-repaired: duplicated base label (1); duplicated base label (1)

# Trading Analysis Report: 5274.TW

- Analysis date: 2026-11-30
- Rating: Hold (PUBLISHED WITH QUALIFICATION)
- At a glance: price 9,600; fair value 9,602–16,461; horizon 3-6 months; status OK_WITH_QUALIFICATION
- Generated: 2026-11-30 03:38:14 UTC
- TradingAgents 0.7.0: openrouter, deep deepseek/deepseek-v4.1-flash-1017, quick deepseek/deepseek-v4.1-flash-1017
- Analysts: market, fundamentals; research debate rounds: 3 of 3; risk debate rounds: 3 of 3
- Decision horizon: 3-6 months; memory-log settlement window 5 trading days
- Configured vendors: core_stock_apis bloomberg,yfinance, technical_indicators bloomberg,yfinance, fundamental_data bloomberg,sec_edgar,yfinance, news_data yfinance, macro_data fred, prediction_markets polymarket
- Data used: fundamental_data bloomberg (get_fundamentals); fundamental_data bloomberg (get_income_statement); core_stock_apis bloomberg (get_stock_data)
- Missing inputs: news and sentiment unavailable; no positive, negative, or neutral adjustment was made. Vendor diagnostics are in the appendix.
- Research model: built from 5274.TW.json (file dated 2026-11-30T11:12:10; model as-of 2026-11-30; newest source 2026-11-30; dependency compatibility not_applicable — built for this run)
- Corpus integrity: COMPLETE
- MODEL_IDENTITY_STATUS: VERIFIED
- OVERALL_MODEL_STATUS: PASS_WITH_QUALIFICATION - model-node sensitivity is UNVERIFIED; model-node mapping is PARTIAL (3 failed); driver metadata has 15 gap(s); verification passed with a qualification
- VERIFIED_LABEL_ALLOWED: FALSE (governs the overall decision label only; each component line keeps its own stated status)
- Price: 9,600 (VERIFIED_CLOSE, as of 2026-11-27, LAST_CLOSE, COMPLETE_OFFICIAL_CLOSE, last completed close)
- OPERATING_MODEL_ARITHMETIC: VERIFIED
- OPERATING_MODEL_CONFIDENCE: VERIFIED
- EPS model: VERIFIED
- MODEL_NODE_SENSITIVITY_STATUS: UNVERIFIED
- MODEL_NODE_MAPPING: PARTIAL
- FAILED_DRIVER_MAPPINGS: 3
- DRIVER_METADATA: MATERIAL_GAPS (15 material gap(s))
- Valuation: CALCULATION_STATUS=VERIFIED; ASSUMPTION_STATUS=ANALYST_ASSUMPTION
- Valuation note: Mechanically verified; valuation multiple is an analyst assumption.
- FORECAST_BUILD_TYPE: NOT_APPLICABLE
- BOTTOM_UP_CLAIM_ALLOWED: TRUE
- Valuation methods: pe VERIFIED, ev_ebitda UNAVAILABLE
- EV/EBITDA inputs: gross_debt EXTRACTED, cash EXTRACTED, depreciation EXTRACTED, ev_multiple ABSENT_IN_CORPUS
- EV/EBITDA enterprise-value method: UNAVAILABLE
- Controlling valuation use: pe only (EV/EBITDA is a cross-check)
- Sensitivity propagation — Reason: 7 published row(s) failed downstream propagation (non-controlling rows; controlling candidates verified)
- Controlling sensitivities: VERIFIED, 3 of 3 controlling candidates verified
- Sensitivity count reconciliation: 7 published row(s) failed, of which 0 were controlling candidates
- Decision-use exclusion: failed rows excluded from decision evidence
- Decision status: PUBLISHED_WITH_QUALIFICATION
- PUBLICATION_STATUS: QUALIFIED
- DECISION_USABILITY: QUALIFIED
- VALIDATION_STATUS: PASS_WITH_QUALIFICATION
- REPORT_STATUS: COMPLETE
- KRONOS_STATUS=AVAILABLE — NeoQuasar/Kronos-base, 10-day, 20 paths; turn candidates: 5d peak 70%, 5d trough 80%, 10d peak 60%, 10d trough 45%
- PUBLISHED_DECISION: Hold
- PRODUCTION_READY: FALSE
- PRODUCTION_REASONS: model status is PASS_WITH_QUALIFICATION; model-node sensitivity is UNVERIFIED; model-node mapping is PARTIAL (3 failed); driver metadata has 15 gap(s); verification passed with a qualification; the recorded model status is PASS_WITH_QUALIFICATION, not VERIFIED
- PUBLICATION_QUALIFICATIONS: model-node sensitivity is UNVERIFIED; model-node mapping is PARTIAL (3 failed); driver metadata has 15 gap(s); verification passed with a qualification; presentation: unresolved placeholder 'not stated' at line 237: 'Fair value**: 9,602–16,461 (base not stated) **Time horizon**: 3-6 months (to end-May 2027) --- **'; presentation auto-repair: duplicated base label (1)
- DECISION_SAFETY_CHECK: PASS (safe fallback available; not a decision pass)
- DECISION_PROCESS_CHECK: PASS
- DECISION_INTEGRITY_CHECK: PASS
- EV_CALCULATION_STATUS: UNAVAILABLE
- EV_METHOD_STATUS: UNAVAILABLE
- MULTIPLE_ASSUMPTION_STATUS: UNRESOLVED
- EQUITY_BRIDGE_STATUS: UNAVAILABLE
- PER_SHARE_BASIS_STATUS: UNAVAILABLE
- PER_SHARE_COMPARISON_STATUS: UNAVAILABLE
- DECISION_USE: CROSS_CHECK_ONLY
- CONTROLLING_METHOD: pe
- EV_DECISION_USE: CROSS_CHECK_ONLY
- Decision basis: fundamental
- Active model version: v1
- Repairs applied: none
- Unresolved challenges: 0 blocking, 24 material
- Deterministic model issues: 4 material capacity_utilisation, 15 material driver_metadata, 2 material driver_overlap, 1 material residual_plug, 1 material seasonality, 7 scenario_only source_variance
- Share bases: market cap period_end_net; forecast EPS diluted_average; dilution sensitivity full_conversion; equity value period_end_net
- Controlling fair value: 9,602–16,461
- Benchmark: company-issued guidance for the guided period; the model's forecast is an agent forecast (AGENT_FORECAST), not company guidance. External consensus is an external estimate (EXTERNAL_ESTIMATE), not company guidance. The Q3/Q4 allocation is internally modelled (AGENT_FORECAST), not company guidance.
- Decision integrity: validated
- Verification: SOURCE_CHECK PASS; MODEL_CHECK PASS_WITH_QUALIFICATION; DECISION_CHECK PASS
- Stage status: research_manager completed_appendix_only; trader completed_appendix_only; portfolio_manager completed_main_report
- Controlling decision: Portfolio Manager (Research Manager and Trader are in the appendix)

## Validation

**Validation status**: PASS_WITH_QUALIFICATION.
- Qualification (non-controlling): model-node sensitivity is UNVERIFIED
- Qualification (non-controlling): model-node mapping is PARTIAL (3 failed)
- Qualification (non-controlling): driver metadata has 15 gap(s)
- Qualification (non-controlling): verification passed with a qualification
- Qualification (non-controlling): presentation: unresolved placeholder 'not stated' at line 237: 'Fair value**: 9,602–16,461 (base not stated) **Time horizon**: 3-6 months (to end-May 2027) --- **'
- Qualification (non-controlling): presentation auto-repair: duplicated base label (1)

## Executive Summary

**Structured actions**: Rating: Hold; Decision horizon: 3-6 months. Controlling fair value 9,602–16,461 (band midpoint 38x 13,032) vs price 9,600.

Hold 5274.TW with a Neutral absolute view: 28.0x FY2027E EPS of 342.9 is at the cycle-trough multiple, but the forecast is within 1.1% of consensus and the entire upside is multiple expansion, so there is no earnings edge to buy before the 4Q26 ramp prints. Existing holders should hold and not add; new money should wait for the November/December monthly revenue that tests the guided NT$6.6-6.8bn quarter, after which a first partial position is justified on the fundamental print plus a completed close above the 10-EMA of 9,654.84. Sizing is capped by ATR at 10.7% of price and limit-down gap risk, not by conviction; a close below 8,730 or a monthly print at/below NT$2.0bn forces review. Modelled band 9,602–16,461; band floor +0.0%, band high +71.5% vs 9,600.

## Fundamental Summary

### Key drivers | 5274.TW sells the out-of-band management silicon inside servers and, increasingly, the surrounding rack: a baseboard management controller (BMC) per server or tray, satellite management controllers (SMC/BIC) per accelerator or compute card, PRoT security chips, and I/O expanders. It is the number-one BMC supplier, fabless-lite with 120 employees, and management positions the franchise vertically across component-, server- and rack-level management [PRES p.5, p.21–30; BRK-NOV]. Revenue is therefore a function of server unit volumes, silicon content per server/rack, ASP (product generation), and the price/cost spread. | Driver | Latest evidence | Forecast impact | Source class |  | |---|---|---|---|---|---| |  | --- | --- | --- | --- |  | |  | Server unit demand | 2027F worldwide servers +18% (general +12%, AI +53%); AI penetration 16%→21% [DEMAND §1] | Underpins +2.7bn BMC core volume in FY2027 bridge | EXTERNAL_ESTIMATE |  | |  | AST2700 ramp (volume × ASP) | 1.5mn units 2026 → 10mn+ 2027; ~50% ASP uplift; 18%/43% of regular BMC in 2027/28; adopted on Trainium 3, TPU v8, AMD Helios, Rubin Ultra | +6.5bn FY2027 revenue; largest single sensitivity (−NT$684/share if 2027 units fall to ~8mn) | COMPANY_GUIDANCE (units) / ANALYST_ASSUMPTION (ASP) |  | |  | Price increase (Dec 2026) | ~20% across all BMC lines per JPM/UBS/CLSA/HSBC; ~10% effective 1 Dec 2026 per Citi — **sources conflict** | +2.0bn FY2027 carryover; a 10% hike instead of 20% cuts FY2027 revenue by ~0.8bn and fair value by ~NT$365/share | Analyst assumption on a conflicted fact |  | |  | Supply / capacity | BT substrate bottleneck easing via E-glass qualification (2H26), a second OSAT, and 2-year LTAs with two OSATs; market under-supplied until 2Q27 | Gates the 4Q26 step; no capacity row in the model is established | COMPANY_GUIDANCE |  | |  | Mix: peripheral controllers | Networking switches, power shelves, CDUs now >15% of shipments (JPM), 15–20% of demand vs 10% prior assumption (Citi) | Supportive of ASP/mix; part of the residual new-product line | EXTERNAL_ESTIMATE |  | |  | Mini BMC (AST1040/1080/1840) | Shipments broadly flat YoY in 2026, concentrated at Meta; 4.5/4.6/4.8mn units 2026/27/28 | AST1840 mass production 2H27 — mostly FY2028 | EXTERNAL_ESTIMATE |  | |  | Competition | Marvell XPU-class rack/cluster silicon; brokers uniformly read it as complementary, with 2–3 year qualification cycles; Nuvoton remains the incumbent challenger | Not in the FY2026–28 numbers; a de-rating risk rather than an earnings risk inside 6 months | EXTERNAL_ESTIMATE |  | |  | End-market concentration | No customer disclosed. Indirect: Meta drives mini BMC; hyperscalers drive BMC | Unquantifiable from the corpus | DERIVED / gap |  | **Disclosure gaps.** The company does not disclose revenue by product line, customer, geography, unit shipments, ASP, backlog or book-to-bill; the presentation names two product groups (Cloud & Enterprise; Smart AV) without any financial split, and the verified model confirms no segment revenue or operating profit exists [PRES p.5; model warning]. Unit and ASP assumptions therefore come from broker notes rather than company data, and the "new products" line in the bridge is a residual, not an independently supported driver. ## 4. Forecast and bridges | NT$ bn (EPS in NT$) | FY2025A | FY2026E | FY2027E | FY2028E | |---|---:|---:|---:|---:| | Revenue | 9.1 | 18.8 (18.2–19.0) | 31.0 (28.5–32.5) | 41.2 (37.0–44.0) | | Gross margin | 68.0% | ~69.4% | ~69.0% | ~68.9% | | Operating profit | 4.7 | 9.9 | 17.4 | 23.5 | | Operating margin | 51.3% | 52.7% | 56.0% | 57.1% | | Net income | 3.9 | 8.3 | 14.3 | 19.1 | | Diluted EPS | 94.5 adj. (103.92 reported) | 202.8 | 342.9 | 459.3 | | Free cash flow | n/a | 7.5 | 13.5 | 18.1 | | Annual figures are the verified model; gross margin is my own estimate anchored on 9M26 actual 70.2%, 4Q26 guidance of 67–68% and consensus 69.7%/69.1%/68.9% [FILING-Q3 p.2; BRK-OCT; CONS]. FY2025 reported EPS of NT$103.92 is pre-share-issue; the model's NT$94.5 is the Bloomberg-adjusted, post-issue comparable [PRES p.7; CONS]. FCF is my calculation (section 5). The ranges are my own, derived from the ranked sensitivity table. **Model versus guidance.** The FY2026 revenue difference (+1.6%) exists only because the model uses HSBC's NT$7.0bn 4Q26 estimate instead of management's NT$6.7bn guidance midpoint [BRK-OCT; model warning]. **Model versus consensus.** FY2027 revenue is +1.1% above consensus on a slightly more aggressive AST2700/price build; FY2028 net profit is 1.9% below consensus purely on tax: consensus implies an 18% effective rate while the model's bridge implies ~20.4%, in line with the 20.42% reported in Q3 [CONS; FILING-Q3 p.2]. | Driver | Assumption | Range | Source class | Evidence | Affected line |  | |---|---|---|---|---|---|---|---| |  | --- | --- | --- | --- | --- | --- |  | |  | Q4 FY2026 revenue | NT$7.0bn | 6.5–7.0 | ANALYST_ASSUMPTION | Guidance 6.6–6.8bn; Oct actual 2.03bn | FY2026 revenue, all downstream |  | |  | FY2027 AST2700 | 10mn+ units, ~50% ASP uplift | 8–11mn | COMPANY_GUIDANCE / ANALYST | JPM, Citi, BofA all carry 10mn+ | +6.5bn revenue |  | |  | December price hike | ~20% across BMC lines | 10–20% | ANALYST (conflicted) | JPM/UBS/CLSA/HSBC vs Citi ~10% | +2.0bn revenue |  | |  | Gross margin | 69.0% flat | 67.5–70.0% | ANALYST | 9M26 70.2%; 4Q guide 67–68%; consensus 69.1% | GP on incremental revenue |  | |  | Opex growth | +31% (to NT$4.1bn) | +25–40% | ANALYST | 9M26 opex ratio 17.4%; CSU/bonus surprises | −0.971bn |  | |  | Effective tax rate | ~20.4% | 19–21% | ANALYST | 3Q26 20.42%; 9M26 19.7% | Net income |  | |  | Share count | 41.583m | 41.583m | COMPANY_ACTUAL | Post share issue [FILING-Q3 p.4] | EPS |  | **Revenue bridge, FY2026E → FY2027E** (base 18.8) | Line | NT$ bn | Note | |---|---:|---| | FY2026E base | 18.8 | Model forecast | | AST2700 ramp and ~50% ASP uplift | +6.5 | 10mn+ vs 1.5mn units; ~50% ASP premium | | Dec-2026 price increase carryover | +2.0 | ~20% applied to roughly half of FY2027 volume | | BMC core volume (AI + general servers) | +2.7 | AI servers 3,302k→5,043k; general 17,025k→19,040k [DEMAND §1] | | New products: PFR, I/O expander, mini BMC | +1.0 | **Residual plug — not independently supported** | | FY2027E | 31.0 | Sums: 18.8 + 12.2 | **Operating-profit bridge, FY2026E → FY2027E** | Line | NT$ bn | |---|---:| | FY2026E operating profit | 9.9 | | Gross profit on +12.2bn revenue at 69.0% | +8.4 | | Operating expense growth and CSU/R&D | −1.0 | | FY2027E operating profit | 17.4 | The implied incremental operating margin is 61.0% (model-derived metric). That is high and should be challenged: it requires opex to fall from 16.3% of revenue to 13.3% while revenue grows 65%. Historically the opex ratio has risen (16.4% in Q3 FY2025 to 17.4% in 9M26). The model's opex line already assumes +31% absolute growth, which is generous on headcount of 120 but tight given two consecutive CSU/bonus overruns; I would not underwrite a higher margin than 56%. **Net-income and EPS bridge, FY2026E → FY2027E** | Line | Value | |---|---:| | Operating profit increase | +7.4 | | Tax and non-operating items (incl. rising absolute tax at ~20.4%) | −1.5 | | Net income | 14.3 | | Diluted shares | 41.583m | | Diluted EPS | 342.9 | **FY2027E → FY2028E revenue bridge** (base 31.0): AST2700 penetration to 43% +5.5, new products AST2705/AST2800 sampling/AST1840 +2.7, AI-server and ASIC demand +2.0 = 41.2. Operating profit 23.5 via +7.0 gross profit and −0.9 opex; net income 19.1. ## 5. Cash flow and inventory | Item (NT$ m) | 9M FY2026 | FY2026E | FY2027E | Formula / source | |---|---:|---:|---:|---| | Operating cash flow | 5,447 | 7,980 | 14,200 | FILING-Q3 p.5; E = NI + D&A − WC | | Capex (PP&E + intangibles) | 354.7 | 500 | 700 | 339.1 + 15.6 [FILING-Q3 p.6] | | Free cash flow | 5,093 | 7,480 | 13,500 | OCF − capex | | FCF conversion | 96.8% | 90% | 95% | FCF ÷ net income | | Inventory | 784.6 | n/a | n/a | FILING-Q3 p.1 (vs 279.7 at 31-Dec-25) | | Inventory days | 41.3 | ~45 | ~45 | avg inventory 532.1 ÷ COGS 3,514.6 × 273 | | DSO | 52.7 | ~55 | ~55 | avg AR 2,279.7 ÷ revenue 11,804.4 × 273 | | DPO | 75.2 | ~78 | ~78 | avg AP 968.5 ÷ COGS 3,514.6 × 273 | | Cash conversion cycle | 18.8 days | ~22 | ~22 | DSO + inventory days − DPO | | Gross debt | 400.0 | n/a | n/a | Short-term borrowings [FILING-Q3 p.1] | | Lease liabilities | 317.8 | n/a | n/a | 41.7 current + 276.1 non-current | | Cash and equivalents | 4,624.0 | n/a | n/a | FILING-Q3 p.1 | | **Net cash** | **3,906.2** | n/a | n/a | debt + leases − cash | | Financial investments (not treated as cash) | 4,900.7 | n/a | n/a | 3,495.6 amortised cost + 876.2 FVTPL + 529.0 FVOCI | All ratios use average balances over the nine-month period (273 days) and are my calculations from [FILING-Q3 p.1, p.5–6]. On period-end rather than average balances, inventory days would be 60.9 and DSO 68.3 — reported here as a conservative cross-check. **Quality assessment.** FCF conversion of 97% is genuinely high, capex is 3% of revenue, and the company is debt-free apart from a NT$400m working-capital draw. The working-capital movement is a **benign pre-build, not a warning**: receivables rose NT$1,347m and inventory NT$505m over nine months, but payables rose NT$705m and employee-compensation accruals NT$365m, leaving net working capital a modest NT$292m drag for +77.7% revenue growth [FILING-Q3 p.5]. Inventory at 41 days of COGS is low in absolute terms for a company building toward a 40% QoQ revenue step. The genuine watch item is that Q4 will consume cash: revenue rising from NT$4.8bn to ~NT$6.8bn mechanically builds receivables of order NT$1.2–1.4bn, which is why I model FY2026 FCF conversion at 90% rather than the 9M26 97%. A rise in inventory days above ~60 with flat monthly revenue would be the first hard evidence of the ODM component build brokers warn about [BRK-NOV]. Dividends consumed NT$3,024m in 9M26 (NT$80/share on the old 37.8m shares, a 77% payout) plus a 10% stock dividend from capital surplus [FILING-Q3 p.4; PRES p.7, p.19].

_Section shortened for length. Further detail is in `appendix.md`._

## Forecast and Valuation

**Valuation status**: Mechanically verified; valuation multiple is an analyst assumption.

### Forecast
Annual figures:
- FY2025 (actual): revenue 9.1, operating profit 4.7, margin 51.3%, net profit 3.9, EPS period_end_net 94.5, EPS diluted_average 94.5, EPS full_conversion 94.5
- FY2026 (forecast): revenue 18.8, operating profit 9.9, margin 52.7%, net profit 8.3, EPS period_end_net 199.1, EPS diluted_average 202.8, EPS full_conversion 199.1
- FY2027 (forecast): revenue 31.0, operating profit 17.4, margin 56.0%, net profit 14.3, EPS period_end_net 342.9, EPS diluted_average 342.9, EPS full_conversion 342.9
- FY2028 (forecast): revenue 41.2, operating profit 23.5, margin 57.1%, net profit 19.1, EPS period_end_net 459.3, EPS diluted_average 459.3, EPS full_conversion 459.3

### Capacity schedule
Capacity schedule: NOT ESTABLISHED. A bridge line names a capacity source, but no capacity row states its basis; do not quote an average.

### Guidance versus model
Management guidance versus the model (guidance is management's number, kept for reference — the model forecasts independently):
| Period | Metric | Guidance | Model | Variance |
|---|---|---|---|---|
| FY2026 | Revenue | 18.5 | 18.8 | +1.6% |
| FY2026 | Operating profit | 9.7 | 9.9 | +2.6% |
| FY2026 | Net profit | 8.1 | 8.3 | +2.9% |

### Consensus versus model
External consensus (Bloomberg consensus file (ASPEED Bloomberg consensus file)), model versus consensus:
| Period | Metric | Consensus | Model | Variance |
|---|---|---|---|---|
| FY2026 | Revenue | 18.3 | 18.8 | +2.6% |
| FY2026 | Operating profit | 9.9 | 9.9 | +0.0% |
| FY2026 | Net profit | 8.3 | 8.3 | +0.0% |
| FY2027 | Revenue | 30.7 | 31.0 | +1.1% |
| FY2027 | Operating profit | 17.2 | 17.4 | +1.1% |
| FY2027 | Net profit | 14.2 | 14.3 | +0.5% |
| FY2028 | Revenue | 41.2 | 41.2 | -0.0% |
| FY2028 | Operating profit | 23.5 | 23.5 | +0.0% |
| FY2028 | Net profit | 19.5 | 19.1 | -1.9% |
Note: the external consensus has no FY2025 row, so that year was not checked against it. Where the model has a reported figure for the year (a filing, or the vendor's annual statement) that figure is used; a derived one is not independently verified.

### Valuation
Valuation: price 9,600 TWD (VERIFIED_CLOSE, as of 2026-11-27), FY2027 EPS 342.9 on diluted_average, P/E 28.0x, fair value 9,602-16,461 TWD.
CALCULATION_STATUS = VERIFIED; ASSUMPTION_STATUS = ANALYST_ASSUMPTION. Mechanically verified; valuation multiple is an analyst assumption.
Earnings: Derived from sourced inputs. Multiple: Analyst-assumed valuation multiple.
Scenarios: Bear 7,532 (-22%); Bull 19,392 (+102%)
Scenario multiples are analyst assumptions unless the scenario names an external source; no scenario is a verified valuation input.
Scenario multiple basis: Bear: Analyst-assumed valuation multiple; Base: Analyst-assumed valuation multiple; Bull: Analyst-assumed valuation multiple.
EV/EBITDA unavailable. ev_multiple: data unavailable - the model selected no EV/EBITDA multiple.

## Debate Summary

### Strongest bull case
The strongest bull case is a valuation-plus-catalyst trade, not an earnings-edge trade: the controlling close is NT$9,600, which is 28.0x FY2027E diluted EPS of NT$342.9 on the verified model , roughly the historical cycle-trough reference cited by JPM . The operating driver is the 4Q26 ramp: management’s unchanged 4Q26 revenue guidance of NT$6.6–6.8bn and gross margin of 67–68%  requires November and December to average about NT$2.34bn after October’s NT$2.03bn , so a November/December confirmation would remove the delivery risk that has driven the 50% three-month drawdown . The difference from market expectations is that the stock’s 50% three-month drawdown and 36.7% discount to the 50-SMA are consistent with investors pricing a 4Q26 miss , while management has kept 4Q26 revenue guidance at NT$6.6–6.8bn and gross margin at 67–68% . If that confirmation occurs, the model’s base scenario of 36x FY2027E EPS 342.9 produces NT$12,345, +29% from the controlling NT$9,600 . The causal chain is: unchanged guidance plus visible monthly revenue -> 4Q26 delivery risk falls -> the market can re-rate from 28.0x toward 36x -> base fair value NT$12,345 and +29% share-price potential over the decision horizon . No usable incremental news or sentiment evidence.

### Strongest bear case
The strongest bear case is that the 4Q26 step is still a forecast, not an observed run-rate: October revenue of NT$2.03bn is only about 30% of the NT$6.7bn 4Q26 guidance midpoint , leaving November and December to average about NT$2.34bn . A miss would hit the FY2027 EPS base of NT$342.9 that the 28.0x multiple is applied to . The difference from market expectations is that consensus still carries FY2027 revenue of NT$30.662bn and the model carries NT$31.0bn , so a 4Q26 miss would cut the EPS base rather than merely validate an already-cut forecast . The technical tape confirms that the market has not repaired: the controlling close of NT$9,600 is below the 50-SMA of NT$15,165.80 and the 200-SMA of NT$14,143.74 , the five-session rebound of +22.1% has come on lower volume than the decline’s heaviest sessions , and ATR at 10.7% of price makes the path gap-prone . The causal chain is: a November/December shortfall -> 4Q26 revenue and gross margin miss -> FY2027 estimates and the 28.0x multiple de-rate -> the model’s bear scenario of NT$7,532, -22% from NT$9,600, becomes the relevant reference . The model’s own bear uses 26x and lower EPS, so the downside is not just a small multiple wobble .

### PM resolution
Rating Hold; existing holders Hold; new investors Wait.

_Section shortened for length. Further detail is in `appendix.md`._

## Technical Summary

**Trend**
- The 1m/3m/6m rows are one trend at three horizons and should not be counted as independent.

**Momentum**
- **Relative momentum (TWSE Index, completed session 2026-11-27 — same session as the controlling close; beta 1.43, 252 common returns, R² 0.43):**

**Volatility**
- This is a high-volatility, deeply damaged chart with an early and unconfirmed bid.

**Relative momentum**

| Window | Stock | Benchmark | Raw excess | Beta | Beta-adjusted excess |
|---|---:|---:|---:|---:|---:|
| 5 sessions | +22.14% | +9.09% | +13.05pp | 1.43 | +9.10pp |
| 1 month | -40.06% | -14.73% | -25.33pp | 1.43 | -18.93pp |
| 3 months | -37.28% | -14.50% | -22.77pp | 1.43 | -16.47pp |
| 6 months | -42.07% | -11.18% | -30.89pp | 1.43 | -26.03pp |

Benchmark: TWSE Index. Price returns, split-adjusted; no dividends or FX conversion.

**Primary support and resistance**
- 7,295–7,860: Major support
- 8,730–9,140: Retest support
- 9,600–9,655: Pivot

**Confirmation and deterioration**
- **Invalidation:** a close below 8,730 would say the 22% bounce failed and refocus 7,295–7,860.

### Kronos price-path forecast
Advisory timing only. Last close 9,600.00 on 2026-11-30; median forecast 9,966.13 at 2026-12-11 (+3.8%); sampled band 7,492.78–11,552.64. This is a model forecast, not a valuation, fair value or price target.

**Candidate turning points** (share of sampled paths; advisory, not calibrated probabilities):

| Horizon | Direction | Window | Probability | Median turn | Sampled band |
|---|---|---|---|---|---|
| 5d | peak | days 4-6 | 70% | 10,286.50 | 8,457.35–12,178.53 |
| 5d | trough | days 4-6 | 80% | 8,870.58 | 7,495.56–11,022.22 |
| 10d | peak | days 8-10 | 60% | 10,423.69 | 9,365.28–14,359.58 |
| 10d | trough | days 8-10 | 45% | 9,037.30 | 7,584.99–9,927.53 |

## Catalysts and Risks

**What would revise the forecast**:
- November 2026 monthly revenue comes in at or below NT$2.0bn, forcing a cut to the 4Q26 revenue forecast and to the FY2027 base.
  - October 2026 revenue was NT$2.03bn, only about 30% of the NT$6.7bn 4Q26 guidance midpoint, so November and December must average ~NT$2.34bn. (ASPEED Technology Inc Company Presentation 20261113, Brokers view Oct 30 2026 )
- The December 2026 BMC price increase is confirmed at ~10% rather than ~20%, cutting FY2027 revenue by roughly NT$0.8bn and fair value by ~NT$365/share.
  - JPM, UBS, CLSA and HSBC describe a ~20% price increase across BMC lines while Citi reports ~10% effective 1 December 2026. (Brokers View Nov 27 2026, Brokers view Oct 30 2026 )
- Company or broker evidence places 2027 AST2700 units near 8mn instead of the 10mn+ carried in the model, cutting operating profit by ~NT$0.92bn and EPS by ~NT$18.00.
  - The FY2026-FY2027 revenue bridge carries +NT$6.5bn from the AST2700 ramp and ~50% ASP uplift on a 10mn+ unit path, while JPM's own model carries 8.3mn units. (Brokers View Nov 27 2026)

**What would trigger a rating review**:
- 4Q26 gross margin prints below 66% against the guided 67-68%, requiring a review of both the rating and the ~69% FY2027 gross-margin assumption.
  - Management reiterated 4Q26 gross margin guidance of 67-68%, unchanged since before the Q3 print. (Brokers View Nov 27 2026, Brokers view Oct 30 2026 )
  - Q3 FY2026 gross margin was 69.48% versus guidance of 67-68%. (ASPEED Technology Inc Quarterly Consolidated 20261111)
- A completed daily close below 8,730 ends the stabilization stance and refocuses the 7,295-7,860 low, requiring review of the Hold.
  - The 11/19 close and the 11/23-11/25 closes formed a retest shelf at 8,730-9,140 above the 7,295 intraday low and 7,860 close of 11/20. (1-month excess return vs benchmark (negative))
- A completed daily close holding above the 10-EMA of 9,654.84 with the 8,730-9,140 shelf intact would justify a first partial position and a review toward a less defensive stance.
  - The 2026-11-27 close of 9,600 sat just below the 10-EMA of 9,654.84 after a +22.1% five-session rebound on volume below the decline's heaviest sessions. (kronos forecast close)

**Downgrade applicability**: APPLICABLE

_Section shortened for length. Further detail is in `appendix.md`._

## Portfolio Manager Decision

**Rating**: Hold

**Actions**
- New investor: Wait
- Existing holder: Hold

**Core rationale**: Three points control the call. First, valuation is the whole case and it is the weakest form of thesis: at the controlling close of 9,600 the stock is 28.0x FY2027E EPS of 342.9 and 20.9x FY2028E EPS of 459.3 against FY2027 revenue growth of +64.9%, operating-profit growth of +75.1%, incremental operating margin of +61.0% and an EBITDA margin of 57.8% — genuinely cheap versus growth, but FY2027 revenue is only +1.1% versus consensus and FY2028 net profit 1.9% below it, so the upside is a re-rating from 28.0x toward the 36x the bull needs, not a differentiated estimate. The Modelled band of 9,602-16,461 is a 28x-48x multiple band: its low end only restates today's multiple and is not a floor, so downside must come from EPS plus multiple together (about 26x on ~NT$290 bear EPS is ~7,540, -21.5%). Second, the catalyst is real, imminent and binary but removes a delivery discount rather than an earnings risk: management has held 4Q26 revenue at NT$6.6-6.8bn and gross margin at 67-68% unchanged, and October's NT$2.03bn is only ~30% of the midpoint, so November and December must average ~NT$2.34bn (+15% MoM each) — yet in Q3 revenue beat the top of guidance by 11.3% while diluted EPS missed consensus by 5-7% because opex ran 208bp high on R&D and cash-settled share units, the second consecutive quarter a revenue beat was absorbed by cost.

**Evidence to upgrade**:
- November 2026 monthly revenue at or above NT$2.2bn, the first half of the ~NT$2.34bn monthly average implied by the guided 4Q26 range of NT$6.6-6.8bn (company guidance).
- December 2026 monthly revenue at or above NT$2.4bn, completing the 4Q26 arithmetic.

**Evidence to downgrade**:
- November or December 2026 monthly revenue at or below NT$2.0bn, versus the ~NT$2.34bn monthly average required by the guided 4Q26 range.
- 4Q26 gross margin below 66% against the guided 67-68%, indicating price/cost erosion rather than supply timing.

_Further detail is in `appendix.md`._

**Fair value**: 9,602–16,461 (base not stated)
**Time horizon**: 3-6 months (to end-May 2027)

---

**Full record.** The complete analyst reports, the full debate transcript, the model diagnostics, the number audit, the retry and vendor diagnostics and the case table are in `appendix.md` beside this report.
