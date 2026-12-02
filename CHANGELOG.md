# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Fundamentals Analyst report structure: eight decision-focused sections with a
  P/E/P/FCF valuation snapshot at the top, mandatory assumption and bridge tables,
  explicit OCF/FCF/inventory calculations, and a 4,000-word target / 4,500-word
  hard cap. Technical context is deliberately excluded; the machine-readable
  `SEGMENT_EVIDENCE` block is unchanged.
- Optional second Fundamentals LLM (`fundamentals_review.py`,
  `--fundamentals-review` / `TRADINGAGENTS_FUNDAMENTALS_REVIEW`): the reviewer
  pre-reads a compact corpus index into a dossier, then reads the draft and
  returns bounded fact/arithmetic/citation/forecast/writing findings; the
  analyst gets one revision pass. It may accept, partially accept or reject
  findings with evidence; there is no second review and no new publication gate.
  The reviewer prompt does not receive the full corpus digest, and document
  reads are capped, so a small-context model cannot silently lose the draft. A
  reviewer that never saw the draft is recorded as `REVIEW_FAILED`, not
  `REVISED`, and is not cached. The TUI asks for the reviewer provider/model
  (defaults to the deep tier), the review diagnostics are saved beside the
  report and in the appendix, and the reviewer model/pre-read/review/revision
  prompt versions are part of the Fundamentals cache key.
- Optional Kronos K-line forecast (`research/kronos.py`, `[kronos]` extra,
  `scripts/kronos_check.py`): a 10-day, 400-bar, 20-path forward price path with
  a bounded sampled band and candidate 5-day/10-day turning points. It is
  advisory timing evidence only: it never sets or changes the rating, fair value,
  target or decision basis. The market analyst, adversarial reviewer, Research
  Manager, Trader and Portfolio Manager receive an explicit prompt block; the
  report header prints `KRONOS_STATUS`, the technical summary shows the path and
  candidates, and failures degrade to the indicator path without blocking the
  run. Forecasts are cached under `<data_cache_dir>/kronos/`; bars use the last
  completed session, and zero-volume placeholder bars are dropped while real
  limit-up/down bars with volume are kept. The prompt block lists the exact
  evidence ids emitted this run. The interactive CLI asks whether to include
  Kronos before the run (`--kronos/--no-kronos` answers it non-interactively;
  the env value supplies the default). Off by default.
- Fundamentals report cache and per-stock clean: the Fundamentals Analyst's
  report and structured `SEGMENT_EVIDENCE` are cached per ticker and analysis
  date under `<data_cache_dir>/fundamentals/`. The cache key is a SHA-256
  fingerprint of every evidence file in the resolved corpus plus the manifest
  overrides, analysis date, model package, portfolio context, decision horizon
  and prompt version. On a hit the LLM call is skipped but the full report is
  returned to the debate, reviewer and PM. `TradingAgents --clean <TICKER>`
  moves that one stock's reports/logs and cache to
  `results_dir/_trash/<stamp>`; `--keep-cache` preserves the cache, `--purge`
  permanently deletes the new trash, and `--yes` answers the confirmation.
  The repo `TradeAgents` wrapper skips its corpus question for a clean command,
  since cleaning does not read the corpus. `scripts/adopt_fundamentals_cache.py`
  seeds the cache from an existing run.
- Point-in-time relative momentum (`dataflows/relative_momentum.py`): the
  Technical Analyst receives 5-session, 1-, 3- and 6-month split-adjusted price
  returns for the stock and its local benchmark, raw excess return, and a
  252-session beta with R² and observation count for beta-adjusted excess
  return. The block ends on the same completed session as the controlling price;
  monthly windows are computed from bars because Bloomberg's `CHG_PCT_*` fields
  are snapshot-only. `CHG_PCT_5D` and `BETA_RAW_OVERRIDABLE` are cross-checks.
  The benchmark is selected by exchange suffix with a run-level override. The
  generated `tech_excess_return_*` / `tech_beta_adjusted_excess_*` evidence is
  advisory timing/context only; it never changes the rating, fair value or
  target. On by default only for a Bloomberg-first price chain with the desktop
  `blpapi` backend; an unknown suffix or missing benchmark produces no block.
- Share-count provenance: the current/net share basis is taken from Bloomberg's
  `Shares Outstanding (m)` overview when the analysis date permits a present-day
  reference snapshot. A historical run withholds that overview and keeps the
  corpus count; the forecast EPS weighted average and full-conversion sensitivity
  remain filing/corpus-derived. Every override is recorded on the share base and
  in the model warnings.
- Deterministic publication controls, universal to every ticker:
  - `research/source_claims.py`: capacity rows are checked against the cited
    passage's period and value; a row whose year is absent from the source is
    `CONTRADICTED` and controlling. A numeric citation in the EV/EBITDA
    rationale that says no document states the multiple is `CONTRADICTED`.
    Findings travel in `source_claim_findings` and fail the controlling roll-up.
  - `research/computed.py`: EBITDA, EBITDA margin, EV/EBITDA per share and the
    quarterly tie-out are computed once and rendered in the package and valuation
    packet. A prose metric outside tolerance is a finding; a wrong EBITDA margin
    in the EV/EBITDA rationale is repaired before publication and recorded as
    `REPAIRED`. The quarterly allocation names whether it sums to guidance or to
    the model annual.
  - `reporting.py`: the header prints one `PUBLICATION_STATUS` and
    `DECISION_USABILITY`; `DECISION_SAFETY_CHECK` is labelled a safe-fallback
    check, not a decision pass.
  - `buy_min_band_floor_pct` (env `TRADINGAGENTS_BUY_MIN_BAND_FLOOR_PCT`): an
    optional global margin-of-safety gate for long calls. Unset preserves the
    existing qualification; `0.0` fails a call whose band floor is below the
    price; a negative value permits a stated shortfall.
  - `research/classification.py`: immutable `data_status`/`source_type`/
    `is_company_guidance`/`source_reference` on controlling values. A guided row
    without a cited filing is `DERIVED_ESTIMATE`; a single broker note is
    `SINGLE_BROKER_ESTIMATE`, not consensus. The renderer, not the LLM, chooses
    the phrases ("Derived FY2026 estimate…", "Selected broker estimate…").
  - `research/values.py`: typed `Money` normalised to base units (`764m ==
    0.764bn`), `SharePrice`/`EPS`/`FairValue`/`TradingVolume` with dimensional
    checks, narrow conversion-claim validation, and a trigger-price parser that
    cannot pick a trading volume as a price.
  - `research/valuation_registry.py`: exactly one `CONTROLLING` range; rejected
    ranges may not appear unlabelled in the executive summary.
  - `research/recommendation.py`: rating vs implied-return consistency with
    structured override reasons and configurable thresholds.
  - `research/publication_gate.py`: hierarchical status roll-up (weakest
    controlling component wins), a mandatory disclosure for degraded/failed
    models, and a single blocker list used by `prepare_final_state`.
  - `research/model_integrity.py`: opaque price/mix multipliers and un-named
    incremental-cost drivers become visible qualifications (never a silent
    `VERIFIED`); contractual language cannot imply enforceable backlog without
    stored evidence; the executive summary comes from a machine-readable
    controlling-assumption object.
  - `reporting.write_report_tree` refuses to write broken markup and removes
    duplicate material paragraphs from the appendix.
- Optional Kronos K-line forecast (`research/kronos.py`), off by default. A
  pretrained OHLCV transformer (NeoQuasar/Kronos-base, MIT) projects the next N
  daily bars; the result is advisory timing evidence only, never valuation. It
  enters the run as four validated technical-evidence ids, is disclosed in the
  header and technical summary, and cannot change the rating. Disabled
  (`kronos_enabled: false`) the path is inert — no import, no download, no
  latency. Removal checklist in the module docstring.
- `tests/fixtures/reports/2383.TW_20261124_105557/claims.json` and
  `tests/test_publication_regression.py`: a fixed offline regression fixture
  asserting none of the failures found in that report reappear.
- Verification receipts (`<TICKER>.verified.json` beside the cached model spec)
  so a later run reuses a built fundamental model only when the corpus, the
  visible document set and the build configuration are unchanged **and** the
  earlier production run produced a verified, publishable report. Deleting the
  receipt forces one rebuild.
- `SOURCE_EVIDENCE` report header line and `source_evidence_status` state key;
  a run whose corpus documents could not be extracted fails `SOURCE_CHECK`,
  blocks publication, and writes no receipt.
- `EXTRACTION_UNAVAILABLE` EV-input status so an unreadable corpus is not
  reported as `ABSENT_IN_CORPUS` (genuine data absence).
- Governance keys (`model_status`, `publication_status`, `verification_checks`,
  `decision_safety_check`, `production_decision_allowed`, …) persisted in
  `full_states_log_<date>.json`, so a failed run can be audited without the
  saved report.

### Changed

- Fundamentals reviewer prompt v5 / revision prompt v7. The review checks units
  and scale (e.g. 億円 vs bn), share-basis and debt-basis consistency across EPS,
  market cap, per-share value, EV and share count, the plausibility of the
  draft's own implied run-rates, the controlling valuation against its
  cross-check, and a self-flagged input that is still used (BLOCKING, not a
  caveat). `BLOCK` is accepted as an alias for `REVISE`, and a
  `[BLOCKING|BLOCKER|MAJOR|MATERIAL|MINOR]` one-line finding is accepted
  alongside the findings table. The revision is told to hit a 4,300-word budget
  under the 4,500 hard cap and never lengthen the draft; the cap fallback keeps
  the forecast/bridge and cash-flow tables whole and may shorten only
  non-calculation table rows. It fixes rather than annotates: an unfixable
  figure is deleted with the conclusions that depend on it and logged in the
  response's `audit_notes`, and a `model_rerun_required` flag publishes the
  review as `UNRESOLVED` instead of `REVISED`. Report prose is investor-facing
  (no reviewer/process vocabulary); each caveat must change a decision or be
  deleted, apart from the required disclosures (fiscal-label convention, named
  share basis, missing inputs, segment limitation).

### Fixed

- The Portfolio Manager's typed actions (`new_investor_action`, `holder_action`,
  `technical_timing`, `fundamental_view`, `valuation_view`, `decision_confidence`,
  `decision_time_horizon`, `decision_entry_condition`) and `action_status` are
  now declared `AgentState` channels. LangGraph silently dropped those node
  updates, so the structured-actions summary lost the actions, the state log
  recorded an empty `action_status`, and an advisory Portfolio Manager output was
  assessed as controlling by the decision-process check.
- The Fundamentals review outcome (`fundamentals_review_status`,
  `fundamentals_review_model`, `fundamentals_review`) is part of the analyst
  subgraph's `extra_output`. It was dropped on the parent-state merge, so the
  header line, the cache-recorded review and the library (`propagate`/backtest)
  state never carried the review result.
- The Fundamentals repair gate labels a blank report from the run's actual
  analyst selection; it previously read an undeclared `analysts` state key, so
  every blank report was labelled `no_fundamentals_analyst`.

### Removed

- The optional Kronos price-path overlay is gone: `research/kronos.py`, the
  `[kronos]` extra, `scripts/kronos_check.py`, the `--kronos/--no-kronos` flag,
  the `TRADINGAGENTS_KRONOS_*` settings, the `kronos_forecast`/`kronos_status`
  state keys, the `tech_kronos_*` evidence ids, the `KRONOS_STATUS` header line
  and the technical-summary subsection. The technical leg is the indicator and
  relative-momentum evidence only. **Upgrading:** remove the `TRADINGAGENTS_KRONOS_*`
  variables and any `pip install -e ".[kronos]"` from your environment; cached
  forecasts under `<data_cache_dir>/kronos/` can be deleted.

### Fixed

- The flat `reports/fundamentals_report.md` is now written only at the
  final-state pass, after the Fundamentals reviewer and the analyst's revision
  finish. The interim live preview is no longer saved as if it were the reviewed
  report; `reports/fundamentals_review.md` is written beside it. A review that
  remains invalid after `fundamentals_review_attempts` raises
  `FundamentalsReviewError`, so the research team, trading team, risk team and PM
  do not run on the unreviewed draft.
- The reviewer and reviser now inject the run ticker and analysis date into
  direct tool calls, so corpus and vendor tools no longer reject every call with
  `ticker: Field required`.
- The Fundamentals reviewer now runs only after the analyst's final answer. A
  tool-call turn is returned to the graph for tool execution and is not reviewed
  as an empty draft; that was the cause of `REVIEW_FAILED` before the analyst had
  written anything.
- An analyst final message with no text is retried without tools. If it is still
  empty, the node raises `EMPTY_REPORT` before the reviewer runs, so a blank
  draft is not sent to three review calls and misreported as a reviewer failure.
  A model that calls a tool on its wrap-up turn is shown that turn as text and
  asked again, so the last turn ends in report text or a clear failure.
- A Fundamentals pre-read that returns `REVIEW_VERDICT: INVALID` is discarded and
  retried instead of being passed to the review as a dossier. If every pre-read
  attempt fails, the review runs with the no-dossier fallback. The tool-limit
  wrap-up now asks each role for its own output (dossier, review findings or
  revised report) instead of telling the pre-read to return a review verdict.
- A review answer without `REVIEW_VERDICT: PASS|REVISE` is not usable, and a
  REVISE must include a findings table row. The reviewer gets one forced-verdict
  call; an unlabelled reasoning trace is retried, never sent to the writer as
  findings. The pre-read dossier is clipped to its 1,500-word budget before the
  review prompt.
- A model whose `valuation.fair_value_basis` names no share base (for example
  `full_share` when the share bases are `period_end_net` and
  `diluted_average`) no longer publishes a `0-0` P/E band. The valuation falls
  back to the model's EPS basis or another base with a positive EPS and records
  the substitution in the spec warnings. If no positive EPS exists, the band is
  `None` and the P/E method is UNAVAILABLE, never a verified `0-0`. The builder
  also normalises a declared basis that is not a share base.
- The research-model builder retries a length-limited or empty response with a
  compact, direct JSON request. Two unusable responses leave the model
  unavailable and write `.failed.json`. The builder uses the deep model only;
  the reviewer model is not used for the build.
- The revision prompt now requires all eight sections, forbids new material and
  expansion beyond the draft's length, and places `REVIEW_RESPONSE` only after
  Section 8. The parser removes the response block wherever it appears and keeps
  report text on both sides, so later sections are not lost when a model puts
  the block early. If a complete revision still exceeds the 4,500-word cap, the
  runtime deterministically trims prose section by section while keeping tables,
  calculations and `SEGMENT_EVIDENCE`; the trimmed revision is used instead of
  the incomplete draft.
- The Fundamentals reviewer has its own output cap
  (`fundamentals_review_max_tokens`, default 16,384), separate from the
  writer/RM/PM cap. Its pre-read reads every visible corpus document through the
  bounded digest and targeted reads and records an evidence dossier, not a
  competing forecast. Review and revision failures are advisory: the analyst's
  latest draft is published with `REVIEW_FAILED`/`REVISION_FAILED` and the run
  proceeds. The review file is not written to the report tree or appendix; the
  one-line header status remains.
- The Fundamentals report targets 4,000 words including tables and hard-caps at
  4,500 (restored from the temporary 3,200/3,500 cap). The reviewer and the
  deterministic validator use the same constants, and the prompt versions are
  bumped so an older cached report is not reused. Before the reviewer runs,
  missing sections are completed with a targeted section-only call; the final
  report is rechecked and the node raises `INCOMPLETE_REPORT` rather than passing
  a partial report to the debate/RM/PM.
- If the model's `SEGMENT_EVIDENCE` JSON retry fails but the report itself
  explicitly states the limitation, the node records `NO_SEGMENT_DISCLOSURE` or
  `SEGMENT_DATA_INCOMPLETE` with source `REPORT_LIMITATION` and no segment rows.
  A report that does not state the limitation still blocks with
  `SEGMENT_EVIDENCE_SCHEMA_MISSING`; no segment value is inferred.
- The research-model builder retries an empty response with a direct JSON
  request, logs `finish_reason` and the reasoning length, and parses only text
  content blocks. Two empty responses still leave the model unavailable and
  write `<TICKER>.failed.json`.
- The Fundamentals reviewer provider and model prompts now appear on every
  interactive run. Remembered values only preselect the picker; they no longer
  skip it, so a stale or small-context reviewer model (for example
  `tencent/hy4`) cannot be used silently.
- The band-claim rewrite now preserves the report's headings and line breaks.
  It previously split the whole Fundamentals report into sentences and joined
  them with spaces, so the main-report summary selector could not find its
  sections and published a truncated raw dump with inline headings. Salvaged
  oversized sections also keep headings, table rows and bullets on their own
  lines. The at-a-glance line now reads `(base 12,345; band midpoint 38x)`
  instead of implying the base value was struck at the band-midpoint multiple.
- The repo `TradeAgents` wrapper now defaults `OMP_NUM_THREADS=1`, preventing a
  native `torch_cpu.dll` access violation (`0xC0000005`) when the optional
  Kronos forecast loads on Windows/Python builds whose default OpenMP thread
  count crashes torch. An explicitly exported value still wins.
- The `TradeAgents` wrapper now defaults `TRADINGAGENTS_MAX_TOKENS=32768`, so the
  research-model builder's JSON spec and the eight-section Fundamentals report
  are not cut off by a provider's default output cap. An explicitly exported
  value still wins; a ChatGPT plan drops the setting.
- Bloomberg current/net share counts now update the capital-structure ledger
  coherently: when treasury is stated, `issued_shares` is set to
  `vendor current net + treasury` alongside `current_net_shares`, so the
  kernel's `issued - treasury = current net` tie-out still holds. An unknown
  treasury is not fabricated as zero. This prevents a valid model from being
  marked unavailable (and the publication blocked) after the vendor override.

### Added

- `tradingagents/config/*.json` (`controls`, `markets`, `sectors`): version-controlled,
  per-market/per-sector validation config shipped as package data
  (`pyproject.toml: tradingagents = ["config/*.json"]`) and loaded through
  `importlib.resources`, so an installed wheel and a source checkout see the
  same defaults with no working-directory dependency. Only genuine deployment
  scalars are exposed as `TRADINGAGENTS_*` runtime overrides.
- `research/contracts.py`: shared frozen schemas for immutable source labels,
  fiscal period kinds, structured bridge base kinds, price session statuses,
  benchmark records and the numeric-claim registry.
- `research/numeric_claims.py`: a registry of exactly the figures eligible to be
  checked (`[[...]]` model marks, controlling drivers, valuation inputs,
  decision-critical outputs) with source/formula lineage, period, unit, currency
  and status. Unmarked prose is never scanned. Persisted in the run state and
  summarised cleanly in `1c_audit`.
- `research/evidence.claim_findings`: a guidance finding now needs a model
  forecast figure, a full-year company-guidance claim and no negation. Quarterly,
  exposure, capex, historical and heading references, plus explicit denials, are
  out of scope. `research/evidence.benchmark_findings` requires a stored,
  source-referenced benchmark behind every beat/miss claim.
- `research/conflicts.py`: controlling-driver conflicts keep every candidate
  with its source lineage and conflict status; the base is chosen only by a
  structured, config-driven `base_case_rule`. No valid rule leaves the base
  unresolved and blocks `VERIFIED` and decision use. Nothing is labelled
  "conservative".
- `research/schemas.Bridge.base_kind` + `research/kernel.py`: a structured base
  kind (`SOURCE_ACTUAL`, `LATEST_QUARTER_RUN_RATE`, `LTM`,
  `MANAGEMENT_GUIDANCE`, `MODEL_FORECAST`) reconciles the base period and base
  value against the spec block; narrative prose is never parsed. `render.py`
  derives the base sentence from those fields.
- `research/price_authority.py`: `PriceValidation`/`validate_session` classify
  each price's session (`COMPLETE_OFFICIAL_CLOSE`, `INCOMPLETE`, `PROVISIONAL`,
  `SINGLE_PRINT`) from zero volume, single prints, near-limit moves, missing
  sessions, corporate-action breaks and a second-source cross-check. A failed
  session cannot keep `VERIFIED_CLOSE`; technical triggers and price-based
  returns are marked unreliable. All thresholds come from packaged config.
- `research/decision_checks.status_rollup`: model, publication and decision
  status derive from the weakest controlling check. A "should not be used"
  warning forces `PRODUCTION_DECISION_ALLOWED = FALSE` and `decision_status =
  PROVISIONAL`; "verified"/"validated" is scrubbed from the investor report.
- `reporting.validate_main_report`: empty/required sections, unresolved citation
  links, raw internal labels and broken markup; required-section enforcement is
  config-driven (no ticker branch).
- `research/assumptions.validate_wording`: a bare "verified fair value" without
  the assumption qualification is rejected; `CALCULATION_STATUS` and
  `ASSUMPTION_STATUS` remain independent axes.
- `research/sensitivity.validate_propagation` and the publication roll-up: a
  material shock that leaves net income, EPS, fair value or expected return
  unchanged is a failed sensitivity and is excluded from decision use.
- `research/valuation_registry.scrub_summary` removes rejected, superseded and
  stress ranges (and a failed method's per-share comparison) from the investor
  summary; `recommendation.assess` stores fundamental view, trading action and
  expected-return band as separate fields with a structured override reason.
- `tests/fixtures/archetypes/archetypes.json` and
  `tests/test_archetype_regressions.py`: nine synthetic universal archetypes
  (manufacturer, loss-making software, bank, REIT, commodity producer,
  non-December fiscal year, dual listing/ADR, restatement, split/issuance).

### Fixed

- A verified-valuation decision is no longer blocked when the PM's free-form
  `decision_audit` omits confirmation/invalidation conditions. The conditions are
  taken from the decision's structured triggers; a documentation-only gap is a
  published qualification, while a substantive audit failure and a real
  SOURCE/MODEL verification failure still block. A `DECISION_CHECK` failure no
  longer becomes `MODEL_STATUS=FAILED` when the model checks passed.
- The number audit no longer reports bridge-line flow-through percentages (e.g.
  "45% incremental gross margin") as marked figures that disagree with the model;
  they are definition notes. The 2383.TW run reported five such false failures.
- `scripts/replay_report.py` re-renders a completed run from
  `full_states_log_<date>.json` and the cached model spec, with no LLM or vendor
  call. The state log now persists `decision_audit_result` and the derived status
  fields the replay needs.
- A cached model is re-checked against a freshly scanned corpus before reuse. A
  source published after the model's as-of date is incompatible, and the header
  prints both dates. If the final number audit finds the spec incompatible, the
  report is diagnostic-only: the rating and fair value are withheld.
- A market snapshot whose session has not closed drops the current bar and uses
  the last completed close. A technical close that differs from the controlling
  price is unverified, so ATR, EMA distance and triggers cannot use a second
  price basis.
- A detected convertible with no resolved treatment blocks EV/EBITDA. A
  structured convertible is treated as debt or assumed converted
  deterministically from its conversion price; an unresolved one is never
  silently excluded from both debt and the share count.
- One controlling P/E base multiple is stored on the valuation; sensitivities
  derive from it, and the report labels the band midpoint separately from an
  analyst Base scenario.
- The renderer blocks unresolved placeholders, numbered section references and
  duplicated adjacent figures. Abbreviations such as i.e./e.g. no longer split
  sentences, and a sizing disclaimer is moved out of downgrade evidence.
- Presentation failures no longer withhold a rating. Cross-references,
  placeholders, duplicated figures, raw document ids and empty sections are
  auto-repaired first; a remaining defect is published as a named qualification
  with its line and offending text. Only a failed controlling model, data or
  decision check may block. A blocked report scrubs the PM's rating from the
  header, at-a-glance line, summary and Portfolio Manager section.
- A production run uses the complete current corpus only. Every visible evidence
  document is checked for readable bytes and extractable text; an unreadable or
  image-only document makes the model `UNAVAILABLE` (`CORPUS INCOMPLETE`) instead
  of building or reusing a forecast from a partial corpus. The header prints
  `Corpus integrity: COMPLETE/INCOMPLETE`.
- Production reports no longer reference a prior or stale model. The forecast is
  built or reused only from the current corpus; stale references remain available
  to diagnostic/replay runs in the appendix.
- Every visible top-level corpus document is read. The builder gives each document
  a bounded excerpt, the Fundamentals Analyst receives a bounded digest of all of
  them, and `read_all_research_documents` returns the same digest. Extraction is
  cached per process, and subdirectories are not read.
- Empty sections are omitted from the main report instead of publishing a blank
  heading.
- A supplied corpus directory is scanned top-level only; subdirectories need an
  explicit `recursive=True`.
- A blocked report now always saves: publication-gate reasons can no longer
  carry a raw `[[...]]` model mark into the header, the decision note or the
  main report (`evidence._with_sentence`, `trading_graph`,
  `reporting._header`/`_publication_sections`). Previously a quoted sentence in
  a finding made the renderer reject the whole report and left an empty folder.
- Beat/miss claims are diagnostics, not publication blockers. A prose heuristic
  cannot distinguish "beat/miss monitoring cadence" from a claim that a beat
  occurred, so `benchmark_findings` is no longer wired into the publication
  gate; the stored `benchmark_records` registry remains as structured evidence.
- The repair gate's downgrade of an unverified `blocking` challenge now reaches
  the correction ledger (`downgrade_blocking_corrections`). Previously the
  counts said "material" while `model_corrections` still said `blocking`, so
  SOURCE_CHECK failed and publication was blocked after the gate had already
  decided the defect must not withhold the rating.
- `1c_audit` no longer reports 21 false-positive "evidence-classification
  problem(s)" on a clean run: the guidance check now requires a figure and
  respects negations and quarterly/non-financial guidance. A genuine
  forecast-as-guidance defect is still flagged.
- `input_probe._unit_ok` accepts scale-suffixed units for every ISO currency
  (`TWD_bn`, `KRW_m`, `HKD_bn`, …) instead of a hardcoded currency allowlist,
  so a non-JPY/USD/EUR/GBP model no longer suppresses EV/EBITDA inputs.
- `values` adds `Percentage`, `BasisPoints` and `MarketCap`, and rejects
  incompatible typed division (`FairValue / TradingVolume`).
- Renderer validation no longer treats legitimate empty brackets (`guidance
  keys ([])`, JSON `[]`, markdown checkboxes, fenced code) as an empty citation,
  and a failed validation no longer leaves an empty report directory.
- `within_rounding_tolerance` accepts the small precision difference between a
  vendor statement and a model row (`12.734` vs `12.7398`) while still rejecting
  a genuine misquote (`60.5` vs `60.885`).
- Conversion-claim checking only reacts to explicit conversion phrases, so a
  conjunction ("bonus issues or rights issues") no longer becomes a unit error;
  scientific notation is no longer partially matched as a scaled amount.
- The publication gate strips its own appended `**Publication blocked**` note
  before scanning prose, and `prepare_final_state` is idempotent, so a second
  call from `save_reports` cannot re-fire the same findings.
- Spec reuse no longer forces a rebuild after a blocked publication when the
  build inputs (`provenance.check`) still match: a blocked report is a
  report-level problem, not a spec defect.
- A transient provider failure (a 429 or 5xx) no longer aborts a run: every
  graph node retries on a bounded exponential backoff (`graph.setup.LLM_RETRY_POLICY`,
  five attempts, 2s→60s) while a 400/401/404 fails immediately. The provider
  SDK's own retry budget sits underneath, so a burst of throttling that outlives
  the SDK's backoff is still ridden out instead of killing the run.

### Changed

- `builder.build_spec` and `_build_spec_from_corpus` refuse to build a model
  from unreadable corpus documents instead of silently falling back to vendor
  statements and LLM guesses. A partly unreadable corpus (one image-only
  document among readable ones) is logged and still builds; `image_only` now
  requires a strict majority of blank pages.
- Reuse no longer depends on elapsed time, `trade_date` or price; the visible
  document set at the analysis date is part of the reuse key.
- Receipt writes are best-effort: a read-only spec directory or a missing
  corpus manifest logs a warning instead of losing a finished report.
- `SOURCE_EVIDENCE` appears in the header only when extraction failed, so
  vanilla and clean runs keep their existing header.
