"""Replay the named Appendix B history independently of the records under test.

This is a finite fixture, not a source of authenticated evidence. Replay
constructs the expected record values without reading the six book records.
"""
from pathlib import Path
import argparse
import json
from action_model import (FiniteBuildService, Controller, SERVICE_CONTRACT,
                          BOUND_POSTCONDITION, assess_caller_observation, assess_ledger)
from record_io import PROFILE

HISTORY_ID = "B17-LOOKUP"
CARD_VERSION = "4.0"


def replay_book_history():
    action_id = "BUILD-REQUEST-17"
    action = dict(profile=PROFILE, record_type="logical_action",
                  logical_action_id=action_id, authority_id="AUTH-BUILD-17",
                  source_revision="REV-C8", payload_id="REQUEST-C8-v1",
                  idempotency_key=action_id, postcondition_id=BOUND_POSTCONDITION,
                  service_contract_id=SERVICE_CONTRACT, max_commits=1)
    service = FiniteBuildService()
    controller = Controller(action)
    # Ticks are part of this fixture. A2 is only a counterfactual retry.
    dispatch = controller.send(service, action, 0)
    if not dispatch["invoked"] or dispatch["additional_invocations"] != 1:
        raise ValueError("the book history requires one accepted send")
    invocation = service.invocations[0]
    attempt = dict(profile=PROFILE, record_type="action_attempt", attempt_id="A1",
                   logical_action_id=invocation["logical_action_id"],
                   payload_id=invocation["payload_id"], source_revision=invocation["source_revision"],
                   idempotency_key=invocation["idempotency_key"], sent_at=invocation["at"])
    operation_id = dispatch["operation_id"]
    service.commit(operation_id, 1)
    # The caller does not receive a reply. Its observation cannot use private state.
    service.at(2)
    timeout = dict(profile=PROFILE, record_type="action_observation",
                   observation_id="OBS-TIMEOUT-A1", logical_action_id=action_id,
                   attempt_id=attempt["attempt_id"], boundary="caller", event="timeout",
                   observed_at=service.clock, event_at=service.clock, service_operation_id=None,
                   job_id=None, source_revision=None, payload_id=None)
    local = assess_caller_observation(timeout)

    def finding(key, tick, observations, parent, method, scope, result):
        return dict(profile=PROFILE, record_type="action_assessment", assessment_id=key,
                    pattern_id="A8", pattern_version=CARD_VERSION, history_id=HISTORY_ID,
                    as_of=tick, logical_action_id=action_id,
                    postcondition_id=action["postcondition_id"], assessment_state=result["assessment_state"],
                    observation_ids=[o["observation_id"] for o in observations],
                    predecessor_assessment_id=parent, method_id=method, verification_scope=scope,
                    all_effect_count=result["all_effect_count"],
                    matching_effect_count=result["matching_effect_count"])

    first = finding("assessment-action-1", service.clock, [timeout], None,
                    "caller-observation-v1", "caller-view-only", local)
    service.at(3)
    result = assess_ledger(service, action)
    jobs = service.authoritative_jobs(action_id)
    if len(jobs) != 1 or jobs[0].operation_id != operation_id:
        raise ValueError("the canonical history requires the one operation dispatched at tick zero")
    job = jobs[0]
    op = service.operations[operation_id]
    if op.job_id != job.job_id or op.accepted_at != attempt["sent_at"]:
        raise ValueError("inconsistent receipt or acceptance")
    observed = dict(profile=PROFILE, record_type="action_observation", observation_id="OBS-COMMIT-301",
                    logical_action_id=op.logical_action_id, attempt_id=attempt["attempt_id"],
                    boundary="service_operation", event="committed", observed_at=service.clock,
                    event_at=job.committed_at, service_operation_id=job.operation_id,
                    job_id=job.job_id, source_revision=op.source_revision, payload_id=op.payload_id)
    later = finding("assessment-action-2", service.clock, [timeout, observed], first["assessment_id"],
                    "effect-ledger-v1", "finite-ledger-complete", result)
    return dict(logical_action=action, action_attempt=attempt, timeout_observation=timeout,
                commit_observation=observed, action_assessment_timeout=first,
                action_assessment_verified=later)


def compare_book_history(documents):
    """Match the named example, not every possible action, to its replay."""
    expected = replay_book_history()
    supplied = {n: v for n, v in documents}
    for name, record in expected.items():
        key = "book_records/" + name + ".json"
        actual = supplied.get(key)
        if actual != record:
            different = sorted(k for k in record if actual is None or actual.get(k) != record[k])
            raise ValueError(f"{HISTORY_ID}: {name} differs from replay in {different}")
    return {"history_id": HISTORY_ID, "compared": list(expected),
            "all_effect_count": expected["action_assessment_verified"]["all_effect_count"],
            "matching_effect_count": expected["action_assessment_verified"]["matching_effect_count"]}


def history_controls():
    """Compare snapshots. Direct acceptance at expiry bypasses the controller by design."""
    action = replay_book_history()["logical_action"]
    service = FiniteBuildService()
    service.commit(service.accept(action, 0), 1)
    def snapshot():
        return dict(tick=service.clock, pending=[op.operation_id for op in service.operations.values()
                    if op.logical_action_id == action["logical_action_id"] and op.job_id is None],
                    **assess_ledger(service, action))
    denied = Controller(action).send(service, action, 10)
    once = snapshot()
    second = service.accept(dict(action, payload_id="REQUEST-C8-v2"), 10)
    pending = snapshot()
    service.commit(second, 11)
    return {"guarded_send": denied, "one_job": once, "one_pending": pending,
            "second_payload_committed": snapshot()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="New folder for the six replayed JSON records")
    args = parser.parse_args()
    records = replay_book_history()
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
        for name, record in records.items():
            (args.export/(name+".json")).write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"history": HISTORY_ID, "records": records, "controls": history_controls()}, indent=2))
