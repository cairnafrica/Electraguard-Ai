from collections import Counter
from datetime import timedelta

from django.db.models import OuterRef, Subquery

from accounts.observer_auth import wat
from reports.incident_input import CATEGORIES
from reports.models import Report, ReviewEvent
from staff.audit import head
from staff.fields import has_kind_field, is_incident, observed_category
from staff.models import AuditEvent


K = 5


def cell(count, suppressed=False):
    if count is None or count < K or suppressed:
        return {"count": None, "suppressed": True}
    return {"count": count, "suppressed": False}


def complementary(counts, hidden):
    """Hide the smallest visible cell until the hidden cells of a line sum to K or more.

    A line with at least two hidden zero cells needs no further masking.
    """
    while True:
        secret = [counts[key] for key in hidden if key in counts]
        if not secret or (len(secret) >= 2 and (not any(secret) or sum(secret) >= K)):
            return
        visible = sorted((value, key) for key, value in counts.items() if key not in hidden)
        if not visible:
            return
        hidden.add(visible[0][1])


def complementary_deltas(counts, vis, hidden, row_delta=None):
    """Hide extra changed visible cells if hidden changes in a line sum to 1..(K-1)."""
    while True:
        vis_keys = [k for k in counts if k in vis]
        secret_d = [counts[k] - vis[k] for k in hidden if k in counts and k in vis]
        changed_secret = [d for d in secret_d if d != 0]
        all_shown_known = all(k in vis for k in counts if k not in hidden)
        if row_delta is not None and all_shown_known:
            shown_d = sum(counts[k] - vis[k] for k in counts if k not in hidden)
            rem = row_delta - shown_d
            bad = rem != 0 and (abs(rem) < K or len(changed_secret) == 1)
        else:
            bad = bool(changed_secret) and (len(changed_secret) < 2 or abs(sum(secret_d)) < K)
        if not bad:
            return True
        candidates = sorted(
            (abs(counts[k] - vis[k]), k)
            for k in vis_keys
            if k not in hidden and counts[k] != vis[k]
        )
        if not candidates:
            return False
        hidden.add(candidates[0][1])


def series(counts, pre_hidden=None):
    hidden = set(pre_hidden or ()) | {key for key, value in counts.items() if value < K}
    complementary(counts, hidden)
    return {key: cell(value, key in hidden) for key, value in counts.items()}


def series_with_deltas(counts, pre_hidden=None, vis=None, row_delta=None):
    hidden = set(pre_hidden or ()) | {key for key, value in counts.items() if value < K}
    complementary(counts, hidden)
    delta_ok = True
    if vis:
        delta_ok = complementary_deltas(counts, vis, hidden, row_delta=row_delta)
        if not delta_ok:
            complementary(counts, hidden)
    return {key: cell(value, key in hidden) for key, value in counts.items()}, delta_ok


def matrix(counts, states, pre_hidden=None):
    hidden = set(pre_hidden or ()) | {key for key, count in counts.items() if count < K}
    while True:
        previous = len(hidden)
        for state in states:
            complementary({(state, cat): counts[state, cat] for cat in CATEGORIES}, hidden)
        for cat in CATEGORIES:
            complementary({(state, cat): counts[state, cat] for state in states}, hidden)
        if len(hidden) == previous:
            return hidden


def matrix_with_deltas(counts, states, pre_hidden=None, vis_cells=None, vis_states=None, state_totals=None):
    hidden = set(pre_hidden or ()) | {key for key, count in counts.items() if count < K}
    unmasked_rows = set()
    while True:
        previous = len(hidden)
        for state in states:
            complementary({(state, cat): counts[state, cat] for cat in CATEGORIES}, hidden)
        for cat in CATEGORIES:
            complementary({(state, cat): counts[state, cat] for state in states}, hidden)
        if vis_cells:
            for state in states:
                row_delta = (
                    state_totals[state] - vis_states[state]
                    if vis_states and state in vis_states and state_totals
                    else None
                )
                row_counts = {(state, cat): counts[state, cat] for cat in CATEGORIES}
                if not complementary_deltas(row_counts, vis_cells, hidden, row_delta=row_delta):
                    unmasked_rows.add(state)
        if len(hidden) == previous:
            return hidden, unmasked_rows


def _prior_visible(org, exclude_pk):
    """Collect the most recent visible count for every cell across all prior published/superseded releases."""
    from .models import Snapshot

    priors = (
        Snapshot.objects.filter(
            organisation=org,
            status__in=(Snapshot.Status.PUBLISHED, Snapshot.Status.SUPERSEDED),
        )
        .exclude(pk=exclude_pk)
        .order_by("published_at", "created_at")
        .values_list("preview", flat=True)
    )
    vis_total = None
    vis_states = {}
    vis_cells = {}
    vis_outcomes = {}
    vis_timeline = {}
    for prev in priors:
        if not prev:
            continue
        t = (prev.get("total") or {}).get("count")
        if t is not None:
            vis_total = t
        for s in prev.get("by_state", []):
            st = (s.get("total") or {}).get("count")
            if st is not None:
                vis_states[s["state_code"]] = st
            for cat, c in (s.get("by_category") or {}).items():
                if (c or {}).get("count") is not None:
                    vis_cells[(s["state_code"], cat)] = c["count"]
        for row in prev.get("outcomes", []):
            if row.get("count") is not None:
                vis_outcomes[row["outcome"]] = row["count"]
        for row in prev.get("timeline", []):
            cnt = (row.get("count") or {}).get("count") if isinstance(row.get("count"), dict) else row.get("count")
            if cnt is not None:
                vis_timeline[row["hour_start"]] = cnt
    return vis_total, vis_states, vis_cells, vis_outcomes, vis_timeline


def build(snapshot):
    org = snapshot.organisation
    closure = ReviewEvent.objects.filter(
        organisation=org, report_id=OuterRef("pk"), action=ReviewEvent.Action.CLOSE,
    ).order_by("-version").values("change__outcome")
    reports = Report.objects.filter(organisation=org).annotate(closed_outcome=Subquery(closure[:1]))
    excluded = dict.fromkeys(("not_closed", "withdrawn", "after_cutoff", "other_kinds", "simulated"), 0)
    states = {}
    counts, state_totals, outcomes, timeline = Counter(), Counter(), Counter(), Counter()
    columns = ["status", "incident_details", "occurred_at", "closed_outcome", *(["kind"] if has_kind_field() else [])]
    for row in reports.values(*columns).iterator():
        details = row["incident_details"]
        area = details.get("area", {})
        category = observed_category(details)
        if row["status"] == Report.Status.WITHDRAWN:
            excluded["withdrawn"] += 1
        elif details.get("simulated"):
            excluded["simulated"] += 1
        elif not is_incident(details, row.get("kind", "incident")) or category not in CATEGORIES or not area.get("state_code"):
            excluded["other_kinds"] += 1
        elif row["status"] != Report.Status.CLOSED:
            excluded["not_closed"] += 1
        elif row["occurred_at"] is None or row["occurred_at"] >= snapshot.cutoff:
            excluded["after_cutoff"] += 1
        elif row["closed_outcome"] not in Report.Outcome.values:
            excluded["not_closed"] += 1
        else:
            state = area["state_code"]
            states[state] = area.get("state_name") or state
            counts[state, category] += 1
            state_totals[state] += 1
            outcomes[row["closed_outcome"]] += 1
            timeline[row["occurred_at"].replace(minute=0, second=0, microsecond=0)] += 1
    counts = {(state, category): counts[state, category] for state in states for category in CATEGORIES}
    vis_total, vis_states, vis_cells, vis_outcomes, vis_timeline = _prior_visible(org, snapshot.pk)

    pre_cells = {
        key for key, val in counts.items()
        if key in vis_cells and 0 < abs(val - vis_cells[key]) < K
    }
    pre_states = {
        state for state, val in state_totals.items()
        if state in vis_states and 0 < abs(val - vis_states[state]) < K
    }
    outcome_counts = {outcome: outcomes[outcome] for outcome in Report.Outcome.values}
    pre_outcomes = {
        outcome for outcome, val in outcome_counts.items()
        if outcome in vis_outcomes and 0 < abs(val - vis_outcomes[outcome]) < K
    }
    pre_timeline = {
        hr for hr, val in timeline.items()
        if wat(hr) in vis_timeline and 0 < abs(val - vis_timeline[wat(hr)]) < K
    }

    total = sum(state_totals.values())
    total_delta = total - vis_total if vis_total is not None else None
    pre_timeline_vis = {hr: vis_timeline[wat(hr)] for hr in timeline if wat(hr) in vis_timeline}

    hidden, bad_state_rows = matrix_with_deltas(
        counts, states, pre_hidden=pre_cells,
        vis_cells=vis_cells, vis_states=vis_states, state_totals=state_totals,
    )
    masked_states, states_delta_ok = series_with_deltas(
        state_totals, pre_hidden=pre_states | bad_state_rows,
        vis=vis_states, row_delta=total_delta,
    )
    masked_outcomes, outcomes_delta_ok = series_with_deltas(
        outcome_counts, pre_hidden=pre_outcomes,
        vis=vis_outcomes, row_delta=total_delta,
    )
    masked_timeline, timeline_delta_ok = series_with_deltas(
        timeline, pre_hidden=pre_timeline,
        vis=pre_timeline_vis, row_delta=total_delta,
    )
    total_cell = cell(total)
    if vis_total is not None and 0 < abs(total - vis_total) < K:
        total_cell = cell(None)
    if not (states_delta_ok and outcomes_delta_ok and timeline_delta_ok):
        total_cell = cell(None)
    dependencies = (masked_states, masked_outcomes, masked_timeline)
    if any(sum(item["suppressed"] for item in dimension.values()) == 1 for dimension in dependencies):
        total_cell = cell(None)
    if total_cell["suppressed"]:
        masked_outcomes = {key: cell(None) for key in masked_outcomes}

    held_small_change = bool(vis_total is not None and total_cell["suppressed"])

    snapshot.preview = {
        "organisation": {"id": str(org.pk), "name": org.name},
        "snapshot_id": str(snapshot.pk), "published_at": None, "cutoff": wat(snapshot.cutoff),
        "delay_minutes": org.public_delay_minutes, "total": total_cell,
        "held_small_change": held_small_change,
        "by_state": [
            {
                "state_code": state, "state_name": states[state], "total": masked_states[state],
                "by_category": {cat: cell(counts[state, cat], (state, cat) in hidden) for cat in CATEGORIES},
            }
            for state in sorted(states)
        ],
        "outcomes": [
            {"outcome": key, **value, "share_percent": (
                round(100 * value["count"] / total, 1) if not (value["suppressed"] or total_cell["suppressed"]) else None
            )}
            for key, value in masked_outcomes.items()
        ],
        "timeline": [{"hour_start": wat(hour), "count": masked_timeline[hour]} for hour in sorted(timeline)],
        "audit_chain_head": head(AuditEvent.objects.filter(organisation=org).last()),
    }
    snapshot.excluded = excluded


def latest_cutoff(organisation, now):
    return now - timedelta(minutes=organisation.public_delay_minutes)


def sum_cells(cells):
    return cell(None) if any(item is None or item["suppressed"] for item in cells) else cell(
        sum(item["count"] for item in cells)
    )


def combined(snapshots):
    if len(snapshots) < 2:
        return None
    states = [{row["state_code"]: row for row in item["by_state"]} for item in snapshots]
    timelines = [{row["hour_start"]: row["count"] for row in item["timeline"]} for item in snapshots]
    outcomes = [{row["outcome"]: row for row in item["outcomes"]} for item in snapshots]
    total = sum_cells([item["total"] for item in snapshots])
    by_state = []
    for state in sorted(set().union(*states)):
        rows = [dimension.get(state) for dimension in states]
        by_state.append({
            "state_code": state, "state_name": next(row["state_name"] for row in rows if row),
            "total": sum_cells([row["total"] if row else None for row in rows]),
            "by_category": {
                cat: sum_cells([row["by_category"].get(cat) if row else None for row in rows])
                for cat in CATEGORIES
            },
        })
    combined_outcomes = []
    for outcome in Report.Outcome.values:
        value = sum_cells([dimension.get(outcome) for dimension in outcomes]) if not total["suppressed"] else cell(None)
        combined_outcomes.append({
            "outcome": outcome, **value,
            "share_percent": round(100 * value["count"] / total["count"], 1) if not value["suppressed"] else None,
        })
    return {
        "published_at": max(item["published_at"] for item in snapshots),
        "cutoff": min(item["cutoff"] for item in snapshots),
        "delay_minutes": max(item["delay_minutes"] for item in snapshots),
        "total": total, "by_state": by_state, "outcomes": combined_outcomes,
        "timeline": [
            {"hour_start": hour, "count": sum_cells([dimension.get(hour) for dimension in timelines])}
            for hour in sorted(set().union(*timelines))
        ],
    }


def counts_toward_totals(report, outcome):
    """Whether a closed report meets the same rules build() uses to count it."""
    details = report.incident_details or {}
    return (
        report.status == Report.Status.CLOSED
        and outcome in Report.Outcome.values
        and not details.get("simulated")
        and is_incident(details, getattr(report, "kind", "incident"))
        and observed_category(details) in CATEGORIES
        and bool((details.get("area") or {}).get("state_code"))
        and report.occurred_at is not None
    )


def public_totals_state(report, outcome, closed_at):
    """REP-06: is this report in the published reviewed totals?

    Returns (state, published_at) where state is None while the report is open or
    withdrawn, "not_counted" when it is closed but outside what the totals count,
    "next" when it qualifies but the published release predates it, and "counted"
    when the published release includes it.
    """
    from .models import Snapshot

    if report.status != Report.Status.CLOSED:
        return None, None
    if not counts_toward_totals(report, outcome):
        return "not_counted", None
    published = Snapshot.objects.filter(
        organisation_id=report.organisation_id, status=Snapshot.Status.PUBLISHED,
    ).only("cutoff", "created_at", "published_at").first()
    if (
        published is not None and closed_at is not None
        and report.occurred_at < published.cutoff and closed_at <= published.created_at
    ):
        return "counted", published.published_at
    return "next", None
