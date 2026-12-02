"""Reader-facing text: no raw model marks, no duplicate sections, no mangled disclosure."""

from __future__ import annotations

from tradingagents import reporting
from tradingagents.research import segments


def test_the_main_report_strips_model_marks(tmp_path):
    state = {
        "trade_date": "2026-11-25",
        "final_trade_decision": (
            "**Rating**: Buy\n\n**Catalysts**: Q4 revenue [[71.0]] and price "
            "[[54.72]]."
        ),
        "fundamentals_report": (
            "## 3. Latest results and operating drivers\n\nUnique body.\n"
        ),
        "market_report": "Trend is down.",
        "publication_status": "OK",
    }

    path = reporting.write_report_tree(state, "TEST", tmp_path, html=False)
    main = path.read_text(encoding="utf-8")

    assert "[[" not in main
    assert "71.0" in main


def test_one_heading_cannot_supply_two_fundamental_sections():
    items = reporting._fundamental_components(
        "## 3. Latest results and operating drivers\n\nUnique body.\n"
    )
    assert sum("Unique body" in item for item in items) == 1


def test_the_canonical_segment_limitation_is_not_rewritten():
    text = (
        "The consolidated forecast is not segment-reconciled and is classified "
        "as top-down."
    )
    assert "not segment-reconciled" in segments.neutralise_bottom_up(text)


def test_a_bold_heading_technical_report_produces_a_summary():
    text = (
        "**Technical analysis - TEST**\n\n"
        "**1. Technical conclusion**\n\n"
        "The 10-day EMA is 100 and the 50-day SMA is 120; trend is down. "
        "MACD is negative and ATR is 10% of price.\n\n"
        "**2. Evidence**\n\n"
        "- Price is below the 50-day SMA.\n\n"
        "**5. Investment implication**\n\n"
        "Wait for confirmation before adding exposure.\n"
    )
    items = reporting._technical_components(text)
    assert items
    assert any("**Trend**" in item for item in items)
    assert any("**Momentum**" in item for item in items)


def test_an_empty_valuation_link_is_unwrapped():
    cleaned = reporting._clean("The evidence [valuation]() is not a link.")
    assert "[valuation]()" not in cleaned
    assert "valuation" in cleaned


def test_public_text_maps_document_ids_and_strips_internal_labels():
    import json

    state = {
        "document_titles": json.dumps({"doc-1": "Annual Report"}),
        "technical_evidence": json.dumps([
            {"evidence_id": "tech_atr_elevated", "metric": "atr_elevated"}
        ]),
    }
    text = (
        "See [doc-1 p.4], bare doc-1, tech_atr_elevated, "
        "(FUNDAMENTAL MODEL 1.0.0), "
        r"C:\Users\me\models\TEST.json, a\_b."
    )
    clean = reporting._sanitize_public_text(text, state)
    assert "[Annual Report p.4]" in clean
    assert "doc-1" not in clean
    assert "atr elevated" in clean
    assert "FUNDAMENTAL MODEL" not in clean
    assert "model 1.0.0" not in clean
    assert "C:\\" not in clean
    assert "a_b" in clean


def test_a_populated_technical_summary_does_not_raise_a_false_gate(tmp_path):
    state = {
        "trade_date": "2026-11-25",
        "final_trade_decision": "**Rating**: Hold\n\n**Executive Summary**: test.",
        "market_report": (
            "**Technical analysis - TEST**\n\n"
            "**1. Technical conclusion**\n\n"
            "The 10-day EMA is 100 and the 50-day SMA is 120; trend is down. "
            "MACD is negative and ATR is 10% of price.\n\n"
            "**5. Investment implication**\n\n"
            "Wait for confirmation before adding exposure.\n"
        ),
        "publication_status": "OK",
    }
    path = reporting.write_report_tree(state, "TEST", tmp_path, html=False)
    main = path.read_text(encoding="utf-8")
    assert "REPORT VALIDATION FAILED" not in main
    assert "**Trend**" in main


def test_the_header_shows_only_the_model_file_name():
    state = {
        "trade_date": "2026-11-25",
        "research_model_source": "reused",
        "research_model_path": r"C:\Users\me\models\TEST.json",
        "research_model_created_at": "2026-11-25T10:00:00",
        "spec_compatibility": "compatible",
    }
    header = reporting._header("TEST", state, None)
    assert "C:\\" not in header
    assert "TEST.json" in header


def test_the_agent_price_block_separates_valuation_from_the_intraday_print():
    from tradingagents.agents import context

    block = context.controlling_price_block({
        "research_price": 101.0,
        "price_source": "VERIFIED_CLOSE",
        "price_as_of": "2026-11-24",
        "price_session": "LAST_CLOSE",
        "intraday_price": 110.0,
        "intraday_as_of": "2026-11-25",
    })
    assert "101" in block
    assert "LAST_CLOSE" in block
    assert "110" in block
    assert "timing evidence only" in block


def test_a_section_with_no_body_fails_the_gate():
    body = (
        "# Trading Analysis Report: TEST\n\n"
        "## Technical Summary\n\n"
        "## Catalysts and Risks\n\n- A condition."
    )
    problems = reporting._required_section_problems(
        body, {"final_trade_decision": "**Rating**: Hold"}
    )
    assert "empty required section: Technical Summary" in problems


def test_an_over_budget_section_may_point_to_the_appendix():
    body = (
        "# Trading Analysis Report: TEST\n\n"
        "## Technical Summary\n\n"
        "_Section shortened for length. Further detail is in `appendix.md`._"
    )
    problems = reporting._required_section_problems(
        body, {"final_trade_decision": "**Rating**: Hold"}
    )
    assert problems == []


def test_a_section_with_only_the_bare_appendix_pointer_fails_the_gate():
    body = (
        "# Trading Analysis Report: TEST\n\n"
        "## Fundamental Summary\n\n"
        "_Further detail is in `appendix.md`._"
    )
    problems = reporting._required_section_problems(
        body, {"final_trade_decision": "**Rating**: Hold"}
    )
    assert "empty required section: Fundamental Summary" in problems


def test_an_empty_label_with_only_an_appendix_pointer_fails_the_gate():
    problems = reporting.validate_rendered(
        "**What would invalidate the view**:\n\n"
        "_Further detail is in `appendix.md`._"
    )
    assert any("empty label" in problem for problem in problems)


def test_an_empty_trigger_list_is_omitted_not_an_empty_label():
    import json

    items = reporting._catalysts_components(
        "**Rating**: Hold",
        {
            "decision_triggers": json.dumps({
                "forecast_revision": [],
                "rating_review": [],
                "thesis_invalidation": [],
            })
        },
    )
    assert not any("What would invalidate the view" in item for item in items)
    problems = reporting.validate_rendered("\n\n".join(items))
    assert not any("empty label" in problem for problem in problems)


def test_a_presentation_failure_publishes_with_a_qualification(tmp_path):
    """A cosmetic defect must not withhold a rating that the controlling checks passed."""
    state = {
        "trade_date": "2026-11-25",
        "final_trade_decision": (
            "**Rating**: Buy\n\n**Executive Summary**: the base base not stated.\n\n"
            "**Evidence to upgrade**: revenue grows.\n\n"
            "**Evidence to downgrade**: margin falls."
        ),
        "fundamentals_report": "## 3. Latest results\n\nSee doc-unresolved-1.",
        "market_report": "Trend is down but the technical report is present.",
        "publication_status": "OK",
        "published_decision": "BUY",
        "final_rating": "Buy",
    }
    path = reporting.write_report_tree(state, "TEST", tmp_path, html=False)
    main = path.read_text(encoding="utf-8")
    assert "REPORT VALIDATION QUALIFICATIONS" in main
    assert "unresolved placeholder 'not stated'" in main
    assert "- PUBLISHED_DECISION: Buy" in main
    assert "- VALIDATION_STATUS: PASS_WITH_QUALIFICATION" in main
    assert "- PUBLISHED_DECISION: NOT_RATED" not in main
    assert "base base" not in main


def test_a_missing_base_is_repaired_from_the_model_band(tmp_path):
    state = {
        "trade_date": "2026-11-25",
        "final_trade_decision": (
            "**Rating**: Buy\n\n"
            "**Executive Summary**: fair value 100-200 (base not stated).\n\n"
            "**Evidence to upgrade**: revenue grows.\n\n"
            "**Evidence to downgrade**: margin falls."
        ),
        "research_fair_value_low": 100.0,
        "research_fair_value_high": 200.0,
        "publication_status": "OK",
        "published_decision": "BUY",
        "final_rating": "Buy",
    }
    path = reporting.write_report_tree(state, "TEST", tmp_path, html=False)
    main = path.read_text(encoding="utf-8")

    assert "(base 150)" in main
    assert "base not stated" not in main
    assert "unresolved placeholder 'not stated'" not in main
    banner = next(line for line in main.splitlines() if line.startswith("> - "))
    assert banner.count("missing base from band midpoint") == 1


def test_the_pm_rationale_keeps_every_point_it_announces():
    text = (
        "**Investment Thesis**: Three points carry the decision. "
        "First, revenue is accelerating. Second, margins are expanding. "
        "Third, the multiple is below peers. Fourth, this point is extra."
    )
    rationale = reporting._core_rationale(text)
    assert "First," in rationale
    assert "Second," in rationale
    assert "Third," in rationale
    assert "Fourth," not in rationale


def test_unvalidated_trader_levels_are_omitted_from_the_executive_summary():
    state = {"trader_status": "advisory"}
    text = (
        "Initiate only on limit fills inside 3,200-3,370 (no market orders). "
        "Add exposure only on a Q4 gross margin of at least 38.0%."
    )
    cleaned = reporting._strip_unvalidated_levels(text, state)
    assert "3,200" not in cleaned
    assert "market orders" not in cleaned
    assert "38.0%" in cleaned
    assert "not schema-validated" in cleaned


def test_a_band_comparison_is_generated_from_structured_fields():
    state = {
        "research_fair_value_low": 3_081,
        "research_fair_value_high": 6_163,
        "research_price": 3_370,
        "research_currency": "TWD",
    }
    sentence = reporting._band_price_sentence(state)
    assert "inside the modelled" in sentence
    assert "TWD 289" in sentence
    assert "TWD 2,793" in sentence
    rewritten = reporting._rewrite_band_claims(
        "The shares at TWD 3,370 sit TWD 308 below the low end of the 3,081-6,163 range.",
        state,
    )
    assert "TWD 308 below" not in rewritten
    assert "inside the modelled" in rewritten


def test_a_band_rewrite_preserves_headings_and_paragraphs():
    state = {
        "research_fair_value_low": 3_081,
        "research_fair_value_high": 6_163,
        "research_price": 3_370,
        "research_currency": "TWD",
    }
    text = (
        "# Fundamental Analysis: TEST\n\n"
        "## 1. Executive conclusion\n\n"
        "The shares at TWD 3,370 sit TWD 308 below the low end of the "
        "3,081-6,163 range.\n\n"
        "## 2. Actual results\n\nRevenue 100.\n"
    )

    rewritten = reporting._rewrite_band_claims(text, state)

    assert "inside the modelled" in rewritten
    assert "TWD 308 below" not in rewritten
    assert "## 1. Executive conclusion" in rewritten
    assert "## 2. Actual results" in rewritten
    assert rewritten.count("\n") == text.count("\n")


def test_a_band_rewrite_does_not_leave_a_fragment_after_an_abbreviation():
    state = {
        "research_fair_value_low": 3_081,
        "research_fair_value_high": 6_163,
        "research_price": 3_370,
        "research_currency": "TWD",
    }
    text = (
        "At 3,370 the stock is below the 3,081-6,163 range "
        '(vs. TWSE down 17%) [doc, JPM]. The gap closes on delivery.'
    )

    rewritten = reporting._rewrite_band_claims(text, state)

    assert "inside the modelled" in rewritten
    assert "TWSE down 17%" not in rewritten
    assert "The gap closes on delivery." in rewritten


def test_a_fundamentals_summary_keeps_section_blocks_when_a_band_claim_is_rewritten():
    state = {
        "research_fair_value_low": 3_081,
        "research_fair_value_high": 6_163,
        "research_price": 3_370,
        "research_currency": "TWD",
    }
    text = (
        "# Fundamental Analysis: TEST\n\n"
        "## 1. Executive conclusion\n\n"
        "The shares at TWD 3,370 sit TWD 308 below the low end of the "
        "3,081-6,163 range.\n\n"
        "## 2. Actual results\n\nRevenue 100.\n\n"
        "## 3. Industry and product drivers\n\nVolume.\n\n"
        "## 4. Forecast and bridges\n\nBridge.\n"
    )

    items = reporting._fundamental_components(text, state)

    assert len(items) >= 2
    assert all(item.startswith("### ") for item in items)
    assert any("Latest results" in item for item in items)
    assert not any(
        "## 2. Actual results" in item and "## 3." in item for item in items
    )


def test_salvaged_units_keep_headings_and_table_rows_on_their_own_lines():
    text = (
        "### Fundamental summary\n"
        "| A | B |\n"
        "|---|---|\n"
        "| 1 | 2 |\n"
        "Revenue grew."
    )

    out = reporting._salvage_units(text, 20)

    assert "### Fundamental summary" in out
    assert "\n| A | B |" in out
    assert "\n|---|---|" in out
    assert "\n| 1 | 2 |" in out


def test_the_at_a_glance_line_separates_the_base_from_the_band_multiple():
    state = {
        "final_rating": "Hold",
        "controlling_fair_value_low": 9_602,
        "controlling_fair_value_high": 16_461,
        "controlling_fair_value_base": 12_345,
        "valuation_multiple_base": 38.0,
        "research_price": 10_560,
    }

    sentence = reporting._structured_executive_summary(state)

    assert "(base 12,345; band midpoint 38x)" in sentence
    assert "38x 12,345" not in sentence


def test_a_vendor_indicator_is_marked_as_not_the_verified_snapshot():
    import json

    state = {
        "technical_evidence": json.dumps([
            {
                "evidence_id": "tech_close_below_50sma",
                "metric": "close_vs_50sma",
                "observed_value": 3_370,
                "comparison_value": 4_711,
                "direction": "below",
                "timeframe": "daily",
                "source_refs": ["technical-analysis"],
            }
        ])
    }
    text = reporting._mark_vendor_indicators(
        "The vendor 50-day average is TWD 4,733, versus a close of TWD 3,370.",
        state,
    )
    assert "not the verified snapshot" in text
    assert "4,711" in text



def test_a_derived_annual_guidance_row_is_not_called_company_guidance():
    from types import SimpleNamespace

    from tradingagents.research import evidence

    spec = SimpleNamespace(
        guidance={"FY2026": {}},
        forecast={"FY2026": {}},
        warnings=["FY2026 guidance row is derived from 9M26 actuals plus Q4 guidance."],
        consensus=None,
        quarterly_plan=None,
    )
    assert evidence.derived_guidance(spec) is True
    assert "model-derived" in evidence.benchmark_statement(spec)
    assert "company-issued annual guidance" in evidence.benchmark_statement(spec)
