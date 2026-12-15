"""A bounded resolver for the constructed Pointer of Inference example.

This is a local, immutable-fixture traversal, not a document entailment engine.
It checks identity, expected kind/revision, supplied validity findings, and
exact terminal-source scope. Recorded source bearing is fixture input. It
never turns a traversal outcome into an assessment of the target claim.
"""

from dataclasses import dataclass
from typing import Literal, Mapping
from record_io import load_json

Kind = Literal["memory", "report", "source"]
Validity = Literal["valid", "invalid", "unknown"]
Bearing = Literal["supports", "contradicts", "does_not_address", "undetermined"]
StopReason = Literal[
    "cycle", "budget_exhausted", "unavailable", "identity_mismatch",
    "kind_mismatch", "revision_mismatch", "invalid_record", "validity_unknown",
    "invalid_validity_value", "missing_reference", "question_mismatch",
    "scope_unknown", "out_of_scope", "invalid_relation_value", "source_checked",
]
STOP_REASONS = (
    "cycle", "budget_exhausted", "unavailable", "identity_mismatch",
    "kind_mismatch", "revision_mismatch", "invalid_record", "validity_unknown",
    "invalid_validity_value", "missing_reference", "question_mismatch",
    "scope_unknown", "out_of_scope", "invalid_relation_value", "source_checked",
)
RESOLVER_VERSION = "2.0"


@dataclass(frozen=True)
class Scope:
    product: str
    release: str
    configuration: str


@dataclass(frozen=True)
class Request:
    question_id: str
    scope: Scope


@dataclass(frozen=True)
class Reference:
    target_id: str
    expected_kind: Kind
    expected_revision: str


@dataclass(frozen=True)
class Record:
    record_id: str
    kind: Kind
    revision: str
    validity: Validity
    next_reference: Reference | None = None
    scope: Scope | None = None
    question_id: str | None = None
    recorded_bearing: Bearing = "undetermined"


@dataclass(frozen=True)
class Resolution:
    stop_reason: StopReason
    stopped_at: str
    path: tuple[str, ...]
    lookups: int
    recorded_bearing: Bearing | None = None


def resolve_reference(
    start: Reference,
    records: Mapping[str, Record],
    request: Request,
    *,
    max_lookups: int,
) -> Resolution:
    """Follow one provenance path under a fixed question and scope.

    max_lookups bounds store accesses, including unsuccessful lookups. A cycle
    is recognized before another lookup, so an exhausted budget can still
    expose an already-known repeat. path contains records actually retrieved;
    stopped_at identifies an unread target or repeated reference when relevant.

    The record mapping must not change during the call. Identifiers name fixed
    record revisions; expected_revision makes mismatches visible. Validity
    values summarize checks supplied by the fixture or an external validator.
    Intermediate records provide provenance links only: reaching an applicable
    source does not prove that earlier summaries represented it faithfully.
    """
    if isinstance(max_lookups, bool) or not isinstance(max_lookups, int):
        raise TypeError("max_lookups must be an integer")
    if max_lookups < 0:
        raise ValueError("max_lookups must be nonnegative")

    current = start
    visited: set[str] = set()
    path: list[str] = []
    lookups = 0

    def finish(reason, relation=None):
        return Resolution(reason, current.target_id, tuple(path), lookups, relation)

    while True:
        if current.target_id in visited:
            return finish("cycle")
        if lookups == max_lookups:
            return finish("budget_exhausted")

        lookups += 1
        record = records.get(current.target_id)
        if record is None:
            return finish("unavailable")
        path.append(current.target_id)
        visited.add(current.target_id)

        if record.record_id != current.target_id:
            return finish("identity_mismatch")
        if record.kind != current.expected_kind:
            return finish("kind_mismatch")
        if record.revision != current.expected_revision:
            return finish("revision_mismatch")
        if record.validity == "invalid":
            return finish("invalid_record")
        if record.validity == "unknown":
            return finish("validity_unknown")
        if record.validity != "valid":
            return finish("invalid_validity_value")

        if record.next_reference is not None:
            current = record.next_reference
            continue
        if record.kind != "source":
            return finish("missing_reference")
        if record.question_id != request.question_id:
            return finish("question_mismatch")
        if record.scope is None:
            return finish("scope_unknown")
        if record.scope != request.scope:
            return finish("out_of_scope")
        if record.recorded_bearing not in {
            "supports", "contradicts", "does_not_address", "undetermined"
        }:
            return finish("invalid_relation_value")
        return finish("source_checked", record.recorded_bearing)


def load_scenario(fixture_id, bundle=None):
    """Construct an independent mapping from the actual canonical JSON."""
    bundle = load_json("fixtures/resolver_scenarios.json") if bundle is None else bundle
    if bundle["profile"] != "poai/4" or bundle["resolver_version"] != RESOLVER_VERSION:
        raise ValueError("unsupported fixture profile or resolver version")
    matches = [s for s in bundle["scenarios"] if s["fixture_id"] == fixture_id]
    if len(matches) != 1:
        raise ValueError("fixture_id must identify exactly one immutable scenario")
    result = {}
    for row in matches[0]["records"]:
        values = dict(row)
        if values["next_reference"] is not None:
            values["next_reference"] = Reference(**values["next_reference"])
        if values["scope"] is not None:
            values["scope"] = Scope(**values["scope"])
        record = Record(**values)
        if record.record_id in result:
            raise ValueError("duplicate record identity inside fixture")
        result[record.record_id] = record
    return result


def fixture_records(*, source_release="4", cyclic=False):
    """Compatibility helper for the three canonical constructed scenarios."""
    if source_release not in {"4", "5"}:
        raise ValueError("only the declared release-4/release-5 fixtures are supplied")
    name = "cycle" if cyclic else "applicable-source" if source_release == "5" else "wrong-release"
    return load_scenario(name)


def run_reference(reference, scenarios=None):
    """Adapt a poai/4 JSON reference; reject unsupported checking semantics."""
    if reference.get("profile") != "poai/4" or reference.get("record_type") != "inference_reference":
        raise ValueError("unsupported reference profile or record type")
    if reference.get("validity_rule_id") != "source-scope-v1":
        raise ValueError("unsupported validity rule")
    start = Reference(reference["target_id"], reference["expected_kind"], reference["expected_revision"])
    request = Request(reference["question_id"], Scope(**reference["scope"]))
    return resolve_reference(start, load_scenario(reference["fixture_id"], scenarios), request,
                             max_lookups=reference["max_lookups"])


if __name__ == "__main__":
    import json
    from dataclasses import asdict
    original = load_json("book_records/inference_reference.json")
    others = load_json("fixtures/additional_records.json")["records"]
    for reference in [original] + [r for r in others if r["record_type"] == "inference_reference"]:
        print(json.dumps({"reference_id": reference["reference_id"],
                          "max_lookups": reference["max_lookups"],
                          **asdict(run_reference(reference))}))
