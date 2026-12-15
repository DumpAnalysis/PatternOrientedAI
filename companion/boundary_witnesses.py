"""Finite A1 grouping and A2 availability witnesses over explicit metadata.

Group IDs are assumed to identify the intended unit; unknown aliases are not
discovered. Availability is the maximum over every declared dependency and
the node's own timestamp. The graph must be complete for the intended claim.
"""
from record_io import load_json


def group_boundary(rows):
    seen = {}
    missing = []
    for row in rows:
        group = row["group_id"]
        if group is None:
            missing.append(row["row_id"])
            continue
        if group in seen and seen[group]["partition"] != row["partition"]:
            return {"assessment_state": "refuted", "group_id": group,
                    "witness": [seen[group]["row_id"], row["row_id"]]}
        seen.setdefault(group, row)
    if missing:
        return {"assessment_state": "unresolved", "missing_group_ids": missing}
    return {"assessment_state": "supported", "checked_rows": len(rows),
            "scope": "declared finite group identifiers only"}


def availability(case):
    nodes = {n["node_id"]: n for n in case["nodes"]}
    if len(nodes) != len(case["nodes"]):
        raise ValueError("duplicate availability-node identity")
    active = set()
    memo = {}

    def visit(identifier):
        if identifier in active:
            raise ValueError("availability dependency cycle")
        if identifier in memo:
            return memo[identifier]
        if identifier not in nodes:
            return None, [identifier], False
        active.add(identifier)
        node = nodes[identifier]
        own = node["available_at"]
        known = [] if own is None else [(own, [identifier])]
        unknown = own is None
        for dependency in node["dependencies"]:
            when, path, complete = visit(dependency)
            unknown |= not complete
            if when is not None:
                known.append((when, [identifier] + path))
        active.remove(identifier)
        # A known late input refutes timeliness even if other inputs are unknown.
        latest = max(known, key=lambda x: x[0]) if known else (None, [identifier])
        value = latest if not unknown or (latest[0] is not None and latest[0] > case["cutoff"]) else (None, [identifier])
        result = (value[0], value[1], not unknown)
        memo[identifier] = result
        return result

    required_at, path, complete = visit(case["target_id"])
    state = "unresolved" if required_at is None else "supported" if required_at <= case["cutoff"] else "refuted"
    return {"assessment_state": state, "required_at": required_at,
            "bound_kind": "unknown" if required_at is None else "exact" if complete else "lower_bound",
            "dependency_path": path, "cutoff": case["cutoff"]}


if __name__ == "__main__":
    import json
    for case in load_json("fixtures/group_cases.json")["cases"]:
        print(json.dumps({"case_id": case["case_id"], **group_boundary(case["rows"])}))
    for case in load_json("fixtures/availability_cases.json")["cases"]:
        print(json.dumps({"case_id": case["case_id"], **availability(case)}))
