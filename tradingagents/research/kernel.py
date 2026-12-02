"""Turn a model spec into numbers, and refuse to do so when they do not tie.

The kernel is deliberately boring: it adds, divides, and compares. Every
forecast figure is either stated in the spec or produced by a named bridge, and
every arithmetic identity the report relies on is checked before anything is
rendered. A failing check means the package is not produced at all.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import contracts
from .schemas import Financials, ModelError, ModelSpec

TOL = 0.15          # model-unit tolerance, i.e. ¥0.15bn on rounded disclosures
EPS_TOL = 0.15      # one decimal place on per-share figures
MARGIN_TOL = 0.15   # percentage points


@dataclass
class Check:
    name: str
    expected: float
    actual: float
    passed: bool
    unit: str = ""

    def describe(self) -> str:
        status = "ok" if self.passed else "FAIL"
        return f"[{status}] {self.name}: expected {self.expected:.4g}{self.unit}, got {self.actual:.4g}{self.unit}"


@dataclass
class PeriodRow:
    label: str
    basis: str
    revenue: float | None
    operating_profit: float | None
    ordinary_profit: float | None
    net_profit: float | None
    operating_margin: float | None
    eps: dict[str, float] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)
    # The reported diluted EPS for an actual period, when the filing or vendor
    # states it. It is the reader-facing actual even when the model's own share
    # basis computes a slightly different number.
    reported_eps: float | None = None


@dataclass
class ModelResult:
    spec: ModelSpec
    rows: list[PeriodRow]
    checks: list[Check]
    market_cap: float | None = None
    pe: dict[str, dict[str, float]] = field(default_factory=dict)
    quarterly_comparison: list[str] = field(default_factory=list)
    # Record-only: where the model, guidance and consensus state different
    # numbers for the same metric-period. See research/conflicts.py.
    conflicts: list = field(default_factory=list)

    def row(self, label: str) -> PeriodRow:
        for row in self.rows:
            if row.label == label:
                return row
        raise ModelError(f"No computed row for period {label!r}")

    @property
    def warnings(self) -> list[str]:
        return list(self.spec.warnings)


def _unit_scale(unit: str) -> tuple[float, float]:
    """``(per_share_factor, market_cap_factor)`` for a unit such as ``JPY_bn``.

    EPS = net_profit * per_share_factor / shares_m; market cap uses the same
    factor against the share price. Getting this wrong is a factor-of-1000 error
    in the two numbers a reader checks first, so it is derived once, explicitly.
    """
    text = str(unit or "").strip().upper().replace(" ", "_")
    suffix = text.rsplit("_", 1)[-1].lower() if "_" in text else ""
    if suffix in {"bn", "b", "billion"}:
        return 1000.0, 1.0 / 1000.0
    if suffix in {"m", "mm", "mn", "million"}:
        return 1.0, 1.0
    if suffix in {"k", "th", "thousand"}:
        return 0.001, 1000.0
    if not suffix:
        # A bare currency is an amount in units, not millions: EPS divides by
        # the share count, and market cap multiplies it back.
        return 1e-6, 1e6
    raise ModelError(
        f"Unsupported model unit {unit!r}; use e.g. JPY_bn, TWD_m, KRW_k or USD"
    )


def eps(net_profit: float, shares_m: float, unit: str) -> float:
    per_share, _ = _unit_scale(unit)
    return net_profit * per_share / shares_m


def shares_implied(net_profit: float, eps_value: float, unit: str) -> float:
    """The share count a quoted EPS implies: the inverse of :func:`eps`.

    Used to tell a forecast difference from a denominator difference when a
    consensus EPS is compared with the model's own.
    """
    if not eps_value:
        raise ModelError("An EPS of zero implies no share count.")
    per_share, _ = _unit_scale(unit)
    return net_profit * per_share / eps_value


def market_cap(price: float, shares_m: float, unit: str) -> float:
    _, cap_factor = _unit_scale(unit)
    return price * shares_m * cap_factor


def per_share(value: float, shares_m: float, unit: str) -> float:
    """A model-unit value expressed per share (the inverse of :func:`market_cap`)."""
    per_share_factor, _ = _unit_scale(unit)
    return value * per_share_factor / shares_m


def reconciles_per_share(
    per_share_value: float | None,
    shares_m: float | None,
    total: float | None,
    unit: str,
    tolerance: float = 0.01,
) -> bool:
    """Whether a per-share figure multiplies back to the total it came from.

    Unit-aware through :func:`market_cap`; 1% allows for display rounding.
    """
    if per_share_value is None or not shares_m or total is None:
        return False
    restored = market_cap(per_share_value, shares_m, unit)
    return abs(restored - total) <= max(1e-6, abs(total) * tolerance)


def _margin(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator * 100.0


def _warn(spec: ModelSpec, message: str) -> None:
    """Append a computed warning once.

    The spec is validated again on every load, and the build already wrote its
    warnings into the file — without this, each run() re-appends the same
    capex/unit warning and the published package shows it twice.
    """
    if message not in spec.warnings:
        spec.warnings.append(message)


def run(spec: ModelSpec, *, strict: bool = True) -> ModelResult:
    """Build every period row and validate the model's arithmetic.

    ``strict=False`` is for a historical replay: it keeps the checks but turns
    the one rule a replay may legitimately violate — a scenario priced on a
    different year than the band — into a warning, because the archived report
    published that mix and a replay must reproduce it, not correct it.
    """
    checks: list[Check] = []
    errors: list[str] = []

    from . import capital

    capital_issues = capital.validate(spec.capital_structure)
    if capital_issues:
        errors.extend(capital_issues)

    for project in spec.projects:
        def _pget(key: str, project=project):
            return getattr(project, key, "") if not isinstance(project, dict) else project.get(key, "")
        name = _pget("project_name") or _pget("project_id") or "project"
        dated = [
            (key, str(_pget(key) or ""))
            for key in (
                "construction_start",
                "commissioning_start",
                "production_start",
                "revenue_contribution_start",
                "depreciation_start",
            )
        ]
        dated = [(key, value) for key, value in dated if value]
        for (first_key, first), (second_key, second) in zip(dated, dated[1:], strict=False):
            if second < first:
                errors.append(
                    f"{name}: {second_key.replace('_', ' ')} {second} precedes "
                    f"{first_key.replace('_', ' ')} {first}"
                )
        if _pget("capex") and not _pget("commissioning_start"):
            _warn(
                spec,
                f"{name} states capex but no commissioning date: its contribution timing "
                "is unverified.",
            )

    from .capacity import validate as validate_capacity

    for message in validate_capacity(spec):
        _warn(spec, message)

    declared = {p.label for p in spec.periods}
    for group_name, group in (
        ("actuals", spec.actuals),
        ("guidance", spec.guidance),
        ("forecast", spec.forecast),
        ("segments", spec.segments),
        ("cashflow", spec.cashflow),
    ):
        unknown = set(group) - declared
        if unknown:
            errors.append(f"{group_name} refers to undeclared period(s): {sorted(unknown)}")

    labels = [p.label for p in spec.periods]
    duplicates = sorted({label for label in labels if labels.count(label) > 1})
    if duplicates:
        errors.append(
            f"period label(s) declared more than once: {duplicates} — keep exactly one "
            "entry per period and change its basis instead of adding a second one"
        )

    by_period: dict[str, Financials] = {}
    sources: dict[str, dict[str, str]] = {}

    for group_name, group in (("actual", spec.actuals), ("guidance", spec.guidance)):
        for label, fin in group.items():
            by_period[label] = _merge(by_period.get(label), fin)
            sources.setdefault(label, {}).update(dict.fromkeys(_present(fin), group_name))

    for label, fin in spec.forecast.items():
        merged = _merge(by_period.get(label), fin)
        by_period[label] = merged
        sources.setdefault(label, {}).update(dict.fromkeys(_present(fin), "forecast"))

    # Guidance is reference: a period still labelled "guidance" whose numbers
    # were forecast over would print management's label above the model's own
    # figures — relabel it, keeping management's numbers in the guidance block.
    for period in spec.periods:
        if period.basis != "guidance":
            continue
        guided = spec.guidance.get(period.label)
        if guided is None:
            continue
        current = by_period.get(period.label, Financials())
        differing = [
            name for name in ("revenue", "operating_profit", "net_profit")
            if guided.get(name) is not None and current.get(name) is not None
            and abs(guided.get(name) - current.get(name)) > TOL
        ]
        if differing:
            errors.append(
                f"{period.label} is labelled basis 'guidance' but its "
                f"{' and '.join(differing)} differ from management's guidance: set that "
                "period's basis to 'forecast' (the guidance block keeps management's "
                "numbers for the comparison table)"
            )

    # Bridges fill or confirm revenue / operating profit for the target period.
    for bridge in spec.bridges:
        _check_bridge_base(spec, bridge, errors)
        if bridge.base_period == bridge.target_period:
            errors.append(
                f"{bridge.metric} bridge goes from {bridge.base_period} to itself: a bridge "
                "moves to a different period. Set base_period to the prior period and "
                "base_value to that period's reported figure; the lines are the changes "
                "that reach the target."
            )
            continue
        check = Check(
            name=f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}",
            expected=bridge.declared_total if bridge.declared_total is not None else bridge.total,
            actual=bridge.total,
            passed=True,
            unit=f" {spec.unit}",
        )
        if bridge.declared_total is not None:
            check.passed = abs(bridge.total - bridge.declared_total) <= TOL
            if not check.passed:
                errors.append(
                    f"{check.name} does not sum: base {bridge.base_value:g} + "
                    f"deltas {bridge.deltas:+g} = {bridge.total:g}, declared {bridge.declared_total:g}"
                )
        checks.append(check)

        # The bridge must start from the number the statement actually shows;
        # otherwise the walk and the table beside it tell different stories.
        base_row = by_period.get(bridge.base_period)
        base_shown = base_row.get(bridge.metric) if base_row is not None else None
        if base_shown is not None and abs(bridge.base_value - base_shown) > TOL:
            errors.append(
                f"{bridge.metric} bridge starts from {bridge.base_value:g} but "
                f"{bridge.base_period} {bridge.metric} is {base_shown:g}"
            )

        if bridge.metric not in {"revenue", "operating_profit", "net_profit"}:
            errors.append(f"Bridge metric {bridge.metric!r} is not a statement line")
            continue
        target = by_period.setdefault(bridge.target_period, Financials())
        existing = target.get(bridge.metric)
        if existing is not None and abs(existing - bridge.total) > TOL:
            errors.append(
                f"{bridge.target_period} {bridge.metric} is stated as {existing:g} but the bridge "
                f"builds {bridge.total:g}"
            )
        setattr(target, bridge.metric, bridge.total)
        sources.setdefault(bridge.target_period, {})[bridge.metric] = "bridge"

    # --- the topline must exist for whatever the model forecasts ----------
    # A forecast year with net profit but no revenue or operating profit is an
    # orphan: EPS computes anyway while margin and growth read n/a, so a reader
    # sees a bottom line with no business behind it. The fix is to forecast the
    # topline — state the assumption and bridge it — never to drop it.
    for period in spec.periods:
        if period.basis == "actual":
            continue    # a disclosure gap in a reported year cannot be filled
        fin = by_period.get(period.label, Financials())
        if fin.net_profit is None:
            continue
        missing = [
            name for name, value in
            (("revenue", fin.revenue), ("operating_profit", fin.operating_profit))
            if value is None
        ]
        if missing:
            errors.append(
                f"{period.label} forecasts net profit {fin.net_profit:g} without "
                f"{' and '.join(missing)}: forecast the topline and operating profit as "
                "well — state the assumption and bridge them from the previous year; "
                "net profit cannot be modelled on its own"
            )

    rows: list[PeriodRow] = []
    from .shares import forecast_eps_basis

    forecast_basis = forecast_eps_basis(spec)
    for period in spec.periods:
        fin = by_period.get(period.label, Financials())
        eps_values: dict[str, float] = {}
        for base in spec.share_bases:
            if period.basis == "actual" and fin.eps is not None:
                # A reported actual is a historical fact: use the disclosed
                # per-share figure, not a re-derivation from net profit and a
                # share count that may have changed during the year.
                eps_values[base.name] = float(fin.eps)
                continue
            shares = _effective_shares(spec, period, base.name, forecast_basis)
            if fin.net_profit is None or shares is None:
                continue
            value = eps(fin.net_profit, shares, spec.unit)
            if reconciles_per_share(value, shares, fin.net_profit, spec.unit):
                eps_values[base.name] = value
            else:
                # A per-share figure that does not multiply back to net income
                # is not publishable; drop that basis so P/E and per-share
                # outputs are suppressed, and name the reason.
                spec.warnings.append(
                    f"[SUPPRESSED: RECONCILIATION FAILED] {period.label} EPS on "
                    f"{base.name} does not multiply back to net income"
                )
        row = PeriodRow(
            label=period.label,
            basis=period.basis,
            revenue=fin.revenue,
            operating_profit=fin.operating_profit,
            ordinary_profit=fin.ordinary_profit,
            net_profit=fin.net_profit,
            operating_margin=_margin(fin.operating_profit, fin.revenue),
            eps=eps_values,
            sources=sources.get(period.label, {}),
            reported_eps=fin.eps,
        )
        rows.append(row)

    # A forecast that lands on management's guidance for every line was adopted,
    # not built: the guidance table prints +0.0% everywhere and a reader cannot
    # tell whose numbers these are. The model may still arrive at guidance from
    # its own quarters — but then it says so, in a warning naming the period.
    for row in rows:
        guided = spec.guidance.get(row.label)
        if guided is None or row.basis == "guidance":
            continue
        tied = (
            (row.revenue, guided.revenue),
            (row.operating_profit, guided.operating_profit),
            (row.net_profit, guided.net_profit),
        )
        if not all(a is not None and b is not None and abs(a - b) <= TOL for a, b in tied):
            continue
        if any(
            row.label in note
            and "guidance" in note.lower()
            and "base_kind" not in note.lower()
            for note in spec.warnings
        ):
            continue    # the coincidence is on the record: the report can explain it
        errors.append(
            f"{row.label} forecast equals management guidance on every line (revenue, "
            "operating profit, net profit): that is adoption, not an independent build. "
            "Build the year from your own quarters and bridges — and if your numbers "
            "legitimately land on guidance, add a warnings entry naming this period that "
            "explains why they coincide."
        )

    # --- quarterly build -------------------------------------------------
    # A plan derives Q2-Q4 from Q1 actual plus H1/FY guidance. A reported table
    # in the spec is then a cross-check on the plan's judgement, not its source.
    comparison: list[str] = []
    if spec.quarterly_plan:
        from .quarterly import QuarterlyPlan, build as build_quarters, compare

        plan = QuarterlyPlan.from_dict(spec.quarterly_plan)
        derived, _lines = build_quarters(spec, plan)
        if spec.quarterly:
            comparison = compare(derived, spec.quarterly, TOL)
            if comparison:
                checks.append(
                    Check(name="quarterly plan vs reported", expected=0, actual=len(comparison),
                          passed=False, unit=" differences")
                )
        spec.quarterly = derived
        spec.quarterly_fy = plan.fy_label
        spec.h1_label = plan.h1_label

    if spec.quarterly:
        quarters = list(spec.quarterly.items())
        guided = spec.guidance.get(spec.quarterly_fy)
        for metric in ("revenue", "operating_profit", "net_profit"):
            total = sum(q.get(metric) or 0 for _, q in quarters)
            # The plan derives quarters FROM management guidance, so guidance is
            # the number they must tie to. The annual row may be the model's own
            # forecast over that guidance (guidance is reference, not the answer),
            # which is a difference to report, not an arithmetic failure.
            guide_value = guided.get(metric) if guided is not None else None
            row_value = by_period.get(spec.quarterly_fy, Financials()).get(metric)
            source = guide_value if guide_value is not None else row_value
            if source is not None:
                checks.append(
                    _check(f"quarters sum to {spec.quarterly_fy} {metric}", source, total, spec.unit)
                )
                if abs(total - source) > TOL:
                    errors.append(
                        f"Quarterly {metric} sums to {total:g} but {spec.quarterly_fy} is {source:g}"
                    )
                elif (
                    guide_value is not None
                    and row_value is not None
                    and abs(row_value - guide_value) > TOL
                ):
                    _warn(
                        spec,
                        f"{spec.quarterly_fy} quarters follow management guidance "
                        f"({guide_value:g} {metric}) while the annual row is the model's own "
                        f"forecast ({row_value:g}): they are meant to differ.",
                    )
            if spec.h1_label and len(quarters) >= 2:
                h1 = by_period.get(spec.h1_label, Financials()).get(metric)
                if h1 is not None:
                    first_half = (quarters[0][1].get(metric) or 0) + (quarters[1][1].get(metric) or 0)
                    checks.append(
                        _check(f"Q1+Q2 equal {spec.h1_label} {metric}", h1, first_half, spec.unit)
                    )
                    if abs(first_half - h1) > TOL:
                        errors.append(
                            f"Q1+Q2 {metric} is {first_half:g} but {spec.h1_label} is {h1:g}"
                        )

    # --- segments --------------------------------------------------------
    order = {period.label: index for index, period in enumerate(spec.periods)}
    for label, segments in spec.segments.items():
        revenue = by_period.get(label, Financials()).revenue
        operating = by_period.get(label, Financials()).operating_profit
        for segment in segments:
            # A contribution before the disclosed commissioning period is not a
            # forecast, it is a timing error: the repair gate can zero it, and
            # the report must never publish it silently.
            starts = order.get(segment.commissioning) if segment.commissioning else None
            here = order.get(label)
            if starts is not None and here is not None and here < starts and abs(segment.revenue) > TOL:
                _warn(
                    spec,
                    f"{label} books {segment.revenue:g} of {segment.name} revenue but "
                    f"{segment.name} is commissioned in {segment.commissioning}: remove the "
                    "unsupported contribution or mark the period unverified.",
                )
        if revenue is not None:
            total = sum(s.revenue for s in segments)
            checks.append(_check(f"{label} segment revenue", revenue, total, spec.unit))
            if abs(total - revenue) > TOL:
                errors.append(f"{label} segments sum to {total:g} revenue, group is {revenue:g}")
        if operating is not None:
            total = sum(s.operating_profit for s in segments)
            checks.append(_check(f"{label} segment operating profit", operating, total, spec.unit))
            if abs(total - operating) > TOL:
                errors.append(f"{label} segments sum to {total:g} operating profit, group is {operating:g}")

    # --- cash flow -------------------------------------------------------
    for label, flow in spec.cashflow.items():
        net_profit = by_period.get(label, Financials()).net_profit
        if net_profit is not None and abs(flow.net_profit - net_profit) > TOL:
            errors.append(
                f"{label} cash flow uses net profit {flow.net_profit:g}, model has {net_profit:g}"
            )
        revenue = by_period.get(label, Financials()).revenue
        if revenue:
            if flow.capex / revenue > 0.20:
                _warn(
                    spec,
                    f"{label} capex is {flow.capex / revenue:.0%} of revenue; check the unit "
                    "(a Japanese filing's 億円 is 0.1bn, not 1bn).",
                )
            if flow.depreciation / revenue > 0.20:
                _warn(
                    spec,
                    f"{label} depreciation is {flow.depreciation / revenue:.0%} of revenue; "
                    "check the unit.",
                )
        expected_ocf = flow.net_profit + flow.depreciation + flow.working_capital_change
        checks.append(_check(f"{label} operating cash flow", expected_ocf, flow.operating_cash_flow, spec.unit))
        checks.append(
            _check(f"{label} free cash flow", expected_ocf - flow.capex, flow.free_cash_flow, spec.unit)
        )

    # --- per-share and valuation ----------------------------------------
    if not spec.share_bases:
        raise ModelError("The model needs at least one share base to compute EPS")
    basis = spec.eps_basis
    if not any(base.name == basis for base in spec.share_bases):
        # A spec that names one basis is the normal case; fall back rather than
        # leaving market cap silently empty.
        basis = spec.share_bases[0].name
        spec.eps_basis = basis

    # --- disclosed EPS ---------------------------------------------------
    # The computed EPS reuses net profit and the share count, so recomputing it
    # from the same three inputs proves nothing. A stated EPS is the one
    # independent check on the denominator; without one there is nothing to
    # compare, and that is reported as no check rather than as a pass.
    for period in spec.periods:
        fin = by_period.get(period.label)
        row = next((candidate for candidate in rows if candidate.label == period.label), None)
        if fin is None or fin.eps is None or row is None:
            continue
        shares = _effective_shares(spec, period, basis, forecast_basis)
        computed = (
            eps(fin.net_profit, shares, spec.unit)
            if fin.net_profit is not None and shares
            else None
        )
        if computed is None:
            continue
        check = _check(
            f"{period.label} stated EPS ({basis})", fin.eps, computed, spec.currency, tol=EPS_TOL
        )
        checks.append(check)
        if not check.passed:
            message = (
                f"{period.label} states EPS {fin.eps:g} but net profit {row.net_profit:g} "
                f"on {basis} ({spec.share_base(basis).shares_m:g}m shares) gives {computed:g}: "
                "one of the three inputs is wrong"
            )
            if period.basis == "actual":
                # A reported actual is a historical fact, not a forecast error.
                # Keep the model usable, show the reported figure and warn.
                spec.warnings.append(
                    f"[REPORTED EPS] {message} The reported diluted EPS is retained "
                    "as the actual; the computed figure stays for the forecast basis."
                )
            else:
                errors.append(message)

    market_caps: dict[str, float] = {}
    pe: dict[str, dict[str, float]] = {}
    from .shares import market_cap_basis

    cap_shares = spec.valuation.market_cap_shares_m
    if cap_shares is None:
        from . import capital

        cap_shares = capital.market_cap_shares(
            spec, spec.share_base(market_cap_basis(spec)).shares_m
        )
    market_cap_value = market_cap(spec.valuation.price, cap_shares, spec.unit)
    for base in spec.share_bases:
        market_caps[base.name] = market_cap_value
        pe[base.name] = {}
        for row in rows:
            value = row.eps.get(base.name)
            if value:
                pe[base.name][row.label] = spec.valuation.price / value

    # Fair-value range: the declared numbers are rounded to a round figure, so
    # compare within 1% rather than to the yen. A wrong multiple is far outside it.
    for label, declared_value, multiple in (
        ("fair value low", spec.valuation.fair_value_low, spec.valuation.fair_value_multiple_low),
        ("fair value high", spec.valuation.fair_value_high, spec.valuation.fair_value_multiple_high),
    ):
        if declared_value is None:
            continue
        row = _valuation_row(rows, spec)
        if row is None:
            continue
        base_eps = row.eps.get(spec.valuation.fair_value_basis or spec.eps_basis)
        if base_eps is None:
            continue
        checks.append(
            _check(
                f"{label} ({multiple:g}x)",
                declared_value,
                base_eps * multiple,
                _price_unit(spec),
                tol=max(5.0, declared_value * 0.01),
            )
        )

    # --- one valuation period --------------------------------------------
    # The band, the scenarios and the case table must price the same year. The
    # 4062.T base scenario used FY3/28 EPS while the band used FY3/27, so the
    # two numbers could not be compared and the case engine inherited a
    # multiple from one year and applied it to another.
    valuation_row = _valuation_row(rows, spec)
    if valuation_row is not None:
        valuation_basis = spec.valuation.fair_value_basis or basis
        valuation_eps = valuation_row.eps.get(valuation_basis)
        for scenario in spec.scenarios:
            declared = (scenario.period or "").strip()
            if declared:
                if declared != valuation_row.label:
                    errors.append(
                        f"scenario {scenario.name} prices {declared} but the fair-value range "
                        f"is on {valuation_row.label}: one model, one valuation period"
                    )
                continue
            if valuation_eps is not None and _same_eps(scenario.eps, valuation_eps):
                continue
            other = next(
                (
                    row
                    for row in rows
                    if row.label != valuation_row.label
                    and row.eps.get(valuation_basis) is not None
                    and _same_eps(scenario.eps, row.eps[valuation_basis])
                ),
                None,
            )
            if other is not None:
                message = (
                    f"scenario {scenario.name} EPS {scenario.eps:g} is {other.label}'s EPS "
                    f"while the fair-value range is on {valuation_row.label} "
                    f"({valuation_eps:g}): state the period, or move the scenario to it"
                )
                if strict:
                    errors.append(message)
                else:
                    _warn(spec, message + " (historical replay: kept as published)")

    for scenario in spec.scenarios:
        expected = scenario.eps * scenario.multiple
        if scenario.target_price is None:
            # Derived, and said so: a check that compares a derived value with
            # the formula that produced it would pass whatever the inputs were.
            # The spec is left as it was; `resolved_target` computes on demand.
            checks.append(
                Check(
                    name=f"scenario {scenario.name} target (derived)",
                    expected=expected,
                    actual=expected,
                    passed=True,
                    unit=f" {spec.currency}",
                )
            )
            continue
        check = _check(
            f"scenario {scenario.name} target",
            expected,
            scenario.target_price,
            spec.currency,
            tol=max(1.0, abs(expected) * 0.001),
        )
        checks.append(check)
        if not check.passed:
            errors.append(
                f"scenario {scenario.name} states a target of {scenario.target_price:g} but "
                f"EPS {scenario.eps:g} x {scenario.multiple:g}x = {expected:g}: the target, "
                "the EPS or the multiple is wrong"
            )

    # Two valuations that cannot both be right: a Base scenario outside the
    # declared fair-value band. The report would print both with nothing bridging
    # them, and a reader cannot tell which one the rating came from.
    fv_row = _valuation_row(rows, spec)
    if fv_row is not None:
        base_eps = fv_row.eps.get(spec.valuation.fair_value_basis or spec.eps_basis)
        low_multiple = spec.valuation.fair_value_multiple_low
        high_multiple = spec.valuation.fair_value_multiple_high
        if base_eps and low_multiple and high_multiple:
            band_low = base_eps * low_multiple
            band_high = base_eps * high_multiple
            for scenario in spec.scenarios:
                if "base" not in scenario.name.lower():
                    continue
                target = scenario.resolved_target
                if target < band_low * 0.95 or target > band_high * 1.05:
                    errors.append(
                        f"Base scenario target {target:g} sits outside the "
                        f"fair-value range {band_low:g}-{band_high:g}: reconcile the scenario "
                        "multiple with the declared fair-value multiples — one model cannot "
                        "publish two valuations that cannot both be right."
                    )

    if errors:
        raise ModelError("Model does not tie:\n  - " + "\n  - ".join(errors))

    # Period-label and share-basis findings are warnings: the dates and counts
    # the model uses are what every computation runs on, so a company-specific
    # label is usable, it just must not be quoted as the canonical year.
    from .periods import audit_periods
    from .shares import basis_warnings

    for message in (*audit_periods(spec), *basis_warnings(spec)):
        _warn(spec, message)

    result = ModelResult(
        spec=spec,
        rows=rows,
        checks=checks,
        market_cap=market_caps.get(spec.eps_basis),
        pe=pe,
        quarterly_comparison=comparison,
    )
    from .conflicts import register

    result.conflicts = register(result)
    return result


def _effective_shares(
    spec: ModelSpec, period, base_name: str, forecast_basis: str
) -> float | None:
    """The share count for one period's EPS on one base.

    A capital structure's period weighted average wins for the forecast-EPS basis;
    every other base keeps its declared count. When the structure exists but the
    period's diluted count cannot be resolved (an undated convertible), the count
    is None and the EPS for that basis is simply absent — never a silent fallback.
    """
    if (
        spec.capital_structure is not None
        and base_name == forecast_basis
        and period.basis == "forecast"
    ):
        from . import capital

        value, _reason = capital.forecast_shares(
            spec.capital_structure, period.label, period.end, period.start
        )
        if value is not None:
            return value
        return None
    return spec.share_base(base_name).shares_m


def _same_eps(left: float, right: float) -> bool:
    """Whether two EPS figures are the same number at one-decimal precision.

    ``EPS_TOL`` is too loose here: 0.15 separates a 0.8 from a 0.9, which are
    different prices, while a 157.25 and a 157.2 are the same rounded figure.
    """
    return abs(left - right) <= max(0.02, abs(left) * 0.001)


def _valuation_row(rows: list[PeriodRow], spec: ModelSpec) -> PeriodRow | None:
    """The row the fair-value range refers to: the declared period, else the first forecast."""
    declared = (spec.valuation.fair_value_period or "").strip()
    if declared:
        for row in rows:
            if row.label == declared:
                return row
        raise ModelError(f"fair_value_period {declared!r} is not a declared period")
    for period in spec.periods:
        if period.basis == "forecast":
            for row in rows:
                if row.label == period.label:
                    return row
    return None


def _price_unit(spec: ModelSpec) -> str:
    return f" {spec.currency}"


def _check(name: str, expected: float, actual: float, unit: str, tol: float = TOL) -> Check:
    return Check(name=name, expected=expected, actual=actual, passed=abs(expected - actual) <= tol,
                 unit=f" {unit}" if unit else "")


def _present(fin: Financials) -> list[str]:
    return [m for m in ("revenue", "operating_profit", "ordinary_profit", "net_profit")
            if fin.get(m) is not None]


def _check_bridge_base(spec: ModelSpec, bridge, errors: list[str]) -> None:
    """The declared base kind must match the spec block the base period is in."""
    kind = str(getattr(bridge, "base_kind", "") or "").strip().upper()
    if not kind:
        basis = next(
            (
                str(getattr(period, "basis", "") or "").lower()
                for period in getattr(spec, "periods", []) or []
                if getattr(period, "label", "") == bridge.base_period
            ),
            "",
        )
        if basis == "actual":
            inferred = contracts.BASE_SOURCE_ACTUAL
        elif basis == "guidance":
            inferred = contracts.BASE_MANAGEMENT_GUIDANCE
        elif basis == "forecast":
            inferred = contracts.BASE_MODEL_FORECAST
        elif bridge.base_period in (spec.quarterly or {}):
            inferred = contracts.BASE_LATEST_QUARTER_RUN_RATE
        else:
            inferred = contracts.BASE_MODEL_FORECAST
        bridge.base_kind = inferred
        _warn(
            spec,
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind was not declared; inferred {inferred} from the spec.",
        )
        return
    if kind not in contracts.BRIDGE_BASE_KINDS:
        errors.append(
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind {kind!r} is not one of {', '.join(contracts.BRIDGE_BASE_KINDS)}"
        )
        return
    block = contracts.base_block(kind)
    if block == "actuals" and bridge.base_period not in spec.actuals:
        errors.append(
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind is {kind} but {bridge.base_period} is not an actual period"
        )
    elif block == "guidance" and bridge.base_period not in spec.guidance:
        errors.append(
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind is {kind} but {bridge.base_period} is not a guidance period"
        )
    elif block == "forecast" and bridge.base_period not in spec.forecast:
        errors.append(
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind is {kind} but {bridge.base_period} is not a forecast period"
        )
    elif block == "quarterly" and not (spec.quarterly or spec.quarterly_plan):
        errors.append(
            f"{bridge.metric} bridge {bridge.base_period} -> {bridge.target_period}: "
            f"base_kind is {kind} but the spec has no quarterly data"
        )


def _merge(base: Financials | None, extra: Financials) -> Financials:
    merged = base or Financials()
    for metric in ("revenue", "operating_profit", "ordinary_profit", "net_profit", "eps"):
        value = extra.get(metric)
        if value is not None:
            setattr(merged, metric, value)
    return merged
