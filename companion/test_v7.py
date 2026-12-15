"""Regression examples for the Version 7 book and its release checks."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import unittest
from unittest.mock import patch

import card_labs as lab
from record_io import canonical_documents, load_json
from validate_records import all_records, printed_resolution_checks, semantic_checks, structure_errors


class EvidenceTests(unittest.TestCase):
    def test_known_pair_survives_partial_coverage(self):
        for fields, expected in ((["text"], "refuted"), (["release"], "unresolved")):
            result = lab.projection(fields, {"text": "other"})
            self.assertEqual(result["assessment_state"], expected)
            self.assertEqual(result["missing_rows"], [3])
            self.assertFalse(result["complete"])
            self.assertEqual(result["witness"], lab.projection(fields)["witness"])

    def test_original_row_numbers_after_a_gap(self):
        rows = lab.example_rows()
        rows.insert(1, {"release": 4})
        with patch.object(lab, "example_rows", return_value=rows):
            result = lab.projection(["text"])
        self.assertEqual(result["witness"], (0, 3, ("supported",), False, True))
        self.assertEqual(result["missing_rows"], [1])

    def test_all_forward_graphs(self):
        # The six possible forward edges give 64 graphs. The only possible
        # paths from note to E are direct or via summary.
        nodes = ["note", "summary", "E", "capture"]
        edges = list(combinations(nodes, 2))
        counts = Counter()
        for mask in range(1 << len(edges)):
            graph = {node: [] for node in nodes}
            for bit, (a, b) in enumerate(edges):
                if mask & (1 << bit):
                    graph[a].append(b)
            direct = "E" in graph["note"]
            via = "summary" in graph["note"] and "E" in graph["summary"]
            result = lab.feedback(graph, [{"record": "note", "at": 4}], 5, True)
            state = result["assessment_state"]
            self.assertEqual(state, "refuted" if direct or via else "supported", graph)
            if direct or via:
                path = result["evaluation_paths"]["note"]
                self.assertEqual((path[0], path[-1]), ("note", "E"))
                self.assertTrue(all(b in graph[a] for a, b in zip(path, path[1:])))
            else:
                self.assertEqual(result["evaluation_paths"], {})
            counts["absent" if not (direct or via) else "internal" if graph["E"] else "root"] += 1
        self.assertEqual(counts, {"absent": 24, "internal": 20, "root": 20})

    def test_only_read_time_changes_across_freeze(self):
        examples = load_json("experiments/cards.json")["A4"]
        first = examples[0]["inputs"]
        self.assertEqual(lab.feedback(**first)["assessment_state"], "supported")
        first["inspections"][1]["at"] = 4
        self.assertEqual(first, examples[1]["inputs"])
        self.assertEqual(lab.feedback(**first)["evaluation_paths"], {"note": ["note", "summary", "E"]})

    def test_known_access_outweighs_missing_ancestry(self):
        for graph in ({"note": ["E"]}, {"note": ["E"], "E": ["unknown"]}):
            found = lab.feedback(graph, [{"record": "note", "at": 4}], 5, False)
            self.assertTrue(found["missing"])
            self.assertEqual(found["assessment_state"], "refuted")
            self.assertEqual(found["evaluation_paths"]["note"], ["note", "E"])
        read = [{"record": "E", "at": 0}]
        self.assertEqual(lab.feedback({}, read, 1, True)["evaluation_paths"], {"E": ["E"]})

    def test_cycle_after_e_is_still_invalid(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            lab.feedback({"note": ["E"], "E": ["note"]}, [{"record": "note", "at": 4}], 5, True)

    def test_origin_check_retains_ultimate_acquisition(self):
        graph = {"note": ["E"], "E": ["capture"], "copy": ["capture"], "capture": []}
        self.assertEqual(lab.ancestry("note", graph), ({"capture"}, set()))
        result = lab.independent(["copy", "note"], graph)
        self.assertEqual(result["assessment_state"], "refuted")

    def test_stale_evidence_and_fresh_outcomes(self):
        result = lab.delivery_demo(True, False)
        self.assertNotEqual(result["original_identity"], result["checked_identity"])
        self.assertEqual(result["stale"], ["locator", "click"])
        self.assertEqual(result["failed"], [])
        self.assertEqual(result["fresh_checks"], {"locator": True, "click": False})
        self.assertEqual(result["assessment_state"], "refuted")

    def test_current_failure_and_unknown_identity(self):
        digest = sha256(b"now").hexdigest()
        records = [dict(check=name, executed=True, passed=False, sha256=value)
                   for name, value in (("current", digest), ("past", sha256(b"then").hexdigest()),
                                       ("unspecified", None))]
        result = lab.outcome(b"now", ["current", "past", "unspecified"], records, True)
        self.assertEqual((result["failed"], result["stale"], result["unknown"]),
                         (["current"], ["past"], ["unspecified"]))

    def test_rechecking_does_not_rewrite_the_original_record(self):
        result = lab.delivery_demo(False, True)
        self.assertEqual(result["fresh_checks"], {"locator": True, "click": True})
        self.assertEqual(result["unknown"], ["click"])
        self.assertEqual(result["assessment_state"], "unresolved")


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.docs = dict(canonical_documents())

    def book(self, stem):
        return self.docs["book_records/" + stem + ".json"]

    def reject(self, docs):
        with self.assertRaises(ValueError):
            semantic_checks(list(docs.items()))

    def test_missing_outcome(self):
        del self.docs["book_records/conflict_resolved.json"]
        self.reject(self.docs)

    def test_valid_open_copy_cannot_replace_the_outcome(self):
        other = dict(self.book("conflict_open"), assessment_id="assessment-conflict-3")
        self.assertFalse(structure_errors(other))
        self.docs["book_records/conflict_resolved.json"] = other
        self.reject(self.docs)

    def test_additional_orphan_resolution(self):
        other = dict(self.book("conflict_resolution"), resolution_record_id="orphan",
                     predecessor_assessment_id="missing-prior", outcome_assessment_id="missing-outcome")
        self.assertFalse(structure_errors(other))
        self.docs["fixtures/additional_records.json"]["records"].append(other)
        self.reject(self.docs)

    def test_outcome_must_link_back(self):
        other = dict(self.book("conflict_resolution"), resolution_record_id="duplicate-link")
        self.docs["fixtures/additional_records.json"]["records"].append(other)
        self.reject(self.docs)

    def test_conflict_requires_scoped_endpoints(self):
        for key in ("predecessor_assessment_id", "outcome_assessment_id"):
            docs = deepcopy(self.docs)
            docs["book_records/conflict_resolution.json"][key] = "assessment-action-1"
            self.reject(docs)

    def test_resolution_id_collisions_in_either_direction(self):
        for a, b in (("cyclic", "wrong_release"), ("wrong_release", "cyclic")):
            docs = deepcopy(self.docs)
            docs["book_records/" + a + "_resolution.json"]["resolution_id"] = (
                self.book(b + "_resolution")["resolution_id"])
            self.reject(docs)

    def test_fresh_resolution_id_and_valid_history(self):
        self.book("wrong_release_resolution")["resolution_id"] = "resolution-fresh"
        docs = list(self.docs.items())
        self.assertTrue(semantic_checks(docs)["semantic_checks_passed"])
        self.assertEqual(len(printed_resolution_checks(docs)), 2)
        closed = self.book("conflict_resolved")
        self.assertEqual((closed["conflict_state"], closed["assessment_state"]), ("resolved", "unresolved"))

    def test_all_scoped_assessments_use_a6(self):
        docs = list(self.docs.items())
        scoped = [item for item in all_records(docs) if item["record_type"] == "scoped_assessment"]
        self.assertEqual(len(scoped), 9)
        for record in scoped:
            with self.subTest(scoped=record["assessment_id"]):
                self.assertEqual(record["pattern_id"], "A6")
                record["pattern_id"] = "A8"
                self.assertTrue(structure_errors(record))
                self.reject(self.docs)
                record["pattern_id"] = "A6"
        self.assertEqual(self.book("action_assessment_verified")["pattern_id"], "A8")
        self.assertTrue(semantic_checks(docs)["semantic_checks_passed"])

    def test_metadata_only_link_allowed_in_profile_but_not_in_printed_replay(self):
        self.book("wrong_release_resolution")["assessment_id"] = "assessment-32"
        docs = list(self.docs.items())
        self.assertTrue(semantic_checks(docs)["semantic_checks_passed"])
        with self.assertRaisesRegex(ValueError, "assessment-27"):
            printed_resolution_checks(docs)

    def test_cycle_replay_requires_its_own_link(self):
        self.book("cyclic_resolution")["assessment_id"] = "assessment-27"
        with self.assertRaisesRegex(ValueError, "assessment-28"):
            printed_resolution_checks(list(self.docs.items()))


if __name__ == "__main__":
    unittest.main()
