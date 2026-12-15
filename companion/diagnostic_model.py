"""restricted-wait-cycle/3: a scoped, finite diagnostic consistency check.

The declared process, claimed members, waits and ownership cover one closed
interval. Locks are blocking, exclusive and released only by an owner that can
progress. A same-capture release or resumption of a claimed dependency conflicts
with a claim that those waits persist throughout that interval. A successful release by a different actor contradicts exclusive ownership.
The thread is the actor for work, release and resumption. A response names
its beneficiary, so it is contextual evidence only. This is
not a debugger, authenticated capture or proof of arbitrary-program deadlock.
"""
from record_io import load_json

CHECKER_ID = "restricted-wait-cycle/3"
PROGRESS_EVENTS = {"response_completed", "lock_released", "thread_resumed", "work_completed"}
PROGRESS_FIELDS = {"event_id", "capture_id", "process_id", "event_at", "event", "thread", "resource"}


def _identifier(value):
    return isinstance(value, str) and bool(value)


def assess_capture(capture):
    """Assess the exact claimed member set in the stated finite interval."""
    # Validate scope and event identities before drawing any conclusion.
    for key in ("capture_id", "process_id"):
        if not _identifier(capture[key]):
            raise ValueError("capture and process identifiers are required")
    start, end = capture["interval_start"], capture["interval_end"]
    if type(start) is not int or type(end) is not int or start < 0 or end < start:
        raise ValueError("capture interval must be nonnegative and ordered")
    members = capture["claim_threads"]
    if (not isinstance(members, list) or not members or any(not _identifier(x) for x in members)
            or len(set(members)) != len(members)):
        raise ValueError("claimed cycle members must be nonempty unique identifiers")
    member_set = set(members)
    escapes = capture["escape_threads"]
    if (not isinstance(escapes, list) or any(not _identifier(x) for x in escapes)
            or len(set(escapes)) != len(escapes)):
        raise ValueError("escape threads must be unique identifiers")
    owners = {}
    for record in capture["ownership"]:
        if set(record) != {"resource", "owner"} or not all(_identifier(v) for v in record.values()):
            raise ValueError("invalid ownership record")
        if record["resource"] in owners:
            raise ValueError("resource has multiple owner records")
        owners[record["resource"]] = record["owner"]
    waits = {}
    for record in capture["waits"]:
        if set(record) != {"thread", "resource"} or not all(_identifier(v) for v in record.values()):
            raise ValueError("invalid wait record")
        if record["thread"] in waits:
            raise ValueError("thread has multiple blocking wait records")
        waits[record["thread"]] = record["resource"]
    seen_events = set()
    relevant = []
    inconsistent = []
    ignored = []
    claimed_resources = {waits[t] for t in members if t in waits}
    for event in capture["external_progress"]:
        if (not isinstance(event, dict) or set(event) != PROGRESS_FIELDS
                or any(not _identifier(event[k]) for k in PROGRESS_FIELDS - {"event_at"})
                or type(event["event_at"]) is not int or event["event_at"] < 0
                or event["event"] not in PROGRESS_EVENTS):
            raise ValueError("invalid structured progress event")
        if event["event_id"] in seen_events:
            raise ValueError("duplicate progress event identity")
        seen_events.add(event["event_id"])
        if event["capture_id"] != capture["capture_id"]:
            reason = "different_capture"
        elif event["process_id"] != capture["process_id"]:
            reason = "different_process"
        elif not start <= event["event_at"] <= end:
            reason = "outside_interval"
        elif (event["event"] == "lock_released" and event["resource"] in claimed_resources
              and event["resource"] in owners and owners[event["resource"]] != event["thread"]):
            inconsistent.append(event["event_id"])
            relevant.append(event["event_id"])
            continue
        elif (event["event"] in {"thread_resumed", "work_completed", "lock_released"}
              and event["thread"] in member_set):
            relevant.append(event["event_id"])
            continue
        else:
            reason = "not_claimed_dependency_progress"
        ignored.append({"event_id": event["event_id"], "reason": reason})
    details = {"checker_id": CHECKER_ID, "capture_id": capture["capture_id"],
               "process_id": capture["process_id"], "claim_threads": list(members),
               "interval_start": start, "interval_end": end,
               "inconsistent_releases": inconsistent, "relevant_progress": relevant, "ignored_progress": ignored,
               "scope": "declared process and closed interval"}

    def result(state, reason, **extra):
        return {"assessment_state": state, "reason": reason, **details, **extra}

    if not capture["complete_capture"]:
        return result("unresolved", "capture_incomplete")
    if not capture["exclusive_owner_released"] or not capture["release_requires_owner_progress"]:
        return result("inapplicable", "lock_semantics_outside_model")
    if inconsistent:
        return result("unresolved", "release_inconsistent_with_ownership")
    graph = {}
    for thread in members:
        if thread not in waits:
            continue
        owner = owners.get(waits[thread])
        if owner is None:
            return result("unresolved", "owner_unobserved")
        graph[thread] = owner
    # A complete capture with a missing member wait has no cycle of the exact
    # claimed members. An unrelated cycle elsewhere cannot satisfy this claim.
    node = sorted(member_set)[0]
    path = []
    while node in member_set and node not in path:
        path.append(node)
        node = graph.get(node)
    cycle = None
    if node in path:
        candidate = path[path.index(node):] + [node]
        if set(candidate[:-1]) == member_set:
            cycle = candidate
    if cycle:
        if relevant:
            return result("unresolved", "conflicting_progress_in_interval", cycle=cycle)
        relevant_escapes = sorted(member_set.intersection(escapes))
        if relevant_escapes:
            return result("inapplicable", "known_timeout_or_escape", cycle=cycle,
                          relevant_escapes=relevant_escapes)
        return result("supported", "restricted_closed_cycle", cycle=cycle,
                      ignored_escapes=sorted(set(escapes) - member_set))
    if relevant:
        return result("refuted", "observed_progress_no_closed_cycle")
    return result("refuted", "no_closed_cycle_in_capture")


if __name__ == "__main__":
    import json
    for capture in load_json("fixtures/diagnostic_cases.json")["cases"]:
        print(json.dumps(assess_capture(capture)))
