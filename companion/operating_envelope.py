"""A14 categorical applicability check for one finite advisory pilot.

This compares declared conditions. It does not estimate predictive quality,
detect arbitrary statistical drift, infer harm, or authorize external action.
Historical evaluation records are kept; this function returns a new result.
"""
from record_io import load_json


def assess_operation(envelope, observation):
    expected = envelope["evaluated_conditions"]
    actual = observation["conditions"]
    differences = [key for key, value in expected.items()
                   if actual.get(key) is not None and actual[key] != value]
    unknown = [key for key in expected if actual.get(key) is None]
    promotion = envelope["promotion"]
    promotion_ok = (promotion["permission_scope"] == "advisory_only"
                    and expected["permission_scope"] == "advisory_only"
                    and promotion["mode"] == "limited_monitored_pilot")
    permission_ok = promotion_ok and actual.get("permission_scope") == "advisory_only"
    if differences:
        state = "inapplicable"
    elif unknown:
        state = "unresolved"
    else:
        state = "supported"
    if not promotion_ok or (not permission_ok and "permission_scope" not in unknown):
        state = "inapplicable"
    response = "continue_limited_pilot" if state == "supported" and permission_ok else "defer_to_ordinary_triage"
    return {"assessment_state": state, "response": response,
            "differences": differences, "unknown_fields": unknown,
            "historical_evaluation_retained": True,
            "claim_scope": "checked structural compatibility only"}


if __name__ == "__main__":
    import json
    envelope = load_json("fixtures/operating_cases.json")
    for observation in envelope["observations"]:
        print(json.dumps({"observation_id": observation["observation_id"],
                          **assess_operation(envelope, observation)}))
