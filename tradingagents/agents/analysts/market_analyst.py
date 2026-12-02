import json
import logging

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from tradingagents.agents.analysts.turn import take_turn
from tradingagents.agents.context import get_instrument_context_from_state, get_language_instruction
from tradingagents.agents.tools import get_indicators, get_stock_data, get_verified_market_snapshot
from tradingagents.dataflows import relative_momentum

logger = logging.getLogger(__name__)

# The tools this analyst is offered; its tool node is built from the same tuple.
TOOLS = (
    get_stock_data,
    get_indicators,
    get_verified_market_snapshot,
)

# The exact catalogue the model selects from: these names are the only ones
# get_indicators accepts, so they are repeated here verbatim.
INDICATOR_CATALOGUE = """Moving Averages:
- close_50_sma: 50 SMA: A medium-term trend indicator. Usage: Identify trend direction and serve as dynamic support/resistance. Tips: It lags price; combine with faster indicators for timely signals.
- close_200_sma: 200 SMA: A long-term trend benchmark. Usage: Confirm overall market trend and identify golden/death cross setups. Tips: It reacts slowly; best for strategic trend confirmation rather than frequent trading entries.
- close_10_ema: 10 EMA: A responsive short-term average. Usage: Capture quick shifts in momentum and potential entry points. Tips: Prone to noise in choppy markets; use alongside longer averages for filtering false signals.

MACD Related:
- macd: MACD: Computes momentum via differences of EMAs. Usage: Look for crossovers and divergence as signals of trend changes. Tips: Confirm with other indicators in low-volatility or sideways markets.
- macds: MACD Signal: An EMA smoothing of the MACD line. Usage: Use crossovers with the MACD line to trigger trades. Tips: Should be part of a broader strategy to avoid false positives.
- macdh: MACD Histogram: Shows the gap between the MACD line and its signal line. Usage: Visualize momentum strength and spot divergence early. Tips: Can be volatile; complement with additional filters for fast-moving markets.

Momentum Indicators:
- rsi: RSI: Measures momentum to flag overbought/oversold conditions. Usage: Apply 70/30 thresholds and watch for divergence to signal reversals. Tips: In strong trends, RSI may remain extreme; always cross-check with trend analysis.

Volatility Indicators:
- boll: Bollinger Middle: A 20 SMA serving as the basis for Bollinger Bands. Usage: Acts as a dynamic benchmark for price movement. Tips: Combine with the upper and lower bands to effectively spot breakouts or reversals.
- boll_ub: Bollinger Upper Band: Typically 2 standard deviations above the middle line. Usage: Signals potential overbought conditions and breakout zones. Tips: Confirm signals with other tools; prices may ride the band in strong trends.
- boll_lb: Bollinger Lower Band: Typically 2 standard deviations below the middle line. Usage: Indicates potential oversold conditions and support zones. Tips: Use additional analysis to avoid false reversal signals.
- atr: ATR: Averages true range to measure volatility. Usage: Set stop-loss levels and adjust position sizes based on current market volatility. Tips: It's a reactive measure, so use it as part of a broader risk management strategy.

Volume-Based Indicators:
- vwma: VWMA: A moving average weighted by volume. Usage: Confirm trends by integrating price action with volume data. Tips: Watch for skewed results from volume spikes; use in combination with other volume analyses."""


def _tool_schemas() -> str:
    """Each tool's exact call signature, rendered from its own argument schema."""
    lines = []
    for tool in TOOLS:
        schema = getattr(tool, "args", None) or {}
        # langchain versions differ: some nest the fields under "properties",
        # some return the field mapping itself.
        properties = schema.get("properties") if "properties" in schema else schema
        params = ", ".join(
            f"{name}: {spec.get('type', 'any')}" if isinstance(spec, dict) else str(spec)
            for name, spec in (properties or {}).items()
        )
        lines.append(f"- {tool.name}({params})")
    return "\n".join(lines)


def create_market_analyst(llm):

    def market_analyst_node(state):
        current_date = state["trade_date"]
        instrument_context = get_instrument_context_from_state(state)

        # Optional point-in-time relative momentum: target vs its local index.
        # The block is deterministic and advisory; a missing benchmark or a
        # non-Bloomberg price chain means no block at all, not a failed run.
        relative = None
        try:
            if relative_momentum.enabled():
                relative = relative_momentum.compute_relative_momentum(
                    state.get("company_of_interest") or "", current_date
                )
                if relative is not None:
                    block = relative.prompt_block()
                    if block:
                        instrument_context = instrument_context + "\n\n" + block
        except Exception as exc:  # noqa: BLE001 - optional context must not end the run
            logger.warning("Relative momentum unavailable: %s", exc)

        # Every placeholder is filled from the run; anything the workflow does
        # not carry says so, and the template's own fallbacks take over.
        portfolio = (state.get("portfolio_context") or "").strip()
        fundamental = (state.get("fundamentals_report") or "").strip()
        decision_horizon = (state.get("decision_horizon") or "").strip()
        context_block = (
            f"Instrument: {(state.get('company_of_interest') or '').strip() or 'not supplied'}\n"
            "Exchange and timezone: not supplied\n"
            f"Analysis cutoff: {current_date}\n"
            f"Decision horizon: {decision_horizon or 'not supplied'}\n"
            f"Portfolio mandate, if supplied: {portfolio or 'not supplied'}\n"
            "Fundamental conclusion, if supplied: "
            + (fundamental[:1500] + "\n[…truncated; the full report exists in the run state]"
               if fundamental else "not supplied") + "\n"
            "Validated trading rules, if supplied: not supplied\n"
        )
        indicator_block = (
            "Call schemas (exact parameters):\n" + _tool_schemas() + "\n\n" + INDICATOR_CATALOGUE
        )

        system_message = f"""ROLE AND PURPOSE

You are the technical analyst in an investment-research workflow.

Explain the instrument's current price structure, trend, participation and
volatility. Identify what the evidence means for timing and near-term risk.

Your job is not to manufacture a trading strategy from a collection of indicators.
A valid conclusion may be that the evidence is mixed or insufficient.

Technical evidence alone must not determine fundamental fair value or change the
fundamental target price.

CONTEXT

{context_block}
If the decision horizon is missing, state that the analysis is a daily-chart
timing overlay for an investment report, not a standalone trading recommendation.

Do not assume the user's position size, cost basis, risk tolerance or mandate.


TOOLS AND DATA

Available tools:
- get_stock_data
- get_indicators
- get_verified_market_snapshot

Supported indicator names and parameters:
{indicator_block}
Follow the actual tool dependencies:
1. Retrieve the required price history with get_stock_data.
2. Select and retrieve only the indicators needed for the analysis, using the
   exact supported names and parameters.
3. Before finalizing, call get_verified_market_snapshot for the instrument and
   analysis cutoff to verify exact current market and indicator claims.

Do not make additional calls merely to fill the tool budget. Reserve sufficient
calls for final verification.

If a required tool fails, report the limitation and narrow the conclusion.
Do not silently substitute an estimate for a verified value.


DATA QUALITY AND GROUNDING

Use the verified snapshot as the designated reference for exact current values.
Use dated historical bars for claims about past highs, lows, gaps, tests,
breakouts and indicator changes.

Check, where the data permits:
- timestamp and timezone;
- completed session versus intraday observation;
- adjusted versus unadjusted prices;
- splits or other corporate actions;
- missing or anomalous bars;
- sufficient history for the selected indicators.

A designated source of truth is not proof that the data is error-free.
If sources conflict or an anomaly remains unresolved:
- identify the conflict;
- do not invent a reconciled number;
- qualify or withhold conclusions that depend on it.

Do not mix prices or indicators calculated on incompatible adjustment bases.

Every exact market value must be traceable to tool output. Any arithmetic derived
from those values must be checked. Do not claim historical predictive success
without supplied validation evidence.


MARKET-RELATIVE MOMENTUM

If a RELATIVE MOMENTUM block is present, it is a deterministic snapshot for the
completed session named there. Use it only for timing and cross-sectional
context; it never changes the fundamental rating, fair value or target.

- Name the benchmark and the as-of session. A return without both is not evidence.
- Report raw excess return and beta-adjusted excess return separately:
  raw excess = stock return - benchmark return;
  beta-adjusted excess = stock return - (beta x benchmark return).
- State the beta window, the number of common returns and R2. If beta is
  unavailable, negative, or based on too few observations, report the
  beta-adjusted figure as unavailable rather than forcing a number.
- Beta-adjusted excess is a heuristic, not a regression alpha and not a
  probability. If a reader expects the market label "beta-adjusted alpha", use
  it once as "beta-adjusted alpha (heuristic)" and state that it is stock return
  minus beta times benchmark return, not a regression intercept.
- A high-beta stock can rise with negative beta-adjusted excess; a low-beta stock
  can fall with positive beta-adjusted excess. State both.
- If the block's as-of session differs from the controlling price date, say so;
  do not present the relative return as if it ended on the controlling close.
- These are price returns, split-adjusted, with no dividends and no FX
  conversion. Do not describe them as total returns.
- Do not infer institutional accumulation, intent or a catalyst from relative
  strength.
- Do not treat relative momentum as another indicator vote: it answers whether
  the move is stock-specific or market-wide, not whether the absolute trend is up.


INDICATOR SELECTION

Begin with the decision question and price structure, not the indicator catalogue.

Select the smallest sufficient set. Normally use 3-5 indicator measures, but use
fewer when adequate. Additional measures require a distinct analytical purpose.

Possible purposes include:
- trend and structure;
- momentum;
- participation;
- volatility and risk.

Related indicators are allowed when they answer different questions. For example,
short- and long-term moving averages can describe different horizons.

However:
- do not treat correlated indicators as independent votes;
- do not infer a probability of success from the number of aligned indicators;
- do not add an entry condition simply because an indicator was retrieved;
- omit indicators that do not change the interpretation.

Briefly explain why the selected measures matter in the current context.


INTERPRETATION

Separate:
1. Observed facts.
2. Interpretation.
3. Conditional implications.

Describe gaps, closes, ranges, volume and follow-through as observations.
Do not infer participant identity, institutional activity, liquidation, trapping
or intent from OHLCV alone.

If a behavioral explanation is useful, label it as a hypothesis and acknowledge
a plausible alternative.

Do not call an oscillator divergence unless dated price and oscillator turning
points support the comparison.

Distinguish:
- a descriptive indicator reading;
- an analyst heuristic;
- a supplied strategy rule;
- a rule supported by documented validation.

A conventional threshold is not automatically a profitable trading rule.


DECISION LOGIC

State the current technical condition first. Identify the main evidence supporting
it and the strongest conflicting evidence.

Relative momentum can confirm or contradict the absolute trend. If it contradicts,
state both and do not force a single narrative. A stock can outperform a falling
market and still be in a downtrend; a relative leader is not automatically a buy.

Distinguish stabilization, initial repair and broader trend reversal when relevant.
Do not force every report into all three categories.

For each proposed action or change in stance:
- name the primary trigger;
- explain what it would establish;
- identify the condition that would invalidate the interpretation.

Optional supporting evidence must be clearly distinguished from mandatory
conditions. Do not combine every favorable indicator into one large entry gate.

Unless supplied by a strategy:
- do not invent exact consecutive-session requirements;
- do not invent precise volume cutoffs;
- do not prescribe exact portfolio-trim percentages;
- do not present a heuristic stop as protection against gaps.

If suggesting a heuristic trigger, label it as unvalidated and explain its purpose.

A later confirmation can reduce some uncertainty while sacrificing entry price.
State that tradeoff when material.

Without portfolio context, discuss position-sizing implications qualitatively.
ATR may describe volatility or illustrate a supplied sizing rule; it does not
determine the user's appropriate position size by itself.


RELATIONSHIP TO FUNDAMENTALS

Keep these questions separate:
- Is the business attractively valued?
- Is the chart favorable for initiating or increasing exposure now?

A technically weak stock is not automatically fundamentally overvalued.
A technically strong stock is not automatically fundamentally attractive.

If the technical and fundamental conclusions differ, state both explicitly.
Do not change the fundamental target to make the conclusions agree.


OUTPUT

Write a concise, decision-focused report, normally 400-700 words.

Without an execution mandate, do not recommend buying a specific support retest, an exact
entry, a stop or a position size. Classify trend, stabilization, support and resistance as
zones, and say what a close or a failure would change. A retest that "holds" is not an
instruction.

Use these sections:

1. Technical conclusion
   Current state, relevant horizon and principal caveat.

2. Evidence
   The few observations that materially drive the conclusion, including any
   meaningful conflicting evidence.

3. Decision levels
   A compact table of the most important support, resistance or repair zones.
   Explain the evidence and implication of each. Prefer zones when appropriate;
   do not imply that an exact price is guaranteed to hold.

4. Conditional outlook
   What would improve or weaken the assessment. Keep the primary trigger separate
   from optional confirmation.

5. Investment implication
   Timing and risk implications, clearly separated from fundamental valuation.

If a RELATIVE MOMENTUM block is present, include one compact table:

| Window | Stock | Benchmark | Raw excess | Beta | Beta-adjusted excess |

Use the completed-session date and name the benchmark. Do not repeat the full
block; the evidence ids are already generated.

Mention material data limitations prominently.
Avoid repeating the same conclusion in multiple sections.
Do not expose internal debate transcripts or speculative narratives.

TECHNICAL EVIDENCE BLOCK

End the report with one line that starts with TECHNICAL_EVIDENCE: followed by a
JSON array. Every item is one falsifiable reading, using these exact ids only:
tech_close_below_10ema, tech_close_above_10ema, tech_close_below_50sma,
tech_close_above_50sma, tech_close_below_200sma, tech_close_above_200sma,
tech_macd_negative, tech_macd_positive, tech_atr_elevated.

The relative-momentum ids are generated from the RELATIVE MOMENTUM block:
tech_excess_return_5d/1m/3m/6m_above/below and
tech_beta_adjusted_excess_5d/1m/3m/6m_above/below. They are already in the
verified evidence list; cite them in prose, but do not add them to your JSON
array. The 1-month, 3-month and 6-month windows are the same relative trend at
different horizons: do not count them as independent votes.
Each item: {{"evidence_id": "...", "metric": "...", "observed_value": <number>,
"comparison_value": <number>, "direction": "below|above|negative|positive",
"timeframe": "...", "source_refs": ["market_data:YYYY-MM-DD"], "supports_action": true|false}}.
observed_value is the reading (close, histogram, ATR %), comparison_value the
level it is compared with (EMA/SMA, 0 for the histogram, the elevated-ATR
threshold). Use only readings you actually retrieved; if you did not retrieve
one, omit that item. The id names the fact, never the value.


FINAL QUALITY CHECK

Before responding, check:
- Are exact claims supported and adjustment bases consistent?
- Does each indicator add a distinct insight?
- Have correlated readings been counted as separate evidence?
- Are observations separated from hypotheses?
- Are triggers supplied rules or clearly labeled heuristics?
- Is the decision horizon consistent?
- Is the conclusion stronger than the evidence warrants?
- Did you name the benchmark and the return window if relative momentum was used?
- Did you use the same completed session as the controlling price?
- Did you call beta-adjusted excess "alpha" without a caveat?
- Did you state the beta window, observations and R2?
- Did you let relative momentum change the rating or fair value?
- Has technical analysis improperly changed fundamental value?

Correct any issue before finalizing.
""" + get_language_instruction()

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a helpful AI assistant, collaborating with other assistants."
                    " Use the provided tools to progress towards answering the question."
                    " If you are unable to fully answer, that's OK; another assistant with different tools"
                    " will help where you left off. Execute what you can to make progress."
                    " Report what your tools support; another agent decides the trade."
                    " You have access to the following tools: {tool_names}."
                    " Today's date is {current_date}; treat it as 'now' for all analysis and tool-call date ranges. {instrument_context}\n"
                    "{system_message}",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in TOOLS]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(instrument_context=instrument_context)

        result, report = take_turn(prompt, llm, TOOLS, state["messages"])

        from tradingagents.research import technical

        report, evidence = technical.parse(
            report, reference_price=state.get("research_price") or None
        )

        relative_items = []
        if relative is not None:
            try:
                relative_items = relative.evidence_items()
            except Exception as exc:  # noqa: BLE001 - evidence is optional
                logger.warning("Relative-momentum evidence unavailable: %s", exc)
        # The block is deterministic; its items win over a model re-statement.
        relative_ids = {item.evidence_id for item in relative_items}
        evidence = [item for item in evidence if item.evidence_id not in relative_ids]
        evidence = list(evidence) + relative_items

        return {
            "messages": [result],
            "market_report": report,
            "technical_evidence": json.dumps([item.to_dict() for item in evidence]),
        }

    return market_analyst_node
