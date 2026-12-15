"""Preserved witness, resolver, and cost regressions for the Version 5 release.

These finite checks retain the original examples' obligations. New record and
service/controller contracts are exercised in the dedicated integration tests.
"""

from dataclasses import replace
from itertools import product
from math import inf, nan
import unittest

from costs import all_in_cost, review_pipeline_cost
from reference_resolver import (
    Record, Reference, Request, Scope, fixture_records, resolve_reference,
)
from witness import example_rows, first_conflict


class WitnessTests(unittest.TestCase):
    def test_book_conflict_is_inspectable(self):
        rows = example_rows()
        result = first_conflict(rows, lambda r: r["text"], lambda r: r["release"] == 5)
        self.assertEqual(result, (0, 2, "supported", False, True))

    def test_noninjective_projection_can_preserve_answers(self):
        rows = example_rows()
        self.assertNotEqual(rows[0], rows[1])
        self.assertEqual(rows[0]["release"], rows[1]["release"])
        self.assertIsNone(first_conflict(
            rows, lambda r: r["release"], lambda r: r["release"] == 5
        ))

    def test_empty_input_is_no_witness_not_coverage(self):
        self.assertIsNone(first_conflict([], lambda r: r[0], lambda r: r[1]))

    def test_errors_are_not_silently_reported_as_preservation(self):
        with self.assertRaises(TypeError):
            first_conflict(example_rows(), lambda r: [r["release"]], lambda r: True)
        with self.assertRaises(KeyError):
            first_conflict(example_rows(), lambda r: r["text"], lambda r: r["missing"])

    def test_against_pairwise_definition_on_small_sequences(self):
        possible_rows = [(0, False), (0, True), (1, False), (1, True)]
        for rows in product(possible_rows, repeat=4):
            conflicting = [
                (i, j) for i in range(len(rows)) for j in range(i + 1, len(rows))
                if rows[i][0] == rows[j][0] and rows[i][1] != rows[j][1]
            ]
            result = first_conflict(rows, lambda r: r[0], lambda r: r[1])
            self.assertEqual(result is None, not conflicting)
            if result is not None:
                i, j, key, left, right = result
                self.assertIn((i, j), conflicting)
                self.assertEqual((key, left, right), (rows[i][0], rows[i][1], rows[j][1]))


class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.start = Reference("M", "memory", "1")
        self.request = Request("offline_export", Scope("Meridian", "5", "default"))

    def resolve(self, records, budget=3, start=None, request=None):
        return resolve_reference(
            self.start if start is None else start,
            records,
            self.request if request is None else request,
            max_lookups=budget,
        )

    def test_applicable_source_returns_recorded_bearing_not_claim_status(self):
        result = self.resolve(fixture_records(source_release="5"))
        self.assertEqual(result.stop_reason, "source_checked")
        self.assertEqual(result.recorded_bearing, "supports")
        self.assertEqual(result.path, ("M", "R", "D5"))
        self.assertEqual(result.lookups, 3)
        self.assertFalse(hasattr(result, "claim_status"))

    def test_wrong_version_does_not_refute_claim(self):
        result = self.resolve(fixture_records())
        self.assertEqual(result.stop_reason, "out_of_scope")
        self.assertIsNone(result.recorded_bearing)

    def test_cycle_is_separate_from_budget_and_requires_no_repeat_lookup(self):
        result = self.resolve(fixture_records(cyclic=True), budget=2)
        self.assertEqual(result.stop_reason, "cycle")
        self.assertEqual(result.stopped_at, "M")
        self.assertEqual(result.path, ("M", "R"))
        self.assertEqual(result.lookups, 2)
        self.assertIsNone(result.recorded_bearing)

    def test_budget_boundary(self):
        records = fixture_records(source_release="5")
        zero = self.resolve(records, budget=0)
        self.assertEqual((zero.stop_reason, zero.lookups, zero.path),
                         ("budget_exhausted", 0, ()))
        short = self.resolve(records, budget=2)
        self.assertEqual((short.stop_reason, short.stopped_at, short.lookups),
                         ("budget_exhausted", "D5", 2))
        self.assertEqual(self.resolve(records, budget=3).stop_reason, "source_checked")

    def test_unavailable_target(self):
        records = fixture_records(source_release="5")
        del records["D5"]
        result = self.resolve(records)
        self.assertEqual((result.stop_reason, result.lookups), ("unavailable", 3))
        self.assertEqual(result.path, ("M", "R"))

    def test_wrong_kind_and_revision(self):
        records = fixture_records(source_release="5")
        self.assertEqual(self.resolve(records, start=Reference("M", "report", "1")).stop_reason,
                         "kind_mismatch")
        self.assertEqual(self.resolve(records, start=Reference("M", "memory", "2")).stop_reason,
                         "revision_mismatch")

    def test_invalid_or_unknown_validity_stops_before_source(self):
        for validity, expected in (("invalid", "invalid_record"), ("unknown", "validity_unknown")):
            records = fixture_records(source_release="5")
            records["R"] = replace(records["R"], validity=validity)
            result = self.resolve(records)
            self.assertEqual(result.stop_reason, expected)
            self.assertEqual(result.lookups, 2)
            self.assertIsNone(result.recorded_bearing)

    def test_unknown_scope_wrong_question_and_incomplete_path(self):
        records = fixture_records(source_release="5")
        records["D5"] = replace(records["D5"], scope=None)
        self.assertEqual(self.resolve(records).stop_reason, "scope_unknown")
        records = fixture_records(source_release="5")
        different = replace(self.request, question_id="supported_cpu")
        self.assertEqual(self.resolve(records, request=different).stop_reason, "question_mismatch")
        records["R"] = replace(records["R"], next_reference=None)
        self.assertEqual(self.resolve(records).stop_reason, "missing_reference")

    def test_identity_mismatch_and_invalid_budget(self):
        records = fixture_records(source_release="5")
        records["M"] = replace(records["M"], record_id="OTHER")
        self.assertEqual(self.resolve(records).stop_reason, "identity_mismatch")
        with self.assertRaises(ValueError):
            self.resolve({}, budget=-1)
        with self.assertRaises(TypeError):
            self.resolve({}, budget=True)


class CostTests(unittest.TestCase):
    def test_original_all_in_costs(self):
        self.assertEqual(all_in_cost(wrong=8, deferred=20, error_cost=10, deferral_cost=2), 120)
        self.assertEqual(all_in_cost(wrong=16, deferred=0, error_cost=10, deferral_cost=2), 160)

    def test_break_even_and_both_sides(self):
        for rate, expected in ((0.0, 120), (0.1, 140), (0.2, 160), (0.3, 180)):
            actual = review_pipeline_cost(
                wrong=8, deferred=20, error_cost=10,
                review_handling_cost=2, review_error_rate=rate,
            )
            self.assertAlmostEqual(actual, expected)

    def test_all_in_and_handling_are_not_the_same_cost_model(self):
        all_in = all_in_cost(wrong=8, deferred=20, error_cost=10, deferral_cost=2)
        handling = review_pipeline_cost(
            wrong=8, deferred=20, error_cost=10,
            review_handling_cost=2, review_error_rate=0.25,
        )
        self.assertEqual((all_in, handling), (120, 170))

    def test_invalid_inputs_do_not_produce_plausible_totals(self):
        for value in (-1, inf, nan):
            with self.assertRaises(ValueError):
                all_in_cost(wrong=8, deferred=20, error_cost=value, deferral_cost=2)
        with self.assertRaises(TypeError):
            all_in_cost(wrong=True, deferred=20, error_cost=10, deferral_cost=2)
        with self.assertRaises(ValueError):
            review_pipeline_cost(wrong=8, deferred=20, error_cost=10,
                                 review_handling_cost=2, review_error_rate=1.1)


if __name__ == "__main__":
    unittest.main()
