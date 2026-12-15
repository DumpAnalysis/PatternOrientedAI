"""Run local companion checks and write exact execution evidence as JSON.

Ordinary execution uses the standard library. --jsonschema and --audit-yaml
activate optional development-only validators already installed by the user.
No package or interpreter is installed by this script; no network is used.
"""
import argparse
import ast
import contextlib
import hashlib
import importlib.metadata
import io
import json
import runpy
import sys
from pathlib import Path
import unittest
from collections import Counter
from record_io import ROOT, canonical_documents, generated_book_records, load_json
from reference_resolver import STOP_REASONS
from validate_records import all_records, full_jsonschema_check, semantic_checks, printed_resolution_checks


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.results = []
        self.subtests = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.results.append({"test": test.id(), "outcome": "passed"})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.results.append({"test": test.id(), "outcome": "failed"})

    def addError(self, test, err):
        super().addError(test, err)
        self.results.append({"test": test.id(), "outcome": "error"})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        self.subtests.append({"test": subtest.id(), "outcome": "passed" if err is None else "failed"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jsonschema", action="store_true")
    parser.add_argument("--audit-yaml", action="store_true")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    stream = io.StringIO()
    test_modules = ["test_examples", "test_v3", "test_v4_records", "test_v4_models", "test_v5", "test_v6", "test_v7"]
    suite = unittest.defaultTestLoader.loadTestsFromNames(test_modules)
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordedResult).run(suite)
    report = {"release": "Pattern-Oriented AI Version 7 companion", "profile": "poai/4",
              "executed_python": sys.version, "executable": Path(sys.executable).name,
              "intended_minimum_python": "3.10",
              "report_scope": "One invocation on the interpreter recorded in executed_python.",
              "tests": {"modules": test_modules, "count": result.testsRun, "failures": len(result.failures),
                        "errors": len(result.errors), "successful": result.wasSuccessful(),
                        "individual_results": result.results, "subtests": result.subtests,
                        "transcript": stream.getvalue()},
              "demonstrations": {}}
    if not result.wasSuccessful():
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results/check_results.json").write_text(json.dumps(report, indent=2) + "\n")
        print(stream.getvalue())
        return 1
    modules = ["witness", "reference_resolver", "costs", "action_model",
               "boundary_witnesses", "authorization_model", "diagnostic_model", "operating_envelope", "book_history", "card_labs"]
    for module in modules:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            previous = sys.argv
            try:
                sys.argv = [module + ".py"]
                runpy.run_path(str(ROOT / (module + ".py")), run_name="__main__")
            finally:
                sys.argv = previous
        report["demonstrations"][module + ".py"] = output.getvalue()
    documents = list(canonical_documents())
    report["finite_semantic_checks"] = semantic_checks(documents)
    report["printed_assessment_links"] = printed_resolution_checks(documents)
    records = list(all_records(documents))
    report["canonical_inventory"] = {
        "documents": len(documents), "records": len(records),
        "document_names": [name for name, _ in documents],
        "record_types": dict(sorted(Counter(record["record_type"] for record in records).items())),
        "book_records": [name for name, _ in documents if name.startswith("book_records/")],
    }
    report["version_axes"] = {
        "manuscript": "7", "working_cards": "4.0", "record_profile": "poai/4",
        "resolver": "2.0", "resolver_validity_rule": "source-scope-v1",
        "source_assessment_method": "source-scope-check/2",
        "caller_method": "caller-observation-v1", "ledger_method": "effect-ledger-v1",
        "enforcement_method": "decision-effect-check/1",
        "action_model": load_json("fixtures/action_schedules.json")["service_contract_id"],
        "diagnostic_check": load_json("fixtures/diagnostic_cases.json")["checker_id"],
    }
    report["generated_book_views"] = generated_book_records(check=True)
    report["resolver_stop_reasons_exercised"] = list(STOP_REASONS)
    report["printed_reference_budget"] = load_json("book_records/inference_reference.json")["max_lookups"]
    report["maximum_book_yaml_line_length"] = max(
        len(line) for path in (ROOT / "book_records").glob("*.yaml")
        for line in path.read_text().splitlines())
    report["optional_development_dependencies"] = {}
    if args.jsonschema:
        report["full_jsonschema_validation"] = full_jsonschema_check()
        report["optional_development_dependencies"]["jsonschema"] = importlib.metadata.version("jsonschema")
    else:
        report["full_jsonschema_validation"] = "not requested; standard-library profile checks executed"
    if args.audit_yaml:
        import yaml
        comparisons = []
        for path in sorted((ROOT / "book_records").glob("*.json")):
            expected = json.loads(path.read_text())
            actual = yaml.safe_load(path.with_suffix(".yaml").read_text())
            if expected != actual:
                raise ValueError("JSON/YAML semantic mismatch: " + path.name)
            comparisons.append({"record": path.stem, "equal": True})
        report["independent_yaml_parse"] = comparisons
        report["optional_development_dependencies"]["PyYAML"] = importlib.metadata.version("PyYAML")
    else:
        report["independent_yaml_parse"] = "not requested; deterministic generated-view comparison executed"
    syntax = {}
    for path in sorted(ROOT.glob("*.py")):
        ast.parse(path.read_text(), filename=path.name, feature_version=(3, 10))
        syntax[path.name] = "Python 3.10 grammar accepted by this runtime's parser; not execution on 3.10"
    report["static_compatibility_inspection"] = syntax
    from card_labs import run_cases
    report["card_examples"] = run_cases()
    hashed = list((ROOT / "experiments").glob("*.json")) + list(ROOT.glob("*.py")) + list((ROOT / "book_records").glob("*.json")) + list((ROOT / "fixtures").glob("*.json")) + list((ROOT / "schema").glob("*.json"))
    report["checked_source_sha256"] = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(hashed)}
    report["limitations"] = ["Constructed finite inputs only; no empirical AI-performance result.",
                             "No external service, debugger, authentication provider or telemetry integration executed.",
                             "Schema and local semantic checks do not establish external truth or policy correctness.",
                             "This report covers one run. Each additional interpreter has its own run."]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/check_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"tests": result.testsRun, "passed": result.wasSuccessful(),
                      "canonical_documents": report["finite_semantic_checks"]["documents"],
                      "generated_book_views": len(report["generated_book_views"]),
                      "resolver_stop_reasons": len(STOP_REASONS), "demonstrations": len(modules),
                      "executed_python": sys.version.split()[0],
                      "report": "results/check_results.json"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
