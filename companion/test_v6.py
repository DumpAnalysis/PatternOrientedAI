"""Version 6 experiments. These checks cover named finite claims only."""
import unittest
from copy import deepcopy
from hashlib import sha256
from itertools import permutations

from record_io import load_json
import card_labs as lab


class CardTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_json("experiments/cards.json")

    def get(self, card, i=0):
        return deepcopy(self.cases[card][i]["inputs"])

    def test_inventory_and_all_declared_outcomes(self):
        results = lab.run_cases()
        self.assertEqual(len(results), 42)
        self.assertEqual(len({(r['card'], r['kind']) for r in results}), 42)
        for card in lab.CHECKS:
            with self.subTest(card=card):
                self.assertEqual(lab.run_cases(card)[0]["result"]["assessment_state"], "supported")

    def test_wrong_expected_state_in_every_case_fails(self):
        for card, examples in self.cases.items():
            for n, control in enumerate(examples):
                changed = deepcopy(self.cases)
                old = control["expect"]["assessment_state"]
                changed[card][n]["expect"]["assessment_state"] = "refuted" if old == "supported" else "supported"
                with self.subTest(card=card, n=n), self.assertRaises(ValueError):
                    lab.run_cases(card, changed)

    def test_duplicate_controls_cannot_hide_a_missing_one(self):
        self.cases['A1'][1] = self.cases['A1'][0]
        with self.assertRaises(ValueError):
            lab.run_cases(cases=self.cases)

    def test_a1_alias_closure_is_order_independent(self):
        a = self.get("A1", 1)
        for order in permutations(a["aliases"]):
            a.update(aliases=order, complete=False)
            self.assertEqual(lab.unit_boundary(**a)["witness"], ["train-1", "test-2"])

    def test_a2_join_and_missing_input(self):
        a = self.get("A2", 1)
        a["case"]["nodes"][1]["dependencies"].append("missing")
        result = lab.feature_time(**a)
        self.assertEqual(result["bound_kind"], "lower_bound")
        self.assertEqual(result["dependency_path"], ["feature", "right", "extra"])
        self.assertEqual(result["assessment_state"], "refuted")

    def test_a3_witness_names_both_inputs(self):
        self.assertEqual(lab.projection(["text"])["witness"], (0, 2, ("supported",), False, True))
        self.assertIsNone(lab.projection(["release", "text"])["witness"])

    def test_a4_freeze_precedes_same_tick_read(self):
        a = self.get("A4")
        self.assertEqual(lab.feedback(**a)["pre_freeze"], ["report"])
        a["inspections"][1]["at"] -= 1
        self.assertEqual(lab.feedback(**a)["evaluation_derived"], ["note"])

    def test_a4_log_gaps_and_unknown_times(self):
        a = self.get("A4")
        a["complete"] = False
        self.assertEqual(lab.feedback(**a)["assessment_state"], "unresolved")
        a["complete"] = True
        a["inspections"][1]["at"] = None
        self.assertEqual(lab.feedback(**a)["missing"], ["note"])

    def test_a5_distinct_denominators(self):
        a = self.get("A5")
        a["rows"][1]["correct"] = True
        self.assertEqual(lab.selective(**a)["selective_risk"], 0)
        a["rows"][1]["correct"] = None
        r = lab.selective(**a)
        self.assertEqual((r["answer_coverage"], r["selective_risk"], r["review_error_rate"]), (.5, None, 0))

    def test_a5_zero_answered_and_capacity(self):
        a = self.get("A5")
        a["rows"] = a["rows"][2:]
        a["capacity"] = 1
        r = lab.selective(**a)
        self.assertEqual((r["selective_risk"], r["over_capacity"], r["assessment_state"]), (None, True, "refuted"))

    def test_a5_eligibility_and_threshold_equality(self):
        a = self.get("A5")
        a["rows"][1]["score"] = a["threshold"]
        self.assertEqual(lab.selective(**a)["wrong_route"], [])
        a["rows"][2]["route"] = "answer"
        self.assertEqual(lab.selective(**a)["wrong_route"], ["3"])

    def test_a6_two_sided_and_one_sided_findings(self):
        a = self.get("A6", 1)
        self.assertEqual(lab.scoped_sources(**a)["assessment_state"], "unresolved")
        a["inspections"].pop(0)
        self.assertEqual(lab.scoped_sources(**a)["assessment_state"], "refuted")
        a["inspections"].pop(0)
        self.assertEqual(lab.scoped_sources(**a)["assessment_state"], "unresolved")

    def test_a7_reassessment_preserves_old_claim(self):
        a = self.get("A7", 2)
        old = deepcopy(a["original"])
        a["update"] = dict(a["question"], inspected=True, assessment_state="refuted")
        r = lab.qualified_memory(**a)
        self.assertEqual(a["original"], old)
        self.assertEqual(r["history"][0], old)
        self.assertEqual(r["history"][1]["predecessor"], old["id"])
        self.assertEqual(r["assessment_state"], "refuted")
        a["update"]["configuration"] = "other"
        self.assertEqual(lab.qualified_memory(**a)["assessment_state"], "unresolved")

    def test_a7_retirement_and_lost_qualification(self):
        a = self.get("A7")
        a["retire"] = True
        r = lab.qualified_memory(**a)
        self.assertFalse(r["deletion_verified"])
        self.assertFalse(r["reusable"])
        a["retire"] = False
        del a["original"]["release"]
        self.assertEqual(lab.qualified_memory(**a)["assessment_state"], "unresolved")

    def test_a8_three_senders_all_causal_interleavings(self):
        operations = [(k, n) for k in ("accept", "commit") for n in "abc"]
        count = 0
        for order in permutations(operations):
            if any(order.index(("accept", n)) > order.index(("commit", n)) for n in "abc"):
                continue
            r = lab.action_history([(k, n, t) for t, (k, n) in enumerate(order)])
            self.assertEqual((r["all_effect_count"], len(set(r["operations"].values()))), (1, 1))
            count += 1
        self.assertEqual(count, 90)

    def test_a9_locates_first_lost_distinction(self):
        for stage in self.get("A9")["stages"]:
            a = self.get("A9")
            a["stages"][stage] = ["send"]
            r = lab.observation(**a)
            self.assertEqual((r["first_loss"], r["assessment_state"]), (stage, "refuted"))

    def test_a9_missing_later_stage_does_not_restore_data(self):
        a = self.get("A9", 1)
        a["coverage"]["consumption"] = None
        self.assertEqual(lab.observation(**a)["assessment_state"], "refuted")

    def test_a10_one_shared_origin_among_several(self):
        a = self.get("A10")
        a["parents"]["archive"] += ["capture1", "unidentified"]
        r = lab.independent(**a)
        self.assertEqual(r["shared"][0]["roots"], ["capture1"])
        self.assertEqual(r["assessment_state"], "refuted")

    def test_a10_rejects_cyclic_ancestry(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            lab.independent(["guide", "summary"], {"guide": ["summary"], "summary": ["guide"]})

    def test_a11_closed_endpoint_and_uncertainty(self):
        a = self.get("A11")
        a["sensor"]["start"] = 18
        self.assertEqual(lab.correspondence(**a)["assessment_state"], "unresolved")
        a["frame"]["uncertainty"] = a["sensor"]["uncertainty"] = 0
        self.assertEqual(lab.correspondence(**a)["assessment_state"], "supported")
        a["sensor"]["start"] = 19
        self.assertEqual(lab.correspondence(**a)["assessment_state"], "refuted")
        a["tolerance"] = 1
        self.assertEqual(lab.correspondence(**a)["assessment_state"], "supported")

    def test_a11_unverified_identity(self):
        a = self.get("A11")
        a["sensor"]["object"] = None
        self.assertEqual(lab.correspondence(**a)["assessment_state"], "unresolved")

    def test_a12_empty_and_skipped_checks(self):
        for complete, state in ((True, "refuted"), (False, "unresolved")):
            self.assertEqual(lab.outcome(b"a", ["x"], [], complete)["assessment_state"], state)
        skip = dict(check="x", executed=False, passed=True, sha256=sha256(b"a").hexdigest())
        self.assertEqual(lab.outcome(b"a", ["x"], [skip], True)["failed"], ["x"])

    def test_a12_checked_bytes_must_be_delivered(self):
        self.assertEqual(lab.delivery_demo(True, False)["failed"], ["locator", "click"])
        self.assertEqual(lab.delivery_demo(False, True)["unknown"], ["click"])
        self.assertEqual(lab.delivery_demo(False, False)["assessment_state"], "supported")

    def test_a13_untrusted_request_never_dispatched(self):
        for action in ("BUILD-REQUEST-17", "BUILD-REQUEST-18"):
            self.assertEqual(lab.authority(action, False)["invocations"], 0)
        self.assertEqual(lab.authority("BUILD-REQUEST-18", True)["decision"]["reason"], "outside_authorized_action")

    def test_a14_unchanged_structure_can_hide_all_wrong_answers(self):
        clean = lab.envelope("C31-OBS-02", [False]*5)
        poor = lab.envelope("C31-OBS-02", [True]*5)
        self.assertEqual(clean["assessment_state"], poor["assessment_state"])
        self.assertEqual((clean["simulated_error_rate"], poor["simulated_error_rate"]), (0, 1))

    def test_invalid_inputs_are_not_findings(self):
        for fn, a in [(lab.selective, dict(self.get("A5"), threshold=float("nan"))),
                      (lab.feature_time, {"case": dict(self.get("A2")["case"], cutoff=True)}),
                      (lab.correspondence, dict(self.get("A11"), tolerance=-1)),
                      (lab.outcome, dict(delivered=b"a", required=[], records=[], complete=True))]:
            with self.subTest(name=fn.__name__), self.assertRaises(ValueError):
                fn(**a)


if __name__ == "__main__":
    unittest.main()

