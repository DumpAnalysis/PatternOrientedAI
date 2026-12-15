"""Finite build-service model with separate acceptance, commitment and evidence.

Contract finite-build-v2: one sequentially applied event is atomic. A key is
bound to the full (logical action, payload, source revision) tuple on acceptance
and retained for the declared positive number of ticks, including a pending
operation. The canonical schedules use ten ticks. At tick >= expiry the key
can be reused. Commitment creates one job per operation. The durable operation
and invocation ledgers are complete for this finite model; secondary listings
lag. Controller.send consumes the retry verdict before any accept call.
These are stipulated model properties, not measurements of a remote service.
"""
from dataclasses import dataclass
from record_io import load_json

SERVICE_CONTRACT = "finite-build-v2"
BOUND_POSTCONDITION = "one-bound-build"


@dataclass(frozen=True)
class Job:
    job_id: str
    operation_id: str
    logical_action_id: str
    payload_id: str
    source_revision: str
    committed_at: int
    visible_at: int


@dataclass
class Operation:
    operation_id: str
    logical_action_id: str
    payload_id: str
    source_revision: str
    accepted_at: int
    expires_at: int
    job_id: str | None = None


class FiniteBuildService:
    def __init__(self, *, retention_ticks=10, visibility_lag=5):
        if type(retention_ticks) is not int or retention_ticks <= 0:
            raise ValueError("retention_ticks must be a positive integer")
        if type(visibility_lag) is not int or visibility_lag < 0:
            raise ValueError("visibility_lag must be a nonnegative integer")
        self.retention_ticks = retention_ticks
        self.visibility_lag = visibility_lag
        self.keys = {}
        self.operations = {}
        self.jobs = []
        self.clock = 0
        self.accept_calls = 0
        self.invocations = []

    def at(self, tick):
        if type(tick) is not int or tick < self.clock:
            raise ValueError("model ticks must be nondecreasing nonnegative integers")
        self.clock = tick

    def accept(self, action, tick):
        """Atomic key comparison and pending-operation creation."""
        self.at(tick)
        self.accept_calls += 1
        self.invocations.append({"at": tick, "logical_action_id": action["logical_action_id"],
                                 "payload_id": action["payload_id"],
                                 "source_revision": action["source_revision"],
                                 "idempotency_key": action["idempotency_key"]})
        key = action["idempotency_key"]
        prior = self.keys.get(key)
        if prior is not None and tick >= self.operations[prior].expires_at:
            del self.keys[key]
            prior = None
        if prior is not None:
            op = self.operations[prior]
            bound = (op.logical_action_id, op.payload_id, op.source_revision)
            requested = (action["logical_action_id"], action["payload_id"], action["source_revision"])
            if requested != bound:
                raise ValueError("same key with changed bound content")
            return op.operation_id
        oid = "OP-" + str(301 + len(self.operations))
        op = Operation(oid, action["logical_action_id"], action["payload_id"],
                       action["source_revision"], tick, tick + self.retention_ticks)
        self.operations[oid] = op
        self.keys[key] = oid
        return oid

    def commit(self, operation_id, tick):
        """Commit once per operation; retries can recover the same job identity."""
        self.at(tick)
        op = self.operations[operation_id]
        if op.job_id is not None:
            return op.job_id
        jid = "JOB-" + str(301 + len(self.jobs))
        self.jobs.append(Job(jid, operation_id, op.logical_action_id, op.payload_id,
                            op.source_revision, tick, tick + self.visibility_lag))
        op.job_id = jid
        return jid

    def secondary_listing(self, tick):
        self.at(tick)
        return [j for j in self.jobs if j.visible_at <= tick]

    def authoritative_jobs(self, logical_action_id):
        return [j for j in self.jobs if j.logical_action_id == logical_action_id]


class Controller:
    """Conservative check-and-send boundary for one trusted logical action.

    The action is copied at construction. Its identifiers denote immutable
    fixture values. This controller does not authenticate the supplying path;
    the separate authorization example checks the trusted grant's scope.
    """
    def __init__(self, action, *, first_sent_at=0, guaranteed_retention=10):
        if type(first_sent_at) is not int or first_sent_at < 0:
            raise ValueError("first_sent_at must be a nonnegative integer")
        if type(guaranteed_retention) is not int or guaranteed_retention <= 0:
            raise ValueError("guaranteed_retention must be a positive integer")
        if action["service_contract_id"] != SERVICE_CONTRACT:
            raise ValueError("unsupported finite service contract")
        if action["postcondition_id"] != BOUND_POSTCONDITION:
            raise ValueError("unsupported finite postcondition")
        if type(action["max_commits"]) is not int or action["max_commits"] != 1:
            raise ValueError("this controller requires the one-commit contract")
        self.bound = dict(action)
        self.first_sent_at = first_sent_at
        self.guaranteed_retention = guaranteed_retention
        self.retry_deadline = first_sent_at + guaranteed_retention

    def retry_gate(self, candidate, tick):
        if type(tick) is not int or tick < self.first_sent_at:
            raise ValueError("send tick precedes the declared first attempt")
        fields = ("logical_action_id", "payload_id", "source_revision", "idempotency_key",
                  "authority_id", "service_contract_id", "postcondition_id", "max_commits")
        if any(candidate[f] != self.bound[f] for f in fields):
            return "retry_rejected_payload"
        if tick >= self.retry_deadline:
            return "retry_rejected_expired"
        return "retry_allowed"

    def send(self, service, candidate, tick):
        """Invoke only after an allowed verdict; return the observed call count.

        This finite wrapper is the sole dispatch path used by run_schedule.
        Retention is an explicit assumption: a controller cannot claim a
        guarantee longer than the supplied service's configured retention.
        """
        if self.guaranteed_retention > service.retention_ticks:
            raise ValueError("controller retention exceeds the service guarantee")
        service.at(tick)
        before = service.accept_calls
        verdict = self.retry_gate(candidate, tick)
        operation_id = None
        if verdict == "retry_allowed":
            operation_id = service.accept(candidate, tick)
        return {"retry_gate": verdict, "invoked": operation_id is not None,
                "operation_id": operation_id,
                "additional_invocations": service.accept_calls - before}


def assess_ledger(service, action):
    """Check one complete bound effect, following its operation and payload.

    The postcondition includes the logical action, immutable payload identity,
    source revision, and cardinality. A receipt alone cannot establish this
    result; the complete finite ledger and operation bindings are assumed.
    """
    if action["postcondition_id"] != BOUND_POSTCONDITION:
        raise ValueError("unsupported finite postcondition")
    jobs = service.authoritative_jobs(action["logical_action_id"])
    missing_operation = any(j.operation_id not in service.operations for j in jobs)
    matching = [j for j in jobs if j.operation_id in service.operations
                and j.source_revision == action["source_revision"]
                and j.payload_id == action["payload_id"]
                and service.operations[j.operation_id].logical_action_id == action["logical_action_id"]
                and service.operations[j.operation_id].source_revision == action["source_revision"]
                and service.operations[j.operation_id].payload_id == action["payload_id"]
                and service.operations[j.operation_id].job_id == j.job_id]
    if len(jobs) == 1 and len(matching) == 1:
        state = "supported"
    elif len(jobs) > 1 or (not missing_operation and len(jobs) != len(matching)):
        state = "refuted"
    else:
        state = "unresolved"
    return {"assessment_state": state,
            "matching_effect_count": None if missing_operation else len(matching),
            "all_effect_count": len(jobs), "job_ids": [j.job_id for j in jobs]}


def assess_caller_observation(observation):
    """The local timeout alone cannot decide whether a remote commit occurred."""
    if observation.get("boundary") != "caller" or observation.get("event") != "timeout":
        raise ValueError("this finite caller checker accepts only a timeout observation")
    return {"assessment_state": "unresolved", "matching_effect_count": None, "all_effect_count": None}


def run_schedule(schedule_id, *, action=None, spec=None):
    action = load_json("book_records/logical_action.json") if action is None else action
    spec = load_json("fixtures/action_schedules.json") if spec is None else spec
    if schedule_id not in {s["schedule_id"] for s in spec["schedules"]}:
        raise ValueError("unknown finite fault schedule")
    if spec["service_contract_id"] != SERVICE_CONTRACT or action["service_contract_id"] != SERVICE_CONTRACT:
        raise ValueError("action and schedule must use the declared service contract")
    service = FiniteBuildService(retention_ticks=spec["retention_ticks"])
    controller = Controller(action, guaranteed_retention=spec["retention_ticks"])
    trace = []
    gate = "retry_allowed"
    empty_secondary_observed = False
    initial = None
    private_at_timeout = None
    dispatches = []

    def dispatch(candidate, tick, attempt_id):
        result = controller.send(service, candidate, tick)
        dispatches.append({"attempt_id": attempt_id, **result})
        return result

    def initial_send(tick=0):
        result = dispatch(action, tick, "A1")
        if not result["invoked"]:
            raise ValueError("canonical initial dispatch was denied")
        return result["operation_id"]

    def observe_timeout():
        nonlocal initial, private_at_timeout
        initial = assess_caller_observation({"boundary": "caller", "event": "timeout"})
        # This snapshot belongs to the test designer, not the caller's evidence.
        private_at_timeout = {"accepted_operations": len(service.operations),
                              "committed_jobs": len(service.jobs)}

    if schedule_id == "before_acceptance":
        trace.append("A1 lost before acceptance; caller times out")
        observe_timeout()
        sent = dispatch(action, 1, "A2")
        gate = sent["retry_gate"]
        if sent["invoked"]:
            service.commit(sent["operation_id"], 2)
        else:
            trace.append("retry denied; no operation was accepted")
    elif schedule_id == "after_acceptance":
        oid = initial_send()
        trace.append("A1 accepted but pending; caller times out")
        observe_timeout()
        sent = dispatch(action, 1, "A2")
        gate = sent["retry_gate"]
        if sent["invoked"] and sent["operation_id"] != oid:
            raise AssertionError("same-key pending operation was duplicated")
        if not sent["invoked"]:
            trace.append("retry denied; the original pending operation can still commit")
        service.commit(oid, 2)
    elif schedule_id == "after_commitment":
        oid = initial_send()
        service.commit(oid, 1)
        trace.append("JOB-301 committed; A1 reply lost")
        observe_timeout()
        sent = dispatch(action, 2, "A2")
        gate = sent["retry_gate"]
        if sent["invoked"]:
            service.commit(sent["operation_id"], 2)
        else:
            trace.append("retry denied; complete operation ledger consulted")
    elif schedule_id == "key_expiry":
        oid = initial_send()
        service.commit(oid, 1)
        observe_timeout()
        trace.append("A1 reply lost; retry considered at exact expiry tick")
        sent = dispatch(action, controller.retry_deadline, "A2")
        gate = sent["retry_gate"]
        if sent["invoked"]:
            raise AssertionError("an expired retry must not be dispatched")
        trace.append("automatic retry stopped; complete operation ledger consulted")
    elif schedule_id == "concurrent_retries":
        first = initial_send()
        sent = dispatch(action, 0, "A2")
        gate = sent["retry_gate"]
        observe_timeout()
        trace.append("A1/A2 acceptance events interleaved before commitment")
        service.commit(first, 1)
        if sent["invoked"]:
            service.commit(sent["operation_id"], 1)
    elif schedule_id == "delayed_visibility":
        oid = initial_send()
        service.commit(oid, 1)
        observe_timeout()
        empty_secondary_observed = service.secondary_listing(2) == []
        trace.append("empty lagging listing is not used as proof of noncommitment")
        gate = "authoritative_lookup"
    elif schedule_id == "changed_payload":
        oid = initial_send()
        service.commit(oid, 1)
        observe_timeout()
        changed = dict(action, payload_id="REQUEST-C8-v2")
        sent = dispatch(changed, 2, "A2")
        gate = sent["retry_gate"]
        if sent["invoked"]:
            raise AssertionError("a changed payload must not be dispatched")
        trace.append("A2 changes bound input and is rejected before a service call")
    result = assess_ledger(service, action)
    result.update(schedule_id=schedule_id, initial_caller_assessment=initial["assessment_state"],
                  private_state_at_timeout=private_at_timeout,
                  retry_gate=gate, accept_calls=service.accept_calls,
                  dispatches=dispatches,
                  empty_secondary_observed=empty_secondary_observed, trace=trace)
    return result


def expiry_counterexample():
    """A deliberately unguarded retry can duplicate after retention expires."""
    action = load_json("book_records/logical_action.json")
    service = FiniteBuildService()
    service.commit(service.accept(action, 0), 1)
    service.commit(service.accept(action, 10), 11)
    return assess_ledger(service, action)


if __name__ == "__main__":
    import json
    for row in load_json("fixtures/action_schedules.json")["schedules"]:
        print(json.dumps(run_schedule(row["schedule_id"]), sort_keys=True))
    print(json.dumps({"unguarded_expiry_counterexample": expiry_counterexample()}, sort_keys=True))
