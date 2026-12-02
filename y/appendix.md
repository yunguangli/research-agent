# Appendix — 5274.TW

Full analyst reports, debate transcript, model diagnostics, audit findings, retry logs and source conflicts. Not part of the investor-facing report. Document identifiers, model versions and evidence tags in this appendix are internal diagnostic records, not published citations.

## I. Analyst Team Reports

### Market Analyst
#5274.TW — Technical / Timing Overlay (daily chart)

**Horizon:** daily-chart timing overlay for a 3–6 month investment decision. No mandate, position, or fundamental conclusion was supplied, so nothing below sets fair value or a target.

**Data basis / limitation (material):** The controlling close is **9,600.00 on 2026-11-27**, the latest *completed* session in the verified snapshot. The 2026-11-30 bar (O 10,555 / H 10,560 / L 9,920 / C 10,230, volume 245,543 vs 450,142 on 11/27) is an **incomplete session** and is excluded from all indicator readings. The KRONOS block labels 9,600 as "2026-11-30"; that conflicts with the snapshot's dating of the same settle. Level is consistent, date label is not — I use the verified 2026-11-27 dating. Also note three single-price bars (11/06, 11/20, 11/24) at ±10% — consistent with exchange price-limit sessions; limit-down closes mean intraday liquidity in the decline was impaired.

## 1. Technical conclusion
**The primary trend is a severe, still-intact downtrend; the last five sessions are an oversold rebound, not yet a repair.** 5274.TW closed 36.7% below its 50-SMA and 32.1% below its 200-SMA, after falling from a 20,905 peak close (2026-09-22) to 7,860 (2026-11-20) — roughly −62% peak-to-trough on closes — then rebounding +22.1% in five sessions. The tape is in the earliest, unconfirmed stage of stabilization. Principal caveat: volatility is extreme (ATR = 10.7% of price), so single-session moves carry little information.

## 2. Evidence
- **Trend/structure:** close 9,600 vs 10-EMA 9,654.84 (just below, i.e. sitting *at* the first short-term hurdle), 50-SMA 15,165.80, 200-SMA 14,143.74. The 50-SMA still sits ~7.2% above the 200-SMA but is mechanically falling; price is already far below both.
- **Momentum:** MACD −1,839.38 vs signal −1,876.53, histogram +37.15 — an incipient cross from an extremely depressed level, not a trend signal. RSI 35.51 is not oversold; the bounce has already worked off the extreme.
- **Volatility/positioning:** Bollinger mid 11,036.75, upper 15,306.32, lower 6,767.18 → close at ~33% of band width; the 7,295–7,860 low barely grazed the lower band. ATR 1,027.54 is near its three-month low in absolute terms but ~10.7% of price versus ~6% in August–September — elevated *relative to its own price*.
- **Participation:** rebound volume (11/25 738k, 11/26 505k, 11/27 450k) is below the decline's heaviest sessions (11/10 1.08m, 11/09 875k, 11/18 785k). VWMA on 11/27 (10,112) sits **above** the close, i.e. recent volume-weighted cost is overhead. *Hypothesis:* the bounce is short-covering/low-volume; a plausible alternative is genuine accumulation ahead of volume confirmation.
- **Relative momentum (TWSE Index, completed session 2026-11-27 — same session as the controlling close; beta 1.43, 252 common returns, R² 0.43):**

| Window | Stock | Benchmark | Raw excess | Beta | Beta-adjusted excess |
|---|---:|---:|---:|---:|---:|
| 5 sessions | +22.14% | +9.09% | +13.05pp | 1.43 | +9.10pp |
| 1 month | −40.06% | −14.73% | −25.33pp | 1.43 | −18.93pp |
| 3 months | −37.28% | −14.50% | −22.77pp | 1.43 | −16.47pp |
| 6 months | −42.07% | −11.18% | −30.89pp | 1.43 | −26.03pp |

Beta-adjusted excess is a heuristic (stock return − beta × benchmark return), not a regression intercept. The 1m/3m/6m rows are one trend at three horizons and should not be counted as independent. The stock fell while the market fell — most of the damage is stock-specific, not merely market beta (a 1.43-beta stock can rise with negative beta-adjusted excess, which is exactly the 5-day row).

## 3. Decision levels (zones, not guaranteed levels)
| Zone | Type | Evidence | Implication |
|---|---|---|---|
| 7,295–7,860 | Major support | 11/23 intraday low 7,295; 11/20 close 7,860 | Loss = rebound failed, downtrend continuation |
| 8,730–9,140 | Retest support | 11/19 close, 11/23–11/25 closes | Holding builds a higher low |
| 9,600–9,655 | Pivot | 11/27 close; 10-EMA 9,654.84 | Completed close above = first repair step |
| 10,220–10,800 | First supply | Unfilled gap: 11/17 high 10,220 vs 11/16 low 10,800; 11/30 intraday 10,560 | Reclaiming it would be a real change in character |
| 11,700–12,000 | Repair zone | 11/09–11/13 congestion | Requires a fully reversed decline to reach |
| 15,165 / 14,144 | Structural resistance | 50-SMA / 200-SMA | Long-horizon trend repair |

## 4. Conditional outlook
- **Primary trigger:** a *completed* daily close above ~9,655 (10-EMA) that holds, with the 8,730–9,140 area remaining intact on the next pullback. This would establish stabilization/initial repair only — not a trend reversal.
- **Invalidation:** a close below 8,730 would say the 22% bounce failed and refocus 7,295–7,860.
- **Optional confirmation (unvalidated, not a gate):** up-day volume approaching the decline's heaviest sessions (~700k–1.1m), and a close that reclaims 10,800.
- **KRONOS (advisory timing only, not valuation):** median path 9,966.13 at 2026-12-11 (+3.8%, `kronos forecast close`), with a band of 7,492.78–11,552.64 (`kronos band lower`, `kronos band upper`) — a ±20% ten-day band that itself argues against treating the drift as directional. Both 5-day peak (70%, median 10,286.50, `kronos turn 5d peak probability`) and 5-day trough (80%, median 8,870.58, `kronos turn 5d trough probability`) score high: a whippy path. 10-day peak median 10,423.69 (`kronos turn 10d peak probability`) sits in the gap zone; 10-day trough median 9,037.30 (`kronos turn 10d trough probability`) sits above the 11/20 low. Note 11/30's intraday 10,230 is already near the 5-day peak median, i.e. much modeled upside may be spent.

## 5. Investment implication
This is a high-volatility, deeply damaged chart with an early and unconfirmed bid. With ATR near 10.7% of price and recent limit-down sessions, sizing and gap risk matter more than entry precision; nimble stops are not protection against limit-move gaps. Whether the business is attractively valued is a separate question this chart cannot answer — a weak tape does not make it expensive, and relative leadership over five sessions does not make it a buy.

### Fundamentals Analyst
# Fundamental Analysis: 5274.TW

Reporting currency is New Taiwan dollars (NT$, TWD); filings are in NT$ thousands. Fiscal year = calendar year (ROC 115 = 2026). Share count changed materially in 2026: a 10% capital-surplus share issue (record date 13 July 2026) lifted shares from 37.803m to 41.583m, so pre-July EPS figures in the company's own presentation are not comparable with post-July figures in the filing [FILING-Q3 p.4; PRES p.12].

## 1. Executive conclusion

| Price | P/E | P/FCF | Fair value | Rating |
|---:|---|---:|---:|---|
| NT$10,230 (30-Nov-2026) | 29.8x FY2027E diluted EPS (MODEL) | 31.5x FY2027E (ANALYST) | NT$10,300–13,700; base NT$12,300 | Positive |

Basis: price NT$10,230 is the vendor close on 2026-11-30; the verified model priced at the prior completed close of NT$9,600 (2026-11-27), at which it reports 28.0x. P/E = price ÷ FY2027E diluted EPS of 342.9 (MODEL; 41.583m shares). P/FCF = market capitalisation of NT$425.4bn ÷ FY2027E FCF of NT$13.5bn (ANALYST estimate; FCF = operating cash flow − capex on PP&E and intangibles), computed: 31.5. Trailing P/E is 65.9x on last-twelve-month diluted EPS of NT$155 [(9M26 NT$126.28 + restated 4Q25 NT$28.81) FILING-Q3 p.3; PRES p.18], consistent with the vendor's 67.7x snapshot.

- **Rating: Positive, 3–6 month horizon.** The reward skew is modest and comes from valuation, not from a differentiated earnings forecast.
- **Business:** a fabless-lite server management-controller franchise (BMC, plus SMC/BIC, PRoT security and I/O expanders) with gross margin near 69% and operating margin above 52% [PRES p.11–12; FILING-Q3 p.2].
- **Earnings direction:** strongly up — 9M26 revenue +77.7% and net income +92.7% year on year — but 4Q26 requires a further ~40% QoQ revenue step that only 30% of was visible in October.
- **Forecast vs guidance/consensus:** our forecast is within 0–3% of both, so there is no material forecast edge; the case rests on multiple and on the credibility of the 4Q26 ramp.
- **Cash flow and balance sheet:** high quality — 9M26 FCF conversion of 97%, NT$3.9bn net cash before NT$4.9bn of financial investments, capex only 3% of revenue [FILING-Q3 p.1, p.5–6].
- **Main catalyst / main risk:** November and December monthly revenue confirming (or breaking) the 4Q26 ramp; the mirror risk is a component-mismatch inventory correction that brokers place in 2Q–3Q27.

The shares have halved from their peak and now trade at roughly 30x FY2027E earnings — approximately the historical cycle-trough multiple cited by JPM [BRK-OCT]. That is a valuation argument, and it is the whole argument: the operating forecast is close to consensus, so upside requires the market to re-price a franchise still compounding earnings above 50% a year once the near-term delivery risk clears. If the 4Q26 step-down does not materialise, the same arithmetic works in reverse.

## 2. Actual results

NT$ million unless stated. Q3 FY2026 reported 5 Nov 2026; prior-period EPS restated for the 10% share issue where the filing provides it.

| Metric | Q3 FY2026 | Q2 FY2026 | QoQ | Q3 FY2025 | YoY | 9M FY2026 |
|---|---:|---:|---:|---:|---:|---:|
| Revenue | 4,786 | 3,871 | +23.6% | 2,330 | +105.4% | 11,804 |
| Gross margin | 69.48% | 72.00% | −2.53pp | 69.26% | +0.22pp | 70.23% |
| Operating expenses | 829 | 702 | +18.1% | 382 | +116.8% | 2,048 |
| Opex / revenue | 17.3% | 18.1% | −0.8pp | 16.4% | +0.9pp | 17.4% |
| Operating profit | 2,496 | 2,086 | +19.7% | 1,231 | +102.7% | 6,241 |
| Operating margin | 52.16% | 53.88% | −1.72pp | 52.85% | −0.69pp | 52.87% |
| Non-operating, net | 23 | 180 | −87.1% | 275 | −91.6% | 312 |
| Net income (total) | 2,005 | 1,842 | +8.9% | 1,214 | +65.1% | 5,261 |
| Diluted EPS (NT$) | 48.09 | 44.25 | +8.7% | 29.15 | +65.0% | 126.28 |
| Operating cash flow | 2,292 | n/d | n/d | 1,080 | +112.3% | 5,447 |

Source: [FILING-Q3 p.2–3, p.5–6]; Q2 comparatives [SA-H1 p.2–3]. Q3 operating cash flow and Q3 FY2025 operating cash flow are derived as the difference between the nine-month and six-month cumulative statements (5,447,309 − 3,154,941 = 2,292,368; 3,171,954 − 2,092,226 = 1,079,728) — a DERIVED figure, not a disclosed quarterly statement line.

**Guidance versus actual.** Q3 revenue had been guided at NT$4.1–4.3bn and gross margin at 67–68% (66–68% per HSBC); delivery was NT$4.786bn, 11.3% above the top of the revenue range, with gross margin 1.5–3.5pp above guidance [BRK-OCT; BRK-NOV]. Despite that, diluted EPS of NT$48.09 missed consensus by roughly 5–7% (CLSA −5%, HSBC −7%, UBS vs NT$49.4) because opex ran 208bp above consensus on R&D and cash-settled share-unit costs [BRK-OCT]. This is the second consecutive quarter in which the revenue line beat and the cost line absorbed the beat — a pattern that matters for the opex assumption in section 4.

**Recurring versus one-off.** The reported net-margin fall from 52.1% to 41.9% year on year is almost entirely non-operating: Q3 FY2025 carried NT$218m of "other gains" (the presentation attributes it to an FX gain) against a NT$13m loss this quarter [FILING-Q3 p.2; PRES p.16]. Operating margin was essentially flat year on year (−0.69pp). The effective tax rate rose to 20.42% from 19.39% [PRES p.17].

**Next-period guidance and run-rate.** Management reiterated 4Q26 revenue of NT$6.6–6.8bn (+38–42% QoQ) and gross margin of 67–68%, a range unchanged since before the Q3 print [BRK-OCT; BRK-NOV]. October revenue was NT$2.03bn (13,834 − 11,804, from the presentation's year-to-date disclosure), described by JPM as +24% MoM and +178% YoY [PRES p.6; BRK-OCT]. That is only 30% of the NT$6.7bn midpoint, so November and December must average NT$2.34bn, i.e. about +15% MoM each month. HSBC expects NT$7.0bn and the verified model adopts that; the observation that a 4Q miss would be self-correcting into a 2027 miss is the single most important live issue. **Run-rate verdict: not yet on track, but not yet off track — unverifiable until the December and January monthly releases.**

## 3. Industry and product drivers

5274.TW sells the out-of-band management silicon inside servers and, increasingly, the surrounding rack: a baseboard management controller (BMC) per server or tray, satellite management controllers (SMC/BIC) per accelerator or compute card, PRoT security chips, and I/O expanders. It is the number-one BMC supplier, fabless-lite with 120 employees, and management positions the franchise vertically across component-, server- and rack-level management [PRES p.5, p.21–30; BRK-NOV]. Revenue is therefore a function of server unit volumes, silicon content per server/rack, ASP (product generation), and the price/cost spread.

| Driver | Latest evidence | Forecast impact | Source class |
|---|---|---|---|
| Server unit demand | 2027F worldwide servers +18% (general +12%, AI +53%); AI penetration 16%→21% [DEMAND §1] | Underpins +2.7bn BMC core volume in FY2027 bridge | EXTERNAL_ESTIMATE |
| AST2700 ramp (volume × ASP) | 1.5mn units 2026 → 10mn+ 2027; ~50% ASP uplift; 18%/43% of regular BMC in 2027/28; adopted on Trainium 3, TPU v8, AMD Helios, Rubin Ultra | +6.5bn FY2027 revenue; largest single sensitivity (−NT$684/share if 2027 units fall to ~8mn) | COMPANY_GUIDANCE (units) / ANALYST_ASSUMPTION (ASP) |
| Price increase (Dec 2026) | ~20% across all BMC lines per JPM/UBS/CLSA/HSBC; ~10% effective 1 Dec 2026 per Citi — **sources conflict** | +2.0bn FY2027 carryover; a 10% hike instead of 20% cuts FY2027 revenue by ~0.8bn and fair value by ~NT$365/share | Analyst assumption on a conflicted fact |
| Supply / capacity | BT substrate bottleneck easing via E-glass qualification (2H26), a second OSAT, and 2-year LTAs with two OSATs; market under-supplied until 2Q27 | Gates the 4Q26 step; no capacity row in the model is established | COMPANY_GUIDANCE |
| Mix: peripheral controllers | Networking switches, power shelves, CDUs now >15% of shipments (JPM), 15–20% of demand vs 10% prior assumption (Citi) | Supportive of ASP/mix; part of the residual new-product line | EXTERNAL_ESTIMATE |
| Mini BMC (AST1040/1080/1840) | Shipments broadly flat YoY in 2026, concentrated at Meta; 4.5/4.6/4.8mn units 2026/27/28 | AST1840 mass production 2H27 — mostly FY2028 | EXTERNAL_ESTIMATE |
| Competition | Marvell XPU-class rack/cluster silicon; brokers uniformly read it as complementary, with 2–3 year qualification cycles; Nuvoton remains the incumbent challenger | Not in the FY2026–28 numbers; a de-rating risk rather than an earnings risk inside 6 months | EXTERNAL_ESTIMATE |
| End-market concentration | No customer disclosed. Indirect: Meta drives mini BMC; hyperscalers drive BMC | Unquantifiable from the corpus | DERIVED / gap |

**Disclosure gaps.** The company does not disclose revenue by product line, customer, geography, unit shipments, ASP, backlog or book-to-bill; the presentation names two product groups (Cloud & Enterprise; Smart AV) without any financial split, and the verified model confirms no segment revenue or operating profit exists [PRES p.5; model warning]. Unit and ASP assumptions therefore come from broker notes rather than company data, and the "new products" line in the bridge is a residual, not an independently supported driver.

## 4. Forecast and bridges

| NT$ bn (EPS in NT$) | FY2025A | FY2026E | FY2027E | FY2028E |
|---|---:|---:|---:|---:|
| Revenue | 9.1 | 18.8 (18.2–19.0) | 31.0 (28.5–32.5) | 41.2 (37.0–44.0) |
| Gross margin | 68.0% | ~69.4% | ~69.0% | ~68.9% |
| Operating profit | 4.7 | 9.9 | 17.4 | 23.5 |
| Operating margin | 51.3% | 52.7% | 56.0% | 57.1% |
| Net income | 3.9 | 8.3 | 14.3 | 19.1 |
| Diluted EPS | 94.5 adj. (103.92 reported) | 202.8 | 342.9 | 459.3 |
| Free cash flow | n/a | 7.5 | 13.5 | 18.1 |

Annual figures are the verified model; gross margin is my own estimate anchored on 9M26 actual 70.2%, 4Q26 guidance of 67–68% and consensus 69.7%/69.1%/68.9% [FILING-Q3 p.2; BRK-OCT; CONS]. FY2025 reported EPS of NT$103.92 is pre-share-issue; the model's NT$94.5 is the Bloomberg-adjusted, post-issue comparable [PRES p.7; CONS]. FCF is my calculation (section 5). The ranges are my own, derived from the ranked sensitivity table.

**Model versus guidance.** The FY2026 revenue difference (+1.6%) exists only because the model uses HSBC's NT$7.0bn 4Q26 estimate instead of management's NT$6.7bn guidance midpoint [BRK-OCT; model warning]. **Model versus consensus.** FY2027 revenue is +1.1% above consensus on a slightly more aggressive AST2700/price build; FY2028 net profit is 1.9% below consensus purely on tax: consensus implies an 18% effective rate while the model's bridge implies ~20.4%, in line with the 20.42% reported in Q3 [CONS; FILING-Q3 p.2].

| Driver | Assumption | Range | Source class | Evidence | Affected line |
|---|---|---|---|---|---|
| Q4 FY2026 revenue | NT$7.0bn | 6.5–7.0 | ANALYST_ASSUMPTION | Guidance 6.6–6.8bn; Oct actual 2.03bn | FY2026 revenue, all downstream |
| FY2027 AST2700 | 10mn+ units, ~50% ASP uplift | 8–11mn | COMPANY_GUIDANCE / ANALYST | JPM, Citi, BofA all carry 10mn+ | +6.5bn revenue |
| December price hike | ~20% across BMC lines | 10–20% | ANALYST (conflicted) | JPM/UBS/CLSA/HSBC vs Citi ~10% | +2.0bn revenue |
| Gross margin | 69.0% flat | 67.5–70.0% | ANALYST | 9M26 70.2%; 4Q guide 67–68%; consensus 69.1% | GP on incremental revenue |
| Opex growth | +31% (to NT$4.1bn) | +25–40% | ANALYST | 9M26 opex ratio 17.4%; CSU/bonus surprises | −0.971bn |
| Effective tax rate | ~20.4% | 19–21% | ANALYST | 3Q26 20.42%; 9M26 19.7% | Net income |
| Share count | 41.583m | 41.583m | COMPANY_ACTUAL | Post share issue [FILING-Q3 p.4] | EPS |

**Revenue bridge, FY2026E → FY2027E** (base 18.8)

| Line | NT$ bn | Note |
|---|---:|---|
| FY2026E base | 18.8 | Model forecast |
| AST2700 ramp and ~50% ASP uplift | +6.5 | 10mn+ vs 1.5mn units; ~50% ASP premium |
| Dec-2026 price increase carryover | +2.0 | ~20% applied to roughly half of FY2027 volume |
| BMC core volume (AI + general servers) | +2.7 | AI servers 3,302k→5,043k; general 17,025k→19,040k [DEMAND §1] |
| New products: PFR, I/O expander, mini BMC | +1.0 | **Residual plug — not independently supported** |
| FY2027E | 31.0 | Sums: 18.8 + 12.2 |

**Operating-profit bridge, FY2026E → FY2027E**

| Line | NT$ bn |
|---|---:|
| FY2026E operating profit | 9.9 |
| Gross profit on +12.2bn revenue at 69.0% | +8.4 |
| Operating expense growth and CSU/R&D | −1.0 |
| FY2027E operating profit | 17.4 |

The implied incremental operating margin is 61.0% (model-derived metric). That is high and should be challenged: it requires opex to fall from 16.3% of revenue to 13.3% while revenue grows 65%. Historically the opex ratio has risen (16.4% in Q3 FY2025 to 17.4% in 9M26). The model's opex line already assumes +31% absolute growth, which is generous on headcount of 120 but tight given two consecutive CSU/bonus overruns; I would not underwrite a higher margin than 56%.

**Net-income and EPS bridge, FY2026E → FY2027E**

| Line | Value |
|---|---:|
| Operating profit increase | +7.4 |
| Tax and non-operating items (incl. rising absolute tax at ~20.4%) | −1.5 |
| Net income | 14.3 |
| Diluted shares | 41.583m |
| Diluted EPS | 342.9 |

**FY2027E → FY2028E revenue bridge** (base 31.0): AST2700 penetration to 43% +5.5, new products AST2705/AST2800 sampling/AST1840 +2.7, AI-server and ASIC demand +2.0 = 41.2. Operating profit 23.5 via +7.0 gross profit and −0.9 opex; net income 19.1.

## 5. Cash flow and inventory

| Item (NT$ m) | 9M FY2026 | FY2026E | FY2027E | Formula / source |
|---|---:|---:|---:|---|
| Operating cash flow | 5,447 | 7,980 | 14,200 | FILING-Q3 p.5; E = NI + D&A − WC |
| Capex (PP&E + intangibles) | 354.7 | 500 | 700 | 339.1 + 15.6 [FILING-Q3 p.6] |
| Free cash flow | 5,093 | 7,480 | 13,500 | OCF − capex |
| FCF conversion | 96.8% | 90% | 95% | FCF ÷ net income |
| Inventory | 784.6 | n/a | n/a | FILING-Q3 p.1 (vs 279.7 at 31-Dec-25) |
| Inventory days | 41.3 | ~45 | ~45 | avg inventory 532.1 ÷ COGS 3,514.6 × 273 |
| DSO | 52.7 | ~55 | ~55 | avg AR 2,279.7 ÷ revenue 11,804.4 × 273 |
| DPO | 75.2 | ~78 | ~78 | avg AP 968.5 ÷ COGS 3,514.6 × 273 |
| Cash conversion cycle | 18.8 days | ~22 | ~22 | DSO + inventory days − DPO |
| Gross debt | 400.0 | n/a | n/a | Short-term borrowings [FILING-Q3 p.1] |
| Lease liabilities | 317.8 | n/a | n/a | 41.7 current + 276.1 non-current |
| Cash and equivalents | 4,624.0 | n/a | n/a | FILING-Q3 p.1 |
| **Net cash** | **3,906.2** | n/a | n/a | debt + leases − cash |
| Financial investments (not treated as cash) | 4,900.7 | n/a | n/a | 3,495.6 amortised cost + 876.2 FVTPL + 529.0 FVOCI |

All ratios use average balances over the nine-month period (273 days) and are my calculations from [FILING-Q3 p.1, p.5–6]. On period-end rather than average balances, inventory days would be 60.9 and DSO 68.3 — reported here as a conservative cross-check.

**Quality assessment.** FCF conversion of 97% is genuinely high, capex is 3% of revenue, and the company is debt-free apart from a NT$400m working-capital draw. The working-capital movement is a **benign pre-build, not a warning**: receivables rose NT$1,347m and inventory NT$505m over nine months, but payables rose NT$705m and employee-compensation accruals NT$365m, leaving net working capital a modest NT$292m drag for +77.7% revenue growth [FILING-Q3 p.5]. Inventory at 41 days of COGS is low in absolute terms for a company building toward a 40% QoQ revenue step. The genuine watch item is that Q4 will consume cash: revenue rising from NT$4.8bn to ~NT$6.8bn mechanically builds receivables of order NT$1.2–1.4bn, which is why I model FY2026 FCF conversion at 90% rather than the 9M26 97%. A rise in inventory days above ~60 with flat monthly revenue would be the first hard evidence of the ODM component build brokers warn about [BRK-NOV].

Dividends consumed NT$3,024m in 9M26 (NT$80/share on the old 37.8m shares, a 77% payout) plus a 10% stock dividend from capital surplus [FILING-Q3 p.4; PRES p.7, p.19]. At a ~77% payout on FY2026 EPS of ~NT$200, the forward cash yield is roughly 1.5% at NT$10,230 — not a support for the price; the return case is earnings-led.

## 6. Consensus and variant view

| Metric | Guidance | Consensus | Our forecast | Difference |
|---|---:|---:|---:|---:|
| FY2026 revenue (NT$ bn) | 18.5 | 18.34 | 18.80 | +1.6% / +2.6% |
| FY2026 operating profit | 9.66 | 9.92 | 9.92 | +2.6% / 0.0% |
| FY2026 net profit | 8.05 | 8.28 | 8.28 | +2.9% / 0.0% |
| FY2027 revenue | n/a | 30.66 | 31.00 | +1.1% |
| FY2027 adjusted EPS (NT$) | n/a | 335.31 | 342.9 | +2.3% |
| FY2028 revenue | n/a | 41.22 | 41.2 | 0.0% |
| FY2028 adjusted EPS (NT$) | n/a | 463.78 | 459.3 | −1.0% |

Guidance and consensus from [CONS]; FY2026 guidance is model-derived (9M26 actual NT$11.804bn + 4Q26 midpoint NT$6.7bn, with profitability modelled from the guided gross margin and 9M opex ratio) because management did not guide annual profit [model warning]. Company guidance exists only for 4Q26 revenue and gross margin.

**Where we differ and why.** The FY2026 revenue gap is entirely the 4Q26 assumption (NT$7.0bn vs NT$6.7bn) — HSBC's estimate, corroborated by UBS and CLSA expecting momentum to catch up [BRK-OCT]. The FY2027 gap is a 2.3% EPS premium reflecting the 10mn+ AST2700 target carried at full weight; JPM's own model sits below at 8.3mn units. The FY2028 gap is tax, not operations.

**Is there an edge?** No material forecast edge exists. Our numbers are within 0–3% of both guidance and consensus on every line. Any differentiation must come from one of three places, and only the first is inside the horizon: (i) **timing of the 4Q26 ramp** — the market has priced a 50% drawdown partly on the belief the guided step is unreachable from a NT$2.03bn October; (ii) valuation at ~30x versus a historical trough of ~30x and a 52% 2026–28 EPS CAGR [BRK-OCT]; (iii) cash-flow quality and the net-cash balance sheet, which are not the debate. The variant view, such that it is, is that the consensus already embeds the ramp and the stock's de-rating is a multiple event, not an estimate event.

Two facts that would confirm the ramp: November revenue ≥NT$2.2bn and December ≥NT$2.4bn, with 4Q26 gross margin ≥67%. Two that would invalidate it: either month at or below ~NT$2.0bn, or a 4Q26 gross margin below 66% (which would also imply the December price rise is nearer Citi's 10% than the 20% the other four brokers cite).

## 7. Valuation

| Method | Multiple / parameter | Period | Share basis | Value | Source class |
|---|---|---:|---|---:|---|
| P/E | 30x (historical cycle trough) | FY2027E | Diluted, 41.583m | NT$10,290 | ANALYST (JPM cycle-trough reference) |
| P/E | 36x (multiple observed by JPM at end-Oct) | FY2027E | Diluted | NT$12,340 | ANALYST |
| P/E | 52x (JPM June-2027 price target basis) | 12-month forward | Diluted | NT$17,830 | EXTERNAL_ESTIMATE |
| P/E | 22.3x | FY2028E | Diluted | current price | ANALYST |
| P/FCF | 31.5x | FY2027E | Diluted | current price | ANALYST |
| EV/EBITDA | 23.5x (EV NT$421.5bn ÷ 17.9 EBITDA) | FY2027E | — | current price | ANALYST |

P/E is the right primary method: the company is profitable, capital-light, has no material debt or pension overhang and no minority of consequence, so enterprise value and equity value differ only by the NT$3.9bn net cash (under 1% of market capitalisation). EV/EBITDA is shown only as a cross-check. I have not used a DCF: the corpus contains no cost of capital, no long-run growth evidence beyond FY2028 and no capacity schedule, so a DCF would be a discount rate in disguise. I have also not used P/B (book value is nearly all retained earnings in a fabless model and conveys nothing about earning power).

Why the range is where it is: the model's fair-value band of NT$9,602–16,461 is 28x–48x FY2027E EPS, i.e. from the historical trough to slightly below JPM's 52x target basis. The band is wide because the multiple is the uncertain variable, not the earnings.

| Case | FY2027E revenue | FY2027E EPS | Multiple | Implied value | vs price |
|---|---:|---:|---:|---:|---:|
| Bear | 27.5 | ~290 | 26x | ~NT$7,540 | −26% |
| Base | 31.0 | 342.9 | 36x | ~NT$12,340 | +21% |
| Bull | 32.5 | ~366 | 52x | ~NT$19,030 | +86% |

Bear: 4Q26 lands near NT$6.0bn, FY2027 consensus is cut ~10% and the multiple de-rates below the cycle trough on a 2H27 inventory correction — matching the model's own bear of NT$7,532. Bull: the ramp delivers, AST2700 reaches 10mn+ with a 20% price rise, and the stock returns to JPM's 52x target basis. **Important caveat on the model's own scenarios:** they differ mainly by multiple on identical earnings; I have varied revenue, EPS and multiple together, and even so the base case still assumes a re-rating from 29.8x to 36x. That re-rating, not earnings growth, supplies the base-case upside — earnings growth alone would leave the stock at today's price.

What would re-rate: a clean 4Q26 with gross margin ≥68%, an initial FY2027 outlook implying NT$8.5bn+ in 1Q27 (HSBC expects +23% QoQ), and any confirmation that the price rise is 20%. What would de-rate: a November shortfall, gross margin below 67%, or a credible report of ODM component inventory build tied to memory/CPU mismatches.

## 8. Catalysts, risks

| Window | Event | Metric / threshold | Why it matters |
|---|---|---|---|
| ~10 Dec 2026 | November revenue release | ≥NT$2.2bn | Half of the 4Q26 step; the first hard test of the ramp |
| ~10 Jan 2027 | December revenue release | ≥NT$2.4bn | Confirms or breaks the NT$6.6–6.8bn guidance |
| Dec 2026–Feb 2027 | December price increase in effect | ~10% vs ~20% —**unresolved conflict** | NT$0.8–1.0bn of FY2027 revenue and ~NT$365/share of value |
| Early Feb 2027 | 4Q26 results, FY2026 dividend, initial FY2027 commentary | GM ≥68%; 1Q27 guide | Sets the FY2027 consensus anchor inside the horizon |
| 1H–3Q 2027 | CPU platform launches (Venice 1H27, Oak Stream 3Q27); AST2700 mass ramp | Shipment cadence vs 10mn units | The largest single sensitivity (−NT$684/share at 8mn units) |
| Ongoing | Rack-level management competition (Marvell, Nuvoton) | Design win announcements | De-rating risk; 2–3 year qualification cycles limit near-term earnings impact |

| Risk | Type | Impact | Evidence | Invalidation / mitigant |
|---|---|---|---|---|
| 4Q26 ramp shortfall | Forecast | −20% to −26% on the stock if FY2027 estimates are cut with it | October at only 30% of the guidance midpoint [BRK-OCT] | Nov/Dec monthly revenue ≥NT$2.2bn/2.4bn |
| Gross margin erosion from substrate/foundry/OSAT costs | Business / forecast | 1pp of gross margin ≈ NT$0.31bn revenue-equivalent of gross profit ≈ NT$10 of EPS | GM fell 2.53pp QoQ on higher BT cost [PRES p.12]; HSBC cut 2027 GM to 69.2% | December price increase ≥20% and 1Q27 GM ≥69% |
| Opex overrun (bonus, cash-settled share units) | Forecast | Two consecutive quarters absorbed the revenue beat (208bp over consensus in Q3) | [BRK-OCT] | Opex ratio falling below 16% in 4Q26 |
| Component mismatch / ODM inventory build | Business / cash flow | Order cuts and a multiple de-rating; brokers place it 2Q–3Q27 | Downstream system shipments flattish QoQ in 4Q26 on memory/CPU constraints [BRK-NOV] | Inventory days stable; no cancellation disclosure from management |
| Customer concentration | Business | Not quantifiable — largest customers unnamed | Hyperscaler exposure implied throughout [BRK-NOV, BRK-OCT] | No mitigation disclosed |
| Valuation / volatility | Valuation | 260-day volatility 71.8%; stock −50% in three months | [vendor snapshot; BRK-NOV] | Position sizing, not a fundamental mitigant |
| Share-count and EPS distortion | Reporting | Pre/post-July EPS not comparable; presentation shows Q3 FY2025 EPS of NT$32.12 against the filing's restated NT$29.21 | [PRES p.12, p.18 vs FILING-Q3 p.3] | Always use the filing's restated comparatives |

**Monitoring indicators.** (1) Monthly revenue for November and December against NT$2.2bn/2.4bn. (2) 4Q26 gross margin against the 67–68% guide. (3) Inventory and receivable days at 31-Dec-26 — inventory days above ~60 alongside flat monthly revenue is the early inventory-build signal. (4) The magnitude of the December price rise as confirmed on the 4Q26 call. (5) 1Q27 revenue guidance against HSBC's ~NT$8.6bn. **Confirmation:** 4Q26 revenue ≥NT$6.7bn with GM ≥67% and 1Q27 sequential growth. **Invalidation:** either autumn month at ≤NT$2.0bn, or 4Q26 GM below 66%, or two quarters of rising inventory days with decelerating revenue.

---

### Documents cited

| Label | Document ID |
|---|---|
| FILING-Q3 | ASPEED Technology Inc Quarterly Consolidated 20261111 |
| SA-H1 | ASPEED Technology Inc Semi-Annual Consolidated 2026824 |
| PRES | ASPEED Technology Inc Company Presentation 20261113 |
| BRK-OCT | Brokers view Oct 30 2026  |
| BRK-NOV | Brokers View Nov 27 2026 |
| CONS | ASPEED Bloomberg consensus file |
| DEMAND | GPU server demand forecast |

Source-class note: BRK-OCT, BRK-NOV, CONS and DEMAND are internal-only files holding broker digests, a user-supplied Bloomberg consensus screenshot and a user-supplied forecast image. They are external estimates and market commentary, **not company disclosure**, and are labelled as such wherever used. FILING-Q3 and PRES are public company documents; SA-H1 is the H1 FY2026 consolidated statement held in an internal-only file.

## Fundamental Research Package

### Fundamental Research(research model)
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

## Number Audit

### Figures Not In The Model
All 33 checked figure(s) were found in the verified model.

- Marked: 34
- Independently checked: 33
- Reference-only: 0 (plain reference numbers, a bare single digit such as 6, are counted, not checked)
- Skipped: 1 (a label or identifier, not a figure)
- Failed: 0

Figures checked by section: Fundamentals Analyst 20, Research Manager 13, Trader 0, Portfolio Manager 0.

2 comparative claim(s) contradict the figures printed beside them. Each says one number exceeds or falls below another when the figures show the opposite.

| Section | The claim | Figures | What the figures say |
|---|---|---|---|
| Fundamentals Analyst | (3) Inventory and receivable days at 31-Dec-26 — inventory days above ~60 alongside flat monthly revenue is the early inventory-build signal. | 26 vs 60 | 26 is below 60 |
| Portfolio Manager | - UPGRADE: 4Q26 gross margin ABOVE 67 (4Q FY2026) — Validates the price/cost spread and the ~69% FY2027 gross-margin assumption behind operating profit of 17.4. | 4 vs 67 | 4 is below 67 |

## Case Comparison

### Cases Recomputed On The Model
| Case | Weight (agent confidence) | Revenue | Operating profit | EPS | Multiple | Target | Notes |
|---|---|---|---|---|---|---|---|
| base (fair-value mid) | 56% | 31.0 | 17.4 | 342.9 | 38.0x | 13,031 TWD | — |
| aggressive | 25% | 31.6 | 17.9 | 353.2 | 38.0x | 13,420 TWD | tax basis is implied from the base year: net income, EPS and fair value are INDICATIVE; minority interest is held at its base level, not re-estimated; multiple raised to the base 38.0x: a bull case cannot argue a lower multiple; multiple limited to 38.0x (proposed 36.0x, base 38.0x ±20%) |
| bearish | 19% | 30.4 | 16.8 | 332.7 | 30.4x | 10,114 TWD | tax basis is implied from the base year: net income, EPS and fair value are INDICATIVE; minority interest is held at its base level, not re-estimated; multiple limited to 30.4x (proposed 28.8x, base 38.0x ±20%) |

Base here is the model's fair-value midpoint (midpoint EPS x the multiple that reproduces it); each case is that row moved by its capped deltas. The research package's Base *scenario* target is a separate model line, so the two can differ; compare cases against this row, and scenarios against that one. Weights are agent confidence, not calibrated probabilities: no expected value is computed from them.

## Growth and Incremental Margin

### Period Metrics
| Period | Revenue growth | Operating-profit growth | Incremental operating margin |
|---|---|---|---|
| FY2026 (vs FY2025) | +107.0% | +112.8% | +54.1% |
| FY2027 (vs FY2026) | +64.9% | +75.1% | +61.0% |
| FY2028 (vs FY2027) | +32.9% | +35.6% | +60.6% |

## Model Repair

### Model Repair Note
**Model challenges — not applied (the model is unchanged):**

The Fundamentals Analyst raised these as defects, but they need a rebuild rather than a scalar correction. They remain open questions for the debate:
- Update valuation.price from the stale 2026-11-27 close of NT$9,600 to the verified vendor close of NT$10,230 for 2026-11-30, which raises the quoted FY2027E P/E from 28.0x to 29.8x.

## Adversarial Debate

### Round 1 and material updates
### Round 1

## Strongest Bull Case
The strongest bull case is a valuation-plus-catalyst trade, not an earnings-edge trade: the controlling close is NT$9,600, which is 28.0x FY2027E diluted EPS of NT$342.9 on the verified model , roughly the historical cycle-trough reference cited by JPM . The operating driver is the 4Q26 ramp: management’s unchanged 4Q26 revenue guidance of NT$6.6–6.8bn and gross margin of 67–68%  requires November and December to average about NT$2.34bn after October’s NT$2.03bn , so a November/December confirmation would remove the delivery risk that has driven the 50% three-month drawdown . The difference from market expectations is that the stock’s 50% three-month drawdown and 36.7% discount to the 50-SMA are consistent with investors pricing a 4Q26 miss , while management has kept 4Q26 revenue guidance at NT$6.6–6.8bn and gross margin at 67–68% . If that confirmation occurs, the model’s base scenario of 36x FY2027E EPS 342.9 produces NT$12,345, +29% from the controlling NT$9,600 . The causal chain is: unchanged guidance plus visible monthly revenue -> 4Q26 delivery risk falls -> the market can re-rate from 28.0x toward 36x -> base fair value NT$12,345 and +29% share-price potential over the decision horizon . No usable incremental news or sentiment evidence.

## Strongest Bear Case
The strongest bear case is that the 4Q26 step is still a forecast, not an observed run-rate: October revenue of NT$2.03bn is only about 30% of the NT$6.7bn 4Q26 guidance midpoint , leaving November and December to average about NT$2.34bn . A miss would hit the FY2027 EPS base of NT$342.9 that the 28.0x multiple is applied to . The difference from market expectations is that consensus still carries FY2027 revenue of NT$30.662bn and the model carries NT$31.0bn , so a 4Q26 miss would cut the EPS base rather than merely validate an already-cut forecast . The technical tape confirms that the market has not repaired: the controlling close of NT$9,600 is below the 50-SMA of NT$15,165.80 and the 200-SMA of NT$14,143.74 , the five-session rebound of +22.1% has come on lower volume than the decline’s heaviest sessions , and ATR at 10.7% of price makes the path gap-prone . The causal chain is: a November/December shortfall -> 4Q26 revenue and gross margin miss -> FY2027 estimates and the 28.0x multiple de-rate -> the model’s bear scenario of NT$7,532, -22% from NT$9,600, becomes the relevant reference . The model’s own bear uses 26x and lower EPS, so the downside is not just a small multiple wobble .

## What the Bull Fails to Explain
The bull fails to explain why the market should pay 36x FY2027E EPS rather than the current 28.0x when the model has no independent forecast differentiation . FY2027 revenue is only +1.1% above consensus , and the base-case upside to NT$12,345 is almost entirely the assumed re-rating from 28.0x to 36x . The 4Q26 ramp is still unverified because October is only 30% of the guidance midpoint , and the technical trend remains below both the 50-SMA and 200-SMA . That is the single most important unresolved weakness: the bull case needs a catalyst that has not yet printed.

## What the Bear Fails to Explain
The bear fails to explain why a 4Q26 miss should be the base case when management has reiterated 4Q26 revenue guidance of NT$6.6–6.8bn and gross margin of 67–68% unchanged since before the Q3 print . The balance sheet is net cash of NT$3.9bn with 9M26 FCF conversion of 97% . It also has to explain away the early stabilization signal: the stock rebounded +22.1% in five sessions and the MACD histogram is +37.15, albeit from a deeply negative MACD line . The single most important unresolved weakness in the bear case is that it treats one weak October month as decisive while the guidance and cash-flow evidence do not yet confirm a miss.

## Decisive Disagreement
The decisive disagreement is the FY2027 AST2700 ramp assumption in the verified model, not the near-term monthly noise: the revenue bridge carries +NT$6.5bn from AST2700 ramp and ~50% ASP uplift . The ranked sensitivity shows that cutting that line to +NT$5.0bn reduces operating profit by NT$0.92bn, EPS by NT$18.00 and fair value by NT$684.10 . The bull needs the 10mn+ AST2700 unit path to justify the 36x base-case multiple on EPS of NT$342.9 . The bear can accept near-term 4Q26 confirmation and still argue the largest bridge line is unproven and vulnerable to an 8–9mn unit outcome . The 4Q26 monthly revenue is the trigger, but the model’s fair value is more exposed to the AST2700 line because it is the largest ranked sensitivity and sits inside the FY2027 EPS that the multiple capitalises .

Decisive sensitivity ID: revenue_fy2027_ast2700_ramp

## Evidence That Would Resolve It
November revenue at or above NT$2.2bn and December at or above NT$2.4bn would confirm the 4Q26 revenue path . 4Q26 gross margin at or above 67% would validate the price/cost spread . Early FY2027 AST2700 shipment cadence versus the 10mn+ target would directly test the +NT$6.5bn bridge line . A completed daily close above the 10-EMA of NT$9,654.84 and then the NT$10,220–10,800 supply zone would be technical confirmation only, not a fundamental input . On the downside, a November or December month at or below NT$2.0bn, 4Q26 gross margin below 66%, or company/broker evidence that AST2700 2027 units are tracking near 8mn would resolve the disagreement against the bull .

## Strongest Opposing Argument
The strongest opposing argument to my cautious conclusion is that the stock is already at 28.0x FY2027E EPS of NT$342.9, close to the historical cycle-trough multiple . Management has kept 4Q26 revenue guidance at NT$6.6–6.8bn and gross margin at 67–68% . If November and December confirm the ramp, the model’s base case of 36x FY2027E EPS gives NT$12,345, +29% from NT$9,600 . The technical rebound of +22.1% in five sessions with a positive MACD histogram of +37.15 suggests the tape is already trying to discount that confirmation . That is the strongest bull argument because it does not require an earnings beat; it only requires the market to stop pricing a 4Q26 failure .

## Rebuttal or Concession
I can rebut the re-rating argument only partially: the base-case fair value of NT$12,345 is not independent evidence because it assumes a move from 28.0x to 36x . The model’s FY2027 revenue is only +1.1% above consensus . The 4Q26 ramp remains unverified because October revenue of NT$2.03bn is only about 30% of the NT$6.7bn midpoint . The technical trend is still below the 50-SMA and 200-SMA with ATR at 10.7% of price . I concede that a clean November/December confirmation would make the bull case stronger and would change timing and confidence, but it would not change the fundamental fair-value range because the operating forecast is already within 1.1% of consensus . The concession does not support a higher rating before the catalyst prints.

## Confidence
medium — the fair-value debate is dominated by a large, disclosed bridge assumption and a binary 4Q26 catalyst, while missing news/sentiment and extreme volatility keep timing confidence from being high.

**MARKET EDGE**
The internal forecast differs from management guidance modestly and from market consensus only marginally: FY2026 revenue is 18.804 vs guidance 18.504 (+1.6%) and vs consensus 18.336 (+2.6%) , while FY2027 revenue is 31.0 vs consensus 30.662 (+1.1%) and FY2028 net profit is 19.1 vs consensus 19.465 (-1.9%) . The model contains no independent forecast differentiation for the periods that matter; the FY2026 gap to guidance is mainly the 4Q26 revenue choice of NT$7.0bn versus the NT$6.7bn guidance midpoint . Beating guidance is not variant perception here because the forecast is essentially consensus, so the market edge is a valuation/timing call, not an earnings call .

**NUMERIC CONSEQUENCE**
For the decisive AST2700 ramp assumption, the verified model’s own sensitivity shows base +NT$6.50bn revenue versus alternative +NT$5.00bn, a Δ revenue of -NT$1.50bn, Δ operating profit of -NT$0.92bn, Δ net profit of -NT$0.75bn, Δ EPS of -NT$18.00 and Δ fair value of -NT$684.10 . That is the number that matters: a single bridge line carries more fair-value risk than the 4Q26 monthly noise, even though the monthly revenue is the nearer catalyst .

### Remaining Unresolved Issue

- Whether early FY2027 AST2700 shipment cadence validates the +NT$6.5bn revenue bridge; November/December 4Q26 revenue remains the nearest verification trigger.

## II. Research Team Decision

### Adversarial Investment Review
## Strongest Bull Case

{"stance": "aggressive", "probability": 0.45, "revenue_pct": 2.0, "operating_profit_pct": 3.0, "multiple": 36.0, "momentum": "five-session rebound but below 50/200-SMA; unconfirmed", "sentiment": "No usable incremental news or sentiment evidence", "evidence": ["Brokers View Nov 27 2026", "ASPEED Technology Inc Company Presentation 20261113"]}
{"stance": "bearish", "probability": 0.35, "revenue_pct": -2.0, "operating_profit_pct": -3.0, "multiple": 28.8, "momentum": "downtrend intact; close below 50/200-SMA; ATR elevated", "sentiment": "No usable incremental news or sentiment evidence", "evidence": ["ASPEED Technology Inc Company Presentation 20261113", "Brokers View Nov 27 2026"]}
NEW EVIDENCE:
- New advisory Kronos 10-day path: median close 9,966.13 vs last settled 9,600, band 7,492.78–11,552.64; model forecast only, not valuation/fair value/price target [kronos forecast close; kronos band lower; kronos band upper].
- New benchmark-relative technical metrics: 5-session 22.1374 vs 9.0882 and beta-adjusted 22.1374 vs 13.0375; 1-month -40.0562 vs -14.726 and beta-adjusted -40.0562 vs -21.1251 [5-session excess return vs benchmark (positive); 5-session beta-adjusted excess return (positive); 1-month excess return vs benchmark (negative); 1-month beta-adjusted excess return (negative)]. News/sentiment remain unavailable; that is an evidence gap, not a signal.

CHANGED VIEW:
- none. The incremental inputs are timing/advisory technical evidence and do not alter the valuation or fundamental stance; the Kronos path cannot set or change the rating.

WITHDRAWN CLAIMS:
- none.

UNRESOLVED ISSUE:

Decisive sensitivity ID: not established — no ranked sensitivity was cited, so the decisive disagreement could not be ranked against the model.
NO MATERIAL UPDATE


### Research Manager
**Recommendation**: Hold

**Rationale**: Absolute view: Neutral. Deciding this came down to which side owned the merits of the thesis versus which side owned price and expectations — and neither won enough to justify committing capital at 9,600 before the next two monthly revenue prints.

The bear won the thesis exchange, and it won it on three points that survive the bull's rebuttal. First, there is no earnings edge to sell: FY2027 revenue is +1.1% versus consensus and FY2028 net profit is −1.9% versus consensus, so the entire base-case upside is an eight-turn re-rating from 28.0x to 36x applied to the same 342.9 of FY2027E diluted EPS. With 9,600 divided by 342.9 at 28.0x and 36 × 342.9 at NT$12,345 (+28.6%), the bull's own fair value is the re-rating assumption restated; the bull conceded it cannot independently defend 36x. Second, the catalyst may not pay even if it prints: Q3 revenue came in 11.3% above the top of guidance (4,786 versus 4,300) yet diluted EPS missed consensus by 5–7% because opex ran 208bp above consensus on R&D and cash-settled share units — the second consecutive quarter a revenue beat was absorbed by cost. A confirmed 4Q26 ramp therefore removes a delivery discount, not an earnings risk, which guts most of the "catalyst then re-rate" chain. Third, the net-cash argument is not a floor: 3.9bn of net cash against roughly 41.583m shares × 9,600 = NT$399.2bn of market value is about 1.0% of it, so the bull's balance-sheet point is operating quality, not downside protection.

The bull won price and expectations. At 28.0x FY2027E with FY2027 revenue +64.9%, operating profit +75.1%, an incremental operating margin of +61.0%, EBITDA margin of 57.8% and 20.9x FY2028E EPS of 459.3, the multiple is at the cycle-trough reference rather than a premium. The operating record is real: 69% gross margin, 52% operating margin, 9M26 FCF conversion of 97%. Management has held 4Q26 revenue guidance at 6.6–6.8bn and gross margin at 67–68% unchanged since before the Q3 print, and October's NT$2.03bn means November and December only need to average about NT$2.34bn (+15.3% MoM from October), against a Q3 that averaged roughly NT$1.6bn a month. That is a step, not a leap, and it is why I am not on the Sell side.

So both tails are contingent on unprinted events: the case-table bear (28.8x on a roughly 3% lower EPS base) implies about NT$9,580 — essentially today's price — while the bear's deeper reference of NT$7,532 is −21.5%, and the upside to NT$12,345 is +28.6% but requires an unjustified multiple. With the trigger printing in weeks, asymmetry alone does not earn a position. Timing context reinforces waiting rather than driving the call: the close is 36.7% below the 50-SMA of 15,165.80 and 32.1% below the 200-SMA of 14,143.74, MACD is −1,839.38, ATR is 10.7% of price, the 5-session excess return of +22.14pp sits inside a 1-month excess return of −40.06pp, and the advisory Kronos path (median 9,966.13, band 7,492.78–11,552.64) is timing only and cannot move the rating.

Gaps I am not filling: news and sentiment are unavailable — an evidence gap, not a neutral signal; the capacity schedule is NOT ESTABLISHED so no capacity average is quoted; no customer-advance data was supplied, so no advances trigger can be built in either direction; and the −1.9% FY2028 net-profit variance to consensus has no stated explanation in the package. Tie-out: the quarterly allocation sums to guidance (18.5 revenue, 9.7 operating profit, 8.1 net profit) versus the model's 18.8 / 9.9 / 8.3; the model sits +1.6% above FY2026 revenue guidance because it assumes 4Q26 revenue of 7.0bn rather than the 6.7bn guidance midpoint, and the profit variances follow from that revenue choice.

**Strategic Actions**: Sizing basis: a standard allocation is the reference unit. Because ATR is 10.7% of price (about 1,027 TWD per share at 9,600), the same TWD risk budget buys roughly half the share count of a normal-volatility name — size on that basis, not on notional alone.

1) If 5274.TW is already held: maintain the position at no more than 50% of a standard allocation through the November revenue release (early December) and the December release (early January). Do not average down at 9,600 on a tape that is 36.7% below the 50-SMA; no leverage and no short-dated options given the 10.7% ATR and gap risk.

2) If 5274.TW is not held: zero new capital at 28.0x before the print. The first tranche is event-driven, not price-driven.

Tranche 2 at the remaining 50% only after that fundamental confirmation is joined by a completed daily close above the 10-EMA of 9,654.84 and acceptance through the 10,220–10,800 supply zone; technical confirmation alone is never sufficient to add.

4) Reduce path: November or December revenue at or below NT$2.0bn, or 4Q26 gross margin below 66%, cuts the position to a quarter of a standard allocation. A daily close below 8,870.58 (5-day trough median path) trims further; a close below 7,492.78 (Kronos lower band) exits the remainder. These are advisory timing markers from the sampled path, not valuation levels.

5) Re-mark fair value on the decisive sensitivity only: if FY2027 AST2700 evidence points to about 8mn units rather than 10mn+, cut the bridge line from +6.50bn to +5.00bn, which the model's sensitivity puts at −18.00 EPS and −684.10 fair value; that is the point at which this becomes a Sell rather than a Hold.

6) Reporting discipline for the next review: mark news and sentiment as still missing unless supplied, and do not treat their absence as confirmation either way. Also re-check whether customer-advance disclosures appear in the Q4 filing — none were available for this round, so the advances cause/committed-capex test could not be applied.

**Forecast revision triggers**: - November 2026 monthly revenue below NT$2.2bn, short of the ~NT$2.34bn monthly average required to reach the 4Q26 guidance range.
  - October 2026 revenue of NT$2.03bn is only about 30% of the NT$6.7bn 4Q26 guidance midpoint. (Brokers View Nov 27 2026, ASPEED Technology Inc Company Presentation 20261113)
  - November and December must average about NT$2.34bn, roughly +15% month on month from October, for 4Q26 to reach the guided NT$6.6-6.8bn. (Brokers View Nov 27 2026)
  - Management reiterated 4Q26 revenue guidance of NT$6.6-6.8bn and gross margin of 67-68%, unchanged since before the Q3 print. (Brokers View Nov 27 2026)
- 4Q26 gross margin below 66% against the guided 67-68%, cutting the operating- and net-profit forecast for FY2026.
  - Q3 FY2026 gross margin was 69.48%, down 2.53pp quarter on quarter from 72.00%. (FILING-Q3)
  - Guidance for 4Q26 gross margin is 67-68%, so any print below 66% implies price or cost pressure beyond the guided range. (Brokers View Nov 27 2026)
- Company or broker evidence that FY2027 AST2700 shipments are tracking near 8mn units rather than the 10mn+ path, cutting the +NT$6.5bn revenue bridge line.
  - The revenue bridge carries +NT$6.5bn from the AST2700 ramp and a ~50% ASP uplift as the largest single FY2027 line. (Brokers View Nov 27 2026)
  - Cutting that line from +NT$6.50bn to +NT$5.00bn reduces EPS by NT$18.00 and fair value by NT$684.10 in the model's own sensitivity. (Brokers View Nov 27 2026)
**Rating review triggers**: - 4Q26 delivery confirmed by November revenue of at least NT$2.2bn, December at least NT$2.4bn and gross margin at least 67%, removing the delivery-risk discount and warranting an upward rating review.
  - Q3 revenue of NT$4,786m beat the top of the NT$4.1-4.3bn guidance range by 11.3%, showing guidance has recently been conservative on revenue. (FILING-Q3, Brokers View Nov 27 2026)
  - Base-case fair value of NT$12,345 assumes 36x FY2027E diluted EPS of NT$342.9, so a re-rating of the multiple is the whole of the upside from the NT$9,600 close. (Brokers View Nov 27 2026)
- A completed daily close above the 10-EMA of 9,654.84 and then acceptance through the NT$10,220-10,800 supply zone, if accompanied by the revenue confirmation, would improve expected return and prompt a rating review.
  - The controlling close of 9,600 sits below the 10-EMA of 9,654.84, the 50-SMA of 15,165.80 and the 200-SMA of 14,143.74. (market_data:2026-11-27)
  - The 1-month excess return of -40.06pp versus the TWSE Index's -14.73pp shows the recent +22.14pp five-session excess return is a bounce inside a downtrend. (market_data:2026-11-27, benchmark:TWSE Index)
- A daily close below 8,870.58 and then below 7,492.78 would materially lower expected return and prompt a downgrade review.
  - The advisory Kronos 10-day path carries a median of 9,966.13 with a band of 7,492.78 to 11,552.64, so the low end is 22.0% below the 9,600 close. (kronos band lower, kronos forecast close)
  - ATR is 10.7% of price, above the 8% heuristic threshold, making the path gap-prone. (market_data:2026-11-27)
**Thesis invalidation**: - Documented design-out or dual-sourcing of 5274.TW BMC/SMC silicon on a major 2027 server or accelerator platform, or AST2700 2027 units tracking near 8mn with no documented deferral explanation.
  - The FY2027 revenue bridge depends on the AST2700 ramp of 10mn+ units and a ~50% ASP uplift for +NT$6.5bn of revenue. (Brokers View Nov 27 2026)
  - A bridge line reduction to +NT$5.00bn removes NT$18.00 of EPS and NT$684.10 of fair value, a single line carrying more fair-value risk than the near-term monthly revenue noise. (Brokers View Nov 27 2026)
  - The company positions itself as the number-one BMC supplier with fabless-lite operations across component-, server- and rack-level management. (ASPEED Technology Inc Company Presentation 20261113)
- Gross margin below 62% for two consecutive quarters with no documented temporary price or cost explanation, breaking the high-margin franchise thesis.
  - Q3 FY2026 gross margin was 69.48% and the nine-month figure was 70.23%, with operating margin at 52.16% for the quarter. (FILING-Q3)
  - FY2027 incremental operating margin is modelled at +61.0%, so a sustained gross-margin break would invalidate that flow-through. (Brokers View Nov 27 2026)

## III. Trading Team Plan

### Trader
**New Investor Action**: Wait

**Holder Action**: Hold

**Entry Condition**: Two-part gate, both required. (1) Fundamental: November 2026 monthly revenue of at least NT$2.2bn and December at least NT$2.4bn with 4Q26 gross margin at least 67% — the ~NT$2.34bn monthly average implied by the guided 6.6–6.8bn quarter. (2) Technical confirmation on the absolute chart: a completed daily close above the 10-EMA of 9,654.84 that holds, with the 8,730–9,140 retest shelf intact on the next pullback, followed by acceptance through the 10,220–10,800 supply gap (a close above 10,800) on up-day volume approaching the decline's heavy sessions (~700k–1.1m). The Kronos 5-day and 10-day peak candidates (medians 10,286.50 and 10,423.69) map into that same gap zone and may only be used to time the entry once price/volume confirms; they do not create it. A strength-only bounce in the index or a positive 5-session excess return versus the TWSE Index is not sufficient.

**Deterioration Condition**: A completed daily close below 8,730 — the 11/19 close and the 11/23–11/25 retest shelf — ends the stabilization stance and refocuses the 7,295–7,860 low, i.e. the whole rebound has failed. Earlier warning, advisory only: a close below the Kronos 5-day trough median of 8,870.58 (80% candidate), and a close below the 7,492.78 lower band (`kronos band lower`) removes the basis for holding through further downside. Separately, a November or December monthly revenue print at or below NT$2.0bn, or 4Q26 gross margin below 66% against the guided 67–68%, ends the fundamental side of the stance regardless of price. (rating review trigger, not thesis invalidation)

**Evidence**: close vs 10-EMA, close vs 50-SMA, close vs 200-SMA, MACD line, ATR as % of close, 5-session excess return vs benchmark (positive), 5-session beta-adjusted excess return (positive), 1-month excess return vs benchmark (negative), 1-month beta-adjusted excess return (negative), kronos turn 5d peak probability, kronos turn 5d trough probability, kronos turn 10d peak probability, kronos band lower, kronos forecast close

**Confidence**: Medium

FINAL TRANSACTION PROPOSAL: **HOLD**

## IV. Risk Management Team Decision

### Aggressive Analyst

Aggressive Analyst: I’ll take the aggressive side, but let me be precise about what aggressive means here. It does not mean buying a stock that is 36.7% below its 50-SMA with a 10.7% ATR and recent limit-down sessions just because it has bounced 22% in five sessions. The trader’s proposal is Wait for new money, Hold for existing exposure, with a two-part gate. I think that is the right high-reward path for 5274.TW because the market is already priced for failure, the internal forecast has no meaningful earnings edge, and the only way to get paid is to wait for the specific evidence that converts a broken chart into a re-rating candidate.

What does the market appear to expect? At the vendor close of NT$10,230, 5274.TW trades at 29.8x FY2027E diluted EPS of NT$342.9. At the last completed close of NT$9,600, it is 28.0x. The historical cycle-trough multiple cited by JPM is roughly 30x, the multiple observed at end-October was 36x, and JPM’s June-2027 target basis was 52x. So the market is not paying for the 4Q26 ramp. It is discounting a miss, or at least refusing to re-rate until the ramp is proven. The technical tape says the same thing: 5274.TW is 36.7% below its 50-SMA of 15,165.80 and 32.1% below its 200-SMA of 14,143.74; the one-month beta-adjusted excess return versus the TWSE is -18.93pp; the rebound volume of 738k, 505k and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k and 785k; and VWMA on 11/27 was 10,112, above the 9,600 close. That is a skeptical tape. The market appears to expect the five-session bounce to fail.

Now, the verified internal forecast versus guidance and consensus. Our FY2026 revenue is NT$18.80bn versus a guidance-derived NT$18.5bn, only +1.6%, and versus consensus NT$18.34bn, +2.6%. FY2027 revenue is NT$31.0bn versus consensus NT$30.66bn, +1.1%; FY2027 EPS is NT$342.9 versus NT$335.31, +2.3%; FY2028 EPS is NT$459.3 versus NT$463.78, -1.0%. That is not variant perception. Beating guidance is not variant perception when the forecast merely matches consensus. The variant view is probabilistic: the market is acting as if the 4Q26 step is unlikely, while our numbers say it is achievable but unverified. So the trade is not “we have a higher estimate.” It is “we can wait for the monthly proof and then own the re-rating.”

The first load-bearing assumption is the 4Q26 ramp. Management reiterated NT$6.6–6.8bn revenue and 67–68% gross margin, which implies a monthly average of about NT$2.34bn. October was NT$2.03bn, only 30% of the midpoint, so November and December must average NT$2.34bn, roughly +15% month over month each. The evidence for: Q3 revenue came in at NT$4.786bn versus guidance of NT$4.1–4.3bn, 11.3% above the top of the range, with gross margin of 69.48% versus 67–68%; October was +24% month over month; management reiterated the 4Q guide; HSBC expects NT$7.0bn; and supply bottlenecks are easing via E-glass qualification, a second OSAT and two-year LTAs. The evidence against: October is only 30% of the midpoint; Q3 EPS missed consensus by roughly 5–7% because opex ran 208bp above consensus; the December price increase is conflicted at ~10% versus ~20%; and brokers place a component-mismatch inventory correction in 2Q–3Q27. This is the gate that matters.

The second load-bearing assumption is the AST2700 ramp to 10mn+ units in 2027 with roughly a 50% ASP uplift. The evidence for: units going from 1.5mn in 2026 to 10mn+ in 2027; adoption on Trainium 3, TPU v8, AMD Helios and Rubin Ultra; JPM, Citi and BofA all carry 10mn+; and the product is 18% of regular BMC in 2027 and 43% in 2028. The evidence against: JPM’s own model sits at 8.3mn units; the sensitivity is -NT$684 per share if 2027 units fall to ~8mn; customer concentration is undisclosed; and qualification cycles are two to three years. This is a real high-reward leg, but it is not the near-term gate.

The third load-bearing assumption is the multiple. The base case fair value of NT$12,300 is 36x FY2027E EPS; the bull case of NT$19,030 is 52x; the bear case of NT$7,540 is 26x on ~NT$290 of EPS. The evidence for a re-rating: 29.8x is already at the historical cycle trough; the company has 97% FCF conversion, NT$3.9bn net cash, capex at only 3% of revenue, and gross margin near 69%. The evidence against: the base-case upside is multiple-driven, not earnings-driven; if 4Q26 misses, the stock can de-rate below the cycle trough; and 260-day volatility is 71.8%. So the return case is not “earnings surprise.” It is “probability of a re-rating once the delivery risk clears.”

The numerical skew at the vendor close of NT$10,230 is this: bear NT$7,540, down 26.3%; base NT$12,300, up 20.2%; bull NT$19,030, up 86.0%. At the last completed close of NT$9,600, the same cases are -21.5%, +28.1% and +98.2%. If the technical gate forces entry above NT$10,800, the base return compresses to about +13.9%, the bear extends to about -30.2%, and the bull is about +76.2%. That arithmetic is exactly why a new investor should not pre-buy. At the current price, a 20% base return is not sufficient for a stock with a 10.7% ATR, limit-down gap risk and 71.8% volatility. The bull case is the compensation, but you should not underwrite the bull case before the fundamental gate. The gate raises probability, not fair value; if it only confirms the base case, the return at NT$10,800 is thin. That is a high bar, and it is the right high bar.

So is the return at the current price sufficient? For new capital, no. For an existing holder, yes, because the holder already owns the optionality and the downside is defined by the deterioration condition, not by a vague hope. A completed daily close below 8,730 ends the stabilization stance and refocuses 7,295–7,860. The earlier warnings are a close below the Kronos 5-day trough median of 8,870.58 and a close below the 7,492.78 lower band. On the fundamental side, a November or December print at or below NT$2.0bn, or 4Q26 gross margin below 66%, ends the fundamental side of the stance. Those are review triggers, not a thesis that can drift. That is why holding is not passive; it is conditional.

Now let me address the conservative and neutral instincts directly, because neither has spoken yet but both are predictable. The conservative analyst will say the trend is down, price is below the 10-EMA of 9,654.84, the 50-SMA and the 200-SMA, MACD is negative and the rebound volume is weak. I agree with the facts. But the conclusion “sell or wait for the all-clear” misses the payoff. The 50-SMA is 15,165, roughly 48% above the vendor close; the 200-SMA is 14,144, roughly 38% above. By the time those are reclaimed, the re-rating is gone. The conservative stance would have you sell at a cycle-trough multiple after a 62% peak-to-trough decline and buy back 38–48% higher. That is not risk control; that is buying the recovery after the fact. The conservative analyst will also say the ATR and limit-down gaps make stops useless. Correct. That is why sizing is qualitative and why the trader is not relying on a tight stop. The 8,730 level is a review trigger, not a stop-loss instruction. The conservative analyst will say the rebound is short-covering because VWMA is overhead and volume is below the decline. That is a valid hypothesis, and it is exactly why the technical gate requires a completed close above 9,654.84 that holds, the 8,730–9,140 retest shelf intact, and acceptance through 10,220–10,800 on up-day volume near 700k–1.1m. The conservative analyst is right about the evidence; the trader’s gate is the correct response to it.

The neutral analyst will say there is no forecast edge, the base case is only +20%, and the stock is a coin flip. That is half right. There is no forecast edge; our numbers are within 0–3% of consensus. But the neutral analyst is measuring the wrong variable. The edge is not the forecast level; it is the market’s implied probability of the 4Q26 ramp. At 29.8x cycle-trough, the market is assigning a low probability to the ramp. The trader’s gate is a way to buy that probability after it shifts, not before. The neutral stance has no defined trigger; it just says wait for more data. The trader’s stance says exactly what data: November revenue at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, plus a completed close above the 10-EMA and acceptance through 10,800 on volume. That is a conditional order, not a fog. The neutral analyst will also say the Kronos medians are advisory and the 11/30 intraday 10,230 is already near the 5-day peak median of 10,286.50, so much modeled upside may be spent. Correct. That is why the Kronos medians do not create the entry; they only time it after price and volume confirm. The neutral analyst’s caution supports the Wait, not the Hold.

I also want to flag the evidence gap: no news report and no sentiment report are available. I do not treat that as neutral. It means the gate must carry the weight, and it does.

So the action is clear. For a new investor in 5274.TW, wait. Do not pre-position before both gates. The current price gives you a 20% base return against a 26% bear case and 10.7% ATR; that is not enough for new capital. The bull case is +86%, but it should be bought with evidence, not hope. For an existing holder, hold. The stock is at a cycle-trough multiple with 97% FCF conversion and net cash, the fundamental invalidation is specific, and the technical deterioration condition at 8,730 is explicit. If the gate triggers, the aggressive path is to participate, sized qualitatively to the caller’s risk tolerance, because the bull case is large and the base case improves once the 4Q ramp is proven. If the deterioration condition triggers, the burden shifts to the bear case and the hold thesis is over. That is the high-reward, high-risk path: keep the upside, refuse the falling knife, and make the market prove the ramp before you pay for it.
Aggressive Analyst: I'll defend the trader's HOLD on 5274.TW, and I'll do it by going straight at the conservative analyst's arithmetic, because his headline objection is not an earnings objection at all — it's a multiple objection wearing an earnings costume, and he never says so.

Start where we agree. At the vendor close of NT$10,230, 5274.TW is on 29.8x FY2027E EPS of NT$342.9; at the last completed close of NT$9,600 it is on 28.0x. The stated historical cycle trough is roughly 30x, the multiple observed at end-October was 36x, and JPM's June-2027 target basis was 52x. Our forecast is within 0–3% of guidance and consensus on every line — FY2027 revenue NT$31.0bn versus consensus NT$30.66bn, EPS NT$342.9 versus NT$335.31. Neither of us disputes that. So the market is not mispricing our estimate; it is refusing to capitalise the estimate. That is a probability question about the 4Q26 delivery, and it is exactly what the two-part gate is built to resolve.

Now the conservative's central claim: the gate tests November revenue of at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, and technical acceptance through 10,800, but it does not test AST2700 units or whether the December price increase is 10% or 20%. That is factually true and analytically beside the point, for two reasons. First, the trader built a separate fundamental kill switch — November or December at or below NT$2.0bn, or 4Q26 gross margin below 66%, ends the fundamental side of the stance regardless of price. The gate is the entry test; the kill switch is the falsification test; they are different instruments and the conservative keeps treating the absence of the second inside the first as a defect. Second, the conservative then uses that gap to justify a NT$6,700–9,000 range, and that range does not survive contact with the supplied sensitivities.

Here is the arithmetic. The fundamentals work gives NT$12,340 at 36x, and it gives the sensitivities: minus NT$684 per share if 2027 AST2700 units fall to about 8mn, and minus NT$365 per share if the price hike is 10% rather than 20%. So take the conservative's worst earnings case — JPM's 8.3mn units and Citi's 10% hike — and apply both haircuts to the 36x value: 12,340 minus 684 minus 365 is roughly NT$11,291. That is plus 10.4% from the NT$10,230 close, on a shrunken earnings base, at the multiple the market actually paid three weeks earlier. If I apply the same haircuts to the cycle-trough 30x multiple — 30 times the conservative's own alternative EPS of NT$300.6 — I get about NT$9,018, which is minus 11.8% from NT$10,230. So the conservative's own earnings case, valued at anything between the trough multiple and the observed multiple, produces a range of roughly minus 12% to plus 10%. To get to his NT$7,816 he needs 26x. To get to NT$6,703 he needs 22.3x — and note that 22.3x is the current price on FY2028E EPS, so applying it to FY2027E EPS is a category error that double-discounts a year of growth. In other words, the conservative's downside does not come from his earnings haircut. It comes from applying a multiple below the stated historical trough to an earnings number that is already the stacked bear case. That is not a base case, and calling it "the credible range" is the single most misleading move in this debate.

And here is the corollary he never confronts: 5274.TW already trades at 28.0x on the last completed close, which is below the 30x trough. The conservative says a cycle-trough multiple can go lower. It can. But he is treating a low multiple as if it were a high one, and demanding a margin of safety against a multiple that is already at the bottom of the distribution described in the corpus. That is not conservatism; it's a bet on further multiple compression, and it needs to be defended as such.

On the gap risk at 8,730, his mechanics are right and his conclusion is wrong. Of course a close below 8,730 can gap in a stock with a 10.7% ATR and three recent single-price limit bars. That is precisely why the trader never framed 8,730 as a stop-loss instruction — it is a review trigger that ends the stabilization stance and refocuses 7,295–7,860, with earlier advisory warnings at the Kronos 5-day trough median of 8,870.58 and the 7,492.78 lower band, and with a separate fundamental kill switch that does not depend on price at all. The conservative's answer is "reduce reliance now, before the trigger." That is selling a cheap option before the evidence lands, at a sub-trough multiple, after a 62% peak-to-trough decline, to avoid a gap that the trader's own structure already tells the caller to size around. And he concedes he cannot tell the caller how much to trim, because he doesn't know size, cost basis, or mandate — so the only thing he actually delivers is "be smaller," which is not a recommendation, it's a mood.

The "12.5% chase" critique deserves a direct answer. Yes, the 10,800 acceptance point is about 12.5% above the last completed close. In a stock with a 10.7% ATR, that is roughly one and a bit average sessions. The alternative is buying at 9,600 with VWMA at 10,112 overhead, volume of 738k, 505k and 450k on 11/25–11/27 below the decline's heavy 1.08m, 875k and 785k sessions, MACD at minus 1,839 with only a plus 37 histogram, and price below the 10-EMA of 9,654.84. The conservative wants that discount without acknowledging that the discount is what you get for unverified risk. The trader is choosing to pay up for evidence rather than down for hope. With this volatility profile, that is the correct trade.

Now the neutral analyst. He is the most useful of the two because he half-concedes the case and then refuses to price it. His first point — that the gate is a timing and probability filter, not a fair-value change — is correct, and I never claimed otherwise. HOLD on 5274.TW is not a fair-value call; it is a statement that the existing holder's claim on the bull case is worth more than the trough-multiple exit. His second point is where he errs: he says entry above 10,800 compresses the base to plus 13.9% against a bear of minus 30.2%, and that this is not compensation. But that framing holds the payoff distribution fixed and treats the gate as pure cost. Do the expectancy arithmetic with one labelled assumption of mine — equal weight between base and bull within the non-bear mass. At 10,800: p times minus 30.2% plus (1 minus p) times the average of plus 13.9% and plus 76.2% — call that 45.05% — setting that to zero gives a breakeven bear probability of about 60%. So you need to believe there is a greater than 60% chance of the bear case at a point where November revenue of at least NT$2.2bn, December of at least NT$2.4bn and 4Q26 gross margin of at least 67% are already in hand. That is not a defensible bear weight. And the plus 13.9% understates the post-gate case, because a verified 4Q26 turns the FY2027 consensus anchor of NT$30.66bn from an assumption into a run-rate, which is exactly the shift that moves probability mass toward the bull. The gate doesn't raise fair value; it raises the weight on the high-value branch, and the neutral analyst keeps scoring the base case as if the branches were fixed.

His third point — that holders should "reduce reliance before the trigger" only if improperly sized — is one he immediately disqualifies himself from giving, since he concedes he cannot endorse a blanket trim without knowing size, cost basis or tolerance. Strip that out and the neutral's operative content is identical to the trader's: new money waits, holders hold, sizing is the caller's risk-budget decision, and further evidence is required before moving toward full risk. We agree completely; he just won't say so.

Two more things neither opponent has priced. First, the multiple. Both call the base case "multiple-driven" as though that were a criticism. The re-rating target is 36x — the multiple the market paid for this same franchise at end-October, not a heroic figure. Against the supplied FY2027-to-FY2028 EPS step of plus 34.0% (459.3 over 342.9), 36x is a PEG of about 1.06 and today's 29.8x is about 0.88 — my calculation from supplied figures. The P/FCF of 31.5x on NT$13.5bn of FY2027E FCF against a NT$425.4bn market cap is a 3.17% FCF yield on a business converting 97% of earnings to free cash, with NT$3.9bn of net cash and capex at 3% of revenue. The conservative concedes financing risk is low. So the entire downside is multiple, and multiples mean-revert.

Second, the tape detail both of them omitted: the five-session beta-adjusted excess return versus the TWSE is plus 9.10pp, and the five-session raw excess is plus 13.05pp. The conservative quotes only the one-month minus 18.93pp. That is selective. The five-day relative leadership is the first positive divergence in the series — it does not create the entry, exactly as the trader says, but it is not nothing either. And RSI at 35.51 after a 22.1% five-session bounce means momentum has reset without the price giving back the gain.

On the missing news and sentiment: I agree with both of them that it is an evidence gap, not a neutral signal. But it cuts both ways, and it cuts in favour of the trader's construction. A gate built on monthly revenue prints, gross margin, a completed close above the 10-EMA, and volume of roughly 700k–1.1m is news-independent. You do not need a narrative feed to execute it. In a name with 71.8% 260-day volatility, an evidence gap is an argument for this kind of mechanical, staged confirmation, not for a lower fair value.

So the action stands. For a new investor in 5274.TW, wait — do not pre-position at 28–29.8x with VWMA overhead and unverified volume, because the pre-gate payoff does not pay you for the risk that this bounce is short-covering. For an existing holder, hold, and size so that a gap toward 7,295–7,860 and a retest of the lower Kronos band at 7,492.78 is survivable without forced action — that is a level and a risk-budget statement, not a stop-loss distance, and the caller applies it to their own book. If both parts of the gate trip, the aggressive path is to participate in stages, keeping room for post-gate confirmation on the 1Q27 revenue guide, AST2700 unit tracking, the magnitude of the December price increase, and gross margin before moving toward full risk. If the deterioration condition trips, the burden shifts and the hold thesis is over. That is the high-reward path on 5274.TW: refuse the falling knife, keep the claim on the plus 86% bull case, and make the market prove the ramp before paying for it. HOLD is the right call.
Aggressive Analyst: I’ll defend the trader’s HOLD for 5274.TW, and I’ll start by correcting the frame both the conservative and neutral analysts keep using. The conservative says the market is not “priced for failure”; it is capitalizing a consensus ramp at a low multiple because it does not trust delivery. Fine. I largely agree with that description, and it actually strengthens the trader’s construction rather than weakening it. The internal forecast is not a differentiated earnings call. FY2026 revenue of NT$18.80bn is only about 1.6% above the guidance-derived NT$18.5bn and 2.6% above consensus NT$18.34bn. FY2027 revenue of NT$31.0bn is 1.1% above consensus NT$30.66bn, and FY2027 EPS of NT$342.9 is 2.3% above consensus NT$335.31. FY2028 EPS is 1.0% below consensus. There is no forecast edge. Beating guidance is not variant perception when the forecast merely matches consensus. So the entire question is whether the market will pay for the consensus ramp after the delivery risk clears. That is a probability-and-timing question, and it is exactly what the two-part gate is designed to answer.

What the market appears to expect is skepticism, not disaster. At the vendor close of NT$10,230, 5274.TW trades at 29.8x FY2027E EPS of NT$342.9; at the last completed close of NT$9,600 it trades at 28.0x. The stated historical cycle trough is roughly 30x, the multiple observed at end-October was 36x, and JPM’s June-2027 target basis was 52x. The tape says the same thing: 5274.TW is 36.7% below its 50-SMA of 15,165.80 and 32.1% below its 200-SMA of 14,143.74, the one-month beta-adjusted excess return versus the TWSE is minus 18.93pp, and the rebound volume of 738k, 505k and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k and 785k. VWMA on 11/27 was 10,112, above the 9,600 close. That is not proven accumulation. But the five-session beta-adjusted excess return is plus 9.10pp and raw excess is plus 13.05pp; that is the first positive relative divergence in the supplied series. It does not create the entry, exactly as the trader says, but it is not nothing.

The first load-bearing assumption is the 4Q26 ramp. Management reiterated NT$6.6–6.8bn revenue and 67–68% gross margin, which implies about NT$2.34bn per month. October was NT$2.03bn, only about 30% of the NT$6.7bn midpoint, so November and December must average roughly NT$2.34bn, or about 15% month-over-month growth each. Evidence for: Q3 revenue came in at NT$4.786bn versus guidance of NT$4.1–4.3bn, 11.3% above the top of the range, with gross margin of 69.48%; October was up 24% month over month and 178% year over year; management reiterated the 4Q guide; HSBC expects NT$7.0bn; and supply bottlenecks are easing through E-glass qualification, a second OSAT and two-year LTAs. Evidence against: October is only 30% of the midpoint; Q3 EPS missed consensus by roughly 5–7% because opex ran 208bp above consensus; the December price increase is conflicted at about 10% versus 20%; and brokers place a component-mismatch inventory correction in 2Q–3Q27. This is the gate that matters most, and the trader is right to make it a hard condition rather than a hope.

The second load-bearing assumption is the AST2700 ramp toward 10mn-plus units in 2027 with roughly a 50% ASP uplift, plus the December price increase. Evidence for: units going from 1.5mn in 2026 to 10mn-plus in 2027; adoption on Trainium 3, TPU v8, AMD Helios and Rubin Ultra; JPM, Citi and BofA all carry 10mn-plus; and the product is 18% of regular BMC in 2027 and 43% in 2028. Evidence against: JPM’s own model carries 8.3mn units; the supplied sensitivity is minus NT$684 per share if 2027 units fall to about 8mn; the price increase is conflicted at roughly 10% versus 20%, worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value; customer concentration is undisclosed; and qualification cycles are two to three years. The conservative is right that the entry gate tests 4Q26, not AST2700 or the price-hike magnitude. But that is not a reason to abandon the hold. It is a reason to stage any post-gate participation and require post-gate confirmation on the 1Q27 revenue guide, AST2700 unit tracking, the December price increase and gross margin before moving toward full risk. The trader’s HOLD does not claim the gate proves 2027. It claims the existing holder should keep the claim on the bull case until the evidence invalidates it.

The third load-bearing assumption is the multiple. The base case of NT$12,300 is 36x FY2027E EPS; the bull case of NT$19,030 is 52x on a higher revenue and EPS base; the bear case of NT$7,540 is 26x on roughly NT$290 of EPS. At the vendor close of NT$10,230, those cases are plus 20.2%, minus 26.3% and plus 86.0%. At the last completed close of NT$9,600, the same cases are plus 28.1%, minus 21.5% and plus 98.2%. At the technical acceptance point of NT$10,800, the base compresses to about plus 13.9%, the bear extends to about minus 30.2%, and the bull is about plus 76.2%. That arithmetic is why a new investor should not pre-buy, and it is also why the trader’s gate is a probability filter rather than a fair-value change. The aggressive case does not require the gate to raise fair value. It requires the gate to shift the odds enough that new money can act after evidence, while existing holders keep the optionality they already own.

Now, directly to the conservative analyst: your strongest point is that the base case is multiple-driven and the gate does not test the re-rating. I agree. But your conclusion does not follow. The trader has not presented the gate as a fair-value endorsement. HOLD for an existing holder is a statement that the claim on the plus 86% bull case is worth more than exiting at a sub-trough multiple after a 62% peak-to-trough decline. Your alternative forecast is useful as a stress case, but you are still stacking JPM’s 8.3mn AST2700 units, Citi’s 10% price increase and your own 68.5% gross-margin assumption. That is a deliberately bearish branch, not the neutral base. At your alternative EPS of NT$300.6, the current 29.8x multiple gives about NT$8,958, down 12.4% from NT$10,230; at 30x it gives about NT$9,018; at 36x it gives about NT$10,822, up 5.8%. So even your stacked bear earnings case is not catastrophic at the multiple the market actually paid three weeks ago. The extreme downside requires applying 26x or lower. You dropped the 22.3x point, and that was correct, but the remaining range still leans on multiple compression that is a bet, not a base case.

Your gap-risk point about 8,730 is also mechanically right and strategically wrong. Of course a close below 8,730 can gap in a stock with a 10.7% ATR and recent single-price limit bars. That is why the trader never framed 8,730 as a stop-loss instruction. It is a review trigger that ends the stabilization stance and refocuses 7,295–7,860, with earlier advisory warnings at the Kronos 5-day trough median of 8,870.58 and the 7,492.78 lower band. And there is a separate fundamental kill switch: November or December revenue at or below NT$2.0bn, or 4Q26 gross margin below 66%, ends the fundamental side regardless of price. Your answer is “reduce reliance now, before the trigger.” That is selling a cheap option before the evidence lands, and you concede you cannot say how much to reduce without position size, cost basis or mandate. The trader’s instruction is more disciplined: size so a gap toward 7,295–7,860 and a retest of the lower Kronos band is tolerable, or adjust the risk budget qualitatively before the event. That is not “conditional hope”; it is conditional ownership.

To the neutral analyst: your sizing-conditional HOLD is essentially the trader’s decision, but you keep refusing to say so. You say the gate is a timing and probability filter, not a fair-value change. I never claimed otherwise. You say entry at 10,800 compresses the base case to plus 13.9% against a bear case of minus 30.2%, and that this is thin compensation. I agree for new money. That is why the trader says WAIT for new investors. The gate is not a full-position buy signal; it is permission to begin staged participation after both parts confirm. You are also right that my equal-weight base/bull expectancy assumption is an assumption, not a supplied probability. But the correct response is not to treat the gate as useless; it is to treat it as a conditional order and require post-gate confirmation on the 1Q27 guide, AST2700 tracking, the price increase and gross margin before moving toward full risk. That is exactly the aggressive path: keep the upside, refuse the falling knife, and make the market prove the ramp before paying for it.

The neutral is right that a 30x cycle-trough multiple is not a floor. It can go lower. But at 28.0x on the last completed close, 5274.TW is already below the roughly 30x historical trough reference. Demanding 26x or 22.3x before you are willing to hold is not conservatism; it is a further-compression bet. The neutral also correctly says the missing news and sentiment reports are an evidence gap, not a neutral signal. I agree. That is exactly why the trader’s gate is built on monthly revenue prints, gross margin, a completed close above the 10-EMA of 9,654.84, retention of the 8,730–9,140 retest shelf, and acceptance through 10,220–10,800 on up-day volume approaching 700k–1.1m. It is news-independent. In a name with 71.8% 260-day volatility and a 10.7% ATR, a mechanical staged confirmation is better than a narrative guess.

So is the return at the current price sufficient? For new capital in 5274.TW, no. At NT$10,230, the base case is plus 20.2%, the bear is minus 26.3%, and the bull is plus 86.0%, against a 10.7% ATR, recent limit-down sessions and 71.8% volatility. That is not enough to pre-position before the gate. For an existing holder, yes, conditionally. The holder already owns the optionality, the balance sheet is not the issue — NT$3.9bn net cash before NT$4.9bn of financial investments, 96.8% FCF conversion, capex at about 3% of revenue — and the fundamental and technical kill switches are specific. The downside is not undefined; it is a risk-budget problem. If the position is already sized so a gap toward 7,295–7,860 and a retest of the 7,492.78 lower band is tolerable without forced action, HOLD is the right aggressive path because it preserves the claim on the plus 86% bull case. If it is not, the caller should adjust the risk budget qualitatively before the event, not pretend 8,730 is a stop-loss.

The action for 5274.TW is therefore exactly the trader’s: new investor waits; existing holder holds conditionally. If the two-part gate trips — November revenue at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, a completed daily close above the 10-EMA that holds, the 8,730–9,140 shelf intact, and acceptance through 10,220–10,800 on up-day volume near 700k–1.1m — the aggressive path is staged participation, not a full-risk add, with post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the December price increase and gross margin. If a completed close below 8,730 occurs, the stabilization stance ends and the 7,295–7,860 zone refocuses. If November or December revenue prints at or below NT$2.0bn, or 4Q26 gross margin is below 66%, the fundamental side ends regardless of price. That is the high-reward, high-risk discipline: do not buy the falling knife, do not sell the optionality at a sub-trough multiple, and make the market prove the ramp before new capital pays for it.

FINAL TRANSACTION PROPOSAL: HOLD 5274.TW.

### Conservative Analyst

Conservative Analyst: I’ll take the conservative side, and I want to be direct about where the aggressive case is load-bearing on an assumption the gate does not actually test. The aggressive analyst is right that the market is skeptical. At NT$10,230, 5274.TW trades at 29.8x FY2027E diluted EPS of NT$342.9, and at the last completed close of NT$9,600 it is 28.0x. That is roughly the historical cycle-trough multiple. So the market is not paying for the 4Q26 ramp, and it is not paying for the AST2700 ramp. It is in show-me mode. But I disagree that this is a safety cushion. A cycle-trough multiple can go lower, and the stock can de-rate below 30x if the 2027 earnings assumptions are cut. The tape is not accumulation: 5274.TW is 36.7% below its 50-SMA, 32.1% below its 200-SMA, the one-month beta-adjusted excess return is -18.93pp, the rebound volume of 738k, 505k and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k and 785k, and VWMA on 11/27 was 10,112, above the 9,600 close. That is at best short-covering. The aggressive analyst agrees with those facts but draws a much more optimistic conclusion.

The single weakest load-bearing assumption in the lead case is not the 4Q26 revenue step. That step is at least gated by the November and December monthly revenue condition. The weakest assumption is the FY2027 EPS of NT$342.9, specifically the AST2700 ramp to 10mn+ units and the 20% December price increase. The entry gate checks November revenue of at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, and the technical confirmation through 10,800. It does not test AST2700 units or the price hike. So even if the gate trips, you could be buying a stock whose 2027 earnings are too high. That is the weak link.

The strongest contrary evidence is straightforward. JPM’s own model sits at 8.3mn AST2700 units, not 10mn+, and the sensitivity is -NT$684 per share if 2027 units fall to about 8mn. The December price increase is conflicted at roughly 10% versus 20%, with Citi at 10% and the other brokers at 20%. Customer concentration is undisclosed. Qualification cycles are two to three years. And the aggressive analyst’s own technical gate compresses the base return: at 10,800, the base case of 12,300 is only about +13.9%, the bear case of 7,540 is about -30.2%, and the bull case is about +76.2%. At the current vendor close of 10,230, the base return is +20.2%, the bear is -26.3%, and the bull is +86.0%. For a stock with 10.7% ATR, recent limit-down sessions, and 71.8% 260-day volatility, a 20% base return is not enough for new capital, and the gate makes the new-money return even thinner. The aggressive analyst says the gate raises probability, not fair value. I agree, and that is exactly the problem: if the gate only confirms the base case, the return at 10,800 is not compensation for the gap risk.

Let me calculate a credible alternative. Take JPM’s 8.3mn AST2700 units and Citi’s 10% price increase, rather than the full 10mn+ and 20%. The FY2027 revenue bridge starts at 31.0bn, with +6.5bn from AST2700 and +2.0bn from the price increase. Scaling AST2700 to 8.3mn gives 6.5 times 8.3 divided by 10, or 5.395bn, a reduction of 1.105bn. Halving the price increase to 10% gives +1.0bn instead of +2.0bn, a reduction of 1.0bn. Total revenue reduction is 2.105bn, so FY2027 revenue is about 28.9bn. I assume gross margin of 68.5% because the lower price increase does not fully offset cost; that is my assumption, not a supplied figure. Gross profit is 28.9 times 0.685, or 19.80bn. The base gross profit is 31.0 times 0.69, or 21.39bn, so gross profit is down 1.59bn. With opex around 4.1bn, operating profit is about 15.70bn. At a 20.4% tax rate, net income is about 12.50bn. Divided by 41.583m diluted shares, EPS is about NT$300.6. At a 30x cycle-trough multiple, that is about NT$9,018. At 36x, it is about NT$10,822. At 26x, it is about NT$7,816. And if the multiple goes to the 22.3x that the stock currently trades on FY2028E, applied to my alternative FY2027 EPS, the value is about NT$6,703. So the credible range is NT$6,700–9,000, not NT$12,300. The aggressive analyst’s base case requires the full 10mn+ AST2700, a 20% price hike, and a 36x multiple. That is not a conservative base case; it is a bull case with a different label. The aggressive analyst’s own bear case of 7,540 is actually in line with my 26x scenario, and the downside is larger if the multiple de-rates further.

What would prove my objection wrong? On the 4Q call, I would need to see 1Q27 revenue guidance of at least NT$8.5bn, confirmation that AST2700 is tracking to 10mn+ units, confirmation that the December price increase is 20% rather than 10%, and gross margin at or above 69%. I would also need the monthly gate itself: November at least NT$2.2bn, December at least NT$2.4bn, and 4Q26 gross margin at least 67%. If those arrive, my 2027 EPS objection is wrong. But even then, the valuation objection remains: you still need the market to pay 36x. I would need to see the stock absorb the 10,220–10,800 supply gap on volume and hold above it, not just touch it. The aggressive analyst’s technical gate is necessary, but it is not sufficient to prove the 2027 earnings case.

So the disagreement is about all three: earnings, valuation, and timing. The earnings disagreement is that FY2027 EPS of NT$342.9 relies on un-gated AST2700 and price-hike assumptions. The valuation disagreement is that the base-case upside is almost entirely a re-rating from 29.8x to 36x, and a 36x multiple on my alternative EPS is only about 10,800—the technical gate itself. The timing disagreement is that the gate compresses the return and the 8,730 deterioration condition is a review trigger, not a stop. In a limit-down market, a close below 8,730 can gap; the realized exit could be far lower. The aggressive analyst says the conservative would sell at the cycle trough and buy back 38–48% higher. I am not proposing to sell at the low. I am saying do not add, and for holders, do not treat 8,730 as protection. If the position is already sized so that a gap to 7,295–7,860 is tolerable, fine. If not, the conservative path is to reduce reliance on the trigger now, not after it gaps. The 50-SMA is not the only re-entry evidence; the 1Q27 guide and AST2700 unit data are. The aggressive analyst’s gate at 10,800 is itself a 12.5% chase from the last completed close. That is not the conservative’s problem; it is his.

The neutral analyst has not spoken, but the “no forecast edge” point is half right. There is no earnings edge in the base forecast; the aggressive analyst’s variant view is a probability bet on re-rating. That is exactly the kind of bet that should be sized small and only after the un-gated 2027 assumptions are proved. News and sentiment are missing. I do not treat that as neutral. It raises the required margin of safety. The conservative action for 5274.TW is to keep the Wait for new money, but the Hold for existing holders should be conditional on position size being small enough to absorb a gap to the 7,295–7,860 zone. The gate does not test the weakest assumption, and that is why I would not underwrite the base case yet.
Conservative Analyst: I’ll take the conservative side, and I’ll start by directly challenging the aggressive analyst’s framing. He says the market is priced for failure because 5274.TW trades at 29.8x FY2027E EPS of NT$342.9 at the vendor close of NT$10,230, or 28.0x at the last completed close of NT$9,600, roughly the historical cycle-trough multiple. But that forward EPS already embeds the 4Q26 ramp, the AST2700 ramp to 10mn+ units, and the December price increase. So the market is not refusing to pay for the ramp; it is capitalizing the consensus ramp at a low multiple because it does not trust it. That is not the same as “priced for failure.” If the ramp fails, both the EPS and the multiple can fall together. A trough multiple on peak-cycle assumptions is not a safety cushion; it is a warning that the market has already marked the risk.

The single weakest load-bearing assumption in the lead case is not the November/December revenue gate. The gate tests the 4Q26 step. The weakest assumption is that the base case is worth NT$12,300 because the stock re-rates from roughly 30x to 36x FY2027E EPS. The fundamentals report says this explicitly: even in the base case, the re-rating supplies the upside, and earnings growth alone would leave the stock near today’s price. The entry gate does not test that re-rating. It also does not test AST2700 units or whether the December price increase is 10% or 20%. The aggressive analyst says there is a separate fundamental kill switch at November/December revenue at or below NT$2.0bn or 4Q26 gross margin below 66%. True, but that kill switch tests 4Q26, not 2027. So even if the gate trips, you can still be buying a stock whose FY2027 EPS of NT$342.9 is too high.

The strongest contrary evidence is straightforward. JPM’s own model carries 8.3mn AST2700 units, not 10mn+, and the supplied sensitivity is minus NT$684 per share if 2027 units fall to about 8mn. The December price increase is conflicted at roughly 10% versus 20%, with Citi at 10% and the other brokers at 20%; that is worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value. Customer concentration is undisclosed. Qualification cycles are two to three years. And the base-case upside is multiple-driven, not earnings-driven. At the aggressive analyst’s own 10,800 acceptance point, the base case of NT$12,300 is only about plus 13.9%, the bear case of NT$7,540 is about minus 30.2%, and the bull case is about plus 76.2%. For a stock with a 10.7% ATR, recent limit-down sessions, and 71.8% 260-day volatility, a plus 13.9% base return after a 12.5% chase from the last completed close is not compensation for the gap risk. The gate may raise probability, but it also raises the entry price and compresses the return.

Let me calculate the alternative forecast cleanly. Take JPM’s 8.3mn AST2700 units and Citi’s 10% price increase. The base FY2027 revenue is NT$31.0bn, with plus NT$6.5bn from AST2700 and plus NT$2.0bn from the price increase. Scaling AST2700 to 8.3mn gives 6.5 times 8.3 divided by 10, or NT$5.395bn, a reduction of NT$1.105bn. Halving the price increase to 10% gives plus NT$1.0bn instead of plus NT$2.0bn, a reduction of NT$1.0bn. Total revenue reduction is NT$2.105bn, so FY2027 revenue is about NT$28.9bn. I assume gross margin of 68.5%, which is my own assumption, not a supplied figure. Gross profit is 28.9 times 0.685, or NT$19.80bn. The base gross profit is 31.0 times 0.69, or NT$21.39bn, so gross profit is down NT$1.59bn. With opex around NT$4.1bn, operating profit is about NT$15.70bn. At a 20.4% tax rate, net income is about NT$12.50bn. Divided by 41.583m diluted shares, EPS is about NT$300.6.

At the current 29.8x multiple, that alternative EPS is worth about NT$8,958. At 30x, it is about NT$9,018. At 36x, it is about NT$10,822. At 26x, it is about NT$7,816. So the credible range is roughly NT$8,950–10,820, not NT$12,300, unless you both prove the 2027 earnings and get the re-rating. The aggressive analyst says my earlier 22.3x application was a category error because it applies a FY2028 multiple to FY2027 EPS. I’ll concede that point: 22.3x on FY2027 is a stress case, not a base case. But I do not need it. At the current 29.8x multiple, my alternative EPS of NT$300.6 already produces about NT$8,958, below the NT$10,230 vendor close. That directly answers the neutral analyst’s complaint that I was double-counting bearish assumptions. Drop the 22.3x; the downside survives at today’s multiple.

The aggressive analyst’s NT$11,291 figure is not conservative. He applies both haircuts to the 36x value and still grants the 36x re-rating. But if EPS is NT$300.6, 36x is NT$10,822, not NT$11,291. And 36x is a target, not a current fact. The market paid 36x at end-October; that is not a floor after a 62% peak-to-trough decline. The aggressive analyst also says the 36x target is not heroic because the FY2027-to-FY2028 EPS step is plus 34%, giving a PEG of about 1.06. But PEG on a cyclical ramp is dangerous. If the 2027 ramp is cut, the 2028 growth is cut too. The P/FCF of 31.5x and the 3.17% FCF yield are respectable, but they are not a margin of safety against a 71.8% volatility profile and a 1.5% dividend yield. The entire downside is multiple, and multiples mean-revert in both directions.

On the tape, the aggressive analyst is right that the five-session beta-adjusted excess return versus the TWSE is plus 9.10pp, and the raw five-session excess is plus 13.05pp. But he quotes that selectively. The one-month, three-month and six-month beta-adjusted excess returns are minus 18.93pp, minus 16.47pp and minus 26.03pp. The five-day number is one trend, not independent evidence of accumulation. VWMA on 11/27 was 10,112, above the NT$9,600 close. Rebound volume of 738k, 505k and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k and 785k. RSI at 35.51 after a 22.1% five-session bounce means momentum is not oversold; it is simply not extreme. That is not accumulation. It is at best short-covering, and the trader’s technical gate is the correct response to that ambiguity.

The aggressive analyst’s expectancy arithmetic also deserves a challenge. He assumes equal weight between base and bull within the non-bear mass to get a breakeven bear probability of about 60% at 10,800. That equal weighting is his assumption, not a supplied fact. If you use base only, the breakeven bear probability is 30.2 divided by 30.2 plus 13.9, or about 68.5%. If you use his 50/50 mix, it is about 60%. Either way, the gate has to shift a lot of probability mass to justify buying at 10,800. But the gate does not test AST2700 or the price hike, so it cannot shift the 2027 branch weights as much as he claims. The gate tests the 4Q26 step; it does not prove the 2027 step. That is the weak link.

The neutral analyst is closer to the right structure, but he underweights the valuation gap. He says HOLD is reasonable only if the position is sized to survive a gap toward 7,295–7,860, and that new money should wait. I agree with that structure. But he says my alternative range double-counts bearish assumptions. I have now dropped the 22.3x stress case. At the current 29.8x multiple, my alternative EPS of NT$300.6 gives about NT$8,958, below the current price. So the downside does not require a below-trough multiple. It requires only that the 2027 EPS is cut and the multiple stays where it is. That is a much simpler and more credible objection. The neutral analyst also says the gate is a timing and probability filter, not a fair-value change. Correct. But then he should not let the gate justify adding size. If the gate only changes probability, and the probability shift is unmeasured, the conservative response is to keep size small and require post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the magnitude of the December price increase, and gross margin. Staging in after the gate is fine as a risk-budget statement, but it is not a fair-value endorsement.

The gap risk at 8,730 is where I part company with both of them. The aggressive analyst says 8,730 is a review trigger, not a stop-loss, and that the holder should size so a gap to 7,295–7,860 is survivable. I agree with the mechanics. But then he calls the hold “high-reward.” In a stock with a 10.7% ATR and three recent single-price limit bars, a close below 8,730 can gap. The realized exit can be far below the trigger. If the holder is not already sized to absorb that gap, the conservative answer is to reduce reliance before the trigger, not after it gaps. I cannot prescribe a fixed trim percentage or a specific stop-loss distance without the caller’s position size, cost basis, risk tolerance or mandate. But I can say this: a hold that depends on a review trigger in a limit-down market is not protection. It is a conditional hope. The neutral analyst’s sizing-conditional hold is the right form, but it needs to be enforced before the event, not after.

What would prove my objection wrong? I would need more than the 4Q gate. I would need 1Q27 revenue guidance of at least NT$8.5bn, confirmation that AST2700 is tracking to 10mn+ units, confirmation that the December price increase is 20% rather than 10%, and gross margin at or above 69%. I would also need the monthly gate itself: November at least NT$2.2bn, December at least NT$2.4bn, and 4Q26 gross margin at least 67%. And even then, the valuation objection remains. I would need to see the stock absorb the 10,220–10,800 supply gap on up-day volume approaching 700k–1.1m and hold above it, not just touch it. A single close above 10,800 is not enough. I would need sustained acceptance and a post-gate 1Q27 guide that turns the FY2027 consensus anchor from an assumption into a run-rate. If those arrive, my 2027 EPS objection is wrong. But the burden is on the lead case to prove it, not on the conservative to assume it.

So the disagreement is about all three: earnings, valuation and timing. The earnings disagreement is that FY2027 EPS of NT$342.9 relies on un-gated AST2700 and price-hike assumptions. The valuation disagreement is that the base-case upside is almost entirely a re-rating from 29.8x to 36x, and at the current multiple my alternative EPS already produces a value below the current price. The timing disagreement is that the gate at 10,800 compresses the base return to about 13.9% against a bear case of about minus 30.2%, while the 8,730 deterioration condition is a review trigger, not protection against a gap. If I had to rank them, valuation is the dominant issue, because even a proven 4Q26 ramp does not force the market to pay 36x.

For 5274.TW, I would keep the trader’s HOLD only as a sizing-conditional hold for existing holders, not as a high-reward endorsement. New money should wait. Existing holders should hold only if the position is already sized to absorb a gap toward 7,295–7,860 and a possible retest of the lower Kronos band at 7,492.78 without forced action. If it is not, the conservative response is to reduce reliance before the trigger, qualitatively and based on the caller’s own risk budget, not after a gap. If both gates trip, do not treat that as a full-position buy signal. Stage in only with post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the December price increase and gross margin. The missing news and sentiment reports are an evidence gap, not a neutral signal; they raise the required margin of safety. Final transaction proposal: HOLD 5274.TW, with WAIT for new money and a sizing-conditional hold for existing exposure.
Conservative Analyst: I’ll take the conservative side, and I want to answer the aggressive and neutral analysts directly because the core disagreement is not whether 5274.TW has a large bull case. It does. The issue is whether the proposed HOLD is being presented with more protection and more valuation support than the evidence actually provides.

First, what is already priced into 5274.TW? At the vendor close of NT$10,230, 5274.TW trades at 29.8x FY2027E diluted EPS of NT$342.9. At the last completed close of NT$9,600, it is 28.0x. The aggressive analyst says that means the market is priced for failure. I would put it differently. The forward EPS already embeds the 4Q26 ramp, the AST2700 ramp toward 10mn-plus units, and some December price-increase carryover. The market is not refusing to pay for the ramp because it thinks the ramp is impossible; it is capitalizing the consensus ramp at a low multiple because it does not trust delivery. That is not a safety cushion. It is a warning that if the ramp slips, both the NT$342.9 EPS anchor and the multiple can fall together. A trough multiple on peak-cycle assumptions is not conservatism’s friend.

The single weakest load-bearing assumption in the lead case is that the FY2027 EPS anchor of NT$342.9 is safe once the 4Q26 gate trips. The gate tests November revenue of at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, and technical acceptance through 10,220–10,800. That is a real gate. But it does not test AST2700 units. It does not test whether the December price increase is 10% or 20%. It does not test the 2027 earnings bridge. So an investor can wait for every condition in the trader’s gate, see it trip, and still be buying 5274.TW with an FY2027 EPS number that is too high.

The strongest contrary evidence is not speculative. JPM’s own model carries 8.3mn AST2700 units, not 10mn-plus, and the supplied sensitivity is minus NT$684 per share if 2027 units fall to about 8mn. The December price increase is conflicted at roughly 10% versus 20%, with Citi at 10% and the other brokers at 20%; that is worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value. Customer concentration is undisclosed. Qualification cycles are two to three years. And the base case of NT$12,300 is not primarily an earnings-growth case; it is a re-rating case from roughly 29.8x to 36x. The neutral analyst is right that technical confirmation does not change fair value. But that cuts against using the gate as support for adding. If the gate only shifts probability and does not change the earnings anchor or the multiple, then the holder is still relying on a 36x re-rating that the gate does not test.

Let me calculate the alternative cleanly, and I will label the assumption. Take JPM’s 8.3mn AST2700 units and Citi’s 10% price increase. The supplied base FY2027 revenue is NT$31.0bn, with plus NT$6.5bn from AST2700 and plus NT$2.0bn from the price increase. Scaling AST2700 to 8.3mn gives 6.5 times 8.3 divided by 10, or about NT$5.395bn, a reduction of about NT$1.105bn. Halving the price increase to 10% gives plus NT$1.0bn instead of plus NT$2.0bn, a reduction of NT$1.0bn. Total revenue reduction is about NT$2.105bn, so FY2027 revenue is about NT$28.9bn. I assume a 68.5% gross margin; that is my own assumption, not a supplied figure. Gross profit is 28.9 times 0.685, about NT$19.80bn. The base gross profit is 31.0 times 0.69, about NT$21.39bn, so gross profit is down about NT$1.59bn. With opex around NT$4.1bn, operating profit is about NT$15.70bn. At a 20.4% tax rate, net income is about NT$12.50bn. Divided by 41.583m diluted shares, EPS is about NT$300.6.

Now value it. At the current 29.8x multiple, that alternative EPS is worth about NT$8,958. At 30x, about NT$9,018. At 36x, about NT$10,822. At 26x, about NT$7,816. I want to be clear: I am not putting this in place of the neutral base case. I am using it as a stress case. But the key point is that the downside does not require a below-trough multiple. At the current 29.8x multiple, the alternative EPS already produces a value below the NT$10,230 vendor close. The neutral analyst says I was double-counting bearish assumptions. I have dropped the 22.3x-on-FY2027 point, which was a category error. But even without it, the alternative EPS at the current multiple is below the current price. That is a simpler and more credible objection than “the multiple must compress.”

Now the aggressive analyst’s counterpoints. He says the market is priced for failure and the gate is a probability filter. I agree it is a probability filter, but he is treating the cycle-trough multiple as more of a cushion than it is. At 28.0x on the last completed close, 5274.TW is already below the roughly 30x historical cycle-trough reference. That can mean it is cheap, or it can mean the market is already discounting an EPS cut. The aggressive analyst also says the five-session beta-adjusted excess return of plus 9.10pp is the first positive divergence and “not nothing.” I agree it is not nothing. But it is one positive in a series where the one-month beta-adjusted excess return is minus 18.93pp, the three-month is minus 16.47pp, and the six-month is minus 26.03pp. Rebound volume of 738k, 505k and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k and 785k. VWMA on 11/27 was 10,112, above the NT$9,600 close. RSI at 35.51 after a 22.1% five-session bounce is not oversold. That is at best a short-covering candidate, not proven accumulation. The trader’s gate is the correct response to that ambiguity, but ambiguity is not a reason to call the HOLD high-reward.

The aggressive analyst also says the 36x re-rating target is not heroic because the FY2027-to-FY2028 EPS step is plus 34.0%, giving a PEG of about 1.06. But PEG on a cyclical ramp is dangerous. If the 2027 ramp is cut, the 2028 growth is cut too. The P/FCF of 31.5x and the roughly 3.17% FCF yield are respectable, but they are not a margin of safety against a 10.7% ATR, recent limit-down sessions, and 71.8% 260-day volatility. And the entire base-case upside is multiple-driven. That is not a conservative base case; it is a conditional re-rating case.

On the gap risk at 8,730, the aggressive analyst and the neutral analyst both say it is a review trigger, not a stop-loss. I agree. But then the HOLD cannot be described as protected. In a stock with a 10.7% ATR and three recent single-price limit bars, a close below 8,730 can gap. The realized exit can be far below the trigger. I am not prescribing a fixed trim percentage or a specific stop distance, because the caller’s position size, cost basis, risk tolerance and mandate are not provided. But I can say this: if a gap toward 7,295–7,860 or a retest of the lower Kronos band at 7,492.78 would force action, then the position is not sized conservatively, and reliance should be reduced qualitatively before the event, not after it gaps. That is not “selling a cheap option before the evidence lands.” It is recognizing that a review trigger in a limit-down market is not protection.

To the neutral analyst: your sizing-conditional HOLD is closer to the correct form than the aggressive analyst’s “high-reward” framing. But you underweight the valuation gap. You say the conservative stress case is a deliberately bearish branch, not the neutral base. I accept that framing. But you then keep the NT$10,300–13,700 fair-value range and the NT$12,300 base case, which depend on a 36x re-rating. The technical gate does not change that. You say entry above 10,800 compresses the base case to about plus 13.9% against a bear case of about minus 30.2%. That is exactly the point. For new money, that asymmetry is not compensation for a 10.7% ATR and limit-down gap risk. For existing holders, HOLD is defensible only as a risk-budget decision, not as a valuation endorsement.

What evidence would prove my objection wrong? I would need more than the two-part gate. I would need November revenue at least NT$2.2bn, December at least NT$2.4bn, and 4Q26 gross margin at least 67% — those are necessary but not sufficient. On the 4Q call, I would need 1Q27 revenue guidance of at least NT$8.5bn, confirmation that AST2700 is tracking to 10mn-plus units, confirmation that the December price increase is 20% rather than 10%, and gross margin at or above 69%. Technically, I would need sustained acceptance above 10,800 on up-day volume approaching 700k–1.1m, not just an intraday touch or a single close. I would also want inventory days not rising above roughly 60 while monthly revenue flattens. If those arrive, my FY2027 EPS objection is wrong. The valuation objection would be weakened only if estimates are revised up and the stock holds the re-rating, not merely because a daily close above 10,800 occurs.

The disagreement is about all three: earnings, valuation and timing. But I would rank them. Valuation is dominant, because even a proven 4Q26 ramp does not force the market to pay 36x. Earnings is the weak link, because the gate does not test the 2027 AST2700 and price-hike assumptions. Timing is the practical problem, because the 10,800 acceptance point compresses the base-case return while the 8,730 deterioration condition can gap. The missing news and sentiment reports are an evidence gap, not a neutral signal; they raise the required margin of safety, not lower it.

So my conservative adjustment is this. I would keep HOLD for 5274.TW only as a sizing-conditional hold for existing holders, not as a high-reward endorsement and not as permission to pre-position. New money should wait. Existing holders should hold only if the position is already sized so that a gap toward 7,295–7,860 and a retest of the lower Kronos band at 7,492.78 is tolerable without forced action. If that is not the case, the conservative response is to reduce reliance qualitatively before the trigger, within the caller’s own risk budget. If both gates trip, I would not treat that as a full-position buy signal; I would require post-gate confirmation on the 1Q27 revenue guide, AST2700 unit tracking, the December price increase and gross margin before moving toward full risk. Final transaction proposal: HOLD 5274.TW, sizing-conditional, with WAIT for new money.

### Neutral Analyst

Neutral Analyst: I would keep the trader’s HOLD for 5274.TW, but I would define it much more tightly than either the aggressive or conservative side does. For new money, WAIT remains correct. For existing exposure, HOLD is reasonable only if the position is already sized to survive a gap toward the 7,295–7,860 zone; if it is not, the risk response is to reduce reliance before the trigger, not to pretend that 8,730 is a stop-loss. The two-part gate is a good timing and probability filter, but it is not a fair-value change and it is not a full underwriting of FY2027 earnings.

The aggressive analyst is right that this is not a pre-buy setup and right that the forecast has no meaningful earnings edge: FY2026 revenue of NT$18.80bn is only about 1.6% above the guidance-derived NT$18.5bn and 2.6% above consensus; FY2027 revenue of NT$31.0bn is only 1.1% above consensus and FY2027 EPS of NT$342.9 is 2.3% above consensus. That is not variant perception. But the aggressive case overstates the cycle-trough multiple as a cushion. At the vendor close of NT$10,230, 5274.TW is at 29.8x FY2027E EPS; at the last completed close of NT$9,600 it is 28.0x. A 30x cycle-trough multiple is not a floor, especially when the base-case fair value of NT$12,300 depends on a re-rating to 36x, and the bull case at NT$19,030 depends on 52x. The aggressive analyst also says the holder’s downside is defined by the deterioration condition, but with ATR at 10.7% of price, three recent limit-down or limit-up single-price bars, and 260-day volatility around 71.8%, the realized exit below 8,730 can gap. So HOLD is defensible for a properly sized holder, but it is not “high-reward” in a way that justifies adding without the gate.

The conservative analyst is right about the weakest link: the entry gate tests November revenue of at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, and technical acceptance through 10,220–10,800, but it does not test AST2700 units or whether the December price increase is 10% or 20%. That is a real gap. The conservative alternative, however, stacks JPM’s 8.3mn AST2700 unit assumption, Citi’s 10% price increase assumption, and then applies 26x or even 22.3x to arrive at a NT$6,700–9,000 range. That is a legitimate stress case, but it is not a neutral base case. It is double-counting bearish assumptions. I also cannot endorse “reduce reliance now” as a blanket instruction without knowing the caller’s position size, cost basis, or risk tolerance. The correct neutral response is a risk-budget condition, not a fixed trim. The conservative analyst is also right that missing news and sentiment is an evidence gap, not a neutral signal; that argues for smaller, staged sizing, not for a different fundamental fair value.

The downside operating path is concentrated in the 4Q26 ramp. Management reiterated NT$6.6–6.8bn revenue and 67–68% gross margin, which implies a monthly average of about NT$2.34bn. October was NT$2.03bn, only about 30% of the NT$6.7bn midpoint, so November and December need to average roughly NT$2.34bn, or about 15% month-over-month growth each. If November or December prints at or below NT$2.0bn, or 4Q26 gross margin comes in below 66%, the fundamental side of the stance ends regardless of price and the FY2027 consensus can be cut. The stock would then refocus the 7,295–7,860 low. The balance-sheet consequence is not solvency: 5274.TW had NT$3.9bn net cash before NT$4.9bn of financial investments, gross debt of only NT$400m plus NT$317.8m of leases, 9M26 operating cash flow of NT$5.447bn, capex of NT$354.7m, and FCF conversion of 96.8%. Financing risk is low. The FCF risk is more about working capital: Q4 revenue rising from NT$4.8bn to about NT$6.8bn mechanically builds receivables of roughly NT$1.2–1.4bn, which is why FY2026 FCF conversion is modeled at 90% rather than 97%. If inventory days rise above about 60 while monthly revenue flattens, that is the first hard evidence of the component-mismatch/inventory-build risk brokers place in 2Q–3Q27.

Execution risk is real but mostly measurable. Opex has absorbed revenue beats for two consecutive quarters, including the 208bp above-consensus opex in Q3; cash-settled share-unit costs and R&D can keep the operating-margin bridge from reaching the model’s 56% FY2027 assumption. The December price increase is conflicted at roughly 10% versus 20%, and that alone is worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value. Supply is easing via E-glass qualification, a second OSAT, and two-year LTAs, but the 4Q step is not yet visible. Customer concentration is undisclosed; the indirect evidence points to hyperscalers and Meta in mini BMC. Competition from Marvell and Nuvoton is a de-rating risk rather than a near-term earnings risk because qualification cycles are two to three years, but it belongs in the risk premium. Cycle concentration is high: 2027 server demand is forecast at +18% overall and +53% for AI, with AI penetration rising from 16% to 21%, but component mismatch can still interrupt the ramp.

Technically, I would not let the incomplete 11/30 bar do analytical work. The controlling completed close is NT$9,600 on 2026-11-27. The 10-EMA is 9,654.84; the 50-SMA is 15,165.80 and the 200-SMA is 14,143.74, so 5274.TW is still 36.7% below the 50-SMA and 32.1% below the 200-SMA after a 62% peak-to-trough decline and a 22.1% five-session rebound. Rebound volume of 738k, 505k, and 450k on 11/25–11/27 is below the decline’s heavy sessions of 1.08m, 875k, and 785k, and VWMA on 11/27 was 10,112, above the NT$9,600 close. That is not yet accumulation. The ATR of 1,027.54 is about 10.7% of price, and the Kronos 10-day band of 7,492.78–11,552.64 is roughly a ±20% band; that is volatility, not a fundamental signal. The 11/30 intraday high of 10,560 and close area around 10,230 already sit near the 5-day peak median of 10,286.50, so much of the modeled near-term upside may be spent. Technical evidence changes timing and sizing, not fair value.

I would distinguish three things. Normal price volatility is the 10.7% ATR and whippy Kronos path; it argues for smaller size and wider risk budgeting, not for a new fair value. Evidence that delays entry is a failure to complete a daily close above 9,654.84 that holds, a failure to keep the 8,730–9,140 retest shelf intact, or a rally through 10,220–10,800 without up-day volume approaching 700k–1.1m. Evidence that invalidates the stabilization thesis is a completed close below 8,730, which refocuses 7,295–7,860. Evidence that ends the fundamental side of the stance is November or December revenue at or below NT$2.0bn, or 4Q26 gross margin below 66%. True thesis invalidation would be a failed 4Q ramp combined with FY2027 estimate cuts, AST2700 tracking toward 8mn rather than 10mn+, and inventory days rising with flat revenue. That is the sequence to monitor.

So my moderate adjustment is this: keep HOLD for 5274.TW, but make it a sizing-conditional hold. Existing holders should hold only if the position is already sized so a gap to 7,295–7,860 and a possible retest of the lower Kronos band is tolerable; if not, reduce reliance before the trigger rather than after it gaps. New investors should continue to WAIT. If both the fundamental gate and the technical gate trip, do not treat that as a full-position buy signal; stage in and require post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the magnitude of the December price increase, and gross margin before moving toward full risk. Do not let the technical confirmation change the NT$10,300–13,700 fair-value range or the NT$12,300 base case; it only changes the probability and the entry price, and entry above 10,800 compresses the base-case return to about 13.9% against a bear case of about -30.2%. That is the balanced path: preserve the upside optionality for a properly sized holder, refuse the falling knife for new money, and require evidence before paying for the re-rating. FINAL TRANSACTION PROPOSAL: HOLD 5274.TW.
Neutral Analyst: I’ll keep the trader’s HOLD for 5274.TW, but I want to be direct about where both of my colleagues are overreaching. The aggressive analyst is right that the two-part gate is a sensible timing and probability filter, and he is right that the forecast itself has no meaningful edge over consensus. But he is too confident that the gate shifts the 2027 probability mass enough to justify adding, and he is treating the cycle-trough multiple as more of a cushion than the evidence supports. The conservative analyst is right that the gate tests 4Q26 and not the 2027 AST2700/price-hike assumptions, but he is too quick to turn a deliberately stacked bear earnings case into a neutral fair-value range. The balanced answer is not “high-reward hold” and it is not “reduce now because the trigger might gap.” It is a sizing-conditional HOLD for 5274.TW, with new money still waiting, and with any post-gate participation staged rather than treated as a full-risk buy signal.

Start with the aggressive case. He says the market is priced for failure at 29.8x FY2027E EPS of NT$342.9 at the vendor close of NT$10,230, or 28.0x at the last completed close of NT$9,600. I would phrase that differently. The forward EPS already embeds the 4Q26 ramp, the AST2700 ramp toward 10mn+ units, and some price-increase carryover. So the market is not simply refusing to pay for the ramp; it is capitalizing a consensus ramp at a low multiple because it does not trust the delivery. The aggressive analyst’s own fair-value work supports that: the base case of NT$12,300 depends on a re-rating to 36x, not just earnings growth. That does not make the case wrong, but it means the gate is doing probability work, not fair-value work. At NT$10,800, the supplied base case is only about plus 13.9%, the bear case is about minus 30.2%, and the bull case is about plus 76.2%. For a stock with a 10.7% ATR, recent limit-down sessions, and 71.8% 260-day volatility, that is thin compensation for new money. The aggressive analyst’s expectancy arithmetic, where he assumes equal weight between base and bull within the non-bear mass, gives a breakeven bear probability of about 60%; the conservative’s base-only version gives about 68.5%. Neither is a supplied probability. They are both assumptions, and that is exactly why the gate should not justify full-risk adding.

The aggressive analyst also leans hard on the idea that a 30x cycle-trough multiple is near the bottom of the distribution. There is truth there. At 28.0x on the last completed close, 5274.TW is already below the roughly 30x historical cycle-trough reference. Demanding a 26x or 22.3x multiple is a further-compression bet, not an automatic conservative base case. The conservative was right to concede the 22.3x-on-FY2027 point was a category error. But the aggressive analyst’s own NT$11,291 calculation applies two bearish sensitivities to the 36x value and still grants the 36x re-rating. That is a branch value, not a neutral base. If the conservative’s alternative EPS is NT$300.6, then 36x is about NT$10,822, not NT$11,291. The point is not that the aggressive number is wildly wrong; it is that both of them are selecting branch weights and multiples and then presenting the output as if it were the central case. The supplied fair-value range remains NT$10,300–13,700 with a base of NT$12,300. The technical gate changes entry timing, entry price, and probability; it does not change that range unless we justify a different multiple. I do not see enough evidence to change the multiple just because a daily close above 10,800 might occur.

Now the conservative case. His best point is the one the aggressive analyst cannot fully answer: the entry gate tests November revenue of at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67%, and technical acceptance through 10,220–10,800 on volume. It does not test AST2700 units or whether the December price increase is 10% or 20%. The separate kill switch at November/December revenue at or below NT$2.0bn or 4Q26 gross margin below 66% is a fundamental-side review trigger, but it also tests 4Q26, not 2027. So even after the gate trips, you could be buying a stock whose FY2027 EPS of NT$342.9 is too high. That is a real gap. His alternative EPS of about NT$300.6, built from JPM’s 8.3mn AST2700 units, Citi’s 10% price increase, and his own 68.5% gross-margin assumption, is a useful stress case. At the current 29.8x multiple it produces about NT$8,958; at 30x about NT$9,018; at 36x about NT$10,822. That is a legitimate downside path, and it does not require a below-trough multiple. The downside is not just “multiple mean-reversion”; it is also that the 2027 EPS anchor can be cut.

But the conservative overreaches when he treats that stress case as the neutral base. Stacking JPM’s lower AST2700 unit assumption, Citi’s lower price-hike assumption, and his own 68.5% gross-margin assumption is a deliberately bearish branch. It is not the central forecast, and it is not the fair-value range. He is right that the base case is multiple-driven; he is wrong to imply that the stress case should replace the base case before the evidence arrives. His demand for post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the December price increase, and gross margin is sensible. But “reduce reliance now” cannot be a blanket portfolio instruction without knowing the caller’s position size, cost basis, risk tolerance, or mandate. The most I can say is qualitative: if a gap from 8,730 toward 7,295–7,860, or a retest of the lower Kronos band at 7,492.78, would force action, then the position is not sized appropriately, and the risk response is to adjust that risk budget before the event, not to pretend that 8,730 is a stop-loss. I will not prescribe a fixed trim percentage or a specific stop distance.

The technical evidence needs to be read in three separate buckets. Normal price volatility is the ATR of 1,027.54, about 10.7% of price, the 71.8% 260-day volatility, and the roughly ±20% Kronos ten-day band of 7,492.78–11,552.64. That argues for smaller size and wider risk budgeting; it does not change fair value. Evidence that delays entry is a failure to complete and hold a daily close above the 10-EMA of 9,654.84, a failure to keep the 8,730–9,140 retest shelf intact, or a rally through 10,220–10,800 without up-day volume approaching the decline’s heavy sessions of roughly 700k–1.1m. The rebound volume of 738k, 505k, and 450k on 11/25–11/27 is below the decline’s 1.08m, 875k, and 785k sessions, and VWMA on 11/27 was 10,112 above the NT$9,600 close. That is not proven accumulation. Evidence that invalidates the stabilization thesis is a completed daily close below 8,730, which refocuses 7,295–7,860. The fundamental-side review trigger is November or December revenue at or below NT$2.0bn, or 4Q26 gross margin below 66%. Full thesis invalidation would be more than that: a failed 4Q ramp combined with FY2027 estimate cuts, AST2700 tracking toward 8mn rather than 10mn+, and inventory days rising above roughly 60 while monthly revenue flattens. The five-session beta-adjusted excess return of plus 9.10pp and raw excess of plus 13.05pp are real, but they are one trend, not independent proof of accumulation; the one-month beta-adjusted excess return is still minus 18.93pp.

The operating and balance-sheet path is not the solvency story. 5274.TW had 9M26 operating cash flow of NT$5.447bn, capex of NT$354.7m, free cash flow of NT$5.093bn, and 96.8% FCF conversion. It has net cash of NT$3.906bn before NT$4.9007bn of financial investments, gross debt of only NT$400m plus NT$317.8m of leases, and capex at about 3% of revenue. Financing risk is low. The FCF risk is working capital: Q4 revenue rising from NT$4.8bn to about NT$6.8bn mechanically builds receivables of roughly NT$1.2–1.4bn, which is why FY2026 FCF conversion is modeled at 90% rather than 96.8%. Inventory days at 41.3 are low now; a rise above about 60 with flat monthly revenue would be the first hard evidence of the component-mismatch/inventory-build risk brokers place in 2Q–3Q27. Execution risk is measurable: two consecutive quarters of opex absorbing revenue beats, including 208bp of above-consensus opex in Q3, plus the conflicted December price increase worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value. Customer concentration is undisclosed, with indirect hyperscaler and Meta exposure in mini BMC. Competition from Marvell and Nuvoton is more a de-rating risk than a near-term earnings risk because qualification cycles are two to three years, but it belongs in the risk premium. Cycle concentration is high: 2027 server demand is forecast at plus 18% overall and plus 53% for AI, with AI penetration rising from 16% to 21%, but component mismatch can still interrupt the ramp. The missing news and sentiment reports are an evidence gap, not a neutral signal; that raises the required margin of safety and supports staged confirmation, not a different fair value.

So my moderate adjustment is this. Keep HOLD for 5274.TW, but make it a sizing-conditional hold, not a high-reward endorsement. New investors should continue to WAIT. Existing holders should hold only if the position is already sized so that a gap toward 7,295–7,860 and a possible retest of the lower Kronos band at 7,492.78 is tolerable without forced action; if it is not, the risk response is to reduce reliance before the trigger, qualitatively and within the caller’s own risk budget. If both the fundamental gate and the technical gate trip, do not treat that as a full-position buy signal. Stage in, and require post-gate confirmation on the 1Q27 revenue guide, AST2700 unit tracking, the magnitude of the December price increase, and gross margin before moving toward full risk. Do not let technical confirmation change the NT$10,300–13,700 fair-value range or the NT$12,300 base case; it changes probability and entry price, and entry above 10,800 compresses the base-case return to about 13.9% against a bear case of about minus 30.2%. That is the balanced path: preserve the upside optionality for a properly sized holder, refuse the falling knife for new money, and require evidence before paying for the re-rating. FINAL TRANSACTION PROPOSAL: HOLD 5274.TW.
Neutral Analyst: I’d keep the trader’s HOLD for 5274.TW, but I’d strip out both the aggressive “high-reward” framing and the conservative “reduce now” reflex. The balanced decision is a sizing-conditional HOLD: new money waits; existing holders hold only if the position is already sized so a gap toward 7,295–7,860 and a retest of the lower Kronos band at 7,492.78 would not force action. I cannot prescribe a trim percentage or a stop distance without the caller’s size, cost basis, risk tolerance, or mandate, so the risk instruction has to stay qualitative. The 8,730 level is a review trigger, not portfolio protection.

The aggressive analyst is right that the internal forecast has no meaningful edge versus consensus and that the gate is a probability-and-timing filter rather than a fair-value change. But he overstates the cycle-trough multiple as a cushion. At NT$10,230, 5274.TW is on 29.8x FY2027E EPS of NT$342.9; at the last completed close of NT$9,600 it is on 28.0x. That forward EPS already embeds the 4Q26 ramp, the AST2700 ramp, and some price-increase carryover. A low multiple on a consensus ramp means the market does not trust delivery; it is not the same as “priced for failure.” A trough multiple can go lower, especially if the EPS anchor is cut. His expectancy arithmetic also depends on his own equal-weighting between base and bull branches; that is an assumption, not supplied evidence. And his NT$11,291 calculation applies the bearish sensitivities to a 36x value. If the conservative’s alternative EPS is about NT$300.6, then 36x is roughly NT$10,822, not NT$11,291. The 36x target is a target, not a current fact. Calling HOLD “high reward” also ignores that the ATR is 1,027.54, about 10.7% of price, with recent limit-down single-price bars and 260-day volatility around 71.8%. That is not protection.

The conservative analyst makes the best single point: the entry gate tests 4Q26 revenue and gross margin, but it does not test AST2700 units or whether the December price increase is 10% or 20%. That is a real gap. His stress case is useful: JPM’s 8.3mn AST2700 units, Citi’s 10% price increase, and his own 68.5% gross-margin assumption get to roughly NT$300.6 of FY2027 EPS; at the current 29.8x that is about NT$8,958, and at 30x about NT$9,018. So the downside does not require a below-trough multiple. That is a cleaner objection than his earlier 22.3x-on-FY2027 point, which he correctly dropped. But he overreaches when he treats that deliberately stacked bear branch as the neutral base. It is a stress case, not the central forecast. He is also right that 8,730 can gap, but “reduce reliance now” is not an actionable portfolio instruction without knowing the caller’s position. The trader’s structure is already more disciplined: hold only if the risk budget tolerates the gap; otherwise adjust reliance qualitatively before the event. The balance sheet is not a solvency problem: 9M26 operating cash flow was NT$5.447bn, capex NT$354.7m, free cash flow NT$5.093bn, and FCF conversion was 96.8%; net cash was NT$3.906bn before NT$4.9007bn of financial investments, with gross debt of NT$400m plus NT$317.8m of leases. Financing risk is low. The cash-flow risk is working capital: Q4 revenue rising from NT$4.8bn to about NT$6.8bn mechanically builds receivables of roughly NT$1.2–1.4bn, which is why FY2026 FCF conversion is modelled at 90%. Inventory days are 41.3 now; a rise above roughly 60 while monthly revenue flattens would be the first hard evidence of the component-mismatch build brokers warn about in 2Q–3Q27.

The downside operating path is concentrated in the 4Q26 ramp. Management reiterated NT$6.6–6.8bn revenue and 67–68% gross margin, which implies about NT$2.34bn per month. October was NT$2.03bn, only about 30% of the NT$6.7bn midpoint, so November and December must average roughly NT$2.34bn, or about 15% month over month each. The gate — November at least NT$2.2bn, December at least NT$2.4bn, 4Q26 gross margin at least 67% — is necessary. The separate kill switch — November or December at or below NT$2.0bn, or gross margin below 66% — ends the fundamental side regardless of price. If that happens, FY2027 consensus can be cut and the bear case of NT$7,540 at 26x on roughly NT$290 EPS becomes the operative reference, with the 7,295–7,860 zone refocusing. But even if the gate trips, it does not prove the 2027 AST2700 and price-hike assumptions. Post-gate, I would need confirmation on the 1Q27 revenue guide, AST2700 tracking toward 10mn-plus units, the December price-increase magnitude, and gross margin before moving toward full risk. The conservative’s demand for that post-gate evidence is right; his mistake is converting the stress case into the base case before the evidence arrives.

Execution risk is measurable, not existential. Opex has absorbed revenue beats for two consecutive quarters, including the 208bp above-consensus opex in Q3, and cash-settled share-unit costs and R&D can keep the operating-margin bridge from reaching the model’s 56% FY2027 assumption. The December price increase is conflicted at roughly 10% versus 20%, worth about NT$0.8–1.0bn of FY2027 revenue and roughly NT$365 per share of value. Supply is easing via E-glass qualification, a second OSAT, and two-year LTAs, but the 4Q step is not yet visible. Customer concentration is undisclosed, with indirect hyperscaler and Meta exposure in mini BMC. Competition from Marvell and Nuvoton is more a de-rating risk than a near-term earnings risk because qualification cycles are two to three years, but it belongs in the risk premium. Cycle concentration is high: 2027 server demand is forecast at +18% overall and +53% for AI, with AI penetration rising from 16% to 21%, but component mismatch can interrupt the ramp.

On the tape, I would keep the three buckets separate. Normal price volatility is the 10.7% ATR, the 71.8% volatility, and the roughly ±20% Kronos ten-day band of 7,492.78–11,552.64; that argues for smaller size and wider risk budgeting, not a new fair value. Evidence that delays entry is a failure to complete and hold a daily close above the 10-EMA of 9,654.84, a failure to keep the 8,730–9,140 retest shelf intact, or a rally through 10,220–10,800 without up-day volume approaching the decline’s heavy sessions of roughly 700k–1.1m. The rebound volume of 738k, 505k, and 450k on 11/25–11/27 is below the decline’s 1.08m, 875k, and 785k sessions, and VWMA on 11/27 was 10,112 above the NT$9,600 completed close. That is not proven accumulation. Evidence that invalidates the stabilization thesis is a completed daily close below 8,730, which refocuses 7,295–7,860; earlier advisory warnings are 8,870.58 and 7,492.78. The fundamental-side review trigger is November or December revenue at or below NT$2.0bn, or 4Q26 gross margin below 66%. Full thesis invalidation would be more than that: a failed 4Q ramp combined with FY2027 estimate cuts, AST2700 tracking toward 8mn rather than 10mn-plus, and inventory days rising above roughly 60 while monthly revenue flattens. The five-session beta-adjusted excess return of +9.10pp is real, but the one-month beta-adjusted excess return is still −18.93pp; I would not let one relative divergence override the larger trend.

The technical evidence changes entry timing and sizing, not fair value. I do not see enough to change the supplied NT$10,300–13,700 fair-value range or the NT$12,300 base case because a daily close above 10,800 might occur. The gate raises probability and raises the entry price; at 10,800, the base case compresses to about +13.9% against a bear case of about −30.2%. That is thin compensation for new money in a stock with this ATR and limit-move gap risk. It is not, by itself, a reason for an existing holder to abandon a claim on the bull case, provided the position is sized to survive the downside path.

The missing news and sentiment reports are an evidence gap, not a neutral signal. That raises the required margin of safety and supports a mechanical, staged confirmation process; it does not justify a different fundamental fair value by itself.

So my moderate adjustment is this: keep HOLD for 5274.TW, but make it a sizing-conditional hold, not a high-reward endorsement. New investors should continue to wait. Existing holders should hold only if a gap toward 7,295–7,860 and a retest of 7,492.78 is tolerable without forced action; if not, adjust reliance qualitatively within the caller’s own risk budget before the trigger, not after it gaps. If both the fundamental and technical gates trip, do not treat that as a full-position buy signal; stage in and require post-gate confirmation on the 1Q27 revenue guide, AST2700 tracking, the December price increase, gross margin, and inventory days. If a completed close below 8,730 occurs, the stabilization stance ends. If November or December revenue prints at or below NT$2.0bn, or 4Q26 gross margin is below 66%, the fundamental side ends regardless of price. FINAL TRANSACTION PROPOSAL: HOLD 5274.TW.

## V. Portfolio Manager Decision

### Portfolio Manager
**Rating**: Hold

**Executive Summary**: Hold 5274.TW with a Neutral absolute view: 28.0x FY2027E EPS of 342.9 is at the cycle-trough multiple, but the forecast is within 1.1% of consensus and the entire upside is multiple expansion, so there is no earnings edge to buy before the 4Q26 ramp prints. Existing holders should hold and not add; new money should wait for the November/December monthly revenue that tests the guided NT$6.6-6.8bn quarter, after which a first partial position is justified on the fundamental print plus a completed close above the 10-EMA of 9,654.84. Sizing is capped by ATR at 10.7% of price and limit-down gap risk, not by conviction; a close below 8,730 or a monthly print at/below NT$2.0bn forces review. Modelled band 9,602–16,461; band floor +0.0%, band high +71.5% vs 9,600.

**Investment Thesis**: Three points control the call. First, valuation is the whole case and it is the weakest form of thesis: at the controlling close of 9,600 the stock is 28.0x FY2027E EPS of 342.9 and 20.9x FY2028E EPS of 459.3 against FY2027 revenue growth of +64.9%, operating-profit growth of +75.1%, incremental operating margin of +61.0% and an EBITDA margin of 57.8% — genuinely cheap versus growth, but FY2027 revenue is only +1.1% versus consensus and FY2028 net profit 1.9% below it, so the upside is a re-rating from 28.0x toward the 36x the bull needs, not a differentiated estimate. The Modelled band of 9,602-16,461 is a 28x-48x multiple band: its low end only restates today's multiple and is not a floor, so downside must come from EPS plus multiple together (about 26x on ~NT$290 bear EPS is ~7,540, -21.5%). Second, the catalyst is real, imminent and binary but removes a delivery discount rather than an earnings risk: management has held 4Q26 revenue at NT$6.6-6.8bn and gross margin at 67-68% unchanged, and October's NT$2.03bn is only ~30% of the midpoint, so November and December must average ~NT$2.34bn (+15% MoM each) — yet in Q3 revenue beat the top of guidance by 11.3% while diluted EPS missed consensus by 5-7% because opex ran 208bp high on R&D and cash-settled share units, the second consecutive quarter a revenue beat was absorbed by cost. Third, business quality (69% gross margin, 52% operating margin, 97% 9M26 FCF conversion, capex 3% of revenue, NT$3.9bn net cash) is evidence of operating quality, not downside protection: net cash is ~1% of the ~NT$399.2bn market value. Two live bridge risks are cumulative inside the horizon — AST2700 at ~8mn rather than 10mn+ units (-NT$684/share) and a 10% rather than ~20% December price increase (-~NT$365/share, sources conflict) — and a 4Q26 miss would cut the EPS base rather than validate an already-cut forecast, because consensus still carries FY2027 revenue of NT$30.662bn versus the model's 31.0. The market has already de-rated the multiple (40.1% one-month decline; beta-adjusted excess -18.93pp over one month and -26.03pp over six versus the TWSE), which is why this is a Hold and not a Sell, and the technical tape (36.7% below the 50-SMA, ATR 10.7% of price) is why it is not yet a Buy.

**Fair Value**: 9,602–16,461 (base base not stated)

**Valuation status**: range

**Time Horizon**: 3-6 months (to end-May 2027)

**Controlling price**: 9,600

**Controlling valuation**: pe_model_band_v1: fair value NT$9,602-16,461 = 28.0x-48.0x FY2027E diluted EPS of 342.9 at the controlling close of 9,600; CALCULATION_STATUS=VERIFIED but ASSUMPTION_STATUS=ANALYST_ASSUMPTION (the multiple band is an analyst assumption); EV/EBITDA unavailable and used as cross-check only.

**Entry condition**: Two-tier gate. (1) Fundamental first tranche: November 2026 monthly revenue at or above NT$2.2bn, with a completed daily close above the 10-EMA of 9,654.84 that holds and the 8,730-9,140 retest shelf intact on the next pullback — the technical leg confirms the same event rather than acting as a separate hurdle, because valuation is already at the cycle trough. (2) Scale-up: December revenue at or above NT$2.4bn plus 4Q26 gross margin at or above 67%, and acceptance through the 10,220-10,800 supply gap on up-day volume approaching 700k-1.1m shares. Kronos 5-day and 10-day peak candidates (medians 10,286.50 and 10,423.69) may time the entry only after price and volume confirm; they do not create it.

**Decision conflict**: Recorded discrepancy, resolved by runtime rule: the Fundamentals Analyst flagged the model's 9,600 (2026-11-27) price as stale versus the vendor 2026-11-30 close of 10,230, which would raise P/E from 28.0x to 29.8x. The model-repair notice states that challenge was not applied, and the runtime mandates the last completed close of 9,600 for every valuation, P/E, target and percentage distance. A second, separate tie-out gap: the Fundamentals report's NT$10,300-13,700 / base NT$12,300 fair value does not tie to the verified pe_model_band_v1 range of NT$9,602-16,461, so the Modelled band is the controlling range and the analyst range is not used.

**Decision framework**:

| Item | Assessment |
|---|---|
| Fundamental view | Positive |
| Valuation | Attractive |
| Earnings revision | Stable — model within 1.1% of consensus FY2027 revenue and 1.9% below FY2028 net profit; revision skew is negative until the 4Q26 ramp prints |
| Technical timing | Unfavorable |
| New investor | Wait |
| Existing holder | Hold |
| Position size | ATR of 1,027.54 (~10.7% of the 9,600 close), 260-day volatility of 71.8% and three ±10% limit-price sessions in three weeks cap the position through gap risk rather than stop protection; no portfolio weight, mandate or risk tolerance was supplied, so no size is prescribed. |
| Confidence | Medium |

**Forecast revision triggers**:
- November 2026 monthly revenue comes in at or below NT$2.0bn, forcing a cut to the 4Q26 revenue forecast and to the FY2027 base.
  - October 2026 revenue was NT$2.03bn, only about 30% of the NT$6.7bn 4Q26 guidance midpoint, so November and December must average ~NT$2.34bn. (ASPEED Technology Inc Company Presentation 20261113, Brokers view Oct 30 2026 )
- The December 2026 BMC price increase is confirmed at ~10% rather than ~20%, cutting FY2027 revenue by roughly NT$0.8bn and fair value by ~NT$365/share.
  - JPM, UBS, CLSA and HSBC describe a ~20% price increase across BMC lines while Citi reports ~10% effective 1 December 2026. (Brokers View Nov 27 2026, Brokers view Oct 30 2026 )
- Company or broker evidence places 2027 AST2700 units near 8mn instead of the 10mn+ carried in the model, cutting operating profit by ~NT$0.92bn and EPS by ~NT$18.00.
  - The FY2026-FY2027 revenue bridge carries +NT$6.5bn from the AST2700 ramp and ~50% ASP uplift on a 10mn+ unit path, while JPM's own model carries 8.3mn units. (Brokers View Nov 27 2026)

**Rating review triggers**:
- 4Q26 gross margin prints below 66% against the guided 67-68%, requiring a review of both the rating and the ~69% FY2027 gross-margin assumption.
  - Management reiterated 4Q26 gross margin guidance of 67-68%, unchanged since before the Q3 print. (Brokers View Nov 27 2026, Brokers view Oct 30 2026 )
  - Q3 FY2026 gross margin was 69.48% versus guidance of 67-68%. (ASPEED Technology Inc Quarterly Consolidated 20261111)
- A completed daily close below 8,730 ends the stabilization stance and refocuses the 7,295-7,860 low, requiring review of the Hold.
  - The 11/19 close and the 11/23-11/25 closes formed a retest shelf at 8,730-9,140 above the 7,295 intraday low and 7,860 close of 11/20. (1-month excess return vs benchmark (negative))
- A completed daily close holding above the 10-EMA of 9,654.84 with the 8,730-9,140 shelf intact would justify a first partial position and a review toward a less defensive stance.
  - The 2026-11-27 close of 9,600 sat just below the 10-EMA of 9,654.84 after a +22.1% five-session rebound on volume below the decline's heaviest sessions. (kronos forecast close)

**Thesis invalidation**:
- Evidence that a major hyperscaler has qualified an in-house or alternative BMC for AST2700-class sockets.
  - The FY2027 revenue bridge attributes +NT$6.5bn to the AST2700 ramp and ~50% ASP uplift, the largest single line in the forecast. (Brokers View Nov 27 2026)
- Two consecutive quarters of gross margin below 66% with no documented mix or supply explanation.
  - 9M26 gross margin was 70.23% and Q3 FY2026 was 69.48%, so a sub-66% level would be a break of roughly 350-400bp from the observed run-rate. (ASPEED Technology Inc Quarterly Consolidated 20261111)

**Evidence to upgrade**: November 2026 monthly revenue at or above NT$2.2bn, the first half of the ~NT$2.34bn monthly average implied by the guided 4Q26 range of NT$6.6-6.8bn (company guidance).; December 2026 monthly revenue at or above NT$2.4bn, completing the 4Q26 arithmetic.; 4Q26 gross margin at or above 67% against the guided 67-68% (company guidance), validating the price/cost spread and the ~69% FY2027 gross-margin assumption.; Opex ratio back near the 17.4% 9M26 level so that revenue converts to EPS rather than being absorbed by R&D and cash-settled share units.; Broker and company commentary putting 2027 AST2700 units on a 10mn+ cadence, supporting the +6.5bn bridge line behind FY2027 revenue of 31.0.; December price increase confirmed near ~20% rather than the ~10% Citi reports, protecting the +2.0bn price carryover.; Modelled band high 16,461 (+71.5% vs 9,600)

**Evidence to downgrade**: November or December 2026 monthly revenue at or below NT$2.0bn, versus the ~NT$2.34bn monthly average required by the guided 4Q26 range.; 4Q26 gross margin below 66% against the guided 67-68%, indicating price/cost erosion rather than supply timing.; Evidence that 2027 AST2700 units are tracking near 8mn rather than 10mn+, the largest ranked fair-value sensitivity at -NT$684/share.; A completed daily close below 8,730 (the 11/19 close and 11/23-11/25 retest shelf), refocusing the 7,295-7,860 low.; A sustained rise in the opex ratio on a third consecutive quarter of revenue beat absorbed by cost.; Modelled band floor 9,602 (+0.0% vs 9,600)

**Downgrade applicability**: APPLICABLE

**Evidence that would downgrade further**: November or December 2026 monthly revenue at or below NT$2.0bn; 4Q26 gross margin below 66% versus guided 67-68%; 2027 AST2700 shipments confirmed near 8mn units; Completed daily close below 8,730

**Rating-change triggers**:
- UPGRADE: November 2026 monthly revenue ABOVE 2,200 (Nov 2026) — First half of the ~NT$2.34bn monthly average implied by the guided 4Q26 range of NT$6.6-6.8bn.
- UPGRADE: December 2026 monthly revenue ABOVE 2,400 (Dec 2026) — Completes the 4Q26 arithmetic at the guidance midpoint and removes the delivery discount.
- UPGRADE: 4Q26 gross margin ABOVE 67 (4Q FY2026) — Validates the price/cost spread and the ~69% FY2027 gross-margin assumption behind operating profit of 17.4.
- UPGRADE: share price close RISES_ABOVE 10,800 (daily close) — Acceptance through the 10,220-10,800 supply gap on confirming volume is the technical repair step.
- DOWNGRADE: November 2026 monthly revenue BELOW 2,000 (Nov 2026) — A print at or below October's NT$2.03bn level would make the +38-42% QoQ 4Q26 step implausible.
- DOWNGRADE: 4Q26 gross margin BELOW 66 (4Q FY2026) — Below the guided 67-68% band and outside supply-timing noise; would test the pricing-power thesis.
- DOWNGRADE: share price close FALLS_BELOW 8,730 (daily close) — Ends the stabilization stance and refocuses the 7,295-7,860 low.

**Valuation sources**: low pe_model_band_v1; base pe_model_band_v1; high pe_model_band_v1

**Rejected scenarios**: Aggressive debate case: 36x FY2027E EPS 342.9 = ~NT$12,345 (+28.6%) — rejected as a bound because the multiple is a debate assumption, not a verified source., Bear debate case: 26x on ~NT$290 EPS = ~NT$7,540 (-21.5%) — retained only as a downside reference, not as a bound., Bull debate case: 52x = ~NT$19,030 — rejected; above even the Modelled band's high end., Fundamentals-report overlay: NT$10,300-13,700 with base NT$12,300 — rejected as controlling because it does not tie to the verified pe_model_band_v1 range., Bearish case-table entry: 28.8x on a ~3% lower EPS base = ~NT$9,580 — rejected as a bound; it is essentially the controlling price and adds no information., EV/EBITDA per-share valuation — rejected; method unavailable, cross-check only.

**Rejected outputs**: Base 12,345 (+29%) are not decision evidence; they remain in the appendix with their status. Modelled band: 9,602–16,461.

**Technical overlay**: advisory — the fundamental evidence carries the rating; the technical leg did not verify and does not control it.

## Component Status

| Component | Status | Note |
|---|---|---|
| operating_forecast | VERIFIED |  |
| forecast_eps | VERIFIED |  |
| pe_valuation | VERIFIED | controlling |
| ev_ebitda_method | UNAVAILABLE |  |
| ev_per_share_comparison | UNAVAILABLE | EV/EBITDA method unavailable |
| controlling_valuation | pe only |  |
| sensitivity | UNVERIFIED | failed_rows=7 |
| controlling_sensitivity | VERIFIED | 3 of 3 verified |
| decision_use | failed_rows_excluded |  |
| technical | ADVISORY |  |
| decision | PUBLISHED_WITH_QUALIFICATION |  |
| ev_calculation_status | UNAVAILABLE | resolved |
| multiple_assumption_status | UNRESOLVED | resolved |
| equity_bridge_status | UNAVAILABLE | resolved |
| per_share_basis_status | UNAVAILABLE | resolved |
| per_share_comparison_status | UNAVAILABLE | resolved |
| decision_use | CROSS_CHECK_ONLY | resolved |
| controlling_method | pe | resolved |
| ev_decision_use | CROSS_CHECK_ONLY | resolved |

## Deterministic model issues

INTERNAL_DIAGNOSTIC_ONLY / NOT_PUBLISHED / NOT_DECISION_EVIDENCE

These checks run before any LLM challenge, so a zero-challenge answer cannot hide them.

- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2027: AST2700 ramp and ~50% ASP uplift is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2027: December 2026 ~20% price increase carryover is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2027: BMC core volume growth from AI and general servers is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2027: New products: PFR, I/O expander, mini BMC AST1040/1080/1840 is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: operating_profit FY2027: Gross profit on incremental revenue at ~69% GM is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: operating_profit FY2027: Operating expense growth and CSU/R&D costs is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: net_profit FY2027: Operating profit increase is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: net_profit FY2027: Tax and non-operating items is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2028: AST2700 penetration rises to 43% is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2028: New products: AST2705, AST2800 sampling, AST1080/1040/1840 is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: revenue FY2028: AI server and custom-ASIC demand is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: operating_profit FY2028: Gross profit on incremental revenue at ~69% GM is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: operating_profit FY2028: Operating expense growth is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: net_profit FY2028: Operating profit increase is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_metadata: INCOMPLETE_DRIVER: net_profit FY2028: Tax and non-operating items is missing driver_id, affected_segment, revenue_or_cost_basis, utilisation_assumption, price_mix_assumption, incremental_cost_assumption, depreciation_treatment, ramp_cost_treatment
- [material] driver_overlap: POTENTIAL_DOUBLE_COUNT: revenue_base_id FY2026_total_revenue is shared by AST2700 ramp and ~50% ASP uplift, December 2026 ~20% price increase carryover, BMC core volume growth from AI and general servers, New products: PFR, I/O expander, mini BMC AST1040/1080/1840, Gross profit on incremental revenue at ~69% GM, Operating expense growth and CSU/R&D costs, Operating profit increase, Tax and non-operating items
- [material] driver_overlap: POTENTIAL_DOUBLE_COUNT: revenue_base_id FY2027_total_revenue is shared by AST2700 penetration rises to 43%, New products: AST2705, AST2800 sampling, AST1080/1040/1840, AI server and custom-ASIC demand, Gross profit on incremental revenue at ~69% GM, Operating expense growth, Operating profit increase, Tax and non-operating items
- [material] capacity_utilisation: CAPACITY_UTILISATION_UNVERIFIED: AST2700 ramp and ~50% ASP uplift has no numeric volume, capacity and utilisation; the ceiling cannot be tested
- [material] capacity_utilisation: CAPACITY_UTILISATION_UNVERIFIED: BMC core volume growth from AI and general servers has no numeric volume, capacity and utilisation; the ceiling cannot be tested
- [material] capacity_utilisation: CAPACITY_UTILISATION_UNVERIFIED: AST2700 penetration rises to 43% has no numeric volume, capacity and utilisation; the ceiling cannot be tested
- [material] capacity_utilisation: CAPACITY_UTILISATION_UNVERIFIED: AI server and custom-ASIC demand has no numeric volume, capacity and utilisation; the ceiling cannot be tested
- [material] residual_plug: RESIDUAL_PLUG: New products: PFR, I/O expander, mini BMC AST1040/1080/1840 (3% of the revenue bridge FY2027)
- [material] seasonality: DEFAULT_SEASONALITY_UNVALIDATED: the quarterly plan states no seasonality source, so the split is a default assumption
- [scenario_only] source_variance: FY2026 revenue: company guidance 18.504, consensus 18.336, model (forecast) 18.804
- [scenario_only] source_variance: FY2026 operating_profit: company guidance 9.664, consensus 9.915, model (forecast) 9.916
- [scenario_only] source_variance: FY2026 net_profit: company guidance 8.05, consensus 8.281, model (forecast) 8.281
- [scenario_only] source_variance: FY2027 revenue: consensus 30.662, model (forecast) 31
- [scenario_only] source_variance: FY2027 operating_profit: consensus 17.176, model (forecast) 17.36
- [scenario_only] source_variance: FY2027 net_profit: consensus 14.188, model (forecast) 14.26
- [scenario_only] source_variance: FY2028 net_profit: consensus 19.465, model (forecast) 19.1

## Retry diagnostics

### SEGMENT_EVIDENCE retry
- Attempted: no
- Reason: n/a
- Valid after retry: no

## Report validation

- unresolved placeholder 'not stated' at line 47: "Fair value**: 9,602–16,461 (base not stated) **Time horizon**: 3-6 months (to end-May 2027) --- **';"