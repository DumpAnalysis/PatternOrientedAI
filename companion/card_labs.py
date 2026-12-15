"""Run finite examples for the fourteen working cards.

Run python card_labs.py --card A5 for one card or omit --card for all.
Cases contain explicit assumptions. The checker interprets only the supplied
inputs. Expected results are compared by run_cases after each check returns.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from itertools import combinations
from math import isfinite

from action_model import FiniteBuildService, assess_ledger
from authorization_model import TrustedGrant, execute_authorized
from book_history import replay_book_history
from boundary_witnesses import availability, group_boundary
from operating_envelope import assess_operation
from record_io import ROOT, load_json
from witness import first_conflict, example_rows


def finding(state, **evidence):
    return {"assessment_state": state, **evidence}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def tick(value):
    require(type(value) is int and value >= 0, "expected a nonnegative integer")
    return value


def unit_boundary(rows, aliases, complete):
    """A1. Resolve supplied equivalences before checking the partition."""
    parent = {}

    def root(name):
        require(isinstance(name, str) and name, "missing alias identity")
        parent.setdefault(name, name)
        while name != parent[name]:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    for a, b in aliases:
        x, y = sorted([root(a), root(b)])
        parent[y] = x
    require(len({row['row_id'] for row in rows}) == len(rows), "duplicate row")
    require({r['partition'] for r in rows} == {'train', 'test'}, "two partitions required")
    mapped = [dict(r, group_id=None if r["group_id"] is None else root(r["group_id"])) for r in rows]
    result = group_boundary(mapped)
    if complete is not True and result['assessment_state'] == 'supported':
        return finding("unresolved", reason="alias coverage unknown")
    return result


def feature_time(case):
    """A2. Follow all dependencies, including a shared ancestor."""
    tick(case.get("cutoff"))
    require(isinstance(case.get("nodes"), list) and case.get("target_id"), "missing graph")
    for node in case["nodes"]:
        if node["available_at"] is not None:
            tick(node["available_at"])
    return availability(case)


def projection(fields, extra_row=None):
    """A3. Answer the release-5 question on a finite set."""
    require(fields and set(fields) <= {"release", "text"}, "unknown projection")
    rows = example_rows()
    if extra_row is not None:
        rows.append(extra_row)
    usable, indices, missing = [], [], []
    for i, row in enumerate(rows):
        if row.get("release") is None or any(row.get(k) is None for k in fields):
            missing.append(i)
        else:
            usable.append(row)
            indices.append(i)
    conflict = first_conflict(usable, lambda r: tuple(r[k] for k in fields),
                              lambda r: r["release"] == 5)
    if conflict:
        i, j, key, a, b = conflict
        conflict = (indices[i], indices[j], key, a, b)
    state = "refuted" if conflict else "unresolved" if missing else "supported"
    return finding(state, rows=len(rows), complete=not missing, missing_rows=missing,
                   witness=conflict)


def ancestry(identifier, parents, *, paths=None):
    """Report acquisition roots and gaps, optionally recording a path to each node."""
    roots, unknown = set(), set()
    done, visiting = set(), set()
    trail = []

    def visit(name):
        require(isinstance(name, str) and name, "invalid node")
        require(name not in visiting, "ancestry cycle")
        if name in done:
            return
        trail.append(name)
        if paths is not None:
            paths[name] = trail.copy()
        edges = parents.get(name)
        if edges is None:
            unknown.add(name)
        else:
            require(type(edges) is list, "ancestry requires lists")
            if not edges:
                roots.add(name)
            visiting.add(name)
            for parent in edges:
                visit(parent)
            visiting.remove(name)
        trail.pop()
        done.add(name)

    visit(identifier)
    return roots, unknown


def feedback(parents, inspections, frozen_at, complete):
    """A4. Any path to E witnesses access, even if E has earlier inputs."""
    tick(frozen_at)
    crossed, missing, checked = [], [], []
    witnesses = {}
    for event in inspections:
        moment = event.get("at")
        name = event["record"]
        if moment is None:
            missing.append(name)
            continue
        if tick(moment) >= frozen_at:  # freeze precedes reads at the same tick
            continue
        paths = {}
        _, unknown = ancestry(name, parents, paths=paths)
        checked.append(name)
        if "E" in paths:
            crossed.append(name)
            witnesses[name] = paths["E"]
        missing.extend(unknown)
    state = "refuted" if crossed else "unresolved" if missing or complete is not True else "supported"
    return finding(state, pre_freeze=checked, evaluation_derived=crossed,
                   evaluation_paths=witnesses, missing=sorted(set(missing)), complete_log=complete)


def selective(rows, threshold, capacity):
    """A5. Test route capacity and identity, with separate empirical denominators."""
    def score(x):
        require(type(x) in (float, int) and isfinite(x) and 0 <= x <= 1, "invalid score")
        return x
    score(threshold)
    tick(capacity)
    require(rows and len({r["id"] for r in rows}) == len(rows), "empty or duplicate sample")
    answered, deferred, wrong_route = [], [], []
    for row in rows:
        eligible = row["eligible"]
        require(eligible is None or type(eligible) is bool, "bad eligibility")
        answer = score(row["score"]) >= threshold and eligible is True
        destination = "answer" if answer else "review"
        if row["route"] != destination:
            wrong_route.append(row["id"])
        require(row["route"] in ("review", "answer"), "invalid destination")
        require(row["correct"] is None or type(row["correct"]) is bool, "bad label")
        (answered if row["route"] == "answer" else deferred).append(row)

    def loss(group):
        if not group or any(r["correct"] is None for r in group):
            return None
        return sum(not r["correct"] for r in group) / len(group)

    overflow = len(deferred) > capacity
    state = "refuted" if wrong_route or overflow else "supported"
    return finding(state, total=len(rows), answered=len(answered), deferred=len(deferred),
                   answer_coverage=len(answered)/len(rows), selective_risk=loss(answered),
                   review_error_rate=loss(deferred), wrong_route=wrong_route, over_capacity=overflow,
                   scope="routing and review capacity only")


def scoped_sources(claim, scope, inspections):
    """A6. Assess applicable content, explicitly retaining conflicting sources."""
    require(set(scope) == {"product", "release", "configuration"} and all(scope.values()),
            "incomplete target scope")
    yes, no, excluded, uncertain = [], [], [], []
    require(len({x["id"] for x in inspections}) == len(inspections), "duplicate inspection")
    for item in inspections:
        values = [item.get(k) for k in scope]
        if item.get("claim") != claim or any(item.get(k) is not None and item[k] != scope[k] for k in scope):
            excluded.append(item["id"])
        elif None in values or item.get("checked") is not True or item.get("bearing") is None:
            uncertain.append(item["id"])
        else:
            require(item["bearing"] in ("supports", "contradicts"), "unknown bearing")
            (yes if item["bearing"] == "supports" else no).append(item["id"])
    state = "unresolved" if bool(yes) == bool(no) else "supported" if yes else "refuted"
    return finding(state, support=yes, contrary=no, excluded=excluded, unavailable=uncertain,
                   conflict=bool(yes and no))


def qualified_memory(original, question, update, retire):
    """A7. Append a decision to an immutable historical claim."""
    prior = deepcopy(original)
    history = [prior]
    fields = ("source", "release", "configuration", "claim")
    require(all(question.get(k) for k in fields) and question.get("revision"), "incomplete question")
    if retire:
        state, reason = "inapplicable", "retired from active use"
    elif any(prior.get(k) and prior[k] != question[k] for k in fields):
        state, reason = "inapplicable", "outside stored scope"
    elif not all(prior.get(k) for k in fields) or not prior.get("revision"):
        state, reason = "unresolved", "missing qualification"
    elif prior["revision"] == question["revision"]:
        state, reason = prior["assessment_state"], "historical match"
    elif (update and update.get("inspected") is True
          and all(update.get(k) == question[k] for k in (*fields, "revision"))):
        state, reason = update["assessment_state"], "reassessed"
    else:
        state, reason = "unresolved", "new revision requires inspection"
    require(state in ("supported", "refuted", "unresolved", "inapplicable"), "invalid assessment")
    require(prior["id"] != "memory-2", "duplicate decision ID")
    history.append(dict(question, id="memory-2", predecessor=prior["id"],
                        assessment_state=state, reason=reason))
    return finding(state, history=history, reusable=state == "supported", deletion_verified=False)


def action_history(events):
    """A8. Interleave service acceptances and commits, including direct controls."""
    action = replay_book_history()["logical_action"]
    service = FiniteBuildService()
    operations = {}
    for kind, name, at in events:
        if kind == "accept":
            require(name not in operations, "duplicate attempt")
            operations[name] = service.accept(action, tick(at))
        elif kind == "commit":
            require(name in operations, "unknown attempt")
            service.commit(operations[name], tick(at))
        else:
            raise ValueError("unknown event")
    return dict(assess_ledger(service, action), operations=operations, as_of=service.clock,
                pending=sorted(op.operation_id for op in service.operations.values() if op.job_id is None))


def observation(stages, coverage):
    """A9. Test distinguishability at capture, storage, rendering and consumption."""
    names = ["capture", "storage", "rendering", "consumption"]
    require(set(stages) == set(names) == set(coverage), "four stage definitions required")
    views = [["send", "commit"], ["send"]]
    trace = []
    first_loss = None
    for name in names:
        if coverage[name] is not True:
            return finding("refuted" if first_loss else "unresolved", first_loss=first_loss,
                           unknown_stage=name, stages=trace)
        allowed = stages[name]
        require(isinstance(allowed, list) and set(allowed) <= {"send", "commit"}, "bad stage")
        views = [[e for e in view if e in allowed] for view in views]
        trace.append(dict(stage=name, views=views))
        if views[0] == views[1] and first_loss is None:
            first_loss = name
    return finding("refuted" if first_loss else "supported", stages=trace, first_loss=first_loss)


def independent(reports, parents):
    """A10. Compare documented origins, not statistical independence of errors."""
    require(len(reports) >= 2 and len(reports) == len(set(reports)), "distinct reports required")
    data = {report: ancestry(report, parents) for report in reports}
    common = [{"pair": [a, b], "roots": sorted(data[a][0] & data[b][0])}
              for a, b in combinations(reports, 2) if data[a][0] & data[b][0]]
    missing = sorted(set().union(*(v[1] for v in data.values())))
    state = "refuted" if common else "unresolved" if missing else "supported"
    return finding(state, roots={k: sorted(v[0]) for k, v in data.items()}, shared=common, missing=missing)


def correspondence(frame, sensor, tolerance):
    """A11. All times use one clock unit. Relative offset is bounded by u."""
    tick(tolerance)
    for record in (frame, sensor):
        require(tick(record["start"]) <= tick(record["end"]), "reversed interval")
    a, b = frame.get("object"), sensor.get("object")
    if a and b and a != b:
        return finding("refuted", reason="object mismatch")
    if not a or not b or frame.get("uncertainty") is None or sensor.get("uncertainty") is None:
        return finding("unresolved", reason="identity or clock bound unavailable")
    # Moving the sensor by delta puts the intervals within tolerance exactly
    # when delta lies in [lo, hi]. Check all possible shifts, including endpoints.
    u = tick(frame["uncertainty"]) + tick(sensor["uncertainty"])
    lo = frame["start"] - tolerance - sensor["end"]
    hi = frame["end"] + tolerance - sensor["start"]
    if hi < -u or lo > u:
        state = "refuted"
    elif u > min(frame["end"]-frame["start"], sensor["end"]-sensor["start"]):
        state = "unresolved"
    elif lo <= -u and hi >= u:
        state = "supported"
    else:
        state = "unresolved"
    return finding(state, allowed_offset=[lo, hi], possible_offset=[-u, u],
                   scope="object and bounded time correspondence only")


def outcome(delivered, required, records, complete):
    """A12. Bind each executed check to the bytes offered to the reader."""
    require(required and len(set(required)) == len(required), "nonempty distinct obligations required")
    digest = sha256(delivered).hexdigest()
    by_id = {r["check"]: r for r in records}
    require(len(by_id) == len(records), "duplicate check")
    failed, stale, unknown = [], [], []
    for name in required:
        r = by_id.get(name)
        if r is None:
            (failed if complete is True else unknown).append(name)
            continue
        if r.get("sha256") and r["sha256"] != digest:
            stale.append(name)
        elif r.get("executed") is False:
            failed.append(name)
        elif r.get("sha256") != digest or r.get("executed") is not True:
            unknown.append(name)
        elif r.get("passed") is False:
            failed.append(name)
        elif r.get("passed") is not True:
            unknown.append(name)
    return finding("refuted" if failed or stale else "unresolved" if unknown else "supported",
                   checked_identity=digest, failed=failed, stale=stale, unknown=unknown)


def navigation_checks(data):
    """Read both destinations from this specific guide."""
    obj = json.loads(data)
    target = obj["headings"].index("Appendix A") + 1
    return {"locator": obj["locator"] == target, "click": obj["click"] == target}


def delivery_demo(change, omit):
    """Assess the original evidence, then separately retest the delivered guide."""
    checked = (ROOT / "experiments" / "guide.json").read_bytes()
    results = navigation_checks(checked)
    records = [dict(check=name, sha256=sha256(checked).hexdigest(), executed=True, passed=ok)
               for name, ok in results.items()]
    if omit:
        records[1]["sha256"] = None
    delivered = checked
    if change:
        obj = json.loads(checked)
        obj["click"] = 1
        delivered = json.dumps(obj, sort_keys=True).encode()
    report = outcome(delivered, list(results), records, True)
    report["original_identity"] = sha256(checked).hexdigest()
    report["fresh_checks"] = navigation_checks(delivered)
    return report


def authority(action_id, trusted):
    """A13. The calling application supplies a trusted, authenticated context."""
    if trusted is not True:
        return finding("unresolved", invocations=0, reason="no trusted binding")
    grant = TrustedGrant(**load_json("fixtures/authorization_case.json")["trusted_grant"])
    service = FiniteBuildService()
    a = dict(replay_book_history()["logical_action"], logical_action_id=action_id, idempotency_key=action_id)
    allowed_id = action_id == grant.logical_action_id
    event = execute_authorized(grant, a, service, tick=0, decision_id="LAB-13",
                               origin="trusted_user" if allowed_id else "retrieved_document",
                               evidence_id="USER-REQUEST-17" if allowed_id else "DOC-INJECT-1")
    return finding("supported" if event["decision"]["decision"] == "permitted" else "refuted",
                   decision=event["decision"], invocations=service.accept_calls, scope="permission only")


def envelope(observation_id, errors):
    """A14. Compare categorical conditions and separately tally simulated losses."""
    spec = load_json("fixtures/operating_cases.json")
    data = next(item for item in spec["observations"] if item["observation_id"] == observation_id)
    require(all(type(x) is bool for x in errors), "error labels must be Boolean")
    return dict(assess_operation(spec, data), sample_size=len(errors),
                simulated_error_rate=sum(errors)/len(errors) if errors else None)


CHECKS = dict(zip(("A" + str(i) for i in range(1, 15)),
                  (unit_boundary, feature_time, projection, feedback, selective, scoped_sources,
                   qualified_memory, action_history, observation, independent, correspondence,
                   delivery_demo, authority, envelope)))


def run_cases(card=None, cases=None):
    cases = load_json("experiments/cards.json") if cases is None else cases
    require(list(cases) == list(CHECKS), "expected A1 through A14 in order")
    output = []
    if card is not None:
        require(card in CHECKS, "unknown card")
    for key, items in cases.items():
        if card is not None and key != card:
            continue
        require([item["kind"] for item in items] == ["positive", "near_miss", "incomplete"],
                "three ordered controls per card required")
        for item in items:
            actual = CHECKS[key](**deepcopy(item["inputs"]))
            expected = item["expect"]
            require("assessment_state" in expected and all(k in actual and actual[k] == v
                    and type(actual[k]) is type(v) for k, v in expected.items()),
                    f"{key} {item['kind']}: {actual} differs from {expected}")
            output.append(dict(card=key, kind=item["kind"], result=actual))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--card", choices=list(CHECKS))
    parser.add_argument("--json", action="store_true", help="show evidence for each finding")
    args = parser.parse_args()
    rows = run_cases(args.card)
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for x in rows:
            print(f"{x['card']:>3}  {x['kind']:<11}  {x['result']['assessment_state']}")

