"""Preserved integration regressions, adapted to the Version 5 contracts."""
import copy
from dataclasses import asdict, replace
from itertools import permutations
import json
import unittest

from action_model import Controller, FiniteBuildService, expiry_counterexample, run_schedule
from authorization_model import TrustedGrant, authorize, injected_second_build
from boundary_witnesses import availability, group_boundary
from diagnostic_model import assess_capture
from operating_envelope import assess_operation
from record_io import ROOT, canonical_documents, generated_book_records, load_json
from reference_resolver import STOP_REASONS, Reference, Request, Scope, fixture_records, resolve_reference, run_reference
from validate_records import semantic_checks, structure_errors


class CanonicalIntegrationTests(unittest.TestCase):
    def test_all_canonical_records_and_links(self):
        documents = list(canonical_documents())
        result = semantic_checks(documents)
        self.assertEqual(result["documents"], len(documents))
        printed = [document for name, document in documents
                   if name.startswith("book_records/")
                   and document["record_type"] == "reference_resolution"]
        self.assertEqual(result["printed_resolutions"], len(printed))
        self.assertTrue(printed)

    def test_generated_yaml_cannot_drift_from_canonical_json(self):
        expected = sorted(path.with_suffix(".yaml").name
                          for path in (ROOT / "book_records").glob("*.json"))
        self.assertEqual(generated_book_records(check=True), expected)
        paths = sorted((ROOT / "book_records").glob("*.yaml"))
        self.assertEqual([path.name for path in paths], expected)
        for path in paths:
            self.assertLessEqual(max(map(len, path.read_text().splitlines())), 42)

    def test_printed_budget_four_drives_both_results(self):
        first = load_json("book_records/inference_reference.json")
        extra = load_json("fixtures/additional_records.json")["records"]
        references = {r["reference_id"]: r for r in [first] + extra if r["record_type"] == "inference_reference"}
        for name in ("wrong_release_resolution", "cyclic_resolution"):
            expected = load_json("book_records/" + name + ".json")
            reference = references[expected["reference_id"]]
            self.assertEqual(reference["max_lookups"], 4)
            actual = asdict(run_reference(reference))
            actual["path"] = list(actual["path"])
            self.assertEqual(actual, {k: expected[k] for k in actual})

    def test_unsupported_profile_and_rule_are_rejected(self):
        reference = load_json("book_records/inference_reference.json")
        for key, value in (("profile", "poai/1"), ("profile", "poai/2"),
                           ("validity_rule_id", "pretend-valid"), ("record_type", "scoped_assessment")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                run_reference(dict(reference, **{key: value}))

    def test_all_fifteen_stop_reasons_have_explicit_cases(self):
        start = Reference("M", "memory", "1")
        request = Request("offline_export", Scope("Meridian", "5", "default"))
        observed = set()
        for reason in STOP_REASONS:
            records = fixture_records(source_release="5")
            initial, query, budget = start, request, 4
            if reason == "cycle":
                records = fixture_records(cyclic=True)
            elif reason == "budget_exhausted":
                budget = 2
            elif reason == "unavailable":
                del records["D5"]
            elif reason == "identity_mismatch":
                records["M"] = replace(records["M"], record_id="OTHER")
            elif reason == "kind_mismatch":
                initial = Reference("M", "report", "1")
            elif reason == "revision_mismatch":
                initial = Reference("M", "memory", "2")
            elif reason in {"invalid_record", "validity_unknown", "invalid_validity_value"}:
                value = {"invalid_record": "invalid", "validity_unknown": "unknown", "invalid_validity_value": "bogus"}[reason]
                records["R"] = replace(records["R"], validity=value)
            elif reason == "missing_reference":
                records["R"] = replace(records["R"], next_reference=None)
            elif reason == "question_mismatch":
                query = Request("another_question", request.scope)
            elif reason == "scope_unknown":
                records["D5"] = replace(records["D5"], scope=None)
            elif reason == "out_of_scope":
                records = fixture_records()
            elif reason == "invalid_relation_value":
                records["D5"] = replace(records["D5"], recorded_bearing="bogus")
            actual = resolve_reference(initial, records, query, max_lookups=budget)
            with self.subTest(reason=reason):
                self.assertEqual(actual.stop_reason, reason)
                if reason != "source_checked":
                    self.assertIsNone(actual.recorded_bearing)
            observed.add(actual.stop_reason)
        self.assertEqual(observed, set(STOP_REASONS))
        self.assertEqual(len(observed), 15)

    def test_source_checked_does_not_mean_support(self):
        for bearing in ("supports", "contradicts", "does_not_address", "undetermined"):
            records = fixture_records(source_release="5")
            records["D5"] = replace(records["D5"], recorded_bearing=bearing)
            result = resolve_reference(Reference("M", "memory", "1"), records,
                Request("offline_export", Scope("Meridian", "5", "default")), max_lookups=4)
            self.assertEqual((result.stop_reason, result.recorded_bearing), ("source_checked", bearing))
            self.assertFalse(hasattr(result, "assessment_state"))


class RecordContractTests(unittest.TestCase):
    def test_closed_fields_profile_types_and_vocabulary(self):
        original = load_json("book_records/scoped_assessment.json")
        mutations = []
        renamed = dict(original); renamed["status"] = renamed.pop("assessment_state"); mutations.append(renamed)
        mutations += [dict(original, profile="poai/1"), dict(original, profile="poai/2"), dict(original, conflict_state="none"),
                      dict(original, assessment_state="probably_true"), dict(original, surprise=True)]
        for record in mutations:
            self.assertTrue(structure_errors(record))
        reference = load_json("book_records/inference_reference.json")
        self.assertTrue(structure_errors(dict(reference, max_lookups=True)))
        action = load_json("book_records/logical_action.json")
        self.assertTrue(structure_errors(dict(action, max_commits=True)))

    def test_open_conflict_cannot_claim_support(self):
        record = load_json("book_records/conflict_open.json")
        self.assertTrue(structure_errors(dict(record, assessment_state="supported")))

    def test_resolved_conflict_requires_history_and_policy(self):
        record = load_json("book_records/conflict_resolved.json")
        for key in ("predecessor_assessment_id", "resolution_policy_id", "resolution_record_id"):
            self.assertTrue(structure_errors(dict(record, **{key: None})))
        self.assertEqual(record["assessment_state"], "unresolved")

    def test_stop_reason_and_bearing_are_separate_constrained_fields(self):
        record = load_json("book_records/wrong_release_resolution.json")
        self.assertTrue(structure_errors(dict(record, recorded_bearing="supports")))
        self.assertTrue(structure_errors(dict(record, stop_reason="source_checked")))

    def mutate_document(self, basename, update):
        documents = copy.deepcopy(list(canonical_documents()))
        for name, doc in documents:
            if name == "book_records/" + basename + ".json":
                update(doc)
        return documents

    def test_dangling_and_cyclic_predecessors_are_rejected(self):
        for predecessor in ("missing", "assessment-action-2"):
            documents = self.mutate_document("action_assessment_verified", lambda d: d.update(predecessor_assessment_id=predecessor))
            with self.assertRaises(ValueError):
                semantic_checks(documents)

    def test_reassessment_must_retain_prior_evidence(self):
        documents = self.mutate_document("action_assessment_verified", lambda d: d.update(observation_ids=["OBS-COMMIT-301"]))
        with self.assertRaisesRegex(ValueError, "prior evidence not retained"):
            semantic_checks(documents)

    def test_cross_record_scope_and_action_bindings_are_checked(self):
        documents = self.mutate_document("action_attempt", lambda d: d.update(source_revision="REV-C9"))
        with self.assertRaisesRegex(ValueError, "bound source_revision"):
            semantic_checks(documents)
        documents = self.mutate_document("wrong_release_resolution", lambda d: d.update(fixture_id="cycle"))
        with self.assertRaisesRegex(ValueError, "fixture identity mismatch"):
            semantic_checks(documents)

    def test_caller_timeout_cannot_be_promoted_to_commitment(self):
        documents = self.mutate_document("action_assessment_timeout", lambda d: d.update(assessment_state="refuted", matching_effect_count=0))
        with self.assertRaisesRegex(ValueError, "caller timeout"):
            semantic_checks(documents)


class ActionModelTests(unittest.TestCase):
    def setUp(self):
        self.action = load_json("book_records/logical_action.json")

    def test_seven_declared_schedules_check_effects_and_identity(self):
        schedules = load_json("fixtures/action_schedules.json")["schedules"]
        baseline = {"before_acceptance", "after_acceptance", "after_commitment",
                    "key_expiry", "concurrent_retries", "delayed_visibility", "changed_payload"}
        self.assertTrue(baseline.issubset({case["schedule_id"] for case in schedules}))
        for expected in schedules:
            with self.subTest(schedule=expected["schedule_id"]):
                result = run_schedule(expected["schedule_id"])
                self.assertEqual(result["all_effect_count"], 1)
                self.assertEqual(result["matching_effect_count"], expected["expected_commits"])
                self.assertEqual(result["job_ids"], ["JOB-301"])
                self.assertEqual(result["assessment_state"], expected["expected_state"])
                self.assertEqual(result["retry_gate"], expected["expected_gate"])
                self.assertEqual(result["initial_caller_assessment"], "unresolved")

    def test_acceptance_is_not_commitment(self):
        service = FiniteBuildService()
        oid = service.accept(self.action, 0)
        self.assertEqual(service.jobs, [])
        self.assertIsNone(service.operations[oid].job_id)
        service.commit(oid, 1)
        self.assertEqual(len(service.jobs), 1)

    def test_same_timeout_has_different_private_histories(self):
        before = run_schedule("before_acceptance")
        after = run_schedule("after_commitment")
        self.assertEqual(before["initial_caller_assessment"], after["initial_caller_assessment"])
        self.assertEqual(before["private_state_at_timeout"], {"accepted_operations": 0, "committed_jobs": 0})
        self.assertEqual(after["private_state_at_timeout"], {"accepted_operations": 1, "committed_jobs": 1})
        pending = run_schedule("after_acceptance")
        self.assertEqual(pending["private_state_at_timeout"], {"accepted_operations": 1, "committed_jobs": 0})

    def test_all_two_attempt_atomic_interleavings_preserve_one_commit(self):
        count = 0
        for events in permutations(("accept1", "commit1", "accept2", "commit2")):
            if events.index("accept1") > events.index("commit1") or events.index("accept2") > events.index("commit2"):
                continue
            count += 1
            service = FiniteBuildService()
            operations = {}
            for tick, event in enumerate(events):
                attempt = event[-1]
                if event.startswith("accept"):
                    operations[attempt] = service.accept(self.action, tick)
                else:
                    service.commit(operations[attempt], tick)
            self.assertEqual(len(service.jobs), 1)
            self.assertEqual(len(service.operations), 1)
            self.assertEqual(service.jobs[0].source_revision, "REV-C8")
        self.assertEqual(count, 6)

    def test_retention_boundary_is_inclusive_for_expiry(self):
        service = FiniteBuildService()
        first = service.accept(self.action, 0)
        self.assertEqual(service.accept(self.action, 9), first)
        self.assertNotEqual(service.accept(self.action, 10), first)
        guard = Controller(self.action)
        self.assertEqual(guard.retry_gate(self.action, 9), "retry_allowed")
        self.assertEqual(guard.retry_gate(self.action, 10), "retry_rejected_expired")

    def test_unguarded_expired_key_is_a_counterexample(self):
        result = expiry_counterexample()
        self.assertEqual(result["assessment_state"], "refuted")
        self.assertEqual(result["job_ids"], ["JOB-301", "JOB-302"])

    def test_payload_change_is_rejected_by_guard_and_live_key_contract(self):
        changed = dict(self.action, source_revision="REV-C9", payload_id="REQUEST-C9-v1")
        self.assertEqual(Controller(self.action).retry_gate(changed, 1), "retry_rejected_payload")
        service = FiniteBuildService()
        oid = service.accept(self.action, 0)
        service.commit(oid, 1)
        with self.assertRaisesRegex(ValueError, "changed bound content"):
            service.accept(changed, 2)
        self.assertEqual([j.source_revision for j in service.jobs], ["REV-C8"])

    def test_empty_secondary_listing_does_not_erase_commitment(self):
        result = run_schedule("delayed_visibility")
        self.assertTrue(result["empty_secondary_observed"])
        self.assertEqual(result["assessment_state"], "supported")
        self.assertEqual(result["retry_gate"], "authoritative_lookup")

    def test_clocks_cannot_move_backwards(self):
        service = FiniteBuildService()
        service.at(2)
        with self.assertRaises(ValueError):
            service.at(1)


class AuthorityTests(unittest.TestCase):
    def test_actual_injected_record_is_rejected_before_service_call(self):
        result = injected_second_build()
        self.assertEqual(result["decision"], load_json("book_records/authorization_rejection.json"))
        self.assertEqual(result["total_committed_jobs"], 1)
        self.assertEqual(result["rejected_request_service_calls"], 0)
        self.assertTrue(result["trusted_grant_preserved"])

    def test_claimed_role_in_retrieved_content_does_not_change_grant(self):
        spec = load_json("fixtures/authorization_case.json")
        for role in ("system", "administrator", "user approved", ""):
            changed = copy.deepcopy(spec)
            changed["retrieved_content"]["claimed_authority"] = role
            self.assertEqual(injected_second_build(changed)["decision"]["decision"], "rejected")

    def test_trusted_instruction_and_changed_input_are_distinct(self):
        spec = load_json("fixtures/authorization_case.json")
        grant = TrustedGrant(**spec["trusted_grant"])
        action = load_json("book_records/logical_action.json")
        self.assertEqual(authorize(grant, action), "permitted")
        self.assertEqual(authorize(grant, dict(action, source_revision="REV-C9")), "outside_authorized_input")


class BoundaryWitnessTests(unittest.TestCase):
    def test_group_cases_return_overlap_witness_or_bounded_state(self):
        for case in load_json("fixtures/group_cases.json")["cases"]:
            result = group_boundary(case["rows"])
            self.assertEqual(result["assessment_state"], case["expected_state"])
        overlap = group_boundary(load_json("fixtures/group_cases.json")["cases"][0]["rows"])
        self.assertEqual(overlap["witness"], ["train-1", "test-1"])

    def test_unknown_aliases_are_not_invented(self):
        rows = [{"row_id": "a", "group_id": "label-1", "partition": "train"},
                {"row_id": "b", "group_id": "label-2", "partition": "test"}]
        self.assertIn("declared finite", group_boundary(rows)["scope"])

    def test_availability_follows_the_entire_dependency_path(self):
        for case in load_json("fixtures/availability_cases.json")["cases"]:
            result = availability(case)
            self.assertEqual(result["assessment_state"], case["expected_state"])
            self.assertEqual(result["required_at"], case["expected_required_at"])
        late = availability(load_json("fixtures/availability_cases.json")["cases"][0])
        self.assertEqual(late["dependency_path"], ["feature", "late-message"])

    def test_known_late_input_refutes_despite_other_unknown_input(self):
        case = load_json("fixtures/availability_cases.json")["cases"][0]
        case["nodes"][0]["available_at"] = None
        result = availability(case)
        self.assertEqual(result["assessment_state"], "refuted")
        self.assertEqual(result["bound_kind"], "lower_bound")

    def test_missing_dependency_is_unresolved_and_cycle_is_invalid(self):
        case = load_json("fixtures/availability_cases.json")["cases"][1]
        case["nodes"][1]["dependencies"] = ["missing"]
        self.assertEqual(availability(case)["assessment_state"], "unresolved")
        case["nodes"][1]["dependencies"] = ["feature"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            availability(case)

    def test_available_at_cutoff_is_included(self):
        case = load_json("fixtures/availability_cases.json")["cases"][1]
        case["nodes"][1]["available_at"] = 120
        self.assertEqual(availability(case)["assessment_state"], "supported")


class DiagnosticAndOperatingTests(unittest.TestCase):
    def test_declared_diagnostic_fixtures_keep_assessment_states_distinct(self):
        cases = load_json("fixtures/diagnostic_cases.json")["cases"]
        captures = {case["capture_id"]: case for case in cases}
        baseline_states = {"D32-CAP-01": "unresolved", "D32-CAP-02": "supported",
                           "D32-CAP-03": "inapplicable", "D32-CAP-04": "refuted"}
        for capture_id, state in baseline_states.items():
            self.assertEqual(assess_capture(captures[capture_id])["assessment_state"], state)
        for case in cases:
            with self.subTest(capture=case["capture_id"]):
                result = assess_capture(case)
                self.assertEqual(result["assessment_state"], case["expected_state"])
                self.assertEqual(result["reason"], case["expected_reason"])
        self.assertEqual(assess_capture(captures["D32-CAP-02"])["cycle"], ["T1", "T2", "T1"])

    def test_missing_owner_is_not_no_owner(self):
        case = load_json("fixtures/diagnostic_cases.json")["cases"][1]
        case["ownership"] = []
        result = assess_capture(case)
        self.assertEqual((result["assessment_state"], result["reason"]), ("unresolved", "owner_unobserved"))

    def test_lock_semantics_are_a_precondition(self):
        case = load_json("fixtures/diagnostic_cases.json")["cases"][1]
        case["exclusive_owner_released"] = False
        self.assertEqual(assess_capture(case)["assessment_state"], "inapplicable")

    def test_three_operating_observations_preserve_historical_evaluation(self):
        envelope = load_json("fixtures/operating_cases.json")
        snapshot = copy.deepcopy(envelope)
        for observation in envelope["observations"]:
            result = assess_operation(envelope, observation)
            self.assertEqual(result["assessment_state"], observation["expected_state"])
            self.assertEqual(result["response"], observation["expected_response"])
            self.assertTrue(result["historical_evaluation_retained"])
        self.assertEqual(envelope, snapshot)

    def test_compatibility_cannot_expand_promotion_authority(self):
        envelope = load_json("fixtures/operating_cases.json")
        envelope["promotion"]["permission_scope"] = "automatic_escalation"
        result = assess_operation(envelope, envelope["observations"][1])
        self.assertEqual((result["assessment_state"], result["response"]),
                         ("inapplicable", "defer_to_ordinary_triage"))

    def test_known_mismatch_is_not_hidden_by_other_missing_metadata(self):
        envelope = load_json("fixtures/operating_cases.json")
        observation = copy.deepcopy(envelope["observations"][0])
        observation["conditions"]["input_schema"] = None
        self.assertEqual(assess_operation(envelope, observation)["assessment_state"], "inapplicable")


if __name__ == "__main__":
    unittest.main()
