"""Structural and cross-record checks for this finite poai/4 profile.

The standard-library structural checker implements ONLY the keywords used in
the shipped schema. It is not a general Draft 2020-12 JSON Schema engine.
`--jsonschema` additionally uses the optional jsonschema development package
to check the schema against its metaschema and every canonical document.
Neither layer authenticates evidence or proves a checking policy appropriate.
"""
from dataclasses import asdict
import json
import re
from record_io import ROOT, canonical_documents, load_json

SUPPORTED = {"$schema", "$id", "title", "description", "$defs", "$ref", "type",
             "const", "enum", "minLength", "pattern", "minimum", "minItems",
             "properties", "required", "additionalProperties", "items",
             "oneOf", "anyOf", "allOf", "if", "then", "else"}


def json_equal(left, right):
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def structure_errors(value, schema=None):
    root = load_json("schema/poai-4.schema.json") if schema is None else schema

    def check(v, rule, path):
        unknown = set(rule) - SUPPORTED
        if unknown:
            raise ValueError(f"unsupported schema keywords: {sorted(unknown)}")
        errors = []
        if "$ref" in rule:
            pointer = rule["$ref"]
            if not pointer.startswith("#/$defs/"):
                raise ValueError("only local profile definitions are supported")
            errors += check(v, root["$defs"][pointer[len("#/$defs/"):]], path)
        types = {"object": lambda x: isinstance(x, dict),
                 "array": lambda x: isinstance(x, list),
                 "string": lambda x: isinstance(x, str),
                 "integer": lambda x: type(x) is int,
                 "boolean": lambda x: type(x) is bool,
                 "null": lambda x: x is None}
        if "type" in rule and not types[rule["type"]](v):
            return errors + [path + ": expected " + rule["type"]]
        if "const" in rule and not json_equal(v, rule["const"]):
            errors.append(path + ": wrong constant")
        if "enum" in rule and not any(json_equal(v, x) for x in rule["enum"]):
            errors.append(path + ": value outside closed vocabulary")
        if isinstance(v, str):
            if len(v) < rule.get("minLength", 0):
                errors.append(path + ": string too short")
            if "pattern" in rule and not re.search(rule["pattern"], v):
                errors.append(path + ": identifier pattern mismatch")
        if type(v) in (int, float) and "minimum" in rule and v < rule["minimum"]:
            errors.append(path + ": value below minimum")
        if isinstance(v, dict):
            props = rule.get("properties", {})
            errors += [path + ": missing " + key for key in rule.get("required", []) if key not in v]
            if rule.get("additionalProperties") is False:
                errors += [path + ": unknown field " + key for key in v if key not in props]
            for key, child in props.items():
                if key in v:
                    errors += check(v[key], child, path + "." + key)
        if isinstance(v, list):
            if len(v) < rule.get("minItems", 0):
                errors.append(path + ": array too short")
            if "items" in rule:
                for index, child in enumerate(v):
                    errors += check(child, rule["items"], f"{path}[{index}]")
        for keyword in ("oneOf", "anyOf"):
            if keyword in rule:
                branches = [check(v, child, path) for child in rule[keyword]]
                matches = sum(not branch for branch in branches)
                if matches < 1 or (keyword == "oneOf" and matches != 1):
                    errors.append(path + ": " + keyword + " constraint failed")
                    # Preserve useful field-level detail for a typed record.
                    if isinstance(v, dict) and v.get("record_type") in root.get("$defs", {}):
                        target = "#/$defs/" + v["record_type"]
                        for child, branch in zip(rule[keyword], branches):
                            if child.get("$ref") == target:
                                errors.extend(branch)
        for child in rule.get("allOf", []):
            errors += check(v, child, path)
        if "if" in rule:
            branch = "then" if not check(v, rule["if"], path) else "else"
            if branch in rule:
                errors += check(v, rule[branch], path)
        return errors

    return check(value, root, "$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def all_records(documents):
    for _, doc in documents:
        if doc["record_type"] == "record_collection":
            yield from doc["records"]
        else:
            yield doc


def scoped_evidence_checks(assessment, evidence, scenarios):
    """Check source-scope-check/2 against its declared finite evidence.

    ``source`` is a retained candidate, not necessarily the deciding source.
    Each deciding ID must name a qualified content inspection of this claim
    under this scope. Resolver annotations are not content inspections.
    Metadata checks may establish scope before passage recovery; they cannot
    supply supporting or contradicting content bearing.
    """
    from reference_resolver import load_scenario

    label = assessment["assessment_id"] + ": "
    require(assessment["pattern_id"] == "A6", label + "source-scope-check/2 requires A6")
    require((assessment["method"], assessment["method_version"]) ==
            ("source-scope-check", "2"), label + "unsupported assessment method")
    require(assessment["assessment_state"] in {"supported", "refuted", "unresolved"},
            label + "source-scope-check/2 has an in-domain checking task")
    retained = assessment["evidence_ids"]
    deciding = assessment["deciding_evidence_ids"]
    require(len(retained) == len(set(retained)), label + "duplicate retained evidence ID")
    require(len(deciding) == len(set(deciding)), label + "duplicate deciding evidence ID")
    require(set(deciding) <= set(retained), label + "deciding evidence is not retained")
    require(all(identifier in evidence for identifier in retained),
            label + "assessment has unavailable evidence ID")
    scenario = load_scenario(assessment["fixture_id"], scenarios)

    def same_claim(item):
        return (item["scope"] == assessment["scope"] and
                item["question_id"] == assessment["question_id"] and
                item["claim"] == assessment["claim"])

    items = []
    qualified_content = {}
    for identifier in retained:
        item = evidence[identifier]
        require(item["fixture_id"] == assessment["fixture_id"], label + "evidence fixture mismatch")
        ref = item["source_ref"]
        if ref is not None:
            require(ref["id"] in scenario, label + "evidence source target missing")
            actual = scenario[ref["id"]]
            require(actual.record_id == ref["id"] and actual.kind == "source",
                    label + "evidence source identity or kind mismatch")
            require(actual.revision == ref["revision"], label + "evidence source revision mismatch")
            if item["check_kind"] == "content_inspection" and item["qualifies"]:
                require(actual.validity == "valid", label + "inspected source validity not established")
                require(actual.scope is not None and asdict(actual.scope) == item["scope"],
                        label + "content inspection source scope mismatch")
                require(actual.question_id == item["question_id"],
                        label + "content inspection source question mismatch")
        elif item["check_kind"] != "provenance":
            raise ValueError(label + "source check lacks its source reference")
        if item["check_kind"] != "content_inspection":
            require(item["bearing"] == "undetermined", label + "non-content check cannot decide content bearing")
        elif item["qualifies"] and same_claim(item):
            qualified_content[identifier] = item
        items.append(item)

    source = assessment["source"]
    if source is not None:
        require(source["id"] in scenario, label + "source target missing from declared fixture")
        actual = scenario[source["id"]]
        require(actual.record_id == source["id"] and actual.kind == "source",
                label + "source identity or kind mismatch")
        require(source["revision"] == actual.revision, label + "source revision mismatch")
        ref = {key: source[key] for key in ("id", "revision", "location")}
        bound = [item for item in items if item["qualifies"] and same_claim(item)
                 and item["source_ref"] == ref]
        recovered = any(item["check_kind"] in {"recovery", "content_inspection"} for item in bound)
        require((source["resolution_status"] == "resolved") == recovered,
                label + "source recovery status contradicts retained recovery checks")
        if recovered:
            require(actual.validity == "valid", label + "recovered source validity not established")
        metadata = any(item["check_kind"] in {"scope_metadata", "content_inspection"} for item in bound)
        if metadata and actual.scope is not None and actual.question_id is not None:
            require(source["applicability"] != "unknown", label + "retained metadata establishes applicability")
        if source["applicability"] != "unknown":
            require(any(item["check_kind"] in {"scope_metadata", "content_inspection"} for item in bound),
                    label + "definite applicability lacks checked metadata")
            known_scope = actual.scope is not None and actual.question_id is not None
            require(known_scope, label + "source scope metadata is unknown")
            matches = asdict(actual.scope) == assessment["scope"] and actual.question_id == assessment["question_id"]
            if source["applicability"] == "applicable":
                require(matches, label + "applicable label contradicts fixture scope or question")
            else:
                require(not matches, label + "out_of_scope label contradicts fixture scope or question")
        inspected_bearings = {item["bearing"] for item in bound
                              if item["check_kind"] == "content_inspection"
                              and item["bearing"] != "undetermined"}
        expected_bearing = next(iter(inspected_bearings)) if len(inspected_bearings) == 1 else "undetermined"
        require(source["bearing"] == expected_bearing,
                label + "source bearing contradicts retained content inspections")

    directions = {item["bearing"] for item in qualified_content.values()}
    two_sided = {"supports", "contradicts"} <= directions
    if assessment["conflict_state"] in {"open", "resolved"}:
        require(two_sided, label + "qualifying two-sided evidence missing")
    if two_sided:
        require(assessment["conflict_state"] in {"open", "resolved"},
                label + "qualifying conflict has been hidden")
    state = assessment["assessment_state"]
    if state in {"supported", "refuted"}:
        required_bearing = "supports" if state == "supported" else "contradicts"
        opposite = "contradicts" if state == "supported" else "supports"
        require(bool(deciding), label + "terminal assessment has no deciding evidence")
        require(all(identifier in qualified_content for identifier in deciding),
                label + "deciding evidence is not a qualifying content inspection")
        require(all(qualified_content[identifier]["bearing"] == required_bearing for identifier in deciding),
                label + "deciding evidence has the wrong bearing")
        require(opposite not in directions, label + "terminal assessment retains qualifying contrary evidence")
        require(assessment["conflict_state"] == "no_conflict_found", label + "terminal assessment has unresolved conflict handling")
    else:
        require(not deciding, label + "unresolved assessment cannot designate deciding evidence")
    return {"assessment_id": assessment["assessment_id"],
            "qualified_content_evidence_ids": sorted(qualified_content),
            "deciding_evidence_ids": list(deciding), "checked_method": "source-scope-check/2"}


def printed_resolution_checks(documents):
    """Bind the two printed examples after general semantic validation."""
    intended = {
        "book_records/wrong_release_resolution.json": ("ref-M-1", "assessment-27"),
        "book_records/cyclic_resolution.json": ("ref-M-cycle", "assessment-28"),
    }
    by_name = dict(documents)
    links = {}
    for name, (reference, assessment) in intended.items():
        item = by_name.get(name)
        require(item is not None and item.get("record_type") == "reference_resolution",
                name + ": missing printed resolution")
        require(item["reference_id"] == reference and item["assessment_id"] == assessment,
                name + ": printed replay requires " + reference + " and " + assessment)
        links[name] = assessment
    return links


def semantic_checks(documents=None):
    """Check the named finite contracts and links, never external truth."""
    documents = list(canonical_documents()) if documents is None else documents
    for name, doc in documents:
        errors = structure_errors(doc)
        require(not errors, name + ": " + "; ".join(errors))
    records = list(all_records(documents))
    by_type = {}
    for record in records:
        by_type.setdefault(record["record_type"], []).append(record)
    require(len(by_type.get("resolver_scenarios", [])) == 1, "one resolver scenario catalog required")
    scenarios = by_type["resolver_scenarios"][0]

    def index(kinds, key):
        result = {}
        for kind in kinds:
            for record in by_type.get(kind, []):
                require(record[key] not in result, "duplicate identity: " + record[key])
                result[record[key]] = record
        return result

    assessments = index(["scoped_assessment", "action_assessment"], "assessment_id")
    references = index(["inference_reference"], "reference_id")
    actions = index(["logical_action"], "logical_action_id")
    attempts = index(["action_attempt"], "attempt_id")
    observations = index(["action_observation"], "observation_id")
    index(["reference_resolution"], "resolution_id")
    resolutions = index(["conflict_resolution"], "resolution_record_id")
    decisions = index(["authorization_decision"], "decision_id")
    enforcement = index(["enforcement_observation"], "observation_id")
    evidence = {}
    for catalog in by_type.get("evidence_catalog", []):
        for item in catalog["items"]:
            require(item["evidence_id"] not in evidence, "duplicate evidence identity")
            evidence[item["evidence_id"]] = item

    for assessment in assessments.values():
        identifier = assessment["assessment_id"]
        predecessor = assessment["predecessor_assessment_id"]
        if predecessor is not None:
            require(predecessor in assessments, identifier + ": missing predecessor")
            prior = assessments[predecessor]
            require(prior["record_type"] == assessment["record_type"], identifier + ": predecessor kind mismatch")
            if assessment["record_type"] == "scoped_assessment":
                stable = ("task_id", "question_id", "claim", "scope", "fixture_id")
                retained = "evidence_ids"
            else:
                stable = ("logical_action_id", "postcondition_id", "history_id")
                require(assessment["as_of"] >= prior["as_of"], "time reversed within action history")
                retained = "observation_ids"
            require(all(prior[k] == assessment[k] for k in stable), identifier + ": changed reassessment subject")
            require(set(prior[retained]) <= set(assessment[retained]), identifier + ": prior evidence not retained")
        seen = set()
        current = identifier
        while current is not None:
            require(current not in seen, identifier + ": predecessor cycle")
            seen.add(current)
            require(current in assessments, identifier + ": missing history record")
            current = assessments[current]["predecessor_assessment_id"]

    from reference_resolver import run_reference, load_scenario
    for result in by_type.get("reference_resolution", []):
        require(result["reference_id"] in references, "resolution has missing reference")
        reference = references[result["reference_id"]]
        require(reference["fixture_id"] == result["fixture_id"], "resolver fixture identity mismatch")
        actual = asdict(run_reference(reference, scenarios))
        actual["path"] = list(actual["path"])
        require(all(actual[k] == result[k] for k in actual), "printed resolution does not match canonical reference")
        require(result["assessment_id"] in assessments, "resolution has missing assessment link")
        linked = assessments[result["assessment_id"]]
        require(linked["record_type"] == "scoped_assessment", "resolution requires a scoped assessment")
        require(linked["fixture_id"] == result["fixture_id"], "assessment fixture mismatch")
        require(reference["question_id"] == linked["question_id"] and reference["scope"] == linked["scope"],
                "reference and assessment must share the question and scope")
        require(reference["max_lookups"] == 4, "printed reference budget differs")

    # Validate in both directions. An orphan record is invisible to a walk
    # starting only at resolved assessments. Subject and retention are checked
    # by the predecessor walk above, policy and evidence by the walk below.
    for rid, resolution in resolutions.items():
        prior = assessments.get(resolution["predecessor_assessment_id"])
        outcome = assessments.get(resolution["outcome_assessment_id"])
        require(prior is not None and prior["record_type"] == "scoped_assessment"
                and prior["conflict_state"] == "open", rid + ": open predecessor required")
        require(outcome is not None and outcome["record_type"] == "scoped_assessment"
                and outcome["conflict_state"] == "resolved", rid + ": resolved outcome required")
        require(outcome["resolution_record_id"] == rid, rid + ": outcome must link back")
        require(outcome["predecessor_assessment_id"] == prior["assessment_id"],
                rid + ": outcome must retain the same predecessor")

    source_checks = []
    for assessment in by_type.get("scoped_assessment", []):
        source_checks.append(scoped_evidence_checks(assessment, evidence, scenarios))
        if assessment["conflict_state"] == "resolved":
            rid = assessment["resolution_record_id"]
            require(rid in resolutions, "missing conflict-resolution record")
            resolution = resolutions[rid]
            require(resolution["outcome_assessment_id"] == assessment["assessment_id"], "resolution outcome mismatch")
            require(resolution["predecessor_assessment_id"] == assessment["predecessor_assessment_id"], "resolution predecessor mismatch")
            require(resolution["resolution_policy_id"] == assessment["resolution_policy_id"], "resolution policy mismatch")
            require(set(resolution["evidence_ids"]) == set(assessment["evidence_ids"]), "resolution evidence mismatch")
            require(assessment["assessment_state"] == "unresolved", "retain_unresolved policy outcome changed")

    for attempt in attempts.values():
        require(attempt["logical_action_id"] in actions, "attempt has no logical action")
        action = actions[attempt["logical_action_id"]]
        for key in ("payload_id", "source_revision", "idempotency_key"):
            require(attempt[key] == action[key], "attempt changes bound " + key)
    for observation in observations.values():
        require(observation["attempt_id"] in attempts, "observation has no attempt")
        attempt = attempts[observation["attempt_id"]]
        require(observation["logical_action_id"] == attempt["logical_action_id"], "observation action mismatch")
        require(observation["observed_at"] >= observation["event_at"] >= attempt["sent_at"], "observation timing contradicts fixture")
        if observation["event"] == "committed":
            for key in ("source_revision", "payload_id"):
                require(observation[key] == attempt[key], "commitment changes bound " + key)
    for assessment in by_type.get("action_assessment", []):
        require(assessment["logical_action_id"] in actions, "action assessment has no action")
        action = actions[assessment["logical_action_id"]]
        require(assessment["postcondition_id"] == action["postcondition_id"], "assessment postcondition mismatch")
        require(all(o in observations for o in assessment["observation_ids"]), "assessment observation missing")
        items = [observations[o] for o in assessment["observation_ids"]]
        require(all(o["logical_action_id"] == assessment["logical_action_id"] for o in items), "assessment mixes actions")
        require(len(items) == len(set(assessment["observation_ids"])), "duplicate action observation")
        require(all(o["observed_at"] <= assessment["as_of"] for o in items), "observation after assessment")
        methods = {"caller-view-only": "caller-observation-v1", "finite-ledger-complete": "effect-ledger-v1"}
        require(assessment["method_id"] == methods[assessment["verification_scope"]], "method and scope disagree")
        total, matching = assessment["all_effect_count"], assessment["matching_effect_count"]
        commits = [o for o in items if o["event"] == "committed"]
        if assessment["assessment_state"] == "supported":
            require(len({o["job_id"] for o in commits}) == 1, "supported action lacks one matching observed job")
            require(assessment["method_id"] == "effect-ledger-v1", "unknown complete-ledger check")
        if assessment["verification_scope"] == "caller-view-only":
            require(not commits and assessment["assessment_state"] == "unresolved" and matching is None and total is None,
                    "caller timeout has been promoted into an effect finding")

        else:
            require(total is not None and (matching is None or matching <= total), "invalid ledger counts")
            require(total >= len({o["job_id"] for o in commits}), "fewer effects than observed jobs")
            if total > 1 or (matching is not None and matching != total):
                expected = "refuted"
            elif total == matching == 1:
                expected = "supported"
            else:
                expected = "unresolved"
            require(assessment["assessment_state"] == expected, "ledger counts and assessment disagree")
    from book_history import compare_book_history
    require(len(attempts) == 2 and len(observations) == 2 and len(by_type["action_assessment"]) == 2,
            "unexpected finite build inventory")
    replay = compare_book_history(documents)
    from action_model import run_schedule
    require(len(actions) == 1, "finite bundle must bind exactly one authorized logical action")
    action = next(iter(actions.values()))
    for catalog in by_type.get("action_schedules", []):
        require(len({x["schedule_id"] for x in catalog["schedules"]}) == 7, "seven distinct fault schedules required")
        for expected in catalog["schedules"]:
            actual = run_schedule(expected["schedule_id"], action=action, spec=catalog)
            require(actual["matching_effect_count"] == expected["expected_commits"], "action effect count differs")
            require(actual["assessment_state"] == expected["expected_state"], "action assessment differs")
            require(actual["retry_gate"] == expected["expected_gate"], "action controller decision differs")
    from authorization_model import assess_enforcement, authorization_examples
    require(len(by_type.get("authorization_case", [])) == 1, "one authorization fixture required")
    for observation in enforcement.values():
        require(observation["decision_id"] in decisions, "enforcement observation has no authorization decision")
        result = assess_enforcement(decisions[observation["decision_id"]], observation)
        require(all(observation[key] == result[key] for key in ("assessment_state", "finding")),
                "enforcement assessment differs from checked evidence")
    expected_auth = authorization_examples(by_type["authorization_case"][0], action)
    require(len(decisions) + len(enforcement) == len(expected_auth), "authorization example count differs")
    for expected in expected_auth:
        if expected["record_type"] == "authorization_decision":
            actual = decisions.get(expected["decision_id"])
        else:
            actual = enforcement.get(expected["observation_id"])
        require(actual == expected, "authorization fixture record differs")
    from boundary_witnesses import group_boundary, availability
    for catalog in by_type.get("group_cases", []):
        for case in catalog["cases"]:
            require(group_boundary(case["rows"])["assessment_state"] == case["expected_state"], "group fixture outcome differs")
    for catalog in by_type.get("availability_cases", []):
        for case in catalog["cases"]:
            actual = availability(case)
            require(actual["assessment_state"] == case["expected_state"] and actual["required_at"] == case["expected_required_at"], "availability fixture outcome differs")
    from diagnostic_model import assess_capture
    for catalog in by_type.get("diagnostic_cases", []):
        for capture in catalog["cases"]:
            actual = assess_capture(capture)
            require(actual["assessment_state"] == capture["expected_state"] and
                    actual["reason"] == capture["expected_reason"], "diagnostic fixture outcome or reason differs")
    from operating_envelope import assess_operation
    for envelope in by_type.get("operating_cases", []):
        for observation in envelope["observations"]:
            actual = assess_operation(envelope, observation)
            require(actual["assessment_state"] == observation["expected_state"] and actual["response"] == observation["expected_response"], "operating fixture outcome differs")
    return {"documents": len(documents), "records_including_nested": len(records),
            "assessment_histories": len(assessments), "printed_resolutions": len(by_type.get("reference_resolution", [])),
            "authorization_decisions": len(decisions), "enforcement_observations": len(enforcement),
            "build_history_replay": replay, "scoped_evidence_checks": source_checks, "semantic_checks_passed": True}


def full_jsonschema_check():
    from jsonschema import Draft202012Validator
    schema = load_json("schema/poai-4.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    count = 0
    for name, document in canonical_documents():
        errors = list(validator.iter_errors(document))
        require(not errors, name + ": " + "; ".join(str(e.message) for e in errors))
        count += 1
    return {"draft": "2020-12", "metaschema_checked": True, "documents_validated": count}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jsonschema", action="store_true", help="also run optional full Draft 2020-12 validation")
    args = parser.parse_args()
    documents = list(canonical_documents())
    output = semantic_checks(documents)
    output["printed_assessment_links"] = printed_resolution_checks(documents)
    if args.jsonschema:
        output["optional_full_schema_validation"] = full_jsonschema_check()
    print(json.dumps(output, indent=2))
