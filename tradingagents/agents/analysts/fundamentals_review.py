"""The optional second Fundamentals LLM: pre-read dossier, one review, one revision.

The reviewer first reads the corpus index and a bounded set of documents, and
returns a compact independent dossier. It then receives the analyst's draft and
returns findings. The analyst gets one revision pass; there is no second review.

Splitting the corpus work into a dossier keeps the review call small enough for a
normal context window: the full corpus digest is not sent to the reviewer, and
the tool reads are bounded.
"""

from __future__ import annotations

import json
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from tradingagents.agents.analysts.turn import _as_text
from tradingagents.agents.context import fill_placeholders, get_language_instruction

PRE_READ_PROMPT_VERSION = 1
REVIEW_PROMPT_VERSION = 5
REVISION_PROMPT_VERSION = 7

REQUIRED_SECTIONS = (
    ("1", "Executive conclusion"),
    ("2", "Actual results"),
    ("3", "Industry and product drivers"),
    ("4", "Forecast and bridges"),
    ("5", "Cash flow and inventory"),
    ("6", "Consensus and variant view"),
    ("7", "Valuation"),
    ("8", "Catalysts, risks"),
)
REVISION_MAX_TOOL_ROUNDS = 4
MAX_FINDINGS = 12
PRE_READ_MAX_WORDS = 1_500
REVIEW_MAX_TOOL_ROUNDS = 3
REPORT_TARGET_WORDS = 4_000
REPORT_HARD_CAP_WORDS = 4_500
# The revision prompt asks for less than the hard cap: a revision that lands
# exactly on the ceiling has no room for a table row or a corrected sentence,
# and the retry then overshoots the same way. The validator still governs 4,500;
# this is the budget the writer is told to hit.
REVISION_WORD_BUDGET = 4_300
# Tables in these sections carry the calculations the report contract requires
# (forecast bridges, OCF/FCF). The last-resort trim never cuts their rows.
_CALCULATION_SECTIONS = frozenset({"4", "5"})


class FundamentalsReviewError(RuntimeError):
    """A configuration or empty-report error that still stops the run.

    Review and revision failures themselves are advisory: the analyst's latest
    report is published with a visible qualification. This error is reserved for
    an empty analyst report or a review enabled without a reviewer model.
    """

    def __init__(self, message: str, markdown: str = "") -> None:
        super().__init__(message)
        self.markdown = markdown

PRE_READ_TEMPLATE = r"""You are the independent Fundamentals reviewer.
No investment report exists yet. Your task is to read the company's evidence and
build your own, compact understanding of the business before you see any draft.

Analysis date: {{analysis_date}}
Instrument: {{instrument_ticker}}
Decision horizon: {{decision_horizon_or_null}}
Report language: {{report_language_or_null}}
Rating vocabulary: {{rating_vocabulary_or_null}}

Available tools:
{{available_tools}}

CORPUS INDEX (titles only; use read_research_document to open a document):
{{corpus_index_or_null}}

Verified model or normalised dataset:
{{verified_model_or_null}}

Required citation format:
{{citation_format_or_null}}

Pre-read rules:
- Read every visible corpus document. Use the index and the bounded digest to
  cover the whole evidence set, then open the pages that carry the latest
  reported results, management guidance, forecast drivers, cash-flow and
  balance-sheet position, risks and key assumptions.
- Call read_research_document with max_chars=6000 for the material pages. If a
  document is long, read the relevant pages rather than skipping it; say what
  you did not open.
- Build an evidence dossier, not a forecast: record what the documents state,
  the source of each material fact, and any conflict between documents. Do not
  build your own valuation, capacity schedule or earnings model; the analyst
  owns those.
- Keep a source map: document ID and page for each material fact.
- Record what you could not verify.
- Do NOT review a draft. None has been supplied. Do not write findings yet.

Return only a dossier, at most {{pre_read_max_words}} words:

## Business model
## Reported actuals and periods
## Guidance and consensus
## Segment, capacity and demand evidence
## Conflicts and open questions
## Source map
## Gaps
"""

REVIEW_TEMPLATE = r"""You are the independent reviewer of a fundamental research report.
You have already read the corpus and built the evidence dossier below. The draft
report is in the human message. Critique the draft against that evidence; do not
build a competing forecast, valuation or capacity schedule, and do not rewrite
the report.

Analysis date: {{analysis_date}}
Instrument: {{instrument_ticker}}
Decision horizon: {{decision_horizon_or_null}}
Report language: {{report_language_or_null}}
Rating vocabulary: {{rating_vocabulary_or_null}}

Available tools:
{{available_tools}}

PRE-READ DOSSIER:
{{review_dossier}}

CORPUS INDEX (titles only; use read_research_document only for cited documents):
{{corpus_index_or_null}}

Verified model or normalised dataset:
{{verified_model_or_null}}

Required citation format:
{{citation_format_or_null}}

Review rules:
- The draft is in the human message. If you cannot see it, return exactly
  `REVIEW_VERDICT: INVALID` and stop. Do not ask for the draft or return a
  format finding.
- Do not rewrite the report, and do not build a competing forecast, valuation
  or capacity schedule. You are checking the draft, not replacing it.
- Every finding must quote the draft's heading and the shortest relevant phrase.
  A finding with no quote is invalid.
- Verify against the model block, your pre-read dossier, and the documents the
  draft cites (read_research_document, max_chars=6000, at most three),
  prioritising the sources behind valuation-critical figures.
- Source conflicts: report the competing figures; do not choose a side.
- Arithmetic and units: margins, growth, bridge sums, P/E, P/FCF, EV, OCF,
  capex, FCF, FCF conversion and working-capital ratios; check units and scale
  (e.g. 億円 vs bn) on every figure.
- Basis consistency: one share basis across EPS, market cap and per-share value;
  convertibles, leases and advances treated the same in debt, EV and share
  count; identical figures wherever repeated; segment sums reconcile to the
  group where the draft claims they do.
- Plausibility: the draft's own implied run-rates (H2 vs H1, quarter vs prior
  quarter) and incremental margins must be supported by the evidence it cites;
  do not model a new run-rate yourself.
- Assumptions: source class; volume/price/mix/capacity double counting; margin
  logic; tax; ranges presented as points; any deviation from guidance or
  consensus names its driver.
- Valuation: the controlling method's fair value is stated once; a cross-check
  method is labelled as such and is not presented as a second controlling value.
  The rating must follow the printed price, the chosen band and the stated
  margin-of-safety rule.
- Self-flagged problems: a draft that discloses an error or an UNRESOLVED input
  but still uses it in forecasts, valuation or the rating is BLOCKING, not a
  caveat.
- Writing: repetition, overclaiming, unsupported certainty, contradictions;
  group minor issues into one finding.
- Contract: exactly eight sections; P/E and P/FCF snapshot first; assumptions and
  bridge tables; OCF/FCF calculations; no summary table; no technical analysis;
  fiscal labels follow the period end; {{report_target_words}}-word target and
  {{report_hard_cap_words}}-word hard cap.
- Fixes must not lengthen the report; prefer cutting or correcting over adding.
- Do not invent facts. If a claim cannot be verified within the tool budget,
  write UNVERIFIED and say what is missing.

Return the verdict first, then the findings table (maximum {{max_findings}},
ordered most severe first):

REVIEW_VERDICT: PASS | REVISE

| ID | Severity | Category | Location | Issue | Evidence | Suggested correction |
|---|---|---|---|---|---|---|

Severity is BLOCKING, MATERIAL or MINOR. Category is FACT_ERROR, ARITHMETIC,
CITATION, FORECAST_ASSUMPTION, CONSISTENCY or WRITING. Every row quotes the draft
and names a document ID/page or a model field. If the draft is clean, return
REVIEW_VERDICT: PASS with no table.
"""

REVISION_TEMPLATE = r"""You are the Fundamentals Analyst who wrote the draft below.
An independent reviewer has returned findings. You own the final report.

Analysis date: {{analysis_date}}
Instrument: {{instrument_ticker}}
Decision horizon: {{decision_horizon_or_null}}
Report language: {{report_language_or_null}}
Rating vocabulary: {{rating_vocabulary_or_null}}

Available tools:
{{available_tools}}

CORPUS INDEX (titles only; use read_research_document only for cited documents):
{{corpus_index_or_null}}

Verified model or normalised dataset:
{{verified_model_or_null}}

Required citation format:
{{citation_format_or_null}}

Revision rules:
- Decide every finding: ACCEPTED, PARTIAL or REJECTED. The reviewer is not a
  source. Do not change a figure that the corpus or the verified model supports
  merely because the reviewer asserts a different one.
- If you reject or partially accept a finding, give the exact document, page or
  model field that supports your position.
- Fix, don't annotate. For an accepted finding, change the number, sentence or
  table and update every dependent figure. Never add report prose saying a
  figure is wrong, unreconciled, "not a product of", or "not used" — that
  belongs in the response block, not the report.
- If a figure cannot be fixed (the model is locked, or the evidence is
  missing), delete the figure and every sentence or conclusion that depends on
  it, and record the deletion in `audit_notes`. Do not leave a caveat where the
  figure was. State the missing input once in investor language ("not
  disclosed") only where the section would otherwise read as complete.
- The report is for an investor, not the reviewer. No process language in the
  report: "agent", "model block", "vendor snapshot", "UNVERIFIED", "computed",
  "residual plug", "source class", "blocking", "finding", or any comment about
  the review or its method. Use the investor phrase instead ("company
  guidance", "our forecast", "not disclosed"). Keep the required disclosures —
  the fiscal-label convention, the named share basis, missing inputs and the
  segment limitation — each in one plain sentence.
- Source conflicts: use the higher-authority source and name it once (company
  disclosure over broker estimate over our own forecast). State the competing
  figure in one clause only when it changes the thesis or both sources have the
  same authority; never choose silently between same-authority sources.
- Each caveat must change a decision or be deleted; one sentence maximum.
- A revision must not increase the word count.
- Open only the documents a finding cites; call read_research_document with
  max_chars=6000 and read at most three documents.
- Keep the eight-section report contract: Executive conclusion with the P/E and
  P/FCF snapshot, Actual results, Industry and product drivers, Forecast and
  bridges, Cash flow and inventory, Consensus and variant view, Valuation, and
  Catalysts, risks. No summary table. No technical analysis.
- Keep the assumptions table and every bridge calculation; keep the OCF, capex,
  FCF and working-capital calculations. Do not shorten by deleting them.
- Budget: at most {{revision_word_budget}} words including tables (hard cap
  {{report_hard_cap_words}}), and never longer than the draft you were given.
  Correct only the reviewer's findings; do not add new material, sections or
  analysis. A fix that would add words must delete at least as many words of
  prose elsewhere. Shorten prose, never the tables or the calculations above.
  All eight sections must remain.
- Preserve the machine-readable SEGMENT_EVIDENCE block at the end of the report.
  Update it only if a corrected segment fact requires it. The runtime validates
  it.
- Return the complete revised report, not a diff. The report must end with
  Section 8 (Catalysts, risks), followed by the SEGMENT_EVIDENCE block if one is
  present.

Only after the complete report, append one block (never inside the report):

REVIEW_RESPONSE:
{"responses": [
  {"id": "...", "disposition": "ACCEPTED|PARTIAL|REJECTED",
   "reason": "...", "evidence": ["..."]}
 ],
 "audit_notes": ["the figure deleted and why"],
 "model_rerun_required": false}

`audit_notes` lists each figure you deleted because it could not be fixed. Set
`model_rerun_required` to true only when a deleted figure is the sole support
for the rating or the fair value; the runtime then records the review as
unresolved rather than revised. Never put REVIEW_RESPONSE before Section 8 or
inside the report, and do not mention this block in the report prose.
"""

COMPLETION_TEMPLATE = r"""You are the Fundamentals Analyst who wrote the draft below.
The draft is complete except for the missing sections. Write only the missing
sections, using the same evidence, figures and citations as the draft.

Analysis date: {{analysis_date}}
Instrument: {{instrument_ticker}}
Report language: {{report_language_or_null}}
Rating vocabulary: {{rating_vocabulary_or_null}}

Verified model or normalised dataset:
{{verified_model_or_null}}

Required citation format:
{{citation_format_or_null}}

Rules:
- Return only the missing sections, each with its exact heading.
- Do not rewrite, repeat or summarise the sections already present.
- Do not add a summary table, technical analysis or REVIEW_RESPONSE block.
- Use the same figures and source citations as the draft; do not introduce a new
  forecast, a new valuation method or a new capacity schedule.
"""


def _section_map(text: str) -> tuple[str, dict[str, str]]:
    matches = list(_SECTION_HEADING.finditer(text or ""))
    if not matches:
        return str(text or "").strip(), {}
    preamble = str(text or "")[: matches[0].start()].strip()
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[match.group(1)] = str(text)[match.end():end].strip()
    return preamble, sections


def missing_sections(report: str) -> list[tuple[str, str]]:
    """The required sections absent from the report."""
    _, sections = _section_map(report)
    return [
        (number, title)
        for number, title in REQUIRED_SECTIONS
        if number not in sections
    ]


def complete_missing_sections(
    llm,
    report: str,
    values: dict,
    missing: list[tuple[str, str]],
) -> str:
    """Ask the writer for only the missing sections."""
    system = fill_placeholders(COMPLETION_TEMPLATE, values) + get_language_instruction()
    human = (
        "DRAFT (for context; do not rewrite it):\n"
        "========================================\n"
        f"{str(report or '').strip()}\n\n"
        "MISSING SECTIONS:\n"
        + "\n".join(f"- ## {number}. {title}" for number, title in missing)
        + "\n\nReturn only the missing sections, with their exact headings."
    )
    response = llm.invoke([SystemMessage(content=system), HumanMessage(content=human)])
    return _message_text(response).strip()


def merge_sections(report: str, completion: str) -> str:
    """Insert completed sections into the draft, preserving existing sections."""
    segment = ""
    marker = re.search(r"(?im)^SEGMENT_EVIDENCE:\s*", report or "")
    if marker:
        segment = str(report)[marker.start():].strip()
        report = str(report)[: marker.start()].rstrip()
    preamble, existing = _section_map(report)
    _, added = _section_map(completion)
    if not added:
        missing = [
            number
            for number, _title in REQUIRED_SECTIONS
            if number not in existing
        ]
        if len(missing) == 1:
            added = {missing[0]: str(completion or "").strip()}
    for number in [number for number, _title in REQUIRED_SECTIONS]:
        if number not in existing and number in added and added[number].strip():
            existing[number] = added[number].strip()
    parts = [preamble] if preamble else []
    for number, title in REQUIRED_SECTIONS:
        body = existing.get(number, "").strip()
        if body:
            parts.append(f"## {number}. {title}\n\n{body}")
    result = "\n\n".join(parts).strip()
    if segment:
        result = f"{result}\n\n{segment}"
    return result


def compact_corpus_index(digest: str, max_chars: int = 4000) -> str:
    """A one-line-per-document index from the corpus digest.

    The digest carries a header per document followed by a bounded excerpt. The
    reviewer only needs the headers; it opens the documents it needs. This keeps
    the review prompt small.
    """
    headers = [
        line.strip()
        for line in str(digest or "").splitlines()
        if line.strip().startswith("--- ") and " | " in line
    ]
    if not headers:
        return str(digest or "")[:max_chars]
    text = "CORPUS INDEX (titles only):\n" + "\n".join(headers)
    return text[:max_chars]


def _message_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or ""))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(content or "")


PRE_READ_WRAP_UP = (
    "You have used every tool round. Return the pre-read dossier now from the "
    "evidence above. Do not return a review verdict."
)
REVIEW_WRAP_UP = (
    "You have used every tool round. The draft is in the first human message. "
    "Return REVIEW_VERDICT: PASS or REVISE with the findings table now. Do not "
    "return INVALID."
)
REVISION_WRAP_UP = (
    "You have used every tool round. Return the complete revised report and the "
    "REVIEW_RESPONSE block now."
)


def _run_tool_loop(
    system: str,
    human: str,
    llm,
    tools,
    max_rounds: int,
    tool_state: dict | None = None,
    wrap_up: str = "",
):
    """Run a short tool loop and return (text, mode).

    LangGraph injects ``ticker``/``trade_date`` into tools called by its tool
    node. The reviewer and reviser call tools directly, so this loop adds the
    same state explicitly; without it every corpus/vendor tool rejects the call
    with ``ticker: Field required``.
    """
    messages = [SystemMessage(content=system), HumanMessage(content=human)]
    if not tools:
        return _message_text(llm.invoke(messages)).strip(), "DIGEST_ONLY"
    try:
        bound = llm.bind_tools(tools)
    except Exception:
        return _message_text(llm.invoke(messages)).strip(), "DIGEST_ONLY"

    by_name = {getattr(tool, "name", ""): tool for tool in tools}
    state = dict(tool_state or {})
    rounds = max(1, int(max_rounds))
    for _ in range(rounds):
        response = bound.invoke(messages)
        messages.append(response)
        calls = getattr(response, "tool_calls", None) or []
        if not calls:
            return _message_text(response).strip(), "TOOLS"
        for call in calls:
            name = str(call.get("name") or "")
            tool = by_name.get(name)
            if tool is None:
                result = f"UNKNOWN_TOOL: {name}"
            else:
                args = dict(call.get("args") or {})
                try:
                    properties = (
                        tool.get_input_schema()
                        .model_json_schema()
                        .get("properties", {})
                    )
                except Exception:
                    properties = {}
                for key in ("ticker", "trade_date"):
                    if key in properties and state.get(key):
                        args[key] = state[key]
                try:
                    result = tool.invoke(args)
                except Exception as exc:  # noqa: BLE001 - a tool failure is a finding
                    result = f"TOOL_ERROR: {type(exc).__name__}: {exc}"
            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=str(call.get("id") or name),
                    name=name,
                )
            )

    messages.append(
        HumanMessage(
            content=wrap_up
            or "You have used every tool round. Return your answer now from the "
            "evidence above."
        )
    )
    return _message_text(llm.invoke(_as_text(messages))).strip(), "TOOL_LIMIT"


def run_pre_read(
    review_llm,
    tools,
    values,
    max_rounds: int = 4,
    tool_state: dict | None = None,
):
    """Build the reviewer's independent dossier before it sees the draft."""
    system = fill_placeholders(
        PRE_READ_TEMPLATE,
        {**values, "pre_read_max_words": str(PRE_READ_MAX_WORDS)},
    ) + get_language_instruction()
    human = (
        "Read the corpus index and the documents you need, then return the "
        "dossier. No draft exists yet; do not write review findings."
    )
    dossier, mode = _run_tool_loop(
        system,
        human,
        review_llm,
        tools,
        max_rounds,
        tool_state,
        wrap_up=PRE_READ_WRAP_UP,
    )
    if is_invalid_pre_read(dossier):
        return "", mode
    return dossier, mode


def _clip_words(text: str, limit: int) -> str:
    """Keep the reviewer's dossier within the pre-read word budget."""
    words = str(text or "").split()
    if len(words) <= limit:
        return str(text or "").strip()
    return (
        " ".join(words[:limit])
        + "\n\n[Dossier truncated to the pre-read budget.]"
    )


def _force_review_verdict(system: str, human: str, llm, previous: str):
    """Ask once more for a verdict after an unlabelled reasoning answer."""
    messages = [SystemMessage(content=system), HumanMessage(content=human)]
    if str(previous or "").strip():
        messages.append(AIMessage(content=previous))
    messages.append(
        HumanMessage(
            content=(
                "Your previous answer did not contain a usable verdict. Return "
                "only one of:\n"
                "REVIEW_VERDICT: PASS\n"
                "or\n"
                "REVIEW_VERDICT: REVISE\n\n"
                "For REVISE, follow it with the findings table in the required "
                "shape. No reasoning, no prose before or after."
            )
        )
    )
    response = llm.invoke(messages)
    return _message_text(response).strip(), "FORCED_VERDICT"


def run_review(
    review_llm,
    tools,
    values,
    draft,
    dossier: str = "",
    max_rounds: int = REVIEW_MAX_TOOL_ROUNDS,
    tool_state: dict | None = None,
):
    """Review one draft against the pre-read dossier and the corpus."""
    review_dossier = _clip_words(
        dossier.strip()
        or "No pre-read dossier was produced; use the corpus index and the draft.",
        PRE_READ_MAX_WORDS,
    )
    system = fill_placeholders(
        REVIEW_TEMPLATE,
        {
            "report_target_words": f"{REPORT_TARGET_WORDS:,}",
            "report_hard_cap_words": f"{REPORT_HARD_CAP_WORDS:,}",
            **values,
            "max_findings": str(MAX_FINDINGS),
            "review_dossier": review_dossier,
        },
    ) + get_language_instruction()
    human = (
        "DRAFT REPORT TO REVIEW\n"
        "=====================\n"
        f"{draft.strip()}\n\n"
        "Return the findings in the required shape. Quote the draft in every "
        "finding. If you cannot see the draft, return REVIEW_VERDICT: INVALID."
    )
    findings, mode = _run_tool_loop(
        system,
        human,
        review_llm,
        tools,
        max_rounds,
        tool_state,
        wrap_up=REVIEW_WRAP_UP,
    )
    if not is_usable_review(findings):
        forced, forced_mode = _force_review_verdict(
            system, human, review_llm, findings
        )
        return forced, f"{mode}->{forced_mode}"
    return findings, mode


def run_revision(
    llm,
    tools,
    values,
    draft,
    findings,
    max_rounds: int = REVISION_MAX_TOOL_ROUNDS,
    tool_state: dict | None = None,
):
    """Revise one draft from findings and return (text, mode)."""
    system = fill_placeholders(
        REVISION_TEMPLATE,
        {
            "report_target_words": f"{REPORT_TARGET_WORDS:,}",
            "report_hard_cap_words": f"{REPORT_HARD_CAP_WORDS:,}",
            "revision_word_budget": f"{REVISION_WORD_BUDGET:,}",
            **values,
        },
    ) + get_language_instruction()
    human = (
        "DRAFT\n"
        "=====\n"
        f"{draft.strip()}\n\n"
        "REVIEWER FINDINGS\n"
        "=================\n"
        f"{findings.strip()}\n\n"
        "Return the complete revised report and the REVIEW_RESPONSE block."
    )
    return _run_tool_loop(
        system,
        human,
        llm,
        tools,
        max_rounds,
        tool_state,
        wrap_up=REVISION_WRAP_UP,
    )


def strip_review_response(text: str) -> tuple[str, str]:
    """Remove the analyst's REVIEW_RESPONSE block from the report.

    The block belongs after Section 8, but a model can place it earlier. Keep
    the report text on both sides of the block instead of truncating at the
    marker, so later sections are not silently lost.
    """
    matches = list(re.finditer(r"(?im)^REVIEW_RESPONSE:\s*", text or ""))
    if not matches:
        return (text or "").strip(), ""
    marker = matches[-1]
    before = (text or "")[: marker.start()].rstrip()
    tail = (text or "")[marker.end() :].lstrip()
    response = tail
    remainder = ""
    try:
        _, end = json.JSONDecoder().raw_decode(tail)
        response = tail[:end].strip()
        remainder = tail[end:].strip()
    except ValueError:
        # Not a JSON block: keep the old behaviour, report before the marker.
        pass
    report = before
    if remainder:
        report = f"{report}\n\n{remainder}".strip()
    return report, response


def has_findings(text: str) -> bool:
    """Whether the reviewer asked for a revision."""
    if not str(text or "").strip():
        return False
    verdict = re.search(
        r"REVIEW_VERDICT:\s*(PASS|REVISE|BLOCK|INVALID)", text, re.IGNORECASE
    )
    return not (verdict and verdict.group(1).upper() in {"PASS", "INVALID"})


def is_invalid_review(text: str) -> bool:
    """A reviewer that never saw the draft is not a review."""
    lower = str(text or "").lower()
    if "review_verdict: invalid" in lower:
        return True
    return any(
        phrase in lower
        for phrase in (
            "no draft",
            "draft report was not supplied",
            "draft is missing",
            "draft is absent",
            "no report text",
        )
    )


def is_invalid_pre_read(text: str) -> bool:
    """A pre-read that returned a review verdict is not a dossier.

    The pre-read is told that no draft exists, so the review's no-draft
    phrases are expected there and are not a defect. Only an explicit invalid
    verdict or a failed pre-read is rejected.
    """
    lower = str(text or "").strip().lower()
    if not lower:
        return True
    return "review_verdict: invalid" in lower or "pre_read_failed" in lower


def is_usable_review(text: str) -> bool:
    """A review must carry a verdict and, for a revision, a finding.

    A model can answer a review with an unlabelled reasoning trace. That is not
    a review: without a verdict the writer has no instruction, and a revision
    request without a finding cannot be acted on.

    ``BLOCK`` is accepted as an alias for ``REVISE``. The reviewer is advisory,
    so a blocking finding is a prioritised revision, not a separate decision
    path; what changes is the severity the writer must resolve, not the control
    flow.
    """
    if not str(text or "").strip() or is_invalid_review(text):
        return False
    verdict = re.search(
        r"REVIEW_VERDICT:\s*(PASS|REVISE|BLOCK|INVALID)", text, re.IGNORECASE
    )
    if not verdict or verdict.group(1).upper() == "INVALID":
        return False
    if verdict.group(1).upper() == "PASS":
        return True
    return bool(
        re.search(r"(?m)^\|\s*(?:F?\d+|[A-Z]\d*)\s*\|", text)
        or re.search(r"(?m)^\|\s*ID\s*\|", text, re.IGNORECASE)
        # The alternate one-line shape: [BLOCKER | MAJOR | MINOR] | quote | ...
        or re.search(
            r"(?m)^\s*[-*]?\s*\[(?:BLOCKING|BLOCKER|MAJOR|MATERIAL|MINOR)\]\s*\|",
            text,
            re.IGNORECASE,
        )
    )


def rejects_blocking(response: str, findings: str) -> bool:
    """A blocking finding was rejected; the report is published as unresolved."""
    return bool(
        re.search(r'"disposition"\s*:\s*"REJECTED"', response or "", re.IGNORECASE)
        and re.search(r"\b(?:BLOCKING|BLOCKER)\b", findings or "", re.IGNORECASE)
    )


def requires_model_rerun(response: str) -> bool:
    """Whether the revision says a deleted figure needs a rebuilt model.

    The flag travels inside ``REVIEW_RESPONSE``, which is stripped from the
    report. A model can also print the flag without valid JSON, so a regex
    fallback covers a truncated block; the status is then the same.
    """
    text = str(response or "").strip()
    if not text:
        return False
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return bool(
            re.search(r'"model_rerun_required"\s*:\s*true', text, re.IGNORECASE)
        )
    return isinstance(data, dict) and data.get("model_rerun_required") is True


def _word_count_basis(report: str) -> str:
    """The prose the report's word cap actually governs.

    The data note, the Documents cited table and the machine-readable
    SEGMENT_EVIDENCE block are excluded by the analyst prompt, so the validator
    must exclude them too or a compliant report is rejected for their words.
    """
    text = re.split(r"(?im)^SEGMENT_EVIDENCE:\s*", report, maxsplit=1)[0]
    text = re.sub(
        r"(?is)^\s*(?:#\s+.*?\n+)?\s*(?:\*\*)?Data note(?:\*\*)?[:.].*?(?:\n\s*\n|$)",
        "",
        text,
        count=1,
    )
    text = re.sub(
        r"(?ims)^#{1,6}\s*Documents cited\b.*?(?=^#{1,6}\s|\Z)",
        "",
        text,
        count=1,
    )
    text = re.sub(
        r"(?ims)^\*\*Documents cited\*\*.*?(?=^#{1,6}\s|\Z)",
        "",
        text,
        count=1,
    )
    return text


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


_SECTION_HEADING = re.compile(r"(?m)^##\s+([1-8])\.\s+(.+?)\s*$")
_TRIM_BUDGETS = {
    "1": 300,
    "2": 400,
    "3": 450,
    "4": 850,
    "5": 550,
    "6": 350,
    "7": 650,
    "8": 450,
}


def _trim_table(block: str, budget: int, *, min_rows: int = 3) -> str:
    """Keep a table's header and the leading rows that fit ``budget`` words.

    Only the last-resort pass reaches a table; the first pass keeps every table
    whole. The header and ``min_rows`` rows are always kept, so a shortened
    table still reads as a table and the section keeps its shape.
    """
    lines = [line for line in block.strip().splitlines() if line.strip()]
    if len(lines) <= 2 + min_rows:
        return "\n".join(lines)
    header = lines[:2]
    rows = lines[2:]
    kept = list(header)
    used = _word_count("\n".join(header))
    for row in rows:
        size = _word_count(row)
        if len(kept) - 2 >= min_rows and used + size > budget:
            break
        kept.append(row)
        used += size
    return "\n".join(kept)


def _trim_body(body: str, budget: int, *, trim_tables: bool = False) -> str:
    """Keep complete blocks, trimming prose before tables and calculations.

    ``trim_tables`` is the last-resort pass: a table in a section without
    calculations may lose its trailing rows. The forecast/bridge and cash-flow
    sections are never passed with it, so their tables stay whole.
    """
    blocks = [block.strip() for block in re.split(r"\n\s*\n", body or "") if block.strip()]
    kept: list[str] = []
    used = 0
    for block in blocks:
        is_table = block.lstrip().startswith("|")
        words = _word_count(block)
        if is_table:
            if trim_tables:
                table = _trim_table(block, max(budget - used, 0))
                kept.append(table)
                used += _word_count(table)
            else:
                kept.append(block)
                used += words
            continue
        if block.lstrip().startswith(("#", "- ", "* ")):
            kept.append(block)
            used += words
            continue
        if used + words <= budget:
            kept.append(block)
            used += words
            continue
        sentences = re.split(r"(?<=[.!?])\s+", block)
        kept_sentences = []
        for sentence in sentences:
            size = _word_count(sentence)
            if kept_sentences and used + size > budget:
                break
            kept_sentences.append(sentence)
            used += size
        if kept_sentences:
            kept.append(" ".join(kept_sentences))
        break
    return "\n\n".join(kept).strip()


def trim_report(report: str, hard_cap: int = REPORT_HARD_CAP_WORDS) -> str:
    """Shorten an over-length eight-section report without dropping a section.

    Tables, bullets and the machine-readable SEGMENT_EVIDENCE block are kept in
    the first pass; prose is trimmed section by section, with the forecast,
    cash-flow and valuation sections given the largest budgets. If that pass is
    still over the cap, a second pass may shorten table rows in sections that
    carry no calculation; the forecast/bridge and cash-flow tables are never
    cut, because their rows are the evidence the report contract requires. If
    the result still exceeds the cap, return it unchanged and let the validator
    reject it.
    """
    text = str(report or "")
    segment = ""
    marker = re.search(r"(?im)^SEGMENT_EVIDENCE:\s*", text)
    if marker:
        segment = text[marker.start():].strip()
        text = text[: marker.start()].rstrip()
    matches = list(_SECTION_HEADING.finditer(text))
    if len(matches) < 8:
        return str(report or "")
    preamble = text[: matches[0].start()].strip()

    def assemble(trim_tables: bool) -> str:
        pieces: list[str] = []
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            number = match.group(1)
            title = match.group(2).strip()
            body = text[match.end():end].strip()
            budget = _TRIM_BUDGETS.get(number, 350)
            section_trim = trim_tables and number not in _CALCULATION_SECTIONS
            trimmed = _trim_body(body, budget, trim_tables=section_trim)
            pieces.append(f"## {number}. {title}\n\n{trimmed}".strip())
        result = "\n\n".join(part for part in [preamble, *pieces] if part).strip()
        if segment:
            result = f"{result}\n\n{segment}"
        return result

    result = assemble(trim_tables=False)
    if _word_count(result) <= hard_cap:
        return result
    result = assemble(trim_tables=True)
    if _word_count(result) > hard_cap:
        return str(report or "")
    return result


def validate_report(text: str) -> list[str]:
    """A lightweight deterministic guard on the revised report's shape."""
    report = str(text or "")
    problems = [
        f"missing section: ## {number}. {title}"
        for number, title in missing_sections(report)
    ]
    if "P/E" not in report or "P/FCF" not in report:
        problems.append("missing P/E or P/FCF in the report")
    if "## 14. Summary table" in report:
        problems.append("summary table reintroduced")
    prose = _word_count_basis(report)
    words = len(re.findall(r"\S+", prose))
    if words > REPORT_HARD_CAP_WORDS:
        problems.append(
            f"report is {words:,} words; hard cap is {REPORT_HARD_CAP_WORDS:,}"
        )
    return problems


def diagnostics(
    status: str,
    model: str,
    findings: str,
    response: str,
    mode: str = "",
    dossier: str = "",
) -> str:
    """The review record saved beside the report, never inside it."""
    lines = [f"**Status:** {status}"]
    if model:
        lines.append(f"**Reviewer:** {model}")
    if mode:
        lines.append(f"**Review mode:** {mode}")
    if dossier.strip():
        lines.extend(["", "### Pre-read dossier", "", dossier.strip()])
    if findings.strip():
        lines.extend(["", "### Reviewer findings", "", findings.strip()])
    if response.strip():
        lines.extend(["", "### Analyst response", "", response.strip()])
    return "\n".join(lines).strip()
