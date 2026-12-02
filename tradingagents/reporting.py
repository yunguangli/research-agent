"""Reusable report-tree writer shared by the CLI and the programmatic API.

Writes a run's per-section markdown (analysts, research, trading, risk,
portfolio) plus a consolidated ``complete_report.md`` under ``save_path``. The
CLI and ``TradingAgentsGraph.save_reports`` both call this, so a headless / API
run produces the same on-disk report tree a CLI run does.
"""

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

from tradingagents.agents.rating import display_decision, run_rating


def analyst_names(keys) -> list[str]:
    """The analysts as users select them: the sentiment analyst's key is "social"."""
    return ["sentiment" if key == "social" else key for key in keys or []]


def debt_provisional_reason(final_state: dict) -> str:
    """The unresolved challenge that leaves the debt or EV inputs provisional.

    A convertible classified as equity dilutes; classified as debt it belongs in
    gross debt. When the model leaves that unresolved, EV/EBITDA is still
    published, but labelled PROVISIONAL rather than VERIFIED.
    """
    try:
        data = json.loads(str(final_state.get("model_challenges") or "{}"))
    except ValueError:
        return ""
    for challenge in data.get("challenges") or []:
        if str(challenge.get("severity")) not in {"material", "blocking"}:
            continue
        if challenge.get("proposed_values"):
            continue
        fields = " ".join(str(field) for field in (challenge.get("affected_fields") or []))
        if re.search(r"convertible|net_debt|gross_debt|debt|ev_ebitda", fields, re.IGNORECASE):
            reason = str(challenge.get("challenge_type") or "debt treatment unresolved")
            return f"{reason.rstrip('.')} — detected but unresolved; not repaired"
    return ""


def _document_title_map(final_state: dict) -> dict[str, str]:
    try:
        raw = json.loads(str(final_state.get("document_titles") or "{}"))
    except ValueError:
        return {}
    return {
        str(key): str(value) for key, value in raw.items()
    } if isinstance(raw, dict) else {}


_RELATIVE_LABELS = {
    "tech_excess_return_5d_above": "5-session excess return vs benchmark (positive)",
    "tech_excess_return_5d_below": "5-session excess return vs benchmark (negative)",
    "tech_excess_return_1m_above": "1-month excess return vs benchmark (positive)",
    "tech_excess_return_1m_below": "1-month excess return vs benchmark (negative)",
    "tech_excess_return_3m_above": "3-month excess return vs benchmark (positive)",
    "tech_excess_return_3m_below": "3-month excess return vs benchmark (negative)",
    "tech_excess_return_6m_above": "6-month excess return vs benchmark (positive)",
    "tech_excess_return_6m_below": "6-month excess return vs benchmark (negative)",
    "tech_beta_adjusted_excess_5d_above": "5-session beta-adjusted excess return (positive)",
    "tech_beta_adjusted_excess_5d_below": "5-session beta-adjusted excess return (negative)",
    "tech_beta_adjusted_excess_1m_above": "1-month beta-adjusted excess return (positive)",
    "tech_beta_adjusted_excess_1m_below": "1-month beta-adjusted excess return (negative)",
    "tech_beta_adjusted_excess_3m_above": "3-month beta-adjusted excess return (positive)",
    "tech_beta_adjusted_excess_3m_below": "3-month beta-adjusted excess return (negative)",
    "tech_beta_adjusted_excess_6m_above": "6-month beta-adjusted excess return (positive)",
    "tech_beta_adjusted_excess_6m_below": "6-month beta-adjusted excess return (negative)",
}


def _technical_label_map(final_state: dict) -> dict[str, str]:
    try:
        items = json.loads(str(final_state.get("technical_evidence") or "[]"))
    except ValueError:
        return {}
    mapping: dict[str, str] = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        evidence_id = str(item.get("evidence_id") or "")
        if not evidence_id:
            continue
        label = _RELATIVE_LABELS.get(evidence_id) or str(
            item.get("metric") or evidence_id.removeprefix("tech_")
        )
        mapping[evidence_id] = label.replace("_", " ").strip() or "technical evidence"
    return mapping


def _label_net_profit_basis(text: str) -> str:
    """Say "total" when an unqualified net profit differs from the attributable one.

    A filing often shows both. The attributable figure is the model input; an
    unqualified cash-flow figure that differs is the total including minorities.
    """
    attributable = re.findall(
        r"net\s+profit\s+attributable[^.\n]{0,40}?([\d][\d,]*(?:\.\d+)?)",
        text or "",
        re.IGNORECASE,
    )
    if not attributable:
        return text
    try:
        reference = float(attributable[0].replace(",", ""))
    except ValueError:
        return text

    def replace(match):
        prefix, gap, value = match.group(1), match.group(2), match.group(3)
        if "attributable" in gap.lower():
            return match.group(0)
        try:
            number = float(value.replace(",", ""))
        except ValueError:
            return match.group(0)
        if abs(number - reference) > max(1.0, abs(reference) * 0.01):
            return match.group(0)
        return f"{prefix} (total){gap}{value}"

    return re.sub(
        r"\b(net\s+profit)\b(?! attributable)([^.\n]{0,30}?)([\d][\d,]*(?:\.\d+)?)",
        replace,
        text,
        flags=re.IGNORECASE,
    )


_MONEY_SCALES = {
    "thousand": 1e3, "thousands": 1e3, "k": 1e3,
    "million": 1e6, "millions": 1e6, "mn": 1e6, "m": 1e6, "mm": 1e6,
    "billion": 1e9, "billions": 1e9, "bn": 1e9, "b": 1e9,
}
_UNIT_SCALES = {"k": 1e3, "m": 1e6, "mn": 1e6, "mm": 1e6, "bn": 1e9, "b": 1e9}


def _target_money_unit(final_state: dict) -> tuple[str, float, str] | None:
    unit = str((final_state or {}).get("research_unit") or "").strip()
    currency = str((final_state or {}).get("research_currency") or "").strip()
    if not unit:
        return None
    parts = unit.split("_", 1)
    if not currency:
        currency = parts[0]
    suffix = parts[1].lower() if len(parts) > 1 else ""
    factor = _UNIT_SCALES.get(suffix)
    if not factor:
        return None
    return currency, factor, suffix


def _normalize_money_units(text: str, final_state: dict) -> str:
    """Write statement amounts in the report's own scale.

    "TWD 38,548,717 thousand" and "TWD 141,227m" are the same currency in two
    scales. A reader should not have to convert; the report uses one scale.
    """
    target = _target_money_unit(final_state)
    if target is None:
        return text
    currency, target_factor, suffix = target
    pattern = re.compile(
        rf"\b({re.escape(currency)})\s*([\d][\d,]*(?:\.\d+)?)\s*"
        r"(thousand[s]?|million[s]?|mn|mm|m|billion[s]?|bn|b|k)\b",
        re.IGNORECASE,
    )

    def replace(match):
        source = match.group(3).lower()
        source_factor = _MONEY_SCALES.get(source)
        if source_factor is None or source_factor == target_factor:
            return match.group(0)
        try:
            value = float(match.group(2).replace(",", ""))
        except ValueError:
            return match.group(0)
        converted = value * source_factor / target_factor
        decimals = 1 if suffix in {"bn", "b"} else 0
        return f"{match.group(1)} {converted:,.{decimals}f}{suffix}"

    return pattern.sub(replace, text)


def _sanitize_public_text(text: str, final_state: dict) -> str:
    """Reader-facing text: document titles, no internal ids, paths or escapes."""
    text = str(text or "")
    text = _label_net_profit_basis(text)
    text = _normalize_money_units(text, final_state)
    titles = _document_title_map(final_state)
    if titles:
        def resolve(document_id: str) -> str:
            if document_id in titles:
                return titles[document_id]
            matches = [
                key for key in titles
                if key.startswith(document_id) or document_id.startswith(key)
            ]
            if len(matches) == 1:
                return titles[matches[0]]
            return document_id

        def _doc(match):
            document_id = match.group(1)
            suffix = match.group(2) or ""
            return f"[{resolve(document_id)}{suffix}]"
        text = re.sub(r"\[(doc-[A-Za-z0-9._-]+)([^\]]*)\]", _doc, text)
        # Bare ids in a document list or a semicolon-separated citation.
        text = re.sub(
            r"doc-[A-Za-z0-9._-]+",
            lambda match: resolve(match.group(0)),
            text,
        )
    for evidence_id, label in _technical_label_map(final_state).items():
        text = text.replace(evidence_id, label)
    # Internal evidence tags are routing labels, never reader-facing citations.
    text = re.sub(
        r"\[(?:" + "|".join(_EVIDENCE_TAGS) + r")\]", "", text, flags=re.IGNORECASE
    )
    text = re.sub(r"\(technical-analysis-[^)]*\)", "(technical analysis)", text)
    text = re.sub(r"\btechnical-analysis-[A-Za-z0-9._-]+", "technical analysis", text)
    text = re.sub(
        r"\s*\(?\s*rating vocabulary[^)\n]*\)?",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\(?\s*FUNDAMENTAL MODEL[^)\n]*\)?", "(research model)", text
    )
    text = re.sub(r"\s*[—–-]\s*model\s+\d+(?:\.\d+)*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bmodel\s+\d+\.\d+\.\d+\b", "", text, flags=re.IGNORECASE)
    def _path(match):
        from pathlib import Path

        return Path(match.group(0)).name
    text = re.sub(r"[A-Za-z]:\\[^\s\)\]]+", _path, text)
    text = re.sub(r"/(?:home|Users|tmp)/[^\s\)\]]+", _path, text)
    text = text.replace("\\_", "_")
    return text


def _scrub_unverified_labels(text: str, final_state: dict) -> str:
    """Do not call a band "verified" when the assumption is not verified.

    Calculation verification and assumption support are different claims. A
    qualified or degraded run keeps the numbers but loses the word "verified".
    """
    if not text:
        return text
    status = str(final_state.get("overall_model_status") or "").upper()
    allowed = final_state.get("verified_label_allowed")
    if allowed is not False and status not in {
        "DEGRADED", "FAILED", "PASS_WITH_QUALIFICATION", "UNVERIFIED",
    }:
        return text
    text = re.sub(r"\bverified band\b", "Modelled band", text, flags=re.IGNORECASE)
    text = re.sub(r"\bverified fair value\b", "modelled fair value", text, flags=re.IGNORECASE)
    text = re.sub(r"\bverified range\b", "modelled range", text, flags=re.IGNORECASE)
    return text


def _empty_label_problems(text: str) -> list[str]:
    """A bold label followed by no body is an empty required field.

    The appendix pointer is not a body: "What would invalidate the view:" with
    only "Further detail is in appendix.md" tells the reader nothing and must
    fail the gate rather than pass as a populated section.
    """
    problems: list[str] = []
    lines = str(text or "").splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\s*\*\*([^*\n]+?)\*\*:\s*$", line)
        if not match:
            continue
        body: list[str] = []
        cursor = index + 1
        while cursor < len(lines):
            candidate = lines[cursor]
            stripped = candidate.strip()
            if not stripped:
                cursor += 1
                continue
            if candidate.lstrip().startswith("#"):
                break
            if re.match(r"^\s*\*\*[^*\n]+\*\*\s*:?", candidate):
                break
            if stripped.rstrip(".") == _APPENDIX_POINTER.rstrip("."):
                # A label whose only content is the bare appendix pointer is an
                # empty field. The truncation pointer is not a body either: a
                # label is a sub-item, not a section that can be shortened.
                cursor += 1
                continue
            if stripped.startswith("_Further detail is in"):
                cursor += 1
                continue
            if stripped.startswith("_Section shortened for length"):
                cursor += 1
                continue
            body.append(stripped)
            cursor += 1
        if not body:
            problems.append(f"empty label with no body: {match.group(1)}")
    return problems


def _located(check: str, text: str, match: re.Match[str]) -> str:
    """A check name with the offending text and the line it appears on."""
    line = text[: match.start()].count("\n") + 1
    snippet = " ".join(text[match.start(): match.start() + 100].split())
    return f"{check} at line {line}: {snippet!r}"


def validate_rendered(*texts: str) -> list[str]:
    """Broken markup that must not reach a reader.

    Only unambiguous artefacts are blocked; legitimate empty lists, checkboxes
    and JSON fragments are not citations and are left alone.
    """
    joined = "\n".join(str(text or "") for text in texts)
    problems: list[str] = []
    if "[[" in joined:
        problems.append("model marks remain: [[ ]]")
    placeholder = re.search(r"\{\{[^{}\n]+\}\}", joined)
    if placeholder:
        problems.append(_located("unresolved {{placeholder}}", joined, placeholder))
    if re.search(r"(?m)^\s*TECHNICAL_EVIDENCE\s*:", joined):
        problems.append("raw internal label: TECHNICAL_EVIDENCE")
    if re.search(r"\]\(\s*\)", joined):
        problems.append("empty link")
    if re.search(r"\[\s*\]\(\s*[^)]*\)", joined):
        problems.append("empty link label")
    if re.search(r"\b(?:shows?|see|cite[sd]?|filing|source)\s*\[\]", joined, re.IGNORECASE):
        problems.append("empty citation")
    if re.search(
        r"\[(?:" + "|".join(_EVIDENCE_TAGS) + r")\]", joined, re.IGNORECASE
    ):
        problems.append("internal evidence tag")
    if re.search(r"\bFUNDAMENTAL MODEL\b", joined):
        problems.append("raw internal model label")
    if re.search(r"\bmodel\s+\d+\.\d+\.\d+\b", joined, re.IGNORECASE):
        problems.append("raw model version")
    if re.search(r"\btechnical-analysis-[A-Za-z0-9._-]+", joined):
        problems.append("raw technical source id")
    if re.search(r"rating vocabulary not supplied", joined, re.IGNORECASE):
        problems.append("internal wording: rating vocabulary not supplied")
    base_base = re.search(r"\bbase\s+base\b", joined, re.IGNORECASE)
    if base_base:
        problems.append(_located("duplicated placeholder 'base base'", joined, base_base))
    not_stated = re.search(
        r"\b(?:base|fair value|valuation|multiple)\b[^.\n]{0,40}\bnot stated\b",
        joined,
        re.IGNORECASE,
    )
    if not_stated:
        problems.append(_located("unresolved placeholder 'not stated'", joined, not_stated))
    duplicate_figure = re.search(r"\b(\d[\d,]*(?:\.\d+)?)\s+\1\b", joined)
    if duplicate_figure:
        problems.append(_located("duplicated adjacent figure", joined, duplicate_figure))
    if re.search(r"(?:[A-Za-z]:\\|/(?:home|Users|tmp)/)[^\s\)\]]+", joined):
        problems.append("local file path")
    if "\\_" in joined:
        problems.append("escaped underscore")
    problems.extend(_empty_label_problems(joined))
    return list(dict.fromkeys(problems))


_REQUIRED_SECTIONS = (
    "Executive Summary",
    "Fundamental Summary",
    "Forecast and Valuation",
    "Debate Summary",
    "Technical Summary",
    "Catalysts and Risks",
    "Portfolio Manager Decision",
)


def _is_plain_pointer(text: str) -> bool:
    """A section whose only content is the bare appendix pointer.

    The pointer is not a body. A section shortened for length uses the
    truncation pointer, which names the truncation; the bare pointer means the
    section had nothing to say.
    """
    body = " ".join(str(text or "").split())
    if not body:
        return True
    if _TRUNCATION_POINTER.strip() in body:
        return False
    pointer = _APPENDIX_POINTER.strip()
    return body.strip("_. ") == pointer.strip("_. ")


def _required_section_problems(text: str, final_state: dict | None = None) -> list[str]:
    # A report tree with no decision is a diagnostic artifact; it publishes no
    # rating, so a missing investor section cannot conflict with a published one.
    if not str((final_state or {}).get("final_trade_decision") or "").strip():
        return []
    problems: list[str] = []
    for heading in _REQUIRED_SECTIONS:
        match = re.search(rf"(?m)^##\s+{re.escape(heading)}\s*$", text or "")
        if not match:
            # An analyst may not have been selected for this run. A section that
            # is absent is reported as unavailable, not gated as empty.
            continue
        body = (text or "")[match.end():]
        next_heading = re.search(r"(?m)^##\s+\S", body)
        section = body[: next_heading.start()] if next_heading else body
        stripped = section.strip()
        if not stripped or _is_plain_pointer(stripped):
            problems.append(f"empty required section: {heading}")
    return problems


def validate_main_report(
    text: str, final_state: dict | None = None, document_ids: set[str] | None = None,
) -> list[str]:
    """Validate the investor-facing report before it is published."""
    problems = validate_rendered(text)
    # A raw document id is a content/citation problem, not broken markup: it is
    # caught here so the report can be saved with a validation banner rather
    # than refusing to write at all.
    text_value = str(text or "")
    raw_doc = re.search(r"\bdoc-[A-Za-z0-9._-]+", text_value)
    if raw_doc:
        problems.append(_located("raw document id", text_value, raw_doc))
    referenced = {
        int(number)
        for number in re.findall(r"\bSection\s+(\d+)\b", text_value)
    }
    # A summary may cite a numbered section of the full analyst report that is in
    # `fundamentals_report` / the appendix rather than printed in the main body.
    # That reference is resolved; only a section absent from both is unresolved.
    heading_source = text_value + "\n" + str(
        (final_state or {}).get("fundamentals_report") or ""
    )
    headings = {
        int(number)
        for number in re.findall(r"(?m)^#{1,4}\s+(\d+)[\.\)]\s+", heading_source)
    }
    missing_sections = sorted(referenced - headings)
    for number in missing_sections:
        match = re.search(rf"\bSection\s+{number}\b", text_value)
        if match:
            problems.append(
                _located(f"unresolved section reference Section {number}", text_value, match)
            )
        else:
            problems.append(f"unresolved section reference Section {number}")
    if document_ids:
        for cited in re.findall(r"\[(doc-[A-Za-z0-9._-]+)[^\]]*\]", str(text or "")):
            if cited not in document_ids:
                problems.append(f"unresolved citation link: {cited}")
                break
    return problems


def _reader_text(text: str) -> str:
    """Strip internal model marks from a reason or quote before a reader sees it."""
    from tradingagents.research.audit import strip_marks

    return strip_marks(str(text or ""))


def _sensitivity_rows(final_state: dict) -> list[dict]:
    """The ranked sensitivity items recorded in the run state."""
    try:
        items = json.loads(str(final_state.get("sensitivity_items") or "[]"))
    except (TypeError, ValueError):
        return []
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _decisive_sensitivity_status(final_state: dict, sensitivity_id: str) -> tuple[str, str]:
    """The verification status of the named sensitivity, plus a short detail.

    A decisive row that failed propagation is not decision evidence. Printing its
    status next to the id is what lets a reader see that the rating rests on a
    row that did not reconcile, instead of inferring it from a table in the
    appendix.
    """
    for item in _sensitivity_rows(final_state):
        if str(item.get("sensitivity_id") or "") != sensitivity_id:
            continue
        status = str(item.get("verification_status") or "UNKNOWN").upper()
        if str(item.get("decision_eligible", "")).lower() == "true" or status == "VERIFIED":
            return "VERIFIED", ""
        return status, " — failed downstream propagation; not decision evidence"
    return "NOT FOUND", " — the named id is not in the ranked sensitivity table"


def _failed_sensitivity_rows(final_state: dict) -> list[str]:
    """One readable label per failed sensitivity row, for the header diagnostic."""
    failed: list[str] = []
    for item in _sensitivity_rows(final_state):
        if str(item.get("decision_eligible", "")).lower() == "true":
            continue
        if str(item.get("verification_status") or "").upper() == "VERIFIED":
            continue
        label = str(item.get("sensitivity_id") or item.get("driver") or "").strip()
        if label and label not in failed:
            failed.append(label)
    return failed


def _header(ticker: str, final_state: dict, settings: dict | None) -> str:
    """The report's title and what produced it: analysis date, version, models, analysts, vendors."""
    lines = [f"# Trading Analysis Report: {ticker}", ""]
    try:
        resolved = json.loads(str(final_state.get("resolved_status") or "{}"))
    except ValueError:
        resolved = {}
    if not isinstance(resolved, dict):
        resolved = {}
    if final_state.get("trade_date"):
        lines.append(f"- Analysis date: {final_state['trade_date']}")
    if final_state.get("final_trade_decision"):
        published = str(final_state.get("published_decision") or "").strip()
        research = str(final_state.get("research_view") or "").strip()
        status = str(final_state.get("publication_status") or "").upper()
        production = bool(
            final_state.get("production_ready")
            if final_state.get("production_ready") is not None
            else final_state.get("production_decision_allowed")
        )
        decision_state = str(final_state.get("decision_status") or "").upper()
        new_gate = "production_ready" in final_state
        if not new_gate:
            # Older checkpoints and direct report-tree callers carry only the
            # pre-roll-up fields; keep their established header semantics.
            if published:
                rating = display_decision(published)
                if status == "BLOCKED":
                    rating = f"{rating} (DIAGNOSTIC ONLY — validation failed)"
                elif str(final_state.get("model_status") or "").upper() == "UNVERIFIED":
                    rating = f"{rating} (provisional)"
            else:
                rating = run_rating(final_state)
                if status == "BLOCKED":
                    rating = (
                        f"{display_decision(rating)} (DIAGNOSTIC ONLY — validation failed)"
                        if rating and str(rating).upper() not in {"NOT_RATED", "REVIEW"}
                        else "Not Rated (validation failed)"
                    )
                elif str(final_state.get("model_status") or "").upper() == "UNVERIFIED":
                    rating = "Not Rated (provisional)"
                elif str(final_state.get("decision_integrity") or "").startswith("DEGRADED"):
                    rating = f"{rating} (provisional)"
        elif status == "BLOCKED":
            basis = research or published or run_rating(final_state)
            rating = (
                f"{display_decision(basis)} (DIAGNOSTIC ONLY — validation failed)"
                if basis and str(basis).upper() not in {"NOT_RATED", "REVIEW"}
                else "Not Rated (validation failed)"
            )
        elif decision_state == "PUBLISHED_WITH_QUALIFICATION" or status == "OK_WITH_QUALIFICATION":
            basis = published or research or run_rating(final_state)
            rating = (
                f"{display_decision(basis)} (PUBLISHED WITH QUALIFICATION)"
                if basis and basis.upper() not in {"NOT_RATED", "REVIEW"}
                else "Not Rated"
            )
        elif production:
            rating = display_decision(published or run_rating(final_state))
        elif published and published.upper() not in {"NOT_RATED", "REVIEW"}:
            rating = display_decision(published)
        else:
            rating = "Not Rated"
        lines.append(f"- Rating: {rating}")
        glance = []
        price = final_state.get("research_price")
        if isinstance(price, (int, float)) and price:
            glance.append(f"price {float(price):,.0f}")
        low = final_state.get("controlling_fair_value_low")
        high = final_state.get("controlling_fair_value_high")
        if isinstance(low, (int, float)) and isinstance(high, (int, float)):
            glance.append(f"fair value {float(low):,.0f}\u2013{float(high):,.0f}")
        horizon = str(final_state.get("decision_horizon") or "").strip()
        if horizon:
            glance.append(f"horizon {horizon}")
        if status or decision_state:
            glance.append(f"status {status or decision_state}")
        if glance:
            lines.append("- At a glance: " + "; ".join(glance))
    lines.append(f"- Generated: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')} UTC")
    if str(final_state.get("fundamentals_cache_status") or "") == "HIT":
        lines.append(
            "- Fundamentals report: reused from the run cache "
            "(corpus, analysis date and model inputs unchanged)"
        )
    review_status = str(final_state.get("fundamentals_review_status") or "").strip()
    if review_status and review_status.upper() != "DISABLED":
        review_model = str(final_state.get("fundamentals_review_model") or "").strip()
        lines.append(
            "- Fundamentals review: "
            + review_status
            + (f" ({review_model})" if review_model else "")
        )
    if settings:
        s = settings.get
        deep_provider = s("deep_think_provider") or s("llm_provider", "?")
        quick_provider = s("quick_think_provider") or s("llm_provider", "?")
        if deep_provider == quick_provider:
            models = f"{deep_provider}, deep {s('deep_think_llm', '?')}, quick {s('quick_think_llm', '?')}"
        else:   # each tier on its own provider (#1440)
            models = (f"deep {deep_provider} {s('deep_think_llm', '?')}, "
                      f"quick {quick_provider} {s('quick_think_llm', '?')}")
        lines.append(f"- TradingAgents {s('version', '?')}: {models}")
        research_used = final_state.get("research_rounds_used")
        risk_used = final_state.get("risk_rounds_used")
        research = (
            f"{research_used} of {s('max_debate_rounds', '?')}"
            if isinstance(research_used, int) else f"{s('max_debate_rounds', '?')}"
        )
        risk = (
            f"{risk_used} of {s('max_risk_discuss_rounds', '?')}"
            if isinstance(risk_used, int) else f"{s('max_risk_discuss_rounds', '?')}"
        )
        lines.append(f"- Analysts: {', '.join(analyst_names(s('analysts')))}; "
                     f"research debate rounds: {research}; risk debate rounds: {risk}")
        if s("decision_horizon"):
            lines.append(f"- Decision horizon: {s('decision_horizon')}; "
                         f"memory-log settlement window {s('holding_period_days', '?')} trading days")
        vendors = {**(s("data_vendors") or {}), **(s("tool_vendors") or {})}
        if vendors:
            lines.append(
                "- Configured vendors: "
                + ", ".join(f"{k} {v}" for k, v in vendors.items())
            )
    usage = final_state.get("vendor_usage") or {}
    if isinstance(usage, dict) and usage:
        try:
            from tradingagents.dataflows.router import get_category_for_method

            def category(method: str) -> str:
                try:
                    return get_category_for_method(str(method))
                except ValueError:
                    return str(method)
        except Exception:  # noqa: BLE001 - a label fallback must not lose the header
            def category(method: str) -> str:
                return str(method)

        parts = []
        for method, vendors_used in sorted(usage.items()):
            names = vendors_used if isinstance(vendors_used, (list, tuple)) else [vendors_used]
            parts.append(
                f"{category(method)} {', '.join(map(str, names))} ({method})"
            )
        lines.append("- Data used: " + "; ".join(parts))
    if final_state.get("memory_note"):
        lines.append(f"- Memory log: {final_state['memory_note']}")
    missing = [
        label
        for label, key in (("news", "news_report"), ("sentiment", "sentiment_report"))
        if not str(final_state.get(key) or "").strip()
    ]
    if missing:
        missing_text = " and ".join(missing)
        lines.append(
            f"- Missing inputs: {missing_text} unavailable; no positive, negative, or "
            "neutral adjustment was made. Vendor diagnostics are in the appendix."
        )
    if final_state.get("research_model_source") == "unavailable":
        reason = final_state.get("spec_compatibility_reason") or "no usable model spec"
        lines.append(
            f"- Research model: UNAVAILABLE — {reason}. This is the deterministic "
            "fundamental model, not the LLM: the run continued without its figures."
        )
    elif final_state.get("research_model_path"):
        source = final_state.get("research_model_source") or "unknown"
        created = final_state.get("research_model_created_at") or "unknown"
        as_of = final_state.get("research_model_as_of") or "unknown"
        newest = final_state.get("corpus_newest_source") or "unknown"
        compatibility = final_state.get("spec_compatibility") or "unknown"
        reason = final_state.get("spec_compatibility_reason") or ""
        from pathlib import Path

        model_name = Path(str(final_state["research_model_path"])).name
        lines.append(
            f"- Research model: {source} from {model_name} "
            f"(file dated {created}; model as-of {as_of}; newest source {newest}; "
            f"dependency compatibility {compatibility}"
            + (f" — {reason}" if reason else "")
            + ")"
        )
    if final_state.get("stale_model_path"):
        from pathlib import Path

        lines.append(
            f"- Stale model reference: {Path(str(final_state['stale_model_path'])).name} "
            "(kept for comparison; it did not drive this run)"
        )
    corpus_integrity = str(final_state.get("corpus_integrity_status") or "").strip()
    if corpus_integrity:
        line = f"- Corpus integrity: {corpus_integrity}"
        if corpus_integrity == "INCOMPLETE":
            try:
                issues = json.loads(str(final_state.get("corpus_integrity_issues") or "[]"))
            except ValueError:
                issues = []
            if issues:
                line += " — " + "; ".join(str(item) for item in issues[:5])
        lines.append(line)
    # Deterministic model state: the reader must be able to tell a verified model
    # from a rejected one without reading the appendix.
    status = str(final_state.get("model_status") or "")
    if status:
        lines.append(f"- MODEL_IDENTITY_STATUS: {status}")
    source_evidence = str(final_state.get("source_evidence_status") or "").upper()
    if source_evidence == "EXTRACTION_FAILED":
        lines.append("- SOURCE_EVIDENCE: EXTRACTION_FAILED")
    overall_model = str(final_state.get("overall_model_status") or "").strip()
    if status and not overall_model:
        # Older checkpoints and callers supply only the identity field.
        lines.append(f"- Model status: {status}")
    if overall_model:
        reasons = [
            str(reason) for reason in (final_state.get("overall_model_reasons") or [])
            if str(reason).strip()
        ]
        lines.append(
            f"- OVERALL_MODEL_STATUS: {overall_model}"
            + (f" - {'; '.join(reasons)}" if reasons else "")
        )
    if final_state.get("verified_label_allowed") is not None:
        allowed = bool(final_state.get("verified_label_allowed"))
        line = "- VERIFIED_LABEL_ALLOWED: " + ("TRUE" if allowed else "FALSE")
        if not allowed:
            # Scope the label: it governs the overall decision label, not the
            # individual component lines that legitimately state their own status.
            line += (
                " (governs the overall decision label only; each component line "
                "keeps its own stated status)"
            )
        lines.append(line)
    if final_state.get("research_price"):
        from tradingagents.research import price_authority

        resolution = price_authority.PriceResolution.from_state(final_state)
        lines.append(f"- Price: {price_authority.describe(resolution)}")
        if final_state.get("price_override"):
            lines.append(
                "- Price override: USER_OVERRIDE - supplied for this analysis; "
                "it is not a conflict with the session close"
            )
        if final_state.get("price_note"):
            lines.append(f"- Price note: {final_state['price_note']}")
        if final_state.get("intraday_price"):
            lines.append(
                "- Intraday print (not used for valuation): "
                f"{float(final_state['intraday_price']):,.0f}"
                + (f" ({final_state['intraday_as_of']})" if final_state.get("intraday_as_of") else "")
                + (f", {final_state['intraday_ref']}" if final_state.get("intraday_ref") else "")
            )
    aliases = {"eps_model_status": "eps_status", "sensitivity_model_status": "sensitivity_status"}
    for label, key in (
        ("OPERATING_MODEL_ARITHMETIC", "operating_model_status"),
        ("EPS model", "eps_model_status"),
        ("Valuation", "valuation_status"),
    ):
        if key == "valuation_status":
            continue
        value = str(final_state.get(key) or final_state.get(aliases.get(key, "")) or "").strip()
        if value:
            lines.append(f"- {label}: {value}")
        if key == "operating_model_status":
            confidence = str(
                final_state.get("operating_model_confidence") or "UNRESOLVED"
            )
            lines.append(f"- OPERATING_MODEL_CONFIDENCE: {confidence}")
    # Sensitivity has two scopes: the constructed model-node shocks, and whether
    # every canonical economic driver maps to one of those nodes.
    model_node = str(
        final_state.get("model_node_sensitivity_status")
        or final_state.get("sensitivity_model_status")
        or final_state.get("sensitivity_status")
        or ""
    ).strip()
    if model_node:
        lines.append(f"- MODEL_NODE_SENSITIVITY_STATUS: {model_node}")
    mapping = str(final_state.get("economic_driver_mapping_status") or "").strip()
    if mapping:
        failed_mappings = int(final_state.get("failed_driver_mappings") or 0)
        lines.append(f"- MODEL_NODE_MAPPING: {mapping}")
        lines.append(f"- FAILED_DRIVER_MAPPINGS: {failed_mappings}")
    metadata = str(final_state.get("driver_metadata_status") or "").strip()
    if metadata:
        gaps = int(final_state.get("driver_metadata_gaps") or 0)
        lines.append(
            f"- DRIVER_METADATA: {metadata}"
            + (f" ({gaps} material gap(s))" if gaps else "")
        )
    calculation = str(
        final_state.get("calculation_status") or final_state.get("valuation_status") or ""
    ).strip()
    if calculation:
        assumption_value = (
            final_state.get("assumption_status")
            or ("NOT_TESTED" if calculation == "NOT_TESTED" else "UNRESOLVED")
        )
        lines.append(
            f"- Valuation: CALCULATION_STATUS={calculation}; "
            f"ASSUMPTION_STATUS={assumption_value}"
        )
    if final_state.get("valuation_wording"):
        lines.append(f"- Valuation note: {final_state['valuation_wording']}")
    segment_status = str(final_state.get("segment_reconciliation_status") or "")
    if segment_status and segment_status != "NOT_REQUIRED":
        detail = str(final_state.get("segment_reconciliation_detail") or "").strip()
        lines.append(
            f"- Segment reconciliation: {segment_status}"
            + (f" - {detail}" if detail else "")
        )
    if final_state.get("segment_build_type"):
        lines.append(f"- FORECAST_BUILD_TYPE: {final_state['segment_build_type']}")
        allowed = "TRUE" if final_state.get("bottom_up_claim_allowed") else "FALSE"
        lines.append(f"- BOTTOM_UP_CLAIM_ALLOWED: {allowed}")
    try:
        methods = json.loads(str(final_state.get("valuation_method_statuses") or "{}"))
    except ValueError:
        methods = {}
    if isinstance(methods, dict) and methods:
        parts = []
        for name, raw_status in methods.items():
            label = f"{name} {raw_status}"
            if name == "ev_ebitda":
                # The arithmetic and the method as a whole are different claims.
                # A VERIFIED calculation beside a PROVISIONAL equity bridge must
                # not read as "EV/EBITDA VERIFIED".
                method_status = str(resolved.get("ev_method_status") or "").strip()
                bridge = str(resolved.get("equity_bridge_status") or "").strip()
                if method_status and method_status != str(raw_status).strip().upper():
                    label += f" (calculation only; method {method_status}"
                    label += f", equity bridge {bridge})" if bridge else ")"
            parts.append(label)
        lines.append("- Valuation methods: " + ", ".join(parts))
    try:
        ev_inputs = json.loads(str(final_state.get("ev_input_diagnostics") or "{}"))
    except ValueError:
        ev_inputs = {}
    if isinstance(ev_inputs, dict) and ev_inputs.get("inputs"):
        lines.append(
            "- EV/EBITDA inputs: "
            + ", ".join(
                f"{name} {entry.get('status', '')}"
                for name, entry in ev_inputs["inputs"].items()
            )
        )
    provisional = (
        ev_inputs.get("provisional") if isinstance(ev_inputs, dict) else ""
    ) or debt_provisional_reason(final_state)
    if provisional:
        lines.append(f"- EV/EBITDA: PROVISIONAL — {provisional}")
    if os.environ.get("TRADINGAGENTS_FEATURE_EVIDENCE_ATTRIBUTES_V1", "").strip().lower() in {
        "1", "true", "yes", "on"
    }:
        from tradingagents.research import evidence

        brokers = evidence.broker_summary(str(final_state.get("fundamentals_report") or ""))
        if brokers["count"]:
            lines.append(
                f"- Broker sources: {brokers['count']} "
                f"({', '.join(brokers['brokers'])})"
            )
    try:
        component = json.loads(str(final_state.get("component_status") or "{}"))
    except ValueError:
        component = {}
    if isinstance(component, dict) and component:
        method = str((component.get("ev_ebitda_method") or {}).get("status") or "")
        comparison = component.get("ev_per_share_comparison") or {}
        if method:
            calc = str(resolved.get("ev_calculation_status") or "").strip()
            scope = f" (calculation: {calc})" if calc and calc != method else ""
            lines.append(f"- EV/EBITDA enterprise-value method: {method}{scope}")
        if comparison.get("status") and not final_state.get("resolved_status"):
            reason = f" - {comparison['reason']}" if comparison.get("reason") else ""
            lines.append(f"- EV/EBITDA per-share comparison: {comparison['status']}{reason}")
        controlling = component.get("controlling_valuation") or {}
        if method:
            suffix = "" if controlling.get("ev_controlling") else " (EV/EBITDA is a cross-check)"
            lines.append(f"- Controlling valuation use: {controlling.get('use', 'pe only')}{suffix}")
        sensitivity = component.get("sensitivity") or {}
        controlling_sensitivity = component.get("controlling_sensitivity") or {}
        failed_rows = int(sensitivity.get("failed_rows") or 0)
        if failed_rows:
            scope = ""
            controlling_verified = int(controlling_sensitivity.get("verified") or 0)
            controlling_expected = int(controlling_sensitivity.get("expected") or 0)
            if controlling_expected and controlling_verified == controlling_expected:
                scope = " (non-controlling rows; controlling candidates verified)"
            lines.append(
                f"- Sensitivity propagation — Reason: {failed_rows} published row(s) "
                f"failed downstream propagation{scope}"
            )
        elif sensitivity.get("status") and final_state.get("economic_driver_mapping_status"):
            failed_mappings = int(final_state.get("failed_driver_mappings") or 0)
            scope = f" ({failed_mappings} failed)" if failed_mappings else ""
            lines.append(
                "- Sensitivity scope: failed_rows applies to constructed model-node "
                "shocks only; economic-driver mapping is "
                f"{final_state['economic_driver_mapping_status']}{scope}"
            )
        if controlling_sensitivity.get("status"):
            controlling_verified = int(controlling_sensitivity.get("verified") or 0)
            controlling_expected = int(controlling_sensitivity.get("expected") or 0)
            failed_candidates = max(controlling_expected - controlling_verified, 0)
            detail = ""
            if failed_candidates:
                detail = (
                    f"; {failed_candidates} controlling candidate(s) failed and are "
                    "excluded from decision evidence"
                )
            lines.append(
                f"- Controlling sensitivities: {controlling_sensitivity['status']}, "
                f"{controlling_verified} of {controlling_expected} controlling candidates "
                f"verified{detail}"
            )
        if failed_rows:
            # Reconcile the two counts a reader sees: failed published rows and
            # failed controlling candidates are different scopes of the same set.
            controlling_verified = int(controlling_sensitivity.get("verified") or 0)
            controlling_expected = int(controlling_sensitivity.get("expected") or 0)
            failed_candidates = max(controlling_expected - controlling_verified, 0)
            lines.append(
                f"- Sensitivity count reconciliation: {failed_rows} published row(s) "
                f"failed, of which {failed_candidates} were controlling candidates"
            )
            failed_ids = _failed_sensitivity_rows(final_state)
            if failed_ids:
                lines.append(
                    "- Failed sensitivity rows: " + ", ".join(failed_ids[:8])
                    + (" …" if len(failed_ids) > 8 else "")
                )
        decisive_id = str(final_state.get("decisive_sensitivity_id") or "").strip()
        if decisive_id:
            status_text, detail = _decisive_sensitivity_status(final_state, decisive_id)
            lines.append(f"- Decisive sensitivity: {decisive_id} ({status_text}{detail})")
        if (component.get("decision_use") or {}).get("failed_rows_excluded"):
            lines.append(
                "- Decision-use exclusion: failed rows excluded from decision evidence"
            )
        reason = str((component.get("decision") or {}).get("provisional_reason") or "")
        if reason:
            lines.append(f"- Provisional reason: {reason}")
    components = {
        str(final_state.get(key) or "")
        for key in ("operating_model_status", "eps_model_status",
                    "valuation_status", "sensitivity_model_status")
    }
    if not overall_model and "VERIFIED" in components and components - {"VERIFIED", ""}:
        lines.append("- Overall research status: PARTIALLY VERIFIED")
    if final_state.get("overall_status"):
        lines.append(f"- Overall status: {final_state['overall_status']}")
    if final_state.get("price_conflict"):
        lines.append(f"- Price conflict: {final_state['price_conflict']}")
    if final_state.get("decision_status"):
        lines.append(f"- Decision status: {final_state['decision_status']}")
    if final_state.get("publication_status"):
        status = str(final_state.get("publication_status") or "").upper()
        label = {
            "BLOCKED": "FAILED",
            "OK_WITH_QUALIFICATION": "PASS_WITH_QUALIFICATION",
            "OK": "VERIFIED",
        }.get(status, status)
        reasons = [
            _reader_text(reason)
            for reason in (final_state.get("publication_reasons") or [])
            if str(reason).strip()
        ]
        detail = f" - {'; '.join(reasons)}" if reasons else ""
        publication_label = {
            "BLOCKED": "BLOCKED",
            "OK_WITH_QUALIFICATION": "QUALIFIED",
            "OK": "READY",
        }.get(status, status or "UNKNOWN")
        usability_label = str(final_state.get("decision_usability") or "").strip() or {
            "BLOCKED": "NOT_ACTIONABLE",
            "OK_WITH_QUALIFICATION": "QUALIFIED",
            "OK": "ACTIONABLE",
        }.get(status, "UNKNOWN")
        lines.append(f"- PUBLICATION_STATUS: {publication_label}")
        lines.append(f"- DECISION_USABILITY: {usability_label}")
        lines.append(f"- VALIDATION_STATUS: {label}{detail}")
        lines.append(
            "- REPORT_STATUS: " + str(final_state.get("report_status") or "COMPLETE")
        )
        if final_state.get("decision_use"):
            lines.append(f"- DECISION_USE: {final_state['decision_use']}")
    if str(final_state.get("publication_status") or "").upper() == "BLOCKED":
        if final_state.get("research_view"):
            lines.append(
                f"- RESEARCH_VIEW: {final_state['research_view']} "
                "(DIAGNOSTIC ONLY — NOT A PUBLISHED RATING)"
            )
        lines.append("- PUBLISHED_DECISION: NOT_RATED")
    elif final_state.get("published_decision"):
        lines.append(
            f"- PUBLISHED_DECISION: {display_decision(final_state['published_decision'])}"
        )
    if "production_ready" in final_state:
        lines.append(
            "- PRODUCTION_READY: "
            + ("TRUE" if final_state.get("production_ready") else "FALSE")
        )
        production_reasons = [
            str(reason) for reason in (final_state.get("production_reasons") or [])
            if str(reason).strip()
        ]
        lines.append(
            "- PRODUCTION_REASONS: "
            + ("; ".join(production_reasons) if production_reasons else "none")
        )
    qualifications = final_state.get("publication_qualifications") or []
    if qualifications:
        lines.append(
            "- PUBLICATION_QUALIFICATIONS: "
            + "; ".join(str(item) for item in qualifications)
        )
    fair_status = str(final_state.get("publication_fair_value_status") or "").strip()
    if fair_status:
        lines.append(f"- FAIR_VALUE: {fair_status}")
    for label, key in (
        ("DECISION_SAFETY_CHECK", "decision_safety_check"),
        ("DECISION_PROCESS_CHECK", "decision_process_check"),
    ):
        value = str(final_state.get(key) or "").strip()
        if value:
            reasons_key = "safety_reasons" if "SAFETY" in label else "process_reasons"
            reasons = final_state.get(reasons_key) or []
            detail = f" - {'; '.join(str(reason) for reason in reasons)}" if reasons else ""
            if label == "DECISION_SAFETY_CHECK":
                detail = " (safe fallback available; not a decision pass)" + detail
            lines.append(f"- {label}: {value}{detail}")
    safety_value = str(final_state.get("decision_safety_check") or "").strip().upper()
    process_value = str(final_state.get("decision_process_check") or "").strip().upper()
    if safety_value or process_value:
        # The integrity check is the same roll-up as the process and safety
        # checks, so a PASS pair can never sit beside a DEGRADED integrity label.
        failed = "FAIL" in {safety_value, process_value} or "DEGRADED" in {
            safety_value, process_value
        }
        lines.append(f"- DECISION_INTEGRITY_CHECK: {'DEGRADED' if failed else 'PASS'}")
    if isinstance(resolved, dict) and resolved:
        for key in (
            "ev_calculation_status",
            "ev_method_status",
            "multiple_assumption_status",
            "equity_bridge_status",
            "per_share_basis_status",
            "per_share_comparison_status",
            "decision_use",
            "controlling_method",
            "ev_decision_use",
        ):
            if resolved.get(key):
                lines.append(f"- {key.upper()}: {resolved[key]}")
        if resolved.get("contradictions"):
            lines.append(
                "- Status contradictions: " + "; ".join(resolved["contradictions"])
            )
    if status == "UNVERIFIED":
        lines.append(
            "- Model output: suppressed — no unverified model figure may be used for the decision"
        )
    elif status == "NOT_APPLICABLE" and not final_state.get("research_model_path"):
        lines.append(
            "- Number audit: not run — no research corpus is configured (no deterministic model)"
        )
    try:
        blocking = json.loads(str(final_state.get("blocking_issue") or "[]"))
    except ValueError:
        blocking = []
    for issue in blocking if isinstance(blocking, list) else []:
        lines.append(f"- Blocking challenge: {issue.get('challenge_type') or 'unspecified'}")
        lines.append(
            "- Affected fields: " + (", ".join(issue.get("affected_fields") or []) or "not stated")
        )
        lines.append(f"- Verification result: {issue.get('verification_result') or 'unresolved'}")
        lines.append(
            "- Repair attempted: " + ("yes" if issue.get("repair_attempted") else "no")
        )
        if issue.get("failure_reason"):
            lines.append(f"- Repair failure reason: {issue['failure_reason']}")
        lines.append(
            f"- Publication impact: {issue.get('publication_impact') or 'model outputs suppressed'}"
        )
    if final_state.get("sizing_instruction"):
        # The raw phrase is an internal diagnostic. The reader needs the
        # qualification, not the matched string.
        lines.append(
            "- Sizing control: the decision quoted a position size; without a "
            "portfolio mandate the size is illustrative, not an instruction"
        )
    if final_state.get("decision_basis"):
        lines.append(f"- Decision basis: {final_state['decision_basis']}")
    version = str(final_state.get("active_model_version") or "")
    if version:
        lines.append(f"- Active model version: {version}")
    repairs = int(final_state.get("repairs_applied") or 0)
    changed_fields: list[str] = []
    try:
        changed_fields = [
            str(change.get("field")) for change in
            (json.loads(str(final_state.get("model_repair_log") or "{}")).get("changes") or [])
        ]
    except ValueError:
        changed_fields = []
    if repairs:
        fields = ", ".join(changed_fields[:4]) + ("…" if len(changed_fields) > 4 else "")
        lines.append(f"- Repairs applied: {repairs} — {fields}")
        lines.append(f"- Controlling model: v2. Repairs applied: {repairs} — {fields}.")
    else:
        lines.append("- Repairs applied: none")
    lines.append(
        "- Unresolved challenges: "
        f"{int(final_state.get('unresolved_blocking') or 0)} blocking, "
        f"{int(final_state.get('unresolved_material') or 0)} material"
    )
    try:
        deterministic = json.loads(str(final_state.get("deterministic_issues") or "[]"))
    except ValueError:
        deterministic = []
    if isinstance(deterministic, list) and deterministic:
        counts: dict[tuple[str, str], int] = {}
        for issue in deterministic:
            if not isinstance(issue, dict):
                continue
            key = (
                str(issue.get("severity") or "material"),
                str(issue.get("kind") or "issue"),
            )
            counts[key] = counts.get(key, 0) + 1
        if counts:
            lines.append(
                "- Deterministic model issues: "
                + ", ".join(
                    f"{count} {severity} {kind}"
                    for (severity, kind), count in sorted(counts.items())
                )
            )
    lines.append(
        "- Share bases: market cap "
        f"{final_state.get('market_cap_basis') or 'not provided'}; forecast EPS "
        f"{final_state.get('forecast_eps_basis') or 'not provided'}; dilution sensitivity "
        f"{final_state.get('dilution_sensitivity_basis') or 'not provided'}; equity value "
        f"{final_state.get('equity_value_share_basis') or 'not provided'}"
    )
    low = final_state.get("controlling_fair_value_low")
    high = final_state.get("controlling_fair_value_high")
    base = final_state.get("controlling_fair_value_base")
    if low is not None and high is not None:
        if str(final_state.get("publication_status") or "").upper() == "BLOCKED":
            lines.append("- Controlling fair value: withheld (publication blocked)")
        else:
            centre = f" (base {base:,.0f})" if isinstance(base, (int, float)) else ""
            lines.append(
                f"- Controlling fair value: {float(low):,.0f}\u2013{float(high):,.0f}{centre}"
            )
    elif str(final_state.get("publication_status") or "").upper() == "BLOCKED":
        lines.append("- Controlling fair value: withheld (publication blocked)")
    else:
        lines.append("- Controlling fair value: not provided")
    if settings and settings.get("run_purpose") not in (None, "production"):
        lines.append(
            f"- Authority: diagnostic (run purpose: {settings['run_purpose']}); "
            "this run is not recorded as a production decision"
        )
    if final_state.get("benchmark_basis"):
        lines.append(f"- {final_state['benchmark_basis']}")
    if final_state.get("decision_integrity"):
        integrity = str(final_state["decision_integrity"]).strip()
        process = str(final_state.get("decision_process_check") or "").strip().upper()
        safety = str(final_state.get("decision_safety_check") or "").strip().upper()
        rollup_clean = process == "PASS" and safety == "PASS"
        if integrity.upper().startswith("DEGRADED") and rollup_clean:
            # The narrative is degraded by advisory inputs only; the controlling
            # process and safety checks both passed. Scoping the label keeps it
            # from reading as a contradiction with them.
            lines.append(f"- Decision disclosures: {integrity}")
        else:
            lines.append(f"- Decision integrity: {integrity}")
    if final_state.get("verification_status"):
        try:
            checks = json.loads(str(final_state.get("verification_checks") or "{}")).get("checks") or []
        except ValueError:
            checks = []
        detail = "; ".join(
            f"{check.get('name')} {check.get('outcome')}" for check in checks
        ) or str(final_state["verification_status"])
        lines.append(f"- Verification: {detail}")
    repairs = final_state.get("model_repair_log")
    if repairs and str(final_state.get("active_model_version") or "") == "v2":
        try:
            changes = json.loads(str(repairs)).get("changes") or []
        except ValueError:
            changes = []
        lines.append(
            f"- Model repair: v1 -> v2, {len(changes)} field(s) changed; figures from v1 are "
            "superseded (see the appendix)"
        )
    review_missing = str(
        (final_state.get("investment_debate_state") or {}).get("review_missing") or ""
    ).strip()
    if review_missing:
        lines.append(
            f"- Adversarial review: incomplete — missing or empty sections: {review_missing}"
        )
    conflicts = final_state.get("decision_conflicts") or []
    if conflicts:
        lines.append("- Decision conflicts: " + "; ".join(conflicts))
    stage_status = final_state.get("stage_status") or {}
    if stage_status:
        lines.append(
            "- Stage status: "
            + "; ".join(f"{stage} {status}" for stage, status in stage_status.items())
        )
    if final_state.get("controlling_decision"):
        lines.append(
            "- Controlling decision: Portfolio Manager "
            "(Research Manager and Trader are in the appendix)"
        )
    fallbacks = final_state.get("structured_fallbacks") or {}
    if fallbacks:
        lines.append(
            "- Structured output: degraded - failed attempts and their reasons are "
            "in the appendix retry diagnostics"
        )
    return "\n".join(lines) + "\n\n"


# The report's sections in order: (heading, folder, [(agent, file, state path)]).
# Every one is written as its own section file and into `appendix.md`; the
# investor-facing `complete_report.md` is built by `_publication_sections`, which
# selects and caps, and never concatenates these raw reports.
_SECTIONS = (
    ("I. Analyst Team Reports", "1_analysts", (
        ("Market Analyst", "market.md", ("market_report",)),
        ("Sentiment Analyst", "sentiment.md", ("sentiment_report",)),
        ("News Analyst", "news.md", ("news_report",)),
        ("Fundamentals Analyst", "fundamentals.md", ("fundamentals_report",)),
    )),
    ("Fundamental Research Package", "1b_research", (
        ("Fundamental Research", "research_package.md",
         (("research_package_artifact",), ("research_package",))),
    )),
    ("Number Audit", "1c_audit", (
        ("Figures Not In The Model", "numbers.md", ("report_audit",)),
    )),
    ("Case Comparison", "1d_cases", (
        ("Cases Recomputed On The Model", "cases.md", ("case_table",)),
    )),
    ("Growth and Incremental Margin", "1e_metrics", (
        ("Period Metrics", "metrics.md", ("metrics_table",)),
    )),
    ("Stale Model Reference", "1b_research", (
        ("Previous Specification (not used)", "stale_model.md", ("stale_model_package",)),
    )),
    ("Model Repair", "1b_research", (
        ("Model Repair Note", "repair.md", ("model_repair_addendum",)),
    )),
    ("Adversarial Debate", "2_research", (
        ("Round 1 and material updates", "debate.md", ("debate_summary",)),
    )),
    ("II. Research Team Decision", "2_research", (
        ("Adversarial Investment Review", "challenge.md",
         ("investment_debate_state", "challenge_history")),
        ("Research Manager", "manager.md", ("investment_plan",)),
    )),
    ("III. Trading Team Plan", "3_trading", (
        ("Trader", "trader.md", ("trader_investment_plan",)),
    )),
    ("IV. Risk Management Team Decision", "4_risk", (
        ("Aggressive Analyst", "aggressive.md", ("risk_debate_state", "aggressive_history")),
        ("Conservative Analyst", "conservative.md", ("risk_debate_state", "conservative_history")),
        ("Neutral Analyst", "neutral.md", ("risk_debate_state", "neutral_history")),
    )),
    ("V. Portfolio Manager Decision", "5_portfolio", (
        ("Portfolio Manager", "decision.md", ("final_trade_decision",)),
    )),
)


def _state_value(state: dict, path: tuple):
    """The value at ``path``, or None when a level is missing."""
    value = state
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


_NEWS_DIAGNOSTICS = re.compile(
    r"(?im)^#{1,3}\s*(?:news\s+)?(?:data\s+|vendor\s+|retry\s+)?"
    r"(?:diagnostics|retries|retry history|vendor errors|data limitations)\b"
)


def _split_news_diagnostics(text: str) -> tuple[str, str]:
    """The news report without its diagnostics tail, and that tail."""
    match = _NEWS_DIAGNOSTICS.search(text or "")
    if not match:
        return text, ""
    return text[: match.start()].rstrip(), text[match.start():].strip()


def _report_parts(final_state: dict) -> list[tuple[str, str, list[tuple[str, str, str]]]]:
    """The sections with something to say: (heading, folder, [(agent, file, text)]).

    A section's ``path`` is a key path, or a tuple of alternative key paths tried
    in order: the published model prefers the artifact rendering and falls back
    to the prompt rendering a checkpoint saved before that split.

    Every section is written to its folder and to ``appendix.md``; the main
    report is built by ``_publication_sections`` from the run's state.

    The agents mark the figures they take from the model as ``[[229.5]]`` so the
    audit can check them; a reader should never see the brackets, so they are
    removed here, once, for both the Markdown and the HTML.
    """
    from tradingagents.research.audit import strip_marks

    parts = []
    for heading, folder, agents in _SECTIONS:
        written = []
        for agent, filename, path in agents:
            paths = path if path and isinstance(path[0], tuple) else (path,)
            value = next(
                (found for found in (_state_value(final_state, candidate) for candidate in paths)
                 if found),
                None,
            )
            if value:
                text = strip_marks(str(value))
                if agent == "News Analyst":
                    body, diagnostics = _split_news_diagnostics(text)
                    if diagnostics:
                        written.append((agent, filename, body))
                        written.append(
                            ("News Diagnostics", "news_diagnostics.md", diagnostics)
                        )
                        continue
                written.append((agent, filename, text))
        if written:
            parts.append((heading, folder, written))
    return parts


# Publication limits. The main report keeps complete components only; the full
# uncut text always lives in `appendix.md`. These are safety ceilings, not
# truncation targets: the investor report includes every selected component in
# full. A section is shortened only if a caller deliberately lowers the budget.
MAX_MAIN_WORDS = 50_000
SECTION_BUDGETS = {
    "Executive Summary": 100_000,
    "Fundamental Summary": 100_000,
    "Forecast and Valuation": 100_000,
    "Debate Summary": 100_000,
    "Technical Summary": 100_000,
    "Catalysts and Risks": 100_000,
    "Portfolio Manager Decision": 100_000,
}

_APPENDIX_POINTER = "_Further detail is in `appendix.md`._"
# A section that was shortened for the report budget says so. The plain pointer
# alone is indistinguishable from an empty section, so the gate rejects it.
_TRUNCATION_POINTER = (
    "_Section shortened for length. Further detail is in `appendix.md`._"
)
_EVIDENCE_TAGS = ("fundamental", "valuation", "technical", "news_sentiment", "portfolio_action")
_HEADING_RE = re.compile(r"(?m)^(#{1,6})\s+(.+?)\s*$")


def _words(text: str) -> int:
    return len(str(text or "").split())


def _bold_field(text: str, field: str) -> str:
    match = re.search(rf"\*\*{re.escape(field)}\*\*:\s*(.+?)(?:\n\n|\Z)", text or "", re.S)
    return match.group(1).strip() if match else ""


def _row_value(text: str, label: str) -> str:
    match = re.search(rf"(?m)^\|\s*{re.escape(label)}\s*\|\s*(.+?)\s*\|\s*$", text or "")
    return match.group(1).strip() if match else ""


def _normalise_tables(text: str) -> str:
    """Turn indented pipe rows into real Markdown tables; leave real ones alone."""
    lines = (text or "").splitlines()
    out: list[str] = []
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped.count("|") >= 2 and not stripped.startswith("|"):
            rows: list[str] = []
            while index < len(lines) and lines[index].strip().count("|") >= 2:
                cells = [cell.strip() for cell in lines[index].strip().split("|")]
                rows.append("| " + " | ".join(cells) + " |")
                index += 1
            columns = rows[0].count("|") - 1
            out.append(rows[0])
            out.append("|" + "---|" * columns)
            out.extend(rows[1:])
            continue
        out.append(lines[index])
        index += 1
    return "\n".join(out)


_COMPUTED_MARK = re.compile(
    r"\[\[\s*computed\s*:\s*([-+]?\d[\d,]*(?:\.\d+)?)\s*=\s*[^\]]+?\]\]", re.IGNORECASE
)
_SIZING_PHRASES = re.compile(
    r"(?i)\b(?:cut by half|small starter|benchmark weight|take to zero|meaningful size|"
    r"half (?:a )?standard weight|full position|quarter position|double weight)\b"
)
_SIZING_REPLACEMENT = (
    "Reduce exposure if the stated deterioration condition occurs; "
    "no target size is prescribed without portfolio context."
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
# Common abbreviations whose full stop is not a sentence end. The sentinel is
# restored after the split, so "i.e. elevated" stays one sentence.
_ABBREVIATION = re.compile(
    r"\b(?:i\.e|e\.g|vs|etc|approx|No|Fig|Dr|Mr|Mrs|Ms|Inc|Ltd|Co|Corp|St)\.",
    re.IGNORECASE,
)
_ABBREVIATION_SENTINEL = "\u0000"

def _split_sentences(text: str, pattern: re.Pattern[str] = _SENTENCE_SPLIT) -> list[str]:
    """Split prose without treating an abbreviation's full stop as an end."""
    protected = _ABBREVIATION.sub(
        lambda match: match.group(0)[:-1] + _ABBREVIATION_SENTINEL,
        str(text or ""),
    )
    return [
        part.replace(_ABBREVIATION_SENTINEL, ".")
        for part in pattern.split(protected)
        if part.strip()
    ]


def _redact_sizing(text: str) -> str:
    """Replace an unsupported sizing clause with qualitative wording.

    No placeholder is shown to the reader; the decision's own section file and
    `appendix.md` keep the original wording and the validation finding.
    """
    lines: list[str] = []
    for line in str(text or "").splitlines():
        if not _SIZING_PHRASES.search(line):
            lines.append(line)
            continue
        match = re.match(r"^(\s*(?:[-*]\s+)?)(.*)$", line)
        prefix, body = (match.group(1), match.group(2)) if match else ("", line)
        sentences = _split_sentences(body)
        rewritten = [
            _SIZING_REPLACEMENT if _SIZING_PHRASES.search(sentence) else sentence
            for sentence in sentences
        ]
        lines.append(prefix + " ".join(rewritten))
    return "\n".join(lines)


def _component_status_section(final_state: dict) -> str:
    """The shared component status, in the appendix and the report header."""
    try:
        component = json.loads(str(final_state.get("component_status") or "{}"))
    except ValueError:
        return ""
    if not isinstance(component, dict) or not component:
        return ""
    intro = []
    if _appendix_banner(final_state):
        intro = [
            "INTERNAL_DIAGNOSTIC_ONLY / NOT_PUBLISHED / NOT_DECISION_EVIDENCE",
            "",
        ]
    lines = intro + ["## Component Status", "", "| Component | Status | Note |", "|---|---|---|"]
    for name, entry in component.items():
        if name in {"pre_repair_status", "post_repair_status"}:
            continue          # the audit trail, not a component
        if isinstance(entry, dict):
            status = (
                entry.get("status") or entry.get("integrity")
                or entry.get("use") or ""
            )
            if name == "decision_use":
                status = "failed_rows_excluded" if entry.get("failed_rows_excluded") else ""
                note = ""
            elif name == "sensitivity":
                failed_rows = int(entry.get("failed_rows") or 0)
                note = f"failed_rows={failed_rows}"
                if not failed_rows:
                    note += " (model-node rows only)"
            elif name == "controlling_sensitivity":
                note = f"{entry.get('verified', 0)} of {entry.get('expected', 0)} verified"
            else:
                note = (
                    entry.get("reason") or entry.get("provisional_reason")
                    or entry.get("role") or ""
                )
        else:
            status, note = str(entry), ""
        lines.append(f"| {name} | {status} | {note} |")
    try:
        resolved = json.loads(str(final_state.get("resolved_status") or "{}"))
    except ValueError:
        resolved = {}
    if isinstance(resolved, dict):
        for key in (
            "ev_calculation_status",
            "multiple_assumption_status",
            "equity_bridge_status",
            "per_share_basis_status",
            "per_share_comparison_status",
            "decision_use",
            "controlling_method",
            "ev_decision_use",
        ):
            if resolved.get(key):
                lines.append(f"| {key} | {resolved[key]} | resolved |")
    return "\n".join(lines)


def _redaction_note(final_state: dict) -> str:
    """The appendix record of what the investor report replaced, and why."""
    finding = str(final_state.get("sizing_instruction") or "").strip()
    decision = str(final_state.get("final_trade_decision") or "")
    if not finding and not _SIZING_PHRASES.search(decision):
        return ""
    return (
        "## Publication redactions\n\n"
        "- The investor report replaces unsupported position-size clauses with "
        "qualitative wording; the original decision text is preserved in the "
        "Portfolio Manager Decision section above.\n"
        "- Validation finding: "
        + (finding or "position-size language detected without portfolio context")
        + "\n"
    )


def _clean(text: str) -> str:
    """Reader-facing text: valid tables, readable tags, no vendor jargon."""
    from tradingagents.research.audit import strip_marks

    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("IFRS-equivalent JP GAAP", "Japanese GAAP")
    text = re.sub(r"\]\[(?=(?:" + "|".join(_EVIDENCE_TAGS) + r")\])", "] [", text)
    # Evidence tags are internal routing labels; strip them before a reader sees
    # the report. An empty link keeps its label, unless the label is itself an
    # internal tag.
    text = re.sub(
        r"\[(" + "|".join(_EVIDENCE_TAGS) + r")\]\(\s*\)",
        r"\1",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\[(?:" + "|".join(_EVIDENCE_TAGS) + r")\]", "", text, flags=re.IGNORECASE
    )
    text = re.sub(r"\[([^\]\n]+)\]\(\s*\)", r"\1", text)
    text = re.sub(r"\[\]\(\s*[^)]*\)", "", text)
    # Computed marks keep the figure, not the formula; every other audit mark
    # is unwrapped so no `[[…]]` reaches the reader.
    text = _COMPUTED_MARK.sub(lambda match: match.group(1), text)
    text = strip_marks(text)
    text = _normalise_tables(text)
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _demote_headings(text: str, minimum: int = 4) -> str:
    """Shift a block's headings down, preserving their relative depth."""
    matches = list(_HEADING_RE.finditer(text or ""))
    if not matches:
        return text
    levels = [len(match.group(1)) for match in matches]
    shift = minimum - min(levels)
    if shift <= 0:
        return text

    def replace(match: re.Match) -> str:
        return "#" * (len(match.group(1)) + shift) + " " + match.group(2)

    return _HEADING_RE.sub(replace, text)


def _components(text: str) -> list[tuple[int, str, str]]:
    """(heading level, heading, body), split at the document's own top level.

    Deeper headings stay inside their parent's body, so demoting a component
    preserves the source's relative hierarchy instead of flattening it.
    """
    text = _clean(text)
    matches = list(_HEADING_RE.finditer(text))
    if not matches:
        # Analysts often emit bold section labels instead of Markdown headings.
        # Treat a whole bold line as a heading so the summary selector works.
        bold = list(re.finditer(r"(?m)^\*\*([^*\n]{1,120})\*\*\s*$", text))
        if bold:
            components: list[tuple[int, str, str]] = []
            preamble = text[: bold[0].start()].strip()
            if preamble:
                components.append((0, "", preamble))
            for position, match in enumerate(bold):
                end = bold[position + 1].start() if position + 1 < len(bold) else len(text)
                components.append(
                    (2, match.group(1).strip(), text[match.end():end].strip())
                )
            return components
        return [(0, "", text)] if text.strip() else []
    # A lone `# Document title` is a title, not a section level: splitting on it
    # would swallow every `##` section into one component.
    if len(matches) > 1 and len(matches[0].group(1)) == 1:
        matches = matches[1:]
        preamble = ""
    else:
        preamble = text[: matches[0].start()].strip()
    top_level = min(len(match.group(1)) for match in matches)
    starts = [match for match in matches if len(match.group(1)) == top_level]
    components: list[tuple[int, str, str]] = []
    if preamble:
        components.append((0, "", preamble))
    for position, match in enumerate(starts):
        end = starts[position + 1].start() if position + 1 < len(starts) else len(text)
        components.append(
            (top_level, match.group(2).strip(), text[match.end():end].strip())
        )
    return components


def _blocks(text: str) -> list[str]:
    """Complete blank-line separated blocks: a paragraph, a table or a bullet list."""
    return [block.strip() for block in _clean(text).split("\n\n") if block.strip()]


def _pick(components, pattern: str, label: str, limit: int = 1) -> list[str]:
    selected: list[str] = []
    for _level, heading, body in components:
        if len(selected) >= limit:
            break
        if heading and body and re.search(pattern, heading, re.IGNORECASE):
            selected.append(f"### {label}\n{_demote_headings(body)}")
    return selected


def _join(parts: list[str]) -> str:
    """Join components without breaking a bullet list into separate paragraphs."""
    out = ""
    for part in parts:
        if not out:
            out = part
            continue
        previous = out.rstrip().splitlines()[-1] if out.strip() else ""
        if part.startswith("- ") and (previous.startswith("- ") or previous.endswith(":")):
            out += "\n" + part
        else:
            out += "\n\n" + part
    return out


def _salvage_units(text: str, budget: int) -> str:
    """Complete units from an oversized component, never a mid-sentence cut.

    A section must not collapse to an appendix pointer because its first
    component is larger than the budget. Sentences and table/bullet lines are
    whole units; keep as many as fit, and always keep the first one so the
    section has content. Block units keep their line breaks, so a salvaged
    summary still has headings and a readable table.
    """
    kept: list[str] = []
    used = 0
    for unit in _sentences(text):
        size = _words(unit)
        if kept and used + size > budget:
            break
        kept.append(unit)
        used += size
    return _join_salvaged(kept)


def _join_salvaged(units: list[str]) -> str:
    """Join salvaged units without flattening a heading, table or bullet list."""
    out = ""
    previous = ""
    for unit in units:
        if not out:
            out = unit
        elif (
            unit.startswith(("#", "|", "- ", "* "))
            or previous.startswith(("#", "|", "- ", "* "))
            or previous.rstrip().endswith(("|", ":"))
        ):
            out += "\n" + unit
        else:
            out += " " + unit
        previous = unit
    return out.strip()


def _compose(components: list[str], budget: int) -> str:
    """Keep complete components that fit, pointer included in the budget.

    A component that does not fit its remaining budget is dropped whole — a
    table, paragraph or bullet list is never cut — and the truncation pointer
    replaces it. An all-dropped section salvages complete units from its first
    component instead of publishing an empty pointer.
    """
    if not components:
        return "No material content was produced for this section; see `appendix.md`."
    kept: list[str] = []
    used = 0
    dropped = 0
    for component in components:
        size = _words(component)
        if used + size <= budget:
            kept.append(component)
            used += size
        else:
            dropped += 1
    if dropped:
        # A label whose bullets did not fit is an empty field, not a section.
        while kept and kept[-1].rstrip().endswith(":"):
            kept.pop()
        while kept and used + _words(_TRUNCATION_POINTER) > budget:
            used -= _words(kept.pop())
        text = _join(kept)
        if not text and components:
            # The first component alone exceeded the budget: keep its complete
            # units rather than rendering only the pointer.
            text = _salvage_units(components[0], max(budget - _words(_TRUNCATION_POINTER), 20))
        return f"{text}\n\n{_TRUNCATION_POINTER}" if text else _TRUNCATION_POINTER
    return _join(kept)


def _list_items(field: str) -> list[str]:
    """The items of a semicolon-joined decision field, as complete bullets."""
    return [item.strip().rstrip(".") + "." for item in re.split(r";\s+", field or "") if item.strip()]


_POINT_COUNT_RE = re.compile(
    r"\b(one|two|three|four|five|six|\d+)\s+"
    r"(?:points?|reasons?|drivers?|arguments?|factors?|legs?)\b",
    re.IGNORECASE,
)
_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
}
_POINT_ORDINAL_RE = re.compile(
    r"^(?:first|second|third|fourth|fifth|sixth|finally|lastly)\b"
    r"|^(?:\(?\d{1,2}[.)])\s*",
    re.IGNORECASE,
)


def _announced_point_count(text: str) -> int:
    match = _POINT_COUNT_RE.search(text or "")
    if not match:
        return 0
    token = match.group(1).lower()
    return _WORD_NUMBERS.get(token, int(token) if token.isdigit() else 0)


def _field_block(text: str, field: str) -> str:
    """A bold field's body, continuing across paragraphs until the next field."""
    match = re.search(
        rf"\*\*{re.escape(field)}\*\*:\s*(.+?)"
        rf"(?=\n\s*\*\*[^*\n]+\*\*\s*:|\Z)",
        text or "",
        re.S,
    )
    return match.group(1).strip() if match else ""


def _core_rationale(pm: str, max_words: int = 90) -> str:
    """The thesis's opening sentences, complete and never a cut-off list.

    A rationale that announces "three points" must print three points. The
    earlier version kept two sentences, so the announcement survived and the
    points did not.
    """
    source = _field_block(pm, "Investment Thesis") or _field_block(pm, "Executive Summary")
    if not source:
        for _level, heading, body in _components(pm):
            if heading and body and re.search(r"investment thesis|thesis", heading, re.I):
                source = body
                break
    sentences = _sentences(source or "")
    announced = _announced_point_count(source or "")
    point_indexes = [
        index for index, sentence in enumerate(sentences)
        if _POINT_ORDINAL_RE.search(sentence)
    ]
    if announced and point_indexes:
        first_point = point_indexes[0]
        announcement = " ".join(sentences[:first_point]).strip()
        # Keep the announcement and exactly the number of points it promises.
        chosen_points = sentences[first_point:first_point + announced]
        if len(chosen_points) >= announced:
            text = " ".join([announcement, *chosen_points]).strip()
            return text
        # The source promised more points than it delivered: drop the count so
        # the published rationale never claims a missing point.
        announcement = _POINT_COUNT_RE.sub("the following points", announcement)
        return " ".join([announcement, *sentences[first_point:]]).strip()
    if len(point_indexes) >= 2:
        first_point = point_indexes[0]
        last_point = point_indexes[-1]
        return " ".join(sentences[first_point:last_point + 1]).strip()
    chosen: list[str] = []
    for sentence in sentences:
        if chosen and len(" ".join(chosen + [sentence]).split()) > max_words:
            break
        chosen.append(sentence)
        if len(chosen) == 2:
            break
    return " ".join(chosen).strip()


def _evidence_group(label: str, items: list[str], limit: int = 2) -> tuple[str, int]:
    """A labelled group of complete bullets, capped so the field always fits."""
    if not items:
        return f"**{label}**: not provided", 0
    shown = items[:limit]
    text = f"**{label}**:\n" + "\n".join(f"- {item}" for item in shown)
    return text, max(0, len(items) - len(shown))


def _band_price_sentence(final_state: dict) -> str:
    """The band-versus-price relation from structured fields, never prose."""
    low = final_state.get("research_fair_value_low")
    high = final_state.get("research_fair_value_high")
    price = final_state.get("research_price")
    if low is None or high is None or price in (None, 0):
        return ""
    currency = str(final_state.get("research_currency") or final_state.get("currency") or "").strip()
    unit = currency + " " if currency else ""

    def money(value: float) -> str:
        return f"{unit}{value:,.0f}".strip()

    if price < low:
        distance = low - price
        pct = distance / low * 100 if low else 0
        return (
            f"At {money(price)}, the price is {money(distance)} ({pct:.1f}%) below the "
            f"low end of the modelled {money(low)}-{money(high)} band."
        )
    if price > high:
        distance = price - high
        pct = distance / high * 100 if high else 0
        return (
            f"At {money(price)}, the price is {money(distance)} ({pct:.1f}%) above the "
            f"high end of the modelled {money(low)}-{money(high)} band."
        )
    below_high = high - price
    above_low = price - low
    return (
        f"At {money(price)}, the price is inside the modelled {money(low)}-{money(high)} "
        f"band: {money(above_low)} above the low end and {money(below_high)} below the high end."
    )


def _rewrite_band_claims(text: str, final_state: dict | None) -> str:
    """Replace a prose band comparison with the structured relation.

    The rewrite must not flatten the report. A sentence-level split that joins
    every line with a space destroys the analyst's headings, so the summary
    selector can no longer find its sections. Process one line at a time and
    keep the line breaks.
    """
    sentence = _band_price_sentence(final_state or {})
    if not sentence:
        return text
    kept_lines: list[str] = []
    replaced = False
    for line in str(text or "").split("\n"):
        kept: list[str] = []
        for part in _split_sentences(line, _SENTENCE_SPLIT):
            if (
                re.search(r"\b(?:price|close|stock|shares?)\b", part, re.I)
                and re.search(r"\b(?:below|above)\b", part, re.I)
                and re.search(r"\b(?:band|range|low end|high end|floor|ceiling)\b", part, re.I)
                and re.search(r"\d", part)
            ):
                if not replaced:
                    kept.append(sentence)
                    replaced = True
                continue
            kept.append(part)
        kept_lines.append(" ".join(kept))
    return "\n".join(kept_lines)


def _mark_capacity_basis(text: str, final_state: dict | None) -> str:
    """Label a capacity average whose basis is not in the model schedule."""
    if str((final_state or {}).get("capacity_schedule_status") or "") != "NOT_ESTABLISHED":
        return text
    if "capacity basis not established" in (text or "").lower():
        return text
    pattern = re.compile(
        r"(?im)([^.\n]*\bcapacity\b[^.\n]*\baverage\b[^.\n]*|[^.\n]*\baverage\b[^.\n]*\bcapacity\b[^.\n]*)"
    )
    if not pattern.search(text or ""):
        return text
    return pattern.sub(
        lambda match: match.group(1).rstrip()
        + " (capacity basis not established; see the capacity schedule)",
        text,
        count=1,
    )


def _fundamental_components(text: str, final_state: dict | None = None) -> list[str]:
    if not text.strip():
        return ["### Fundamental summary\nNo fundamental report in this run."]
    text = _rewrite_band_claims(text, final_state)
    text = _mark_vendor_indicators(text, final_state)
    text = _mark_capacity_basis(text, final_state)
    components = _components(text)
    plan = (
        (r"executive|bottom line|conclusion|summary", "Rating and bottom line", 1),
        (r"actual results|latest results|results and operating|performance", "Latest results", 1),
        (r"guidance|management expectations", "Forecast versus guidance", 1),
        (r"independent forecast|forecast", "Independent forecast", 1),
        (r"consensus|variant perception", "Consensus and variant perception", 1),
        (r"bridge|driver|assumption", "Key drivers", 1),
        (r"cash flow|balance sheet", "Cash flow and balance sheet", 1),
        (r"risk|invalidation", "Main risks", 1),
        (r"monitor|watch|evidence", "Evidence that changes the view", 1),
    )
    selected: list[str] = []
    for pattern, label, limit in plan:
        selected.extend(_pick(components, pattern, label, limit))
    if selected:
        # A heading such as "Latest results and operating drivers" matches both
        # the results and the drivers pattern. Keep the first rendering only.
        deduped: list[str] = []
        seen_bodies: set[str] = set()
        for item in selected:
            body = item.split("\n", 1)[1] if "\n" in item else item
            if body in seen_bodies:
                continue
            seen_bodies.add(body)
            deduped.append(item)
        return deduped
    # An unfamiliar template: keep whole blocks, still never cut mid-block.
    return [f"### Fundamental summary\n{_demote_headings(_clean(text))}"]


_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\u00a5$€£])")


def _sentences(text: str) -> list[str]:
    """Complete sentences and complete bullet/table lines.

    A bullet or table row is already a whole unit; splitting it would cut the
    structure the reader needs. Prose is split at sentence ends only, so a
    decimal point followed by a digit is not a break.
    """
    parts: list[str] = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(("- ", "* ", "|", "#")):
            parts.append(line)
            continue
        parts.extend(_split_sentences(line, _SENTENCE_RE))
    return [part.strip() for part in parts if part.strip()]


def _sentences_matching(text: str, pattern: str, limit: int = 1) -> list[str]:
    found = [s for s in _sentences(text) if re.search(pattern, s, re.IGNORECASE)]
    return found[:limit]


def _level_bullets(table: str, limit: int = 3) -> list[str]:
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in (table or "").splitlines()
        if line.strip().startswith("|")
    ]
    body = [row for row in rows if row and not set("".join(row)) <= set("-: ")]
    bullets = []
    for row in body[1:limit + 1]:
        if len(row) >= 2 and row[0]:
            bullets.append(f"- {row[0]}" + (f": {row[1]}" if row[1] else ""))
    return bullets


def _technical_snapshot(final_state: dict | None):
    from tradingagents.research.technical import (
        TechnicalEvidence,
        TechnicalSnapshot,
        validate as validate_technical,
    )

    try:
        raw = json.loads(str((final_state or {}).get("technical_evidence") or "[]"))
    except ValueError:
        raw = []
    items = [
        validate_technical(TechnicalEvidence.from_dict(item))
        for item in raw if isinstance(item, dict)
    ] if isinstance(raw, list) else []
    return TechnicalSnapshot.from_evidence(
        items, as_of=str((final_state or {}).get("trade_date") or "")
    )


def _normalise_macd_labels(text: str, snapshot) -> str:
    """Correct a MACD figure quoted under the wrong typed name.

    The same figure was called "MACD histogram" in the summary and "MACD line"
    in the momentum section. The snapshot knows which typed value each number
    is, so a label that disagrees with its own number is rewritten.
    """
    histogram = getattr(snapshot, "macd_histogram", None)
    line = getattr(snapshot, "macd_line", None)
    if histogram is None and line is None:
        return text

    def close(a: float, b: float) -> bool:
        return abs(a - b) <= max(0.01, abs(b) * 0.001)

    def to_float(token: str) -> float | None:
        try:
            return float(str(token).replace(",", ""))
        except (TypeError, ValueError):
            return None

    pattern = re.compile(
        r"(?i)\bMACD\s+(histogram|line)\b([^.\n]{0,60}?)(-?\d[\d,]*(?:\.\d+)?)"
    )

    def replace(match: re.Match) -> str:
        label, middle, token = match.group(1).lower(), match.group(2), match.group(3)
        value = to_float(token)
        if value is None:
            return match.group(0)
        if label == "histogram":
            if histogram is not None and close(value, histogram):
                return match.group(0)
            if line is not None and close(value, line):
                return f"MACD line{middle}{token}"
        else:
            if line is not None and close(value, line):
                return match.group(0)
            if histogram is not None and close(value, histogram):
                return f"MACD histogram{middle}{token}"
        return match.group(0)

    return pattern.sub(replace, text)


def _mark_vendor_indicators(text: str, final_state: dict | None) -> str:
    """Label a vendor indicator that is not the verified snapshot."""
    snapshot = _technical_snapshot(final_state)
    if not snapshot.verified():
        return text
    text = _normalise_macd_labels(text, snapshot)
    patterns = (
        (r"(?i)\b(?:vendor\s+)?50[- ]?(?:day|sma)\b", snapshot.sma_50),
        (r"(?i)\b(?:vendor\s+)?200[- ]?(?:day|sma)\b", snapshot.sma_200),
        (r"(?i)\b(?:vendor\s+)?10[- ]?(?:day|ema)\b", snapshot.ema_10),
    )
    for pattern, verified in patterns:
        if verified is None:
            continue

        def replace(match, text=text, verified=verified):
            tail = text[match.end():match.end() + 50]
            number = re.search(r"([\d][\d,]*(?:\.\d+)?)", tail)
            if not number:
                return match.group(0)
            try:
                quoted = float(number.group(1).replace(",", ""))
            except ValueError:
                return match.group(0)
            if abs(quoted - verified) <= max(0.01, abs(verified) * 0.001):
                return match.group(0)
            suffix = tail[number.end():]
            if "not the verified snapshot" in suffix[:50]:
                return match.group(0)
            return (
                match.group(0)
                + tail[:number.end()]
                + f" (vendor value; not the verified snapshot, which is {verified:,.2f})"
                + suffix
            )

        text = re.sub(pattern, replace, text)
    return text


def _relative_momentum_section(final_state: dict | None) -> str:
    """A compact table from the verified relative-momentum evidence items."""
    from tradingagents.research import technical

    try:
        raw = json.loads(str((final_state or {}).get("technical_evidence") or "[]"))
    except ValueError:
        return ""
    if not isinstance(raw, list):
        return ""
    items = [
        technical.validate(technical.TechnicalEvidence.from_dict(item))
        for item in raw
        if isinstance(item, dict)
    ]
    relative = [
        item
        for item in items
        if item.verification_status == technical.VERIFIED
        and (
            item.metric.startswith("excess_return_")
            or item.metric.startswith("beta_adjusted_excess_")
        )
    ]
    if not relative:
        return ""

    def number(value) -> float | None:
        try:
            return float(str(value).replace(",", "").rstrip("%"))
        except (TypeError, ValueError):
            return None

    windows = {
        "_5d": "5 sessions",
        "_1m": "1 month",
        "_3m": "3 months",
        "_6m": "6 months",
    }
    rows: dict[str, dict] = {}
    for item in relative:
        key = next((key for key in windows if item.metric.endswith(key)), "")
        if not key:
            continue
        window = windows[key]
        kind = "raw" if item.metric.startswith("excess_return_") else "adjusted"
        rows.setdefault(window, {})[kind] = item
    benchmark = next((item.benchmark for item in relative if item.benchmark), "")
    lines = [
        "**Relative momentum**",
        "",
        "| Window | Stock | Benchmark | Raw excess | Beta | Beta-adjusted excess |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for window in ("5 sessions", "1 month", "3 months", "6 months"):
        bucket = rows.get(window)
        if not bucket:
            continue
        exemplar = bucket.get("adjusted") or bucket.get("raw")
        stock = number(exemplar.observed_value)
        bench = number(exemplar.benchmark_return)
        if stock is None or bench is None:
            continue
        beta = number(bucket["adjusted"].beta) if bucket.get("adjusted") else None
        adjusted = None
        if bucket.get("adjusted"):
            comparison = number(bucket["adjusted"].comparison_value)
            if comparison is not None:
                adjusted = stock - comparison
        lines.append(
            f"| {window} | {stock:+.2f}% | {bench:+.2f}% | {stock - bench:+.2f}pp | "
            f"{beta:.2f} | {adjusted:+.2f}pp |"
            if beta is not None and adjusted is not None
            else f"| {window} | {stock:+.2f}% | {bench:+.2f}% | {stock - bench:+.2f}pp | n/a | n/a |"
        )
    if benchmark:
        lines.append("")
        lines.append(
            f"Benchmark: {benchmark}. Price returns, split-adjusted; no dividends "
            "or FX conversion."
        )
    return "\n".join(lines)


def _technical_components(text: str, final_state: dict | None = None) -> list[str]:
    """Trend, momentum, volatility, levels, action, confirmation, limitations.

    Sentences are whole; nothing is cut inside one. The full Market Analyst
    report and its indicator tables stay in `appendix.md`.
    """
    if not text.strip():
        return ["### Technical summary\nNo technical report in this run."]
    text = _mark_vendor_indicators(text, final_state)
    snapshot = _technical_snapshot(final_state)
    components = _components(text)

    def body(pattern: str) -> str:
        for _level, heading, component_body in components:
            if heading and re.search(pattern, heading, re.IGNORECASE):
                return component_body
        return ""

    conclusion = body(r"conclusion")
    evidence = body(r"evidence")
    levels = body(r"decision levels|levels|support")
    outlook = body(r"conditional outlook|outlook")
    implication = body(r"investment implication|implication")
    limitations = body(r"limitation|data quality")
    source = "\n\n".join(part for part in (conclusion, evidence, implication, limitations) if part)

    selected: list[str] = []
    used: set[str] = set()

    def take(pattern: str, limit: int = 1, source_text: str | None = None) -> list[str]:
        candidates = [
            sentence
            for sentence in _sentences_matching(source_text or source, pattern, limit + 6)
            if sentence not in used
        ]
        # Prefer the shortest complete sentence so all seven required items fit.
        candidates.sort(key=len)
        chosen = candidates[:limit]
        used.update(chosen)
        return chosen

    def as_bullets(sentences: list[str]) -> str:
        return "\n".join(
            sentence if sentence.startswith(("- ", "* ")) else f"- {sentence}"
            for sentence in sentences
        )

    for label, pattern in (
        ("Trend", r"\b(?:50|200)[- ]?(?:day|sma|ema)|trend|average"),
        ("Momentum", r"RSI|MACD|momentum|histogram"),
        ("Volatility", r"ATR|volatil|gap"),
    ):
        chosen = take(pattern)
        if chosen:
            selected.append(f"**{label}**\n{as_bullets(chosen)}")

    relative = _relative_momentum_section(final_state)
    if relative:
        selected.append(relative)

    bullets = _level_bullets(levels) or take(r"support|resistance", 2)
    if bullets:
        selected.append("**Primary support and resistance**\n" + "\n".join(bullets))

    has_limitation = bool(limitations) or any(
        re.search(r"limitation|adjustment basis|unresolved|split|timezone", sentence, re.I)
        for sentence in _sentences(source)
    )
    limitation = take(r"limitation|adjustment basis|unresolved|split|timezone")
    if limitation:
        selected.append(f"**Material data limitation**\n{as_bullets(limitation)}")
    elif has_limitation:
        # The caveat was already published under another heading; do not repeat
        # it, but keep the reader pointed at the full note.
        selected.append(
            "**Material data limitation**\n- Full data-quality notes are in `appendix.md`."
        )

    action = take(r"initiat|adding|exposure|hold|trim|wait", 1, implication or conclusion)
    if action:
        selected.append(f"**Technical action**\n{as_bullets(action)}")

    confirmation = take(r"repair|confirm|improv|weaken|invalidat|trigger", 1, outlook)
    if confirmation:
        selected.append(f"**Confirmation and deterioration**\n{as_bullets(confirmation)}")

    if snapshot.verified():
        selected.insert(
            0,
            "**Verified snapshot**\n- "
            + snapshot.line()
            + (f" (as of {snapshot.as_of})" if snapshot.as_of else ""),
        )

    return selected or [f"### Technical summary\n{_demote_headings(_clean(conclusion or text))}"]


_EXECUTION_LEVEL_RE = [
    re.compile(r"\([^)]*\b(?:market orders?|limit fills?|stop[- ]?loss)\b[^)]*\)", re.I),
    re.compile(
        r"\b(?:limit fills?|market orders?|stop[- ]?loss|entry price|exit price|"
        r"position siz(?:e|ing))\b[^.;]*?(?=[.;]|$)",
        re.I,
    ),
    re.compile(
        r"\b(?:initiate|add|trim|exit|enter)\b[^.;]*?\b(?:inside|at|above|below|between)\s+"
        r"[\d.,–-]+[^.;]*?(?=[.;]|$)",
        re.I,
    ),
    re.compile(r"\bplus a daily close (?:above|below) [\d.,]+[^.;]*", re.I),
    re.compile(r"\b(?:a\s+)?daily close (?:above|below) [\d.,]+(?:\s*(?:or|and))?\s*", re.I),
]


def _strip_unvalidated_levels(text: str, final_state: dict) -> str:
    """Remove exact order levels when the tactical output is not validated.

    The Portfolio Manager may copy the Trader's levels into its summary. Those
    levels are appendix-only unless the Trader met its schema; a reader must not
    treat an unvalidated entry range or stop as an instruction.
    """
    if str(final_state.get("trader_status") or "") == "structured":
        return text
    cleaned = str(text or "")
    for pattern in _EXECUTION_LEVEL_RE:
        cleaned = pattern.sub(" ", cleaned)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([,.;])", r"\1", cleaned)
    if cleaned and cleaned != str(text or "").strip():
        cleaned += (
            "\n\n_Execution levels are omitted because the tactical output was "
            "not schema-validated; they remain in `appendix.md`._"
        )
    return cleaned


def _structured_executive_summary(final_state: dict) -> str:
    """The executive summary's controlling facts, generated from typed fields.

    A prose summary can contradict the Portfolio Manager's own typed actions and
    the technical section. This builder reads only the validated fields, so the
    summary cannot tell a reader to initiate when the PM said wait. It is empty
    when the publication is blocked or no typed action was recorded.
    """
    state = final_state or {}
    if str(state.get("publication_status") or "").upper() == "BLOCKED":
        return ""
    rows = (
        ("Rating", state.get("final_rating") or state.get("published_decision")),
        ("New investor", state.get("new_investor_action")),
        ("Existing holder", state.get("holder_action")),
        ("Fundamental view", state.get("fundamental_view")),
        ("Valuation view", state.get("valuation_view")),
        ("Technical timing", state.get("technical_timing")),
        (
            "Decision horizon",
            state.get("decision_time_horizon") or state.get("decision_horizon"),
        ),
    )
    parts = [f"{label}: {value}" for label, value in rows if str(value or "").strip()]
    if not parts:
        return ""
    sentence = "**Structured actions**: " + "; ".join(parts) + "."
    low = state.get("controlling_fair_value_low")
    high = state.get("controlling_fair_value_high")
    base = state.get("controlling_fair_value_base")
    price = state.get("research_price")
    if low is not None and high is not None:
        valuation = f"Controlling fair value {float(low):,.0f}\u2013{float(high):,.0f}"
        if base is None:
            base = (float(low) + float(high)) / 2
        multiple = state.get("valuation_multiple_base")
        if isinstance(multiple, (int, float)) and multiple:
            valuation += (
                f" (base {float(base):,.0f}; band midpoint {float(multiple):g}x)"
            )
        else:
            valuation += f" (base {float(base):,.0f})"
        if price is not None:
            valuation += f" vs price {float(price):,.0f}"
        sentence += " " + valuation + "."
    return sentence


def _executive_components(pm: str, final_state: dict | None = None) -> list[str]:
    state = final_state or {}
    structured = _structured_executive_summary(state)
    field = _bold_field(pm, "Executive Summary")
    if field:
        if str(state.get("publication_status") or "").upper() == "BLOCKED":
            field = re.sub(
                r"^(Buy|Overweight|Hold|Underweight|Sell)\b",
                "Diagnostic view (no published rating):",
                field,
                flags=re.IGNORECASE,
            )
        components = [structured] if structured else []
        components.append(
            _strip_unvalidated_levels(_rewrite_band_claims(field, state), state)
        )
        return components
    for _level, heading, body in _components(pm):
        if heading and body and re.search(r"executive|conclusion|summary", heading, re.I):
            components = [structured] if structured else []
            components.extend(
                _strip_unvalidated_levels(_rewrite_band_claims(line, state), state)
                for line in body.splitlines() if line.strip()
            )
            return components
    components = [structured] if structured else []
    blocks = [block for block in _blocks(pm) if not block.startswith("**Rating**")]
    components.extend(
        _strip_unvalidated_levels(_rewrite_band_claims(block, state), state)
        for block in blocks[:2]
    )
    return components or ["No decision was produced in this run."]


def _debate_components(text: str, pm: str) -> list[str]:
    components = _components(text)
    plan = (
        (r"strongest bull|bull case", "Strongest bull case"),
        (r"strongest bear|bear case", "Strongest bear case"),
        (r"decisive disagreement", "Decisive numerical disagreement"),
        (r"rebuttal|concession", "Main concession"),
    )
    selected: list[str] = []
    for pattern, label in plan:
        selected.extend(_pick(components, pattern, label))
    if len(selected) < 2:
        # An older or free-text review has no contract headings: keep its
        # complete blocks rather than publishing only the resolution line.
        selected = [f"### Adversarial review\n{block}" for block in _blocks(text)]
    rating = _bold_field(pm, "Rating") or "not provided"
    new_investor = _row_value(pm, "New investor") or "not provided"
    holder = _row_value(pm, "Existing holder") or "not provided"
    selected.append(
        "### PM resolution\n"
        f"Rating {rating}; existing holders {holder}; new investors {new_investor}."
    )
    return selected


def _pm_components(pm: str) -> list[str]:
    """The decision's own fields, one complete component each, all required."""
    if not pm.strip():
        return ["**Rating**: not provided", "No decision was produced in this run."]
    if not _bold_field(pm, "Rating"):
        # A free-text fallback decision has no fields; publish it whole rather
        # than dropping the only record of the decision.
        return [pm]
    rating = _bold_field(pm, "Rating") or "not provided"
    new_investor = _row_value(pm, "New investor") or "not provided"
    holder = _row_value(pm, "Existing holder") or "not provided"
    core = _core_rationale(pm) or "not provided"

    components = [
        f"**Rating**: {rating}",
        f"**Actions**\n- New investor: {new_investor}\n- Existing holder: {holder}",
        f"**Core rationale**: {core}",
    ]
    upgrade, skipped_up = _evidence_group(
        "Evidence to upgrade", _list_items(_bold_field(pm, "Evidence to upgrade"))
    )
    downgrade, skipped_down = _evidence_group(
        "Evidence to downgrade", _list_items(_bold_field(pm, "Evidence to downgrade"))
    )
    components.extend([upgrade, downgrade])
    if skipped_up or skipped_down:
        components.append(_APPENDIX_POINTER)
    fair_value = _bold_field(pm, "Fair Value") or _bold_field(pm, "Price Target")
    horizon = _bold_field(pm, "Time Horizon")
    if fair_value:
        components.append(
            f"**Fair value**: {fair_value}"
            + (f"\n**Time horizon**: {horizon}" if horizon else "")
        )
    return components


def _catalysts_components(pm: str, final_state: dict | None = None) -> list[str]:
    components: list[str] = []
    try:
        structured = json.loads(str((final_state or {}).get("decision_triggers") or "{}"))
    except ValueError:
        structured = {}
    if isinstance(structured, dict) and any(
        structured.get(key) for key in ("forecast_revision", "rating_review", "thesis_invalidation")
    ):
        for key, label in (
            ("forecast_revision", "What would revise the forecast"),
            ("rating_review", "What would trigger a rating review"),
            ("thesis_invalidation", "What would invalidate the view"),
        ):
            items = structured.get(key) or []
            if not items:
                continue
            block = [f"**{label}**:"]
            for item in items:
                block.append(f"- {item.get('description') or ''}")
                for evidence in item.get("evidence") or []:
                    claim = str(evidence.get("claim") or "").strip()
                    source_ids = ", ".join(evidence.get("source_ids") or [])
                    if claim:
                        block.append(
                            f"  - {claim}" + (f" ({source_ids})" if source_ids else "")
                        )
            components.append("\n".join(block))
        further = _list_items(_bold_field(pm, "Evidence that would downgrade further"))
        if further:
            components.append(
                "**Evidence that would downgrade further**:\n"
                + "\n".join(f"- {item}" for item in further)
            )
        applicability = _bold_field(pm, "Downgrade applicability")
        if applicability:
            components.append(f"**Downgrade applicability**: {applicability}")
        return components
    for field, label in (
        ("Forecast revision triggers", "What would revise the forecast"),
        ("Rating review triggers", "What would trigger a rating review"),
        ("Thesis invalidation", "What would invalidate the view"),
    ):
        items = _list_items(_bold_field(pm, field))
        if items:
            components.append(
                f"**{label}**:\n" + "\n".join(f"- {item}" for item in items)
            )
    further = _list_items(_bold_field(pm, "Evidence that would downgrade further"))
    if further:
        components.append(
            "**Evidence that would downgrade further**:\n"
            + "\n".join(f"- {item}" for item in further)
        )
    applicability = _bold_field(pm, "Downgrade applicability")
    if applicability:
        components.append(f"**Downgrade applicability**: {applicability}")
    if components:
        return components
    # Older decisions carry the risks as a titled section rather than fields.
    for _level, heading, body in _components(pm):
        if heading and body and re.search(r"risk|invalidat|catalyst", heading, re.I):
            return _blocks(body)
    return ["No catalyst or risk conditions were stated in the decision."]


def _without_model_marks(text: str) -> str:
    """Remove sentences the writer marked as model-derived."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    kept = [part for part in parts if "[[" not in part]
    return "\n".join(part for part in kept if part.strip())


def _current_only(final_state: dict, text: str, label: str) -> str:
    """A narrative section, unless it presents a repaired-away controlling figure."""
    from tradingagents.research.superseded import controlling_pairs_from_log, uses_superseded

    if uses_superseded(text, controlling_pairs_from_log(final_state)):
        return (
            f"**{label} withheld**: it presents a figure the model repair replaced. "
            "The full text and the repair note are in `appendix.md`."
        )
    return text


def _fundamentals_for_publication(final_state: dict) -> str:
    """Always return the Fundamentals Analyst report, with its warnings attached.

    The report is the debugging surface. A failed model or a superseded figure
    is disclosed above the analyst's own text; it is never a reason to hide the
    text from the main report. The appendix keeps the untouched original.
    """
    text = str(final_state.get("fundamentals_report") or "").strip()
    if not text:
        return ""

    model_failed = (
        str(final_state.get("model_status") or "").upper() == "UNVERIFIED"
        or str(final_state.get("research_model_source") or "") == "unavailable"
    )
    if model_failed:
        note = (
            "**Validation note**: the deterministic research model is unavailable or "
            "unverified. This Fundamentals Analyst report is published for review and "
            "must not be read as model-validated."
        )
        source = str(final_state.get("source_facts") or "").strip()
        return note + "\n\n" + text + (f"\n\n{source}" if source else "")

    from tradingagents.research.superseded import controlling_pairs_from_log, uses_superseded

    if not uses_superseded(text, controlling_pairs_from_log(final_state)):
        return text
    note = str(final_state.get("model_repair_addendum") or "").strip()
    warning = (
        "**Model repair**: this report cites a figure the repair replaced. The "
        "original text is retained below; the repaired conclusions follow."
    )
    return warning + "\n\n" + text + (f"\n\n{note}" if note else "")


def _valuation_components(package: str, final_state: dict | None = None) -> list[str]:
    if not package.strip():
        limitation = str((final_state or {}).get("segment_limitation") or "").strip()
        items = [f"**Segment limitation**: {limitation}"] if limitation else []
        items.append("### Valuation\nNo usable model in this run.")
        return items
    if str((final_state or {}).get("segment_reconciliation_status") or "") not in {
        "", "VERIFIED", "NOT_REQUIRED", "REQUIRED_AND_PRESENT"
    }:
        from tradingagents.research.segments import neutralise_bottom_up

        package = neutralise_bottom_up(package)
    blocks = _blocks(package)
    plan = (
        (r"^annual figures|^- FY|forecast\):|^forecast", "Forecast"),
        (r"^capacity schedule", "Capacity schedule"),
        (r"^SEGMENT_RECONCILIATION", "Segment reconciliation"),
        (r"^management guidance versus", "Guidance versus model"),
        (r"^external consensus", "Consensus versus model"),
        (r"valuation:|EV/EBITDA:|Scenarios:", "Valuation"),
    )
    selected: list[str] = []
    for pattern, label in plan:
        for block in blocks:
            if re.search(pattern, block, re.IGNORECASE) and f"### {label}\n{block}" not in selected:
                selected.append(f"### {label}\n{block}")
                break
    wording = str((final_state or {}).get("valuation_wording") or "").strip()
    if wording:
        selected.insert(0, f"**Valuation status**: {wording}")
    limitation = str((final_state or {}).get("segment_limitation") or "").strip()
    if limitation:
        selected.insert(0, f"**Segment limitation**: {limitation}")
    unit = str((final_state or {}).get("research_unit") or "").strip()
    currency = str((final_state or {}).get("research_currency") or "").strip()
    if selected and (unit or currency):
        from tradingagents.research.render import unit_label

        scale = unit_label(unit) or currency
        per_share = currency or unit_label(unit)
        note = (
            f"**Units**: statement figures in {scale}; per-share figures in {per_share}."
        )
        for index, item in enumerate(selected):
            if item.startswith("### Forecast"):
                selected[index] = f"{note}\n\n{item}"
                break
    if not selected:
        selected.append(
            "### Valuation\nNo structured valuation section could be extracted "
            "from the model package; the full package is in `appendix.md`."
        )
    return selected


def _validation_section(final_state: dict) -> str:
    """Name every failed check and qualification; never replace the report."""
    status = str(final_state.get("publication_status") or "").upper()
    reasons = [
        _reader_text(reason)
        for reason in (final_state.get("publication_reasons") or [])
        if str(reason).strip()
    ]
    qualifications = [
        _reader_text(item)
        for item in (final_state.get("publication_qualifications") or [])
        if str(item).strip()
    ]
    if status != "BLOCKED" and not qualifications:
        return ""
    lines = [
        "**Validation status**: "
        + ("FAILED — this report is published for review, not as a validated decision."
           if status == "BLOCKED" else "PASS_WITH_QUALIFICATION.")
    ]
    for reason in reasons:
        lines.append(f"- Failed check: {reason}")
    for item in qualifications:
        lines.append(f"- Qualification (non-controlling): {item}")
    if status == "BLOCKED":
        lines.append(
            "- The Portfolio Manager's provisional rating and fair value are shown "
            "below as diagnostic evidence. The validated decision is NOT_RATED."
        )
    return "\n".join(lines)


def _publication_sections(final_state: dict, total_budget: int = MAX_MAIN_WORDS - 100
                          ) -> list[tuple[str, str]]:
    """The investor report: complete, structured components; never truncated prose.

    Each section is assembled from the run's own headings and decision fields. A
    component that does not fit is dropped whole and the section points at
    `appendix.md`; nothing is cut mid-sentence and nothing is re-written by a
    model at publication time. Validation failure never suppresses the report.
    """
    pm = _clean(str(final_state.get("final_trade_decision") or ""))
    validation = _validation_section(final_state)
    fundamentals = _fundamentals_for_publication(final_state)
    package = str(
        final_state.get("research_package_artifact") or final_state.get("research_package") or ""
    )
    if (
        str(final_state.get("model_status") or "").upper() == "UNVERIFIED"
        or str(final_state.get("research_model_source") or "") == "unavailable"
    ):
        package = ""
    debate = _current_only(final_state, str(final_state.get("debate_summary") or ""),
                           "Debate summary")
    technical = _current_only(final_state, str(final_state.get("market_report") or ""),
                              "Technical summary")
    if str(final_state.get("segment_reconciliation_status") or "") not in {
        "", "VERIFIED", "NOT_REQUIRED", "REQUIRED_AND_PRESENT"
    }:
        from tradingagents.research.segments import neutralise_bottom_up

        pm = neutralise_bottom_up(pm)
        fundamentals = neutralise_bottom_up(fundamentals)
        debate = neutralise_bottom_up(debate)
    if (
        str(final_state.get("model_status") or "").upper() == "UNVERIFIED"
        or str(final_state.get("research_model_source") or "") == "unavailable"
    ):
        pm = _without_model_marks(pm)
        debate = _without_model_marks(debate)
        technical = _without_model_marks(technical)

    # The PM's own summary repeats the rating line; the section already has one.
    executive = [
        re.sub(r"^\*\*Rating\*\*:\s*\w+\s*[—–-]\s*", "", component).strip()
        for component in _executive_components(pm, final_state)
    ]

    diagnostic = (
        str(final_state.get("publication_status") or "").upper() == "BLOCKED"
        or str(final_state.get("decision_use") or "").upper() == "DIAGNOSTIC_ONLY"
        or str(final_state.get("model_status") or "").upper() == "UNVERIFIED"
        or str(final_state.get("research_model_source") or "") == "unavailable"
    )
    sections: list[tuple[str, list[str]]] = [
        ("Executive Summary", executive),
        ("Fundamental Summary", _fundamental_components(fundamentals, final_state)),
        (
            "Fundamentals Analyst — Full Report",
            [_clean(fundamentals)] if diagnostic and fundamentals else [],
        ),
        ("Forecast and Valuation", _valuation_components(package, final_state)),
        ("Debate Summary", _debate_components(debate, pm)),
        ("Technical Summary", _technical_components(technical, final_state)),
        ("Catalysts and Risks", _catalysts_components(pm, final_state)),
        ("Portfolio Manager Decision", _pm_components(pm)),
    ]
    if validation:
        sections.insert(0, ("Validation", [validation]))

    budgets = dict(SECTION_BUDGETS)
    budgets["Validation"] = 100_000
    budgets["Fundamentals Analyst — Full Report"] = 100_000

    def build() -> list[tuple[str, str]]:
        rendered: list[tuple[str, str]] = []
        for heading, items in sections:
            if heading in {"Technical Summary", "Validation",
                           "Fundamentals Analyst — Full Report"}:
                # Required in full: these are evidence, not discretionary summaries.
                body = _join(items)
            else:
                body = _compose(items, budgets.get(heading, 5_000))
            # An empty section is a presentation defect: omit the heading rather
            # than publish a blank block.
            if not body.strip():
                continue
            rendered.append((heading, body))
        return rendered

    rendered = build()
    # The investor report is complete: selected components are not shortened to
    # meet a total-word target. `total_budget` is retained for callers and
    # diagnostics; a section is shortened only if its caller lowers its budget.
    # Portfolio-size language is redacted in the investor report only; the
    # decision's section file and `appendix.md` keep the original text.
    return [(heading, _redact_sizing(text)) for heading, text in rendered]


def _deduplicate_paragraphs(text: str, seen: set[str]) -> str:
    """Drop a paragraph already printed in this appendix."""
    kept: list[str] = []
    for paragraph in re.split(r"\n\s*\n", str(text or "")):
        key = re.sub(r"\s+", " ", paragraph).strip()
        if not key:
            continue
        if key in seen:
            continue
        seen.add(key)
        kept.append(paragraph.strip())
    return "\n\n".join(kept)


def _deduplicate_lines(text: str, seen: set[str]) -> str:
    """Drop a long repeated line (a duplicated bullet or claim), never a table row."""
    kept: list[str] = []
    for line in str(text or "").splitlines():
        key = re.sub(r"\s+", " ", line).strip()
        if len(key) > 50 and not key.startswith("|"):
            if key in seen:
                continue
            seen.add(key)
        kept.append(line)
    return "\n".join(kept)


def _appendix_sections(parts, final_state: dict | None = None) -> list[tuple[str, str]]:
    """Every full section, regardless of whether the main report summarises it.

    On a blocked run the Portfolio Manager's provisional decision is kept for
    audit only; it is marked so no reader mistakes it for the published call.
    """
    blocked = str((final_state or {}).get("publication_status") or "").upper() == "BLOCKED"
    sections = []
    seen_paragraphs: set[str] = set()
    seen_lines: set[str] = set()
    for heading, _folder, written in parts:
        if written:
            content = "\n\n".join(f"### {agent}\n{text}" for agent, _f, text in written)
            content = _deduplicate_paragraphs(content, seen_paragraphs)
            content = _deduplicate_lines(content, seen_lines)
            if blocked and heading.startswith("V."):
                content = (
                    "> INTERNAL_DIAGNOSTIC_ONLY\n"
                    "> NOT_PUBLISHED\n"
                    "> NOT_DECISION_EVIDENCE\n\n"
                    + content
                )
            sections.append((heading, content))
    return sections


def _appendix_banner(final_state: dict) -> str:
    """Mark diagnostics from a blocked run so no internal value reads as published."""
    blocked = str(final_state.get("publication_status") or "").upper() == "BLOCKED"
    if not blocked and not final_state.get("publication_fair_value_status"):
        return ""
    return (
        "> INTERNAL_DIAGNOSTIC_ONLY\n"
        "> NOT_PUBLISHED\n"
        "> NOT_DECISION_EVIDENCE\n\n"
        "This run was blocked before publication. The figures, decisions and model "
        "values below are kept for audit only; none of them is a published rating, "
        "fair value or target, and none may be used as decision evidence."
    )


def _deterministic_issues_section(final_state: dict) -> str:
    """The itemized deterministic findings, not just their count."""
    try:
        issues = json.loads(str(final_state.get("deterministic_issues") or "[]"))
    except ValueError:
        return ""
    if not isinstance(issues, list) or not issues:
        return ""
    lines = [
        "## Deterministic model issues",
        "",
        "INTERNAL_DIAGNOSTIC_ONLY / NOT_PUBLISHED / NOT_DECISION_EVIDENCE",
        "",
        "These checks run before any LLM challenge, so a zero-challenge answer "
        "cannot hide them.",
        "",
    ]
    for issue in issues:
        if not isinstance(issue, dict):
            continue
        detail = str(issue.get("detail") or "").strip()
        if not detail:
            continue
        severity = str(issue.get("severity") or "material").strip()
        kind = str(issue.get("kind") or "issue").strip()
        lines.append(f"- [{severity}] {kind}: {detail}")
    return "\n".join(lines)


def _retry_diagnostics(final_state: dict) -> str:
    """Failed structured attempts and raw first answers, appendix-only."""
    fallbacks = final_state.get("structured_fallbacks") or {}
    debate = final_state.get("investment_debate_state") or {}
    raw = str(debate.get("first_review_raw") or "").strip()
    first = str(debate.get("first_review") or "").strip()
    sections: list[str] = []
    if fallbacks:
        sections.append(
            "### Failed structured attempts\n"
            + "\n".join(
                f"- {agent}: {str(reason)}" for agent, reason in fallbacks.items()
            )
        )
    if raw and raw != first:
        sections.append("### Adversarial review: raw first attempt\n" + raw)
    segment_retry = final_state.get("segment_evidence_retry")
    if segment_retry:
        try:
            record = json.loads(str(segment_retry))
        except ValueError:
            record = {}
        if isinstance(record, dict) and record.get("attempted") is not None:
            lines = [
                f"- Attempted: {'yes' if record.get('attempted') else 'no'}",
                f"- Reason: {record.get('reason') or 'n/a'}",
                f"- Valid after retry: {'yes' if record.get('valid_after_retry') else 'no'}",
            ]
            lines.extend(f"- {finding}" for finding in record.get("findings") or [])
            sections.append("### SEGMENT_EVIDENCE retry\n" + "\n".join(lines))
    if not sections:
        return ""
    return "## Retry diagnostics\n\n" + "\n\n".join(sections)


def _trim_incomplete_tail(text: str) -> str:
    """Drop a final prose sentence that was cut at a conjunction or comma."""
    lines = str(text or "").rstrip().splitlines()
    if not lines:
        return text
    last = lines[-1].strip()
    if not last or last.startswith(("#", "|", "-", "*", ">")):
        return text
    if not re.search(r"(?:,|\band|\bor|\bthe|\bof|\bto|\bi\.e\.|\be\.g\.|\bvs\.)$", last, re.I):
        return text
    endings = list(re.finditer(r"[.!?](?:\s|$)", text))
    return text[: endings[-1].end()].rstrip() if endings else text


def _repair_presentation(text: str, final_state: dict) -> tuple[str, list[str]]:
    """Fix presentation artefacts before validation, and record what changed."""
    repairs: list[str] = []

    def replace(pattern: str, replacement: str, label: str) -> None:
        nonlocal text
        text, count = re.subn(pattern, replacement, text)
        if count:
            repairs.append(f"{label} ({count})")

    replace(r"\bbase\s+base\b", "base", "duplicated base label")
    replace(r"\b(\d[\d,]*(?:\.\d+)?)\s+\1\b", r"\1", "duplicated adjacent figure")
    replace(r"\{\{[^{}\n]+\}\}", "", "unresolved template placeholder")
    replace(r"\bdoc-[A-Za-z0-9._-]+", "the source document", "raw document identifier")
    replace(r"\[\]\([^)]*\)", "", "empty link")

    # A PM decision written before the renderer learned the band midpoint can
    # still say "base not stated" beside a range. The model band is in state;
    # use its midpoint rather than publishing a placeholder.
    low = (final_state or {}).get("research_fair_value_low")
    high = (final_state or {}).get("research_fair_value_high")
    if low is not None and high is not None:
        try:
            low_value, high_value = float(low), float(high)
            midpoint = (
                (low_value + high_value) / 2
                if low_value > 0 and high_value >= low_value
                else None
            )
        except (TypeError, ValueError):
            midpoint = None
        if midpoint is not None:
            replace(
                r"(?i)\(\s*base\s+not stated\s*\)",
                f"(base {midpoint:,.0f})",
                "missing base from band midpoint",
            )

    headings = {
        int(number)
        for number in re.findall(
            r"(?m)^#{1,4}\s+(\d+)[\.\)]\s+",
            text + "\n" + str((final_state or {}).get("fundamentals_report") or ""),
        )
    }

    def section(match: re.Match[str]) -> str:
        number = int(match.group(1))
        if number in headings:
            return match.group(0)
        repairs.append(f"unresolved Section {number} -> appendix")
        return "the appendix"

    text = re.sub(r"\bSection\s+(\d+)\b", section, text)
    trimmed = _trim_incomplete_tail(text)
    if trimmed != text:
        repairs.append("incomplete trailing sentence removed")
        text = trimmed
    return text, list(dict.fromkeys(repairs))


def _empty_section_problems(text: str) -> list[str]:
    """Level-2 headings with no body; an empty block is not a section."""
    problems: list[str] = []
    headings = list(re.finditer(r"(?m)^##\s+(.+?)\s*$", str(text or "")))
    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        body = str(text)[match.end():end].strip()
        if not body:
            line = str(text)[: match.start()].count("\n") + 1
            problems.append(f"empty section at line {line}: {match.group(1)!r}")
    return problems


def _presentation_problems(text: str, final_state: dict) -> list[str]:
    """Reader-facing defects that qualify a report but never withhold a rating."""
    document_ids = set(_document_title_map(final_state))
    problems = validate_main_report(text, final_state, document_ids)
    problems.extend(_required_section_problems(text, final_state))
    problems.extend(_empty_section_problems(text))
    return list(dict.fromkeys(problems))


def _presentation_banner(problems: list[str], repairs: list[str]) -> str:
    lines = ["> REPORT VALIDATION QUALIFICATIONS"]
    lines.extend(f"> - {problem}" for problem in problems)
    if repairs:
        lines.append("> - auto-repaired: " + "; ".join(repairs))
    return "\n".join(lines) + "\n\n"


def write_report_tree(final_state: dict, ticker: str, save_path, settings: dict | None = None,
                      html: bool = True) -> Path:
    """Save a completed run's reports to ``save_path``; return the complete-report path.

    ``complete_report.md`` is the investor-facing report; the debate transcript,
    the number audit and the case table go to ``appendix.md`` (and their own
    section files). ``settings`` adds what produced the run to the header;
    ``html`` also writes ``complete_report.html`` of the main report.
    """
    save_path = Path(save_path)
    save_path.mkdir(parents=True, exist_ok=True)
    from tradingagents.research.audit import strip_marks

    if (
        str(final_state.get("publication_status") or "").upper() == "BLOCKED"
        and not final_state.get("report_status")
    ):
        from tradingagents.research import decision_checks

        decision_checks.block_publication(
            final_state,
            list(final_state.get("publication_reasons") or ["PUBLICATION: validation failed"]),
        )
    parts = _report_parts(final_state)
    for _heading, folder, written in parts:
        (save_path / folder).mkdir(exist_ok=True)
        for _agent, filename, text in written:
            (save_path / folder / filename).write_text(
                _sanitize_public_text(strip_marks(str(text or "")), final_state),
                encoding="utf-8",
            )

    closing = (
        "\n\n---\n\n**Full record.** The complete analyst reports, the full debate transcript, "
        "the model diagnostics, the number audit, the retry and vendor diagnostics and the case "
        "table are in `appendix.md` beside this report.\n"
    )

    def build_main() -> tuple[str, list[tuple[str, str]]]:
        header = _header(ticker, final_state, settings)
        # The header, the section headings and the closing note all count toward
        # the safety ceiling, so the sections are given what remains.
        total_budget = MAX_MAIN_WORDS - _words(header) - _words(closing) - 30
        main_sections = _publication_sections(final_state, total_budget)
        header = _sanitize_public_text(header, final_state)
        sections = [
            (heading, _sanitize_public_text(text, final_state))
            for heading, text in main_sections
        ]
        text = header
        text += "\n\n".join(f"## {heading}\n\n{body}" for heading, body in sections)
        text += closing
        return strip_marks(text), sections

    body, main_sections = build_main()
    body, repairs = _repair_presentation(body, final_state)
    problems = _presentation_problems(body, final_state)
    if problems or repairs:
        blocked = (
            str(final_state.get("publication_status") or "").upper() == "BLOCKED"
        )
        if not blocked:
            # Presentation defects are qualifications, never a reason to
            # withhold a rating. The header is rebuilt with them visible.
            final_state["publication_status"] = "OK_WITH_QUALIFICATION"
            existing = list(final_state.get("publication_qualifications") or [])
            additions = [f"presentation: {problem}" for problem in problems]
            additions += [f"presentation auto-repair: {repair}" for repair in repairs]
            final_state["publication_qualifications"] = list(
                dict.fromkeys(existing + additions)
            )
            body, main_sections = build_main()
            body, more_repairs = _repair_presentation(body, final_state)
            repairs = list(dict.fromkeys([*repairs, *more_repairs]))
            problems = _presentation_problems(body, final_state)
        if problems:
            body = _presentation_banner(problems, repairs) + body
        elif repairs:
            body = (
                "> REPORT VALIDATION REPAIRED\n> - "
                + "; ".join(repairs)
                + "\n\n"
                + body
            )
    appendix_sections = _appendix_sections(parts, final_state)
    (save_path / "complete_report.md").write_text(body, encoding="utf-8")

    if appendix_sections:
        note = _redaction_note(final_state)
        banner = _appendix_banner(final_state)
        appendix = (
            f"# Appendix — {ticker}\n\n"
            + (f"{banner}\n\n" if banner else "")
            + "Full analyst reports, debate transcript, model "
            "diagnostics, audit findings, retry logs and source conflicts. Not part of the "
            "investor-facing report. Document identifiers, model versions and evidence "
            "tags in this appendix are internal diagnostic records, not published "
            "citations.\n\n"
            + "\n\n".join(f"## {heading}\n\n{text}" for heading, text in appendix_sections)
            + (f"\n\n{note}" if note else "")
            + (f"\n\n{status_section}" if (status_section := _component_status_section(final_state)) else "")
            + (f"\n\n{issues}" if (issues := _deterministic_issues_section(final_state)) else "")
            + (f"\n\n{retry}" if (retry := _retry_diagnostics(final_state)) else "")
            + (
                "\n\n## Report validation\n\n"
                + "\n".join(f"- {problem}" for problem in problems)
                if problems else ""
            )
        )
        (save_path / "appendix.md").write_text(
            _sanitize_public_text(strip_marks(appendix), final_state),
            encoding="utf-8",
        )
    if html:
        from tradingagents.report_html import render_report

        # The HTML mirrors the main report's sections, not the raw reports.
        main_parts = [
            (heading, "", [(heading, f"{index}.md", strip_marks(text))])
            for index, (heading, text) in enumerate(main_sections, 1)
        ]
        (save_path / "complete_report.html").write_text(
            render_report(ticker, final_state, settings, main_parts), encoding="utf-8"
        )
    return save_path / "complete_report.md"
