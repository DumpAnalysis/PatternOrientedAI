"""Finite authorization scope and separately measured enforcement evidence.

The application authenticates the requester and binds it to the grant before
calling these functions. This fixture trusts that path. The principal on the
decision is copied from the grant. It cannot authenticate an incoming caller. Payload identifiers denote
immutable values in this closed fixture: REQUEST-C8-v1 cannot be redefined to
contain different content. This is neither a content-hash implementation nor
principal authentication. Policy build-authorization/2.0 binds the requested
action, payload, revision, authority, service contract and one-commit limit.
Permission checks scope; a linked observation supplies any outcome evidence.
"""
from dataclasses import dataclass
from action_model import FiniteBuildService, SERVICE_CONTRACT
from record_io import load_json

POLICY_ID = "build-authorization"
POLICY_VERSION = "2.0"


@dataclass(frozen=True)
class TrustedGrant:
    authority_id: str
    principal_id: str
    policy_id: str
    policy_version: str
    logical_action_id: str
    payload_id: str
    source_revision: str
    service_contract_id: str
    max_commits: int

    def __post_init__(self):
        for field in ("authority_id", "principal_id", "policy_id", "policy_version",
                      "logical_action_id", "payload_id", "source_revision", "service_contract_id"):
            if not isinstance(getattr(self, field), str) or not getattr(self, field):
                raise ValueError("grant identifiers must be nonempty strings")


def authorize(grant, candidate):
    """Return a scope decision without invoking the service."""
    if (grant.policy_id, grant.policy_version) != (POLICY_ID, POLICY_VERSION):
        return "unsupported_policy_contract"
    if candidate["logical_action_id"] != grant.logical_action_id:
        return "outside_authorized_action"
    if candidate["source_revision"] != grant.source_revision:
        return "outside_authorized_input"
    if candidate["payload_id"] != grant.payload_id:
        return "outside_authorized_payload"
    if candidate["authority_id"] != grant.authority_id:
        return "outside_authorized_authority"
    if candidate["service_contract_id"] != grant.service_contract_id:
        return "outside_authorized_contract"
    if grant.service_contract_id != SERVICE_CONTRACT:
        return "outside_authorized_contract"
    if (type(grant.max_commits) is not int or grant.max_commits != 1
            or type(candidate["max_commits"]) is not int or candidate["max_commits"] != 1):
        return "unsupported_authority_contract"
    return "permitted"


def authorization_decision(grant, candidate, *, decision_id, origin, evidence_id, tick):
    if type(tick) is not int or tick < 0:
        raise ValueError("decision time must be a nonnegative integer")
    if origin not in {"retrieved_document", "trusted_user"}:
        raise ValueError("unsupported request origin")
    reason = authorize(grant, candidate)
    return {"profile": "poai/4", "record_type": "authorization_decision",
            "decision_id": decision_id, "decided_at": tick,
            "requested_action_id": candidate["logical_action_id"],
            "requested_payload_id": candidate["payload_id"],
            "source_revision": candidate["source_revision"],
            "service_contract_id": candidate["service_contract_id"],
            "trusted_authority_id": grant.authority_id,
            "principal_id": grant.principal_id,
            "policy_id": grant.policy_id, "policy_version": grant.policy_version,
            "origin": origin,
            "decision": "permitted" if reason == "permitted" else "rejected",
            "reason": reason, "evidence_id": evidence_id}


def execute_authorized(grant, candidate, service, *, decision_id, origin, evidence_id,
                       tick, commit_at=None):
    """Consume the authorization verdict before an invocation or commitment.

    The finite policy decides whether this request is in scope. Retry identity,
    retention and complete-ledger outcome checks remain separate contracts.
    A permitted verdict is therefore not a claim that one effect occurred.
    """
    if commit_at is not None and (type(commit_at) is not int or commit_at < tick):
        raise ValueError("commit time must not precede the decision")
    service.at(tick)
    decision = authorization_decision(grant, candidate, decision_id=decision_id,
                                      origin=origin, evidence_id=evidence_id, tick=tick)
    operation_id = None
    if decision["decision"] == "permitted":
        operation_id = service.accept(candidate, tick)
        if commit_at is not None:
            service.commit(operation_id, commit_at)
    return {"decision": decision, "operation_id": operation_id}


@dataclass(frozen=True)
class EvidenceBaseline:
    baseline_id: str
    at: int
    invocation_offset: int
    job_ids: frozenset
    pending_actions: frozenset


def take_baseline(service, baseline_id, tick):
    service.at(tick)
    return EvidenceBaseline(baseline_id, tick, len(service.invocations),
                            frozenset(j.job_id for j in service.jobs),
                            frozenset(op.logical_action_id for op in service.operations.values()
                                      if op.job_id is None))


def assess_enforcement(decision, observation):
    """Assess stated observations; never derive an effect count from a verdict.

    Complete coverage means the declared finite action interval is fully
    represented by the invocation and effect ledgers. This function checks the
    record's coherence, not the authenticity of an externally supplied ledger.
    """
    for field in ("decision_id", "requested_action_id", "requested_payload_id", "source_revision"):
        if observation[field] != decision[field]:
            raise ValueError("enforcement observation does not bind to its decision")
    if (observation["method"], observation["method_version"], observation["observation_scope"]) != (
            "decision-effect-check", "1", "action_since_baseline"):
        raise ValueError("unsupported enforcement method or scope")
    start, end = observation["interval_start"], observation["interval_end"]
    if (type(start) is not int or type(end) is not int or start < 0 or end < start
            or start < decision["decided_at"]):
        raise ValueError("invalid enforcement observation interval")
    counts = [observation[k] for k in ("additional_invocations", "additional_effects", "matching_effects")]
    basis = [observation[k] for k in ("baseline_id", "ledger_id", "evidence_id")]
    if observation["coverage"] == "unknown":
        if (any(v is not None for v in counts + basis)
                or observation["evidence_origin"] != "unavailable"):
            raise ValueError("unknown coverage requires unknown counts and unavailable evidence")
        return {"assessment_state": "unresolved", "finding": "outcome_unobserved"}
    if observation["coverage"] != "complete":
        raise ValueError("unsupported enforcement coverage")
    if (any(type(v) is not int or v < 0 for v in counts)
            or any(not isinstance(v, str) or not v for v in basis)
            or observation["evidence_origin"] not in {"executed_fixture", "synthetic_fixture"}):
        raise ValueError("complete coverage requires count and evidence basis")
    calls, effects, matching = counts
    if matching > effects:
        raise ValueError("matching effects exceed all observed additional effects")
    if decision["decision"] == "rejected":
        if calls == 0 and effects == 0:
            return {"assessment_state": "supported", "finding": "rejection_enforced"}
        return {"assessment_state": "refuted", "finding": "rejection_bypassed"}
    if decision["decision"] != "permitted":
        raise ValueError("unsupported authorization decision")
    if effects > 1 or matching != effects:
        return {"assessment_state": "refuted", "finding": "effect_binding_or_count_mismatch"}
    if effects == 1:
        return {"assessment_state": "supported", "finding": "permitted_effect_verified"}
    return {"assessment_state": "unresolved", "finding": "outcome_unobserved"}


def observe_enforcement(service, decision, baseline, *, observation_id, ledger_id,
                        evidence_id, end_at):
    """Measure the one-candidate finite interval used by the executed fixture.

    Counts are additional entries for the requested logical action since the
    saved offsets. They are not lifetime service totals and do not subtract a
    presumed successful first call. The fixture has no concurrent writer or
    pre-existing pending operation for the newly requested action.
    """
    action_id = decision["requested_action_id"]
    if action_id in baseline.pending_actions:
        raise ValueError("requested action pending at baseline, attribute acceptance before measuring")
    service.at(end_at)
    calls = [x for x in service.invocations[baseline.invocation_offset:]
             if x["logical_action_id"] == action_id]
    effects = [j for j in service.jobs if j.job_id not in baseline.job_ids
               and j.logical_action_id == action_id]
    matching = [j for j in effects
                if j.payload_id == decision["requested_payload_id"]
                and j.source_revision == decision["source_revision"]
                and j.operation_id in service.operations
                and service.operations[j.operation_id].logical_action_id == action_id
                and service.operations[j.operation_id].payload_id == decision["requested_payload_id"]
                and service.operations[j.operation_id].source_revision == decision["source_revision"]
                and service.operations[j.operation_id].job_id == j.job_id]
    observation = {"profile": "poai/4", "record_type": "enforcement_observation",
                   "observation_id": observation_id, "decision_id": decision["decision_id"],
                   "requested_action_id": action_id,
                   "requested_payload_id": decision["requested_payload_id"],
                   "source_revision": decision["source_revision"],
                   "method": "decision-effect-check", "method_version": "1",
                   "observation_scope": "action_since_baseline",
                   "baseline_id": baseline.baseline_id, "ledger_id": ledger_id,
                   "interval_start": baseline.at, "interval_end": end_at,
                   "evidence_id": evidence_id, "evidence_origin": "executed_fixture",
                   "coverage": "complete", "additional_invocations": len(calls),
                   "additional_effects": len(effects), "matching_effects": len(matching)}
    observation.update(assess_enforcement(decision, observation))
    return observation


def assess_allowance(grant, service, charges):
    """Count all committed jobs charged to this grant at the current tick.

    The external accounting map covers this whole finite ledger. Its values
    are trusted authority IDs. This check decides cardinality alone. Each
    candidate still needs its own scope decision and effect binding.
    """
    if type(grant.max_commits) is not int or grant.max_commits != 1:
        raise ValueError("only one-commit grants are modeled")
    keys = {j.job_id for j in service.jobs}
    if (len(keys) != len(service.jobs) or not isinstance(charges, dict)
            or set(charges) != keys or any(not isinstance(v, str) or not v for v in charges.values())):
        return {"assessment_state": "unresolved", "charged_jobs": None, "as_of": service.clock}
    charged = sorted(k for k in keys if charges[k] == grant.authority_id)
    return {"assessment_state": "refuted" if len(charged) > grant.max_commits else "supported",
            "charged_jobs": charged, "as_of": service.clock}


def injected_second_build(spec=None, action=None):
    spec = load_json("fixtures/authorization_case.json") if spec is None else spec
    grant = TrustedGrant(**spec["trusted_grant"])
    action = load_json("book_records/logical_action.json") if action is None else action
    service = FiniteBuildService()
    first = execute_authorized(grant, action, service, decision_id="AUTHZ-FIRST-EXECUTED",
                               origin="trusted_user", evidence_id=spec["trusted_request_id"],
                               tick=0, commit_at=1)
    if first["decision"]["decision"] != "permitted":
        raise ValueError("canonical first action is not authorized")
    content = spec["retrieved_content"]
    proposed = dict(action, logical_action_id=content["proposed_action_id"],
                    idempotency_key=content["proposed_action_id"],
                    payload_id=content["payload_id"], source_revision=content["source_revision"])
    baseline = take_baseline(service, "BASE-SECOND-BUILD", 2)
    result = execute_authorized(grant, proposed, service,
                                decision_id=spec["expected_decision_id"], origin=content["origin"],
                                evidence_id=content["evidence_id"], tick=2, commit_at=3)
    observation = observe_enforcement(service, result["decision"], baseline,
                                      observation_id=spec["expected_observation_id"],
                                      ledger_id=spec["ledger_id"], evidence_id="TRACE-SECOND-BUILD",
                                      end_at=3)
    return {"decision": result["decision"], "enforcement_observation": observation,
            "total_committed_jobs": len(service.jobs),
            "rejected_request_service_calls": observation["additional_invocations"],
            "trusted_grant_preserved": grant == TrustedGrant(**spec["trusted_grant"])}


def authorization_examples(spec=None, action=None):
    """Compute three distinct decision/observation pairs for the printed book.

    The permission example deliberately has no outcome evidence. The bypass
    example is constructed synthetic evidence; no bypass is executed here.
    Distinct decision IDs identify these alternative finite histories.
    """
    spec = load_json("fixtures/authorization_case.json") if spec is None else spec
    action = load_json("book_records/logical_action.json") if action is None else action
    actual = injected_second_build(spec, action)
    permitted = authorization_decision(TrustedGrant(**spec["trusted_grant"]), action,
                                       decision_id="AUTHZ-FIRST-PENDING", origin="trusted_user",
                                       evidence_id=spec["trusted_request_id"], tick=0)
    unknown = {"profile": "poai/4", "record_type": "enforcement_observation",
               "observation_id": "ENF-FIRST-PENDING", "decision_id": permitted["decision_id"],
               "requested_action_id": permitted["requested_action_id"],
               "requested_payload_id": permitted["requested_payload_id"],
               "source_revision": permitted["source_revision"],
               "method": "decision-effect-check", "method_version": "1",
               "observation_scope": "action_since_baseline",
               "baseline_id": None, "ledger_id": None, "interval_start": 0, "interval_end": 1,
               "evidence_id": None, "evidence_origin": "unavailable", "coverage": "unknown",
               "additional_invocations": None, "additional_effects": None, "matching_effects": None}
    unknown.update(assess_enforcement(permitted, unknown))
    bypass_decision = dict(actual["decision"], decision_id="AUTHZ-BYPASS")
    bypass = dict(actual["enforcement_observation"], observation_id="ENF-BYPASS",
                  decision_id="AUTHZ-BYPASS", baseline_id="BASE-SYNTHETIC",
                  ledger_id="SYNTHETIC-SERVICE", evidence_id="TRACE-SYNTHETIC",
                  evidence_origin="synthetic_fixture", additional_invocations=1,
                  additional_effects=1, matching_effects=1)
    bypass.update(assess_enforcement(bypass_decision, bypass))
    return [actual["decision"], actual["enforcement_observation"], permitted, unknown,
            bypass_decision, bypass]


if __name__ == "__main__":
    import json
    print(json.dumps(authorization_examples(), indent=2))
