"""Finite Version 5 record-coherence regressions; no external truth claims."""
import copy
import unittest

from record_io import canonical_documents, load_json
from validate_records import all_records, scoped_evidence_checks, semantic_checks, structure_errors


class ScopedEvidenceContractTests(unittest.TestCase):
    def setUp(self):
        self.documents = list(canonical_documents())
        self.records = {r["assessment_id"]: r for r in all_records(self.documents)
                        if r["record_type"] == "scoped_assessment"}
        self.catalog = load_json("fixtures/evidence_items.json")
        self.evidence = {item["evidence_id"]: item for item in self.catalog["items"]}
        self.scenarios = load_json("fixtures/resolver_scenarios.json")

    def record(self, identifier):
        return copy.deepcopy(self.records[identifier])

    def check(self, record):
        self.assertEqual(structure_errors(record), [])
        self.assertEqual(structure_errors(self.catalog), [])
        return scoped_evidence_checks(record, self.evidence, self.scenarios)

    def test_all_nine_canonical_scoped_assessments(self):
        self.assertEqual(len(self.records), 9)
        for record in self.records.values():
            with self.subTest(assessment=record["assessment_id"]):
                result = self.check(record)
                self.assertEqual(result["checked_method"], "source-scope-check/2")

    def test_exact_wrong_release_promotions_need_deciding_evidence(self):
        for state in ("supported", "refuted"):
            record = self.record("assessment-27")
            record["assessment_state"] = state
            with self.subTest(state=state):
                self.assertTrue(structure_errors(record))
                with self.assertRaisesRegex(ValueError, "no deciding evidence"):
                    scoped_evidence_checks(record, self.evidence, self.scenarios)

    def test_recovery_or_scope_rejection_cannot_decide_the_claim(self):
        for state in ("supported", "refuted"):
            for identifier in ("lookup-D4", "scope-D4"):
                record = self.record("assessment-27")
                record.update(assessment_state=state, deciding_evidence_ids=[identifier])
                with self.subTest(state=state, evidence=identifier):
                    with self.assertRaisesRegex(ValueError, "not a qualifying content inspection"):
                        self.check(record)

    def test_relabeling_wrong_release_does_not_change_canonical_scope(self):
        for state, bearing in (("supported", "supports"), ("refuted", "contradicts")):
            record = self.record("assessment-27")
            record.update(assessment_state=state, deciding_evidence_ids=["scope-D4"])
            record["source"].update(applicability="applicable", bearing=bearing)
            with self.subTest(state=state):
                with self.assertRaisesRegex(ValueError, "applicable label contradicts fixture scope"):
                    self.check(record)

    def test_applicable_source_cannot_be_falsely_labeled_out_of_scope(self):
        record = self.record("assessment-33")
        record["source"]["applicability"] = "out_of_scope"
        with self.assertRaisesRegex(ValueError, "out_of_scope label contradicts fixture scope"):
            self.check(record)

    def test_null_source_with_cycle_only_cannot_decide(self):
        for state in ("supported", "refuted"):
            record = self.record("assessment-28")
            record.update(assessment_state=state, deciding_evidence_ids=["cycle-M-R"])
            with self.subTest(state=state):
                with self.assertRaisesRegex(ValueError, "not a qualifying content inspection"):
                    self.check(record)

    def test_null_candidate_does_not_veto_independent_deciding_evidence(self):
        record = self.record("assessment-29")
        record["source"] = None
        result = self.check(record)
        self.assertEqual(result["deciding_evidence_ids"], ["inspect-D5"])

    def test_support_and_contrary_positive_controls(self):
        for identifier, state, evidence in (("assessment-29", "supported", "inspect-D5"),
                                            ("assessment-30", "refuted", "inspect-D5-NO")):
            record = self.record(identifier)
            with self.subTest(state=state):
                self.assertEqual(record["assessment_state"], state)
                self.assertEqual(self.check(record)["deciding_evidence_ids"], [evidence])

    def test_opposite_terminal_state_is_rejected(self):
        for identifier, wrong_state in (("assessment-29", "refuted"), ("assessment-30", "supported")):
            record = self.record(identifier)
            record["assessment_state"] = wrong_state
            with self.subTest(assessment=identifier):
                with self.assertRaisesRegex(ValueError, "wrong bearing"):
                    self.check(record)

    def test_nondecisive_bearings_cannot_support_or_refute(self):
        for bearing in ("does_not_address", "undetermined"):
            for state in ("supported", "refuted"):
                record = self.record("assessment-29")
                record["source"] = None
                record["assessment_state"] = state
                self.evidence["inspect-D5"]["bearing"] = bearing
                with self.subTest(bearing=bearing, state=state):
                    with self.assertRaisesRegex(ValueError, "wrong bearing"):
                        self.check(record)

    def test_nonqualifying_content_cannot_decide(self):
        record = self.record("assessment-29")
        record["source"] = None
        self.evidence["inspect-D5"]["qualifies"] = False
        with self.assertRaisesRegex(ValueError, "not a qualifying content inspection"):
            self.check(record)

    def test_deciding_ids_must_be_retained_and_available(self):
        record = self.record("assessment-29")
        record["deciding_evidence_ids"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "not retained"):
            self.check(record)
        record["evidence_ids"].append("missing")
        with self.assertRaisesRegex(ValueError, "unavailable evidence ID"):
            self.check(record)

    def test_deciding_evidence_must_check_same_claim_question_and_scope(self):
        mutations = {"claim": "another claim", "question_id": "another_question",
                     "scope": {"product": "Meridian", "release": "4", "configuration": "default"}}
        for key, value in mutations.items():
            original = copy.deepcopy(self.evidence["inspect-D5"])
            record = self.record("assessment-29")
            record["source"] = None
            self.evidence["inspect-D5"][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.check(record)
            self.evidence["inspect-D5"].clear()
            self.evidence["inspect-D5"].update(original)

    def test_inspection_is_bound_to_source_identity_kind_and_revision(self):
        for field, value in (("id", "missing-source"), ("revision", "2")):
            original = copy.deepcopy(self.evidence["inspect-D5"]["source_ref"])
            self.evidence["inspect-D5"]["source_ref"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check(self.record("assessment-29"))
            self.evidence["inspect-D5"]["source_ref"] = original
        scenario = next(s for s in self.scenarios["scenarios"] if s["fixture_id"] == "applicable-source")
        next(r for r in scenario["records"] if r["record_id"] == "D5")["kind"] = "report"
        with self.assertRaisesRegex(ValueError, "identity or kind mismatch"):
            self.check(self.record("assessment-29"))

    def test_noncontent_checks_cannot_assert_content_bearing(self):
        self.evidence["scope-D4"]["bearing"] = "supports"
        self.assertTrue(structure_errors(self.catalog))
        with self.assertRaisesRegex(ValueError, "non-content check cannot decide content bearing"):
            scoped_evidence_checks(self.record("assessment-27"), self.evidence, self.scenarios)

    def test_metadata_can_establish_fit_before_passage_recovery(self):
        for identifier, fit in (("assessment-32", "out_of_scope"), ("assessment-33", "applicable")):
            record = self.record(identifier)
            with self.subTest(fit=fit):
                self.assertEqual(record["source"]["resolution_status"], "unresolved")
                self.assertEqual(record["source"]["applicability"], fit)
                self.assertEqual(record["source"]["bearing"], "undetermined")
                self.check(record)

    def test_metadata_only_cannot_decide_or_claim_recovery(self):
        record = self.record("assessment-33")
        record.update(assessment_state="supported", deciding_evidence_ids=["scope-D5"])
        with self.assertRaisesRegex(ValueError, "not a qualifying content inspection"):
            self.check(record)
        record = self.record("assessment-33")
        record["source"]["resolution_status"] = "resolved"
        with self.assertRaisesRegex(ValueError, "recovery status contradicts"):
            self.check(record)

    def test_unrecovered_or_out_of_scope_source_cannot_have_decisive_bearing(self):
        for identifier in ("assessment-32", "assessment-33", "assessment-27"):
            record = self.record(identifier)
            record["source"]["bearing"] = "supports"
            with self.subTest(assessment=identifier):
                self.assertTrue(structure_errors(record))

    def test_recovery_and_bearing_are_checked_against_retained_items(self):
        record = self.record("assessment-27")
        record["source"]["resolution_status"] = "unresolved"
        with self.assertRaisesRegex(ValueError, "recovery status contradicts"):
            self.check(record)
        record = self.record("assessment-29")
        record["source"]["bearing"] = "contradicts"
        with self.assertRaisesRegex(ValueError, "bearing contradicts retained content"):
            self.check(record)

    def test_rejected_candidate_does_not_veto_other_deciding_source(self):
        record = self.record("assessment-31")
        self.assertEqual(record["source"]["id"], "D4")
        self.assertEqual(record["source"]["applicability"], "out_of_scope")
        result = self.check(record)
        self.assertEqual(result["deciding_evidence_ids"], ["mixed-inspect-D5"])

    def test_qualifying_conflict_cannot_be_hidden(self):
        record = self.record("assessment-conflict-1")
        record["conflict_state"] = "no_conflict_found"
        with self.assertRaisesRegex(ValueError, "conflict has been hidden"):
            self.check(record)
        record.update(assessment_state="supported", deciding_evidence_ids=["E-SUPPORT-5"])
        with self.assertRaisesRegex(ValueError, "conflict has been hidden"):
            self.check(record)

    def test_method_version_and_in_domain_state_are_explicit(self):
        for change in ({"method_version": "1"}, {"method": "unknown-check"},
                       {"assessment_state": "inapplicable"}):
            record = self.record("assessment-27")
            record.update(change)
            with self.subTest(change=change):
                self.assertTrue(structure_errors(record))
                with self.assertRaises(ValueError):
                    scoped_evidence_checks(record, self.evidence, self.scenarios)


class IntegratedRecordBoundaryTests(unittest.TestCase):
    def mutate_document(self, basename, update):
        documents = copy.deepcopy(list(canonical_documents()))
        found = False
        for name, document in documents:
            if name == "book_records/" + basename + ".json":
                update(document)
                found = True
        self.assertTrue(found, basename)
        return documents

    def test_complete_bundle_checks_new_links_and_examples(self):
        result = semantic_checks()
        self.assertEqual(len(result["scoped_evidence_checks"]), 9)
        self.assertEqual(result["authorization_decisions"], 3)
        self.assertEqual(result["enforcement_observations"], 3)

    def test_commit_observation_must_match_bound_payload(self):
        documents = self.mutate_document("commit_observation", lambda d: d.update(payload_id="OTHER-PAYLOAD"))
        with self.assertRaisesRegex(ValueError, "commitment changes bound payload_id"):
            semantic_checks(documents)

    def test_rejection_record_has_no_effect_count(self):
        record = load_json("book_records/authorization_rejection.json")
        self.assertNotIn("external_effects", record)
        self.assertTrue(structure_errors(dict(record, external_effects=0)))

    def test_enforcement_observation_requires_its_decision(self):
        documents = self.mutate_document("authorization_enforcement_zero", lambda d: d.update(decision_id="missing"))
        with self.assertRaisesRegex(ValueError, "no authorization decision"):
            semantic_checks(documents)

    def test_unknown_enforcement_coverage_is_not_zero_effects(self):
        record = load_json("book_records/authorization_outcome_unknown.json")
        self.assertEqual(record["assessment_state"], "unresolved")
        self.assertIsNone(record["additional_effects"])
        self.assertTrue(structure_errors(dict(record, additional_effects=0)))

    def test_structured_progress_requires_identity_and_time(self):
        catalog = load_json("fixtures/diagnostic_cases.json")
        case = next(c for c in catalog["cases"] if c["external_progress"])
        case["external_progress"] = ["untyped_progress"]
        self.assertTrue(structure_errors(catalog))


if __name__ == "__main__":
    unittest.main()
