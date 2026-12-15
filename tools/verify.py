"""Read-only release checks. Run from any directory with Python 3.10+."""
import argparse
from copy import deepcopy
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "companion"
EXPECTED_TESTS = 178


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def process(folder, *arguments):
    result = subprocess.run([sys.executable, "-B", *arguments], cwd=folder, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=240)
    if result.returncode:
        raise RuntimeError(result.stdout[-2400:] + "\n" + result.stderr[-2400:])
    return json.loads(result.stdout)


def mutations():
    """Use the candidate data directly. No release hashes are consulted here."""
    from record_io import canonical_documents
    from validate_records import semantic_checks
    original = dict(canonical_documents())
    require(semantic_checks(list(original.items()))["semantic_checks_passed"], "baseline failed")
    changes = [("action_assessment_verified", "assessment_state", v)
               for v in ("refuted", "unresolved", "inapplicable")]
    changes += [
        ("commit_observation", "job_id", "JOB-999"),
        ("commit_observation", "service_operation_id", "OP-999"),
        ("timeout_observation", "attempt_id", "A2"),
        ("action_assessment_timeout", "method_id", "effect-ledger-v1"),
        ("action_assessment_verified", "method_id", "unrelated"),
        ("inference_reference", "scope.release", "6"),
        ("scoped_assessment", "source.applicability", "unknown"),
        ("action_assessment_verified", "as_of", 4),
        ("action_assessment_verified", "all_effect_count", 2),
    ]
    rejected = []
    for key, path, value in changes:
        docs = deepcopy(original)
        item = docs["book_records/" + key + ".json"]
        fields = path.split(".")
        for field in fields[:-1]:
            item = item[field]
        require(item[fields[-1]] != value, "mutation did not change fixture")
        item[fields[-1]] = value
        try:
            semantic_checks(list(docs.items()))
        except ValueError as exc:
            rejected.append(dict(record=key, field=path, value=value, reason=str(exc)[:220]))
        else:
            raise ValueError("unexpectedly accepted change to " + key + "." + path)
    return rejected


def inspect_report(work, data, audit):
    require(data["tests"]["successful"] and data["tests"]["count"] == EXPECTED_TESTS, "test inventory")
    tests = {row["test"] for row in data["tests"]["individual_results"] if row["outcome"] == "passed"}
    require(len(tests) == EXPECTED_TESTS, "missing or duplicated test")
    require(data["version_axes"]["manuscript"] == "7" and data["report_scope"]
            and "other_interpreters_executed" not in data, "report scope or edition")
    require(data["printed_assessment_links"] == {
        "book_records/wrong_release_resolution.json": "assessment-27",
        "book_records/cyclic_resolution.json": "assessment-28"}, "printed resolution links")
    require(len(data["demonstrations"]) == 10, "missing demonstration")
    require(data["canonical_inventory"]["documents"] == 28 and
            data["canonical_inventory"]["records"] == 36, "canonical inventory")
    require(len(data["generated_book_views"]) == 19, "view count")
    require(data["maximum_book_yaml_line_length"] <= 42, "oversize display line")
    if audit:
        require(data["full_jsonschema_validation"]["documents_validated"] == 28, "schema coverage")
        require(len(data["independent_yaml_parse"]) == 19, "parse coverage")
    for path, digest in data["checked_source_sha256"].items():
        require(sha256((work/path).read_bytes()).hexdigest() == digest, "source changed " + path)
    with (work / "Card_evidence.csv").open(encoding="utf-8-sig", newline="") as src:
        cards = list(csv.DictReader(src))
    require([r["Card"] for r in cards] == ["A" + str(i) for i in range(1, 15)], "card map")
    experiments = data["card_examples"]
    require(len(experiments) == 42, "sample count")
    from card_labs import CHECKS
    chapters = (ROOT / "BOOK.md").read_text(encoding="utf-8")
    patterns = (ROOT / "docs" / "patterns" / "README.md").read_text(encoding="utf-8")
    for i, row in enumerate(cards, start=1):
        key = row["Card"]
        require(row["Test"] in tests, "mapped test did not pass for " + key)
        require(CHECKS[key].__name__ == row["Function"], "wrong function for " + key)
        require("**" + row["Question"] + "**" in patterns, "question mismatch for " + key)
        require(row["Name"] in chapters and row["Name"] in patterns, "documentation " + key)
        require(int(row["Card page"]) == 237 + 2*(i-1), "card page " + key)
        require(int(row["Lab page"]) == 301 + (i-1)//2, "lab page " + key)
        cases = [item["kind"] for item in experiments if item["card"] == key]
        require(cases == ["positive", "near_miss", "incomplete"], "case order " + key)
    return len(cards)


def verify(audit):
    sys.dont_write_bytecode = True
    manifest = process(COMP, "release_manifest.py", "--check")
    require(manifest["manifest_verified"], "companion manifest")
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        work = shutil.copytree(COMP, folder / "companion", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        sys.path.insert(0, str(work))
        flags = ["--jsonschema", "--audit-yaml"] if audit else []
        report = process(work, "run_checks.py", *flags)
        data = json.loads((work / "results/check_results.json").read_text(encoding="utf-8"))
        count = inspect_report(work, data, audit)
        retained = json.loads((COMP / "results/check_results.json").read_text(encoding="utf-8"))
        require(retained["checked_source_sha256"] == data["checked_source_sha256"], "stale shipped report")
        require(retained["card_examples"] == data["card_examples"], "stale expected card results")
        exported = folder / "replay"
        process(work, "book_history.py", "--export", str(exported))
        records = list(exported.glob("*.json"))
        require(len(records) == 6 and all(item.read_bytes() == (work/"book_records"/item.name).read_bytes()
                                         for item in records), "printed build records differ from the replay")
        rejected = mutations()
        require(len(rejected) == 12, "mutation inventory")
        require(process(COMP, "release_manifest.py", "--check") == manifest, "source changed")
        return {"release": "book-v7", "runtime": sys.version.split()[0], "audit": audit, "tests": report["tests"],
                "cards": count, "card_examples": len(data["card_examples"]),
                "printed_views": len(data["generated_book_views"]), "replayed_records": len(records),
                "mutations_rejected": len(rejected), "companion_unchanged": True, "mutations": rejected}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--audit", action="store_true", help="also use the pinned JSON Schema and YAML packages")
    print(json.dumps(verify(args.parse_args().audit), indent=2))

