import json
import os

_TRADINGAGENTS_HOME = os.path.join(os.path.expanduser("~"), ".tradingagents")

# Single source of truth for env-var → config-key overrides. To expose
# a new config key for environment-based override, add a row here — no
# entry-point script changes required. Coercion is driven by the type
# of the existing default, so users can keep writing plain strings in
# their .env file.
_ENV_OVERRIDES = {
    "TRADINGAGENTS_LLM_PROVIDER":         "llm_provider",
    "TRADINGAGENTS_DEEP_THINK_LLM":       "deep_think_llm",
    "TRADINGAGENTS_QUICK_THINK_LLM":      "quick_think_llm",
    "TRADINGAGENTS_DEEP_THINK_PROVIDER":       "deep_think_provider",
    "TRADINGAGENTS_QUICK_THINK_PROVIDER":      "quick_think_provider",
    "TRADINGAGENTS_DEEP_THINK_BACKEND_URL":    "deep_think_backend_url",
    "TRADINGAGENTS_QUICK_THINK_BACKEND_URL":   "quick_think_backend_url",
    "TRADINGAGENTS_LLM_BACKEND_URL":      "backend_url",
    "TRADINGAGENTS_OUTPUT_LANGUAGE":      "output_language",
    "TRADINGAGENTS_FUNDAMENTAL_RATING_VOCABULARY": "fundamental_rating_vocabulary",
    "TRADINGAGENTS_DECISION_HORIZON":     "decision_horizon",
    "TRADINGAGENTS_SEGMENT_PROFIT_SHARE_THRESHOLD": "segment_profit_share_threshold",
    "TRADINGAGENTS_SENSITIVITY_CONTROLLING_SHARE_THRESHOLD": "sensitivity_controlling_share_threshold",
    "TRADINGAGENTS_BUY_MIN_BAND_FLOOR_PCT": "buy_min_band_floor_pct",
    "TRADINGAGENTS_RUN_PURPOSE":          "run_purpose",
    "TRADINGAGENTS_MAX_DEBATE_ROUNDS":    "max_debate_rounds",
    "TRADINGAGENTS_MAX_RISK_ROUNDS":      "max_risk_discuss_rounds",
    "TRADINGAGENTS_MAX_TOOL_ROUNDS":      "max_tool_rounds",
    "TRADINGAGENTS_CHECKPOINT_ENABLED":   "checkpoint_enabled",
    "TRADINGAGENTS_BENCHMARK_TICKER":     "benchmark_ticker",
    "TRADINGAGENTS_TEMPERATURE":          "temperature",
    "TRADINGAGENTS_LLM_MAX_RETRIES":      "llm_max_retries",
    "TRADINGAGENTS_MAX_TOKENS":           "max_tokens",
    # Universal validation controls. The packaged config files are the source of
    # truth; these env vars are genuine runtime overrides only.
    "TRADINGAGENTS_BASE_CASE_RULE":       "base_case_rule",
    "TRADINGAGENTS_MIN_CONSENSUS_CONTRIBUTORS": "consensus_min_contributors",
    "TRADINGAGENTS_PRICE_SECOND_SOURCE_REQUIRED": "price_second_source_required",
    # Optional point-in-time relative momentum: target vs its local benchmark.
    # On by default, but only runs when Bloomberg is first in the price chain;
    # a missing benchmark or non-Bloomberg chain produces no block, not a failure.
    "TRADINGAGENTS_RELATIVE_MOMENTUM_ENABLED": "relative_momentum_enabled",
    "TRADINGAGENTS_RELATIVE_MOMENTUM_BENCHMARK": "relative_momentum_benchmark",
    "TRADINGAGENTS_RELATIVE_MOMENTUM_BETA_WINDOW": "relative_momentum_beta_window",
    "TRADINGAGENTS_RELATIVE_MOMENTUM_CROSS_CHECK": "relative_momentum_cross_check",
    # Reuse the Fundamentals Analyst's report when the corpus, analysis date,
    # model package and prompt-relevant config are unchanged. On by default;
    # set false to force a fresh analyst call.
    "TRADINGAGENTS_FUNDAMENTALS_CACHE": "fundamentals_cache_enabled",
    # Optional second Fundamentals LLM: it reads the same corpus and the draft,
    # fact-checks it, and returns findings for one revision pass. Off by default;
    # the interactive CLI offers it and remembers the answer.
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW": "fundamentals_review_enabled",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_PROVIDER": "fundamentals_review_provider",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_LLM": "fundamentals_review_llm",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_BACKEND_URL": "fundamentals_review_backend_url",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_TEMPERATURE": "fundamentals_review_temperature",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_MAX_TOOL_ROUNDS": "fundamentals_review_max_tool_rounds",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_ATTEMPTS": "fundamentals_review_attempts",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_MAX_TOKENS": "fundamentals_review_max_tokens",
    "TRADINGAGENTS_FUNDAMENTALS_REVIEW_REASONING_EFFORT": "fundamentals_review_reasoning_effort",
    # Provider-specific reasoning/thinking knobs (None = each provider's own
    # default). Settable here for non-interactive runs; the CLI also offers an
    # interactive choice, which is skipped when the matching var is set.
    "TRADINGAGENTS_GOOGLE_THINKING_LEVEL":   "google_thinking_level",
    "TRADINGAGENTS_OPENAI_REASONING_EFFORT": "openai_reasoning_effort",
    "TRADINGAGENTS_REASONING_EFFORT":        "reasoning_effort",
    "TRADINGAGENTS_QUICK_REASONING_EFFORT":  "quick_reasoning_effort",
    "TRADINGAGENTS_DEEP_REASONING_EFFORT":   "deep_reasoning_effort",
    "TRADINGAGENTS_ANTHROPIC_EFFORT":        "anthropic_effort",
}


_BOOL_TRUE = ("true", "1", "yes", "on")
_BOOL_FALSE = ("false", "0", "no", "off")


def _coerce(value: str, reference):
    """Coerce env-var string to the type of the existing default value.

    Invalid values raise ``ValueError`` rather than silently falling back to a
    default — a misspelled boolean (e.g. ``treu``) or non-numeric int should fail
    loudly at startup, not quietly misconfigure an unattended run.
    """
    if isinstance(reference, bool):
        normalized = value.strip().lower()
        if normalized in _BOOL_TRUE:
            return True
        if normalized in _BOOL_FALSE:
            return False
        raise ValueError(
            f"expected a boolean ({'/'.join(_BOOL_TRUE + _BOOL_FALSE)}), got {value!r}"
        )
    if isinstance(reference, int) and not isinstance(reference, bool):
        return int(value)
    if isinstance(reference, float):
        return float(value)
    return value


# Counts whose default is unset, so there is no type to infer from. They are
# still integers: the provider clients validate them again.
_INT_ENV_KEYS = frozenset({"max_tokens", "fundamentals_review_max_tokens"})


def _apply_env_overrides(config: dict) -> dict:
    """Apply TRADINGAGENTS_* env vars to the config dict in-place."""
    for env_var, key in _ENV_OVERRIDES.items():
        raw = os.environ.get(env_var)
        if raw is None or raw == "":
            continue
        reference = 0 if key in _INT_ENV_KEYS else config.get(key)
        try:
            config[key] = _coerce(raw, reference)
        except ValueError as exc:
            raise ValueError(f"Invalid value for {env_var}: {exc}") from exc
    return config


def _json_mapping(env_var: str) -> dict[str, str] | None:
    """A vendor-chain override from a JSON object, e.g. {"news_data": "yfinance"}."""
    raw = os.environ.get(env_var, "").strip()
    if not raw:
        return None
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid value for {env_var}: not valid JSON ({exc})") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Invalid value for {env_var}: expected a JSON object, got {type(value).__name__}")
    return {str(key): str(chain) for key, chain in value.items()}


def _apply_vendor_env(config: dict) -> dict:
    """Merge TRADINGAGENTS_DATA_VENDORS / _TOOL_VENDORS into the vendor maps.

    Per-category selection is what lets a deployment drop a vendor for prices or
    fundamentals while keeping it for news, without editing code.
    """
    for env_var, key in (
        ("TRADINGAGENTS_DATA_VENDORS", "data_vendors"),
        ("TRADINGAGENTS_TOOL_VENDORS", "tool_vendors"),
    ):
        override = _json_mapping(env_var)
        if override is None:
            continue
        merged = dict(config.get(key) or {})
        merged.update(override)
        config[key] = merged
    return config


def build_default_config() -> dict:
    """The built-in defaults with the TRADINGAGENTS_* environment folded in.

    Read when the package is imported, as DEFAULT_CONFIG; call it again to see
    the environment as it is now.
    """
    from tradingagents import config as _config

    controls = _config.controls()
    return _apply_vendor_env(_apply_env_overrides({
        "results_dir": os.getenv("TRADINGAGENTS_RESULTS_DIR") or os.path.join(_TRADINGAGENTS_HOME, "logs"),
        "data_cache_dir": os.getenv("TRADINGAGENTS_CACHE_DIR") or os.path.join(_TRADINGAGENTS_HOME, "cache"),
        "memory_log_path": os.getenv("TRADINGAGENTS_MEMORY_LOG_PATH") or os.path.join(_TRADINGAGENTS_HOME, "memory", "trading_memory.md"),
        # Optional cap on the number of resolved memory log entries. When set,
        # the oldest resolved entries are pruned once this limit is exceeded.
        # Pending entries are never pruned. None disables rotation entirely.
        "memory_log_max_entries": None,
        # LLM settings
        "llm_provider": "openai",
        "deep_think_llm": "gpt-6-sol",
        "quick_think_llm": "gpt-6-luna",
        # When None, each provider's client falls back to its own default endpoint
        # (api.openai.com for OpenAI, generativelanguage.googleapis.com for Gemini, ...).
        # The CLI overrides this per provider when the user picks one. Keeping a
        # provider-specific URL here would leak (e.g. OpenAI's /v1 was previously
        # being forwarded to Gemini, producing malformed request URLs).
        "backend_url": None,
        # A tier may name its own provider and endpoint (#1440): the quick tier serves
        # the analysts, researchers, debaters and trader, the deep tier the managers.
        # None means the tier uses llm_provider and backend_url.
        "quick_think_provider": None,
        "deep_think_provider": None,
        "quick_think_backend_url": None,
        "deep_think_backend_url": None,
        # Provider-specific thinking configuration
        "google_thinking_level": None,      # "high", "minimal", etc.
        "openai_reasoning_effort": None,    # "medium", "high", "low"
        "anthropic_effort": None,           # "high", "medium", "low"
        # Provider-neutral reasoning effort, forwarded to OpenRouter (and used
        # by OpenAI when its own key is unset). "medium" leaves roughly half of
        # the output budget for the answer; a model that rejects it keeps its
        # own default. Set TRADINGAGENTS_REASONING_EFFORT to change it.
        "reasoning_effort": "medium",
        # Per-tier overrides. The writer produces a long report, so it needs the
        # larger share of the budget for text; the RM/PM write short answers.
        "quick_reasoning_effort": None,
        "deep_reasoning_effort": None,
        # Sampling temperature, forwarded to every provider when set. None leaves
        # each provider at its own default. Lower values reduce run-to-run
        # variation on models that honor it; reasoning models largely ignore it
        # and no setting makes LLM output bit-identical across runs (see README).
        "temperature": None,
        # SDK retry budget forwarded to every provider chat client. None leaves each
        # provider/SDK at its own default (usually 2). Raise it to ride out bursty
        # 429 throttling on rate-limited deployments instead of aborting a run (#1091).
        "llm_max_retries": None,
        # Cap on output tokens forwarded to every provider chat client. None leaves
        # each provider at its own default. Set it to bound a model that emits
        # unbounded reasoning/output and hangs or trips a gateway idle timeout
        # (e.g. some deepseek-v4-flash deployments, #1204).
        "max_tokens": None,
        # Checkpoint/resume: when True, LangGraph saves state after each node
        # so a crashed run can resume from the last successful step.
        "checkpoint_enabled": False,
        # Output language for analyst reports and final decision
        # Internal agent debate stays in English for reasoning quality
        "output_language": "English",
        # The horizon the technical analysis is framed against. Asked as an
        # optional CLI question (Enter keeps this default); automation sets
        # TRADINGAGENTS_DECISION_HORIZON instead. Empty keeps the market
        # analyst's own fallback: a daily-chart timing overlay.
        "decision_horizon": "3-6 months",
        "fundamental_rating_vocabulary": "Positive, Neutral, Negative",
        # Optional margin-of-safety policy for a long call. ``None`` keeps the
        # current qualification ("band floor at or below price"); a number is a
        # percentage: 0.0 requires the floor to be at or above the price, -5.0
        # permits a floor up to 5% below it. Applied to every ticker.
        "buy_min_band_floor_pct": None,
        # A segment carrying this share of disclosed segment profit must have its
        # own forecast revenue, profit and margin for every annual forecast year.
        # General system rule, not a company threshold.
        "segment_profit_share_threshold": 0.60,
        # A sensitivity row is controlling evidence when its unshocked bridge
        # line carries at least this share of its target-period bridge. The
        # rule is fixed before any shock, so a propagation bug cannot hide a
        # load-bearing driver by zeroing its fair-value impact.
        "sensitivity_controlling_share_threshold": 0.25,
        # A directional call without a verified valuation needs severe operating
        # deterioration or a cash-flow/balance-sheet/event basis. The thresholds
        # are sector-aware because a 20% OP swing is ordinary for a commodity
        # producer and extreme for a utility.
        "severity_thresholds": {
            "default": {"operating_decline_pct": 20.0, "margin_compression_bp": 300.0},
            "bank": {"operating_decline_pct": 15.0, "margin_compression_bp": 100.0},
            "insurer": {"operating_decline_pct": 15.0, "margin_compression_bp": 150.0},
            "reit": {"operating_decline_pct": 10.0, "margin_compression_bp": 150.0},
            "software": {"operating_decline_pct": 25.0, "margin_compression_bp": 500.0},
            "commodity": {"operating_decline_pct": 35.0, "margin_compression_bp": 600.0},
        },
        # What the run is for. ``production`` may record its decision in the
        # memory log; ``comparison`` and ``replay`` are diagnostic: they are
        # labelled in the report and never teach later runs (a reused spec whose
        # dependencies cannot be verified must not become training feedback).
        "run_purpose": "production",
        # Universal validation controls, seeded from the packaged config files so
        # a clean install and a source checkout start from identical defaults.
        "consensus_min_contributors": controls["consensus"]["min_contributors"],
        "consensus_providers": controls["consensus"]["providers"],
        "base_case_rule": controls["conflicts"]["base_case_rule"],
        "conflict_tolerance": controls["conflicts"]["tolerance"],
        "price_second_source_required": controls["price"]["second_source_required"],
        # Debate and discussion settings
        "max_debate_rounds": 1,
        "max_risk_discuss_rounds": 1,
        "max_recur_limit": 100,
        # Rounds of tool calls an analyst may make before it is asked for its report.
        "max_tool_rounds": 20,
        # News / data fetching parameters
        # Increase for longer lookback strategies or to broaden macro coverage;
        # decrease to reduce token usage in agent prompts.
        "news_article_limit": 20,             # max articles per ticker (ticker-news)
        "global_news_article_limit": 10,      # max articles for global/macro news
        "global_news_lookback_days": 7,       # macro news lookback window
        # Search queries used by get_global_news for macro headlines. Extend or
        # replace to broaden geographic / sector coverage.
        "global_news_queries": [
            "Federal Reserve interest rates inflation",
            "S&P 500 earnings GDP economic outlook",
            "geopolitical risk trade war sanctions",
            "ECB Bank of England BOJ central bank policy",
            "oil commodities supply chain energy",
        ],
        # Data vendor configuration
        # Category-level configuration (default for all tools in category).
        # The configured value is the exact vendor chain — requests are NOT silently
        # routed to vendors you didn't choose. For ordered fallback, list several,
        # e.g. "bloomberg,yfinance". "default" uses all available vendors. Bloomberg
        # is the primary source everywhere it serves the method; Yahoo only ever
        # appears as the last fallback, never first. A vendor the method does not
        # implement raises the typed not-configured error and the chain continues.
        "data_vendors": {
            "core_stock_apis": "bloomberg,yfinance",       # Options: bloomberg, alpha_vantage, yfinance
            "technical_indicators": "bloomberg,yfinance",  # Options: bloomberg, alpha_vantage, yfinance
            # Bloomberg first (income statement, company overview); SEC EDGAR as
            # filed for the US-only lines Bloomberg does not serve yet; Yahoo last.
        "fundamental_data": "bloomberg,sec_edgar,yfinance",  # Options: bloomberg, sec_edgar, alpha_vantage, yfinance
            "news_data": "yfinance",             # Options: alpha_vantage, yfinance
            "macro_data": "fred",                # Options: fred (needs FRED_API_KEY)
            "prediction_markets": "polymarket",  # Options: polymarket (keyless)
        },
        # Tool-level configuration (takes precedence over category-level)
        "tool_vendors": {
            # Example: "get_stock_data": "alpha_vantage",  # Override category default
        },
        # Benchmark for alpha calculation in the reflection layer.
        # ``benchmark_ticker`` (when set) overrides the suffix map for all
        # tickers; leave it None to use ``benchmark_map`` for auto-detection
        # based on the ticker's exchange suffix. SPY remains the US default
        # so the reflection label keeps reading "Alpha vs SPY" for US tickers
        # while non-US tickers get their regional index automatically.
        # Trading days from the first close after the analysis date over which a
        # decision's outcome is measured, for reflection and for the backtest figures.
        "holding_period_days": 5,
        "benchmark_ticker": None,
        "benchmark_map": {
            ".NS":  "^NSEI",       # NSE India (Nifty 50)
            ".BO":  "^BSESN",      # BSE India (Sensex)
            ".T":   "^N225",       # Tokyo (Nikkei 225)
            ".TW":  "^TWII",       # Taiwan (TAIEX)
            ".TWO": "^TWII",       # Taipei OTC (TPEx has no Yahoo index; TAIEX)
            ".KS":  "^KS11",       # Korea (KOSPI)
            ".KQ":  "^KQ11",       # Korea (KOSDAQ)
            ".HK":  "^HSI",        # Hong Kong (Hang Seng)
            ".SI":  "^STI",        # Singapore (Straits Times)
            ".L":   "^FTSE",       # London (FTSE 100)
            ".DE":  "^GDAXI",      # Germany (DAX)
            ".PA":  "^FCHI",       # Paris (CAC 40)
            ".AS":  "^AEX",        # Amsterdam (AEX)
            ".SW":  "^SSMI",       # Switzerland (SMI)
            ".MI":  "FTSEMIB.MI",  # Milan (FTSE MIB)
            ".TO":  "^GSPTSE",     # Toronto (TSX Composite)
            ".AX":  "^AXJO",       # Australia (ASX 200)
            ".SS":  "000001.SS",   # Shanghai (SSE Composite)
            ".SZ":  "399001.SZ",   # Shenzhen (SZSE Component)
            ".SA":  "^BVSP",       # B3 Brazil (Ibovespa)
            "":     "SPY",         # default for US-listed tickers (no suffix)
        },
        # Point-in-time relative momentum: the target against its local
        # Bloomberg index. This is separate from benchmark_map above, which is
        # Yahoo notation for the reflection layer (^TWII is not a Bloomberg
        # security). A suffix absent here returns "not applicable"; set
        # relative_momentum_benchmark to override, or add the market below.
        "relative_momentum_enabled": True,
        "relative_momentum_benchmark": None,
        "relative_momentum_benchmark_map": {
            "":      "SPX Index",        # US listing
            ".TW":   "TWSE Index",       # Taiwan
            ".TWO":  "TWSE Index",       # Taipei OTC; broad Taiwan benchmark
            ".T":    "TPX Index",        # Japan, TOPIX
            ".HK":   "HSI Index",        # Hong Kong
            ".L":    "UKX Index",        # London
            ".DE":   "DAX Index",        # Germany
            ".PA":   "CAC Index",        # France
            ".AS":   "AEX Index",        # Netherlands
            ".MI":   "FTSEMIB Index",    # Italy
            ".MC":   "IBEX Index",       # Spain
            ".SW":   "SMI Index",        # Switzerland
            ".TO":   "SPTSX Index",      # Canada
            ".V":    "SPTSX Index",      # TSX Venture; broad Canada benchmark
            ".AX":   "AS51 Index",       # Australia
            ".KS":   "KOSPI Index",      # Korea
            ".KQ":   "KOSDAQ Index",     # Korea, KOSDAQ
            ".SI":   "STI Index",        # Singapore
            ".NZ":   "NZSE50FG Index",   # New Zealand
            ".JK":   "JCI Index",        # Indonesia
            ".BK":   "SET Index",        # Thailand
            ".PS":   "PCOMP Index",      # Philippines
            ".MX":   "MEXBOL Index",     # Mexico
            ".SA":   "IBOV Index",       # Brazil
            ".NS":   "NIFTY Index",      # India, NSE
            ".BO":   "SENSEX Index",     # India, BSE
            ".SS":   "SHCOMP Index",     # Shanghai
            ".SZ":   "SZCOMP Index",     # Shenzhen
            ".ST":   "OMX Index",        # Sweden
            ".CO":   "OMXC25 Index",     # Denmark
            ".HE":   "OMXH25 Index",     # Finland
            ".VI":   "ATX Index",        # Austria
            ".BR":   "BEL20 Index",      # Belgium
            ".LS":   "PSI20 Index",      # Portugal
            ".IR":   "ISEQ Index",       # Ireland
            ".IS":   "XU100 Index",      # Turkey
        },
        # Bloomberg's default beta window is not documented; the cross-check
        # pins it to ~one year and the bar-derived beta remains controlling.
        "relative_momentum_beta_window": 252,
        "relative_momentum_cross_check": True,
        # Reuse the Fundamentals Analyst report (and its segment evidence) when
        # the evidence corpus, analysis date, model package and prompt-relevant
        # configuration are byte-for-byte unchanged. The cache lives under
        # data_cache_dir/fundamentals and is cleared by `--clean`.
        "fundamentals_cache_enabled": True,
        # Optional second Fundamentals LLM. It uses the deep tier unless the
        # caller names a provider/model. It is advisory: one review, one revision,
        # no second review pass, and no new publication gate.
        "fundamentals_review_enabled": False,
        "fundamentals_review_provider": None,
        "fundamentals_review_llm": None,
        "fundamentals_review_backend_url": None,
        "fundamentals_review_temperature": 0.0,
        "fundamentals_review_max_tool_rounds": 6,
        "fundamentals_review_attempts": 3,
        # No ceiling of its own: the reviewer uses the provider's maximum, like
        # every other agent. Set TRADINGAGENTS_FUNDAMENTALS_REVIEW_MAX_TOKENS to
        # bound it deliberately.
        "fundamentals_review_max_tokens": None,
    # The reviewer reasons at the same level as every other agent.
    "fundamentals_review_reasoning_effort": "medium",

    }))


DEFAULT_CONFIG = build_default_config()
