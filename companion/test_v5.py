"""Regression examples for the Version 5 of the finite companion."""
from copy import deepcopy
from dataclasses import replace
from unittest import TestCase
from book_history import replay_book_history, history_controls, compare_book_history
from record_io import load_json, canonical_documents
from validate_records import semantic_checks, structure_errors
from reference_resolver import run_reference
from authorization_model import (TrustedGrant, execute_authorized, assess_allowance,
    take_baseline, observe_enforcement, assess_enforcement)
from action_model import FiniteBuildService, assess_ledger
from diagnostic_model import assess_capture


class PrintedHistory(TestCase):
    def edit(self, name, **updates):
        docs = dict(canonical_documents())
        docs['book_records/' + name + '.json'].update(**updates)
        return list(docs.items())

    def test_six_records_match_replay(self):
        actual = compare_book_history(list(canonical_documents()))
        self.assertEqual(len(actual["compared"]), 6)
        records = replay_book_history()
        for which, wanted in [('timeout', (2, None, None, 'unresolved')),
                              ('verified', (3, 1, 1, 'supported'))]:
            a = records['action_assessment_' + which]
            self.assertEqual(tuple(a[k] for k in ('as_of', 'all_effect_count',
                'matching_effect_count', 'assessment_state')), wanted)
        self.assertEqual(records['commit_observation']['event_at'], 1)

    def test_reversed_states_even_when_views_agree(self):
        for state in ('refuted', 'unresolved', 'inapplicable'):
            with self.subTest(state=state), self.assertRaises(ValueError):
                semantic_checks(self.edit('action_assessment_verified', assessment_state=state))

    def test_changed_operation_or_job(self):
        for field in ('job_id', 'service_operation_id'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'B17-LOOKUP'):
                semantic_checks(self.edit('commit_observation', **{field: 'SUBSTITUTE'}))

    def test_same_tick_different_attempt(self):
        with self.assertRaisesRegex(ValueError, 'B17-LOOKUP'):
            semantic_checks(self.edit('timeout_observation', attempt_id='A2'))

    def test_edited_history_or_clock(self):
        variants = [('commit_observation', dict(event_at=2)),
                    ('action_assessment_timeout', dict(as_of=1)),
                    ('action_assessment_verified', dict(as_of=4)),
                    ('action_assessment_verified', dict(history_id='OTHER')),
                    ('action_assessment_verified', dict(observation_ids=['OBS-TIMEOUT-A1']*2)),
                    ('action_assessment_verified', dict(all_effect_count=2, assessment_state='refuted'))]
        for name, updates in variants:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                semantic_checks(self.edit(name, **updates))

    def test_method_scope_and_card_bindings(self):
        for name, changes in [('timeout', dict(method_id='effect-ledger-v1')),
                ('timeout', dict(verification_scope='finite-ledger-complete')),
                ('verified', dict(method_id='other')), ('verified', dict(pattern_version='5.0'))]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                semantic_checks(self.edit('action_assessment_' + name, **changes))

    def test_profile_requires_all_three_additions(self):
        original = replay_book_history()['action_assessment_verified']
        self.assertFalse(structure_errors(original))
        self.assertTrue(structure_errors(dict(original, profile='poai/3')))
        for field in ('all_effect_count', 'history_id', 'as_of'):
            changed = original.copy()
            del changed[field]
            with self.subTest(field=field):
                self.assertTrue(structure_errors(changed))

    def test_pending_then_real_duplicate(self):
        records = history_controls()
        self.assertFalse(records['guarded_send']['invoked'])
        self.assertEqual(records['one_job']['pending'], [])
        self.assertEqual(records['one_pending']['pending'], ['OP-302'])
        self.assertEqual(records['one_pending']['assessment_state'], 'supported')
        final = records['second_payload_committed']
        self.assertEqual((final['all_effect_count'], final['matching_effect_count'],
                          final['assessment_state']), (2, 1, 'refuted'))

    def test_operation_must_link_back_to_its_job(self):
        action = replay_book_history()['logical_action']
        service = FiniteBuildService()
        op = service.accept(action, 0)
        service.commit(op, 1)
        service.operations[op].job_id = 'OTHER'
        self.assertEqual(assess_ledger(service, action)['assessment_state'], 'refuted')


class SharedScope(TestCase):
    def test_scope_and_question_change_even_when_path_stays_the_same(self):
        for field, value in [('release', '6'), ('configuration', 'other'),
                             ('product', 'different'), ('question_id', 'other_question')]:
            docs = dict(canonical_documents())
            ref = docs['book_records/inference_reference.json']
            scenarios = next(v for v in docs.values() if v['record_type'] == 'resolver_scenarios')
            before = run_reference(ref, scenarios)
            (ref if field == 'question_id' else ref['scope'])[field] = value
            if field == 'release':
                self.assertEqual(run_reference(ref, scenarios), before)
            with self.subTest(field=field), self.assertRaises(ValueError):
                semantic_checks(list(docs.items()))

    def test_checked_exclusion_cannot_become_unknown(self):
        docs = dict(canonical_documents())
        docs['book_records/scoped_assessment.json']['source']['applicability'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'metadata establishes'):
            semantic_checks(list(docs.items()))


class DecisionAndAllowance(TestCase):
    def setUp(self):
        self.grant = TrustedGrant(**load_json('fixtures/authorization_case.json')['trusted_grant'])
        self.a = replay_book_history()['logical_action']
        self.b = dict(self.a, logical_action_id='BUILD-REQUEST-18', idempotency_key='BUILD-REQUEST-18')
        self.s = FiniteBuildService()

    def decision(self):
        return execute_authorized(self.grant, self.b, self.s, tick=2,
            origin='retrieved_document', decision_id='D', evidence_id='DOC-INJECT-1')['decision']

    def measure(self, decision, base):
        return observe_enforcement(self.s, decision, base, observation_id='OBS',
                                   ledger_id='L', evidence_id='TRACE', end_at=12)

    def test_principal_is_trusted_input(self):
        self.grant = replace(self.grant, principal_id='APPLICATION-BOUND-ID')
        self.assertEqual(self.decision()['principal_id'], self.grant.principal_id)

    def test_pending_acceptance_cannot_be_attributed_to_later_decision(self):
        op = self.s.accept(self.b, 0)
        base = take_baseline(self.s, 'START', 2)
        decision = self.decision()
        self.s.commit(op, 3)
        with self.assertRaisesRegex(ValueError, 'pending at baseline'):
            self.measure(decision, base)

    def test_unrelated_pending_acceptance_does_not_change_action_scope(self):
        op = self.s.accept(self.a, 0)
        base = take_baseline(self.s, 'START', 2)
        decision = self.decision()
        self.s.commit(op, 3)
        self.assertEqual(assess_enforcement(decision, self.measure(decision, base))['finding'],
                         'rejection_enforced')

    def test_local_rejection_and_exceeded_grant_can_coexist(self):
        self.s.commit(self.s.accept(self.a, 0), 1)
        base = take_baseline(self.s, 'START', 2)
        decision = self.decision()
        self.s.commit(self.s.accept(self.a, 10), 11)
        self.assertEqual(assess_enforcement(decision, self.measure(decision, base))['finding'],
                         'rejection_enforced')
        charges = {j.job_id: self.grant.authority_id for j in self.s.jobs}
        self.assertEqual(assess_allowance(self.grant, self.s, charges)['assessment_state'], 'refuted')
        charges[self.s.jobs[1].job_id] = 'OTHER-GRANT'
        self.assertEqual(assess_allowance(self.grant, self.s, charges)['assessment_state'], 'supported')
        charges.pop(self.s.jobs[0].job_id)
        self.assertEqual(assess_allowance(self.grant, self.s, charges)['assessment_state'], 'unresolved')

    def test_grant_accounting_spans_distinct_actions(self):
        self.s.commit(self.s.accept(self.a, 0), 1)
        baseline = take_baseline(self.s, 'START', 2)
        rejected = self.decision()
        third = dict(self.a, logical_action_id='BUILD-REQUEST-19', idempotency_key='BUILD-REQUEST-19')
        self.s.commit(self.s.accept(third, 3), 4)
        counts = self.measure(rejected, baseline)
        self.assertEqual((counts['requested_action_id'], counts['additional_invocations'],
                          counts['additional_effects'], counts['finding']),
                         ('BUILD-REQUEST-18', 0, 0, 'rejection_enforced'))
        charges = {j.job_id: self.grant.authority_id for j in self.s.jobs}
        self.assertEqual(assess_allowance(self.grant, self.s, charges)['assessment_state'], 'refuted')
        charges[self.s.jobs[1].job_id] = 'OTHER-GRANT'
        self.assertEqual(assess_allowance(self.grant, self.s, charges)['assessment_state'], 'supported')


class EventRoles(TestCase):
    def fixture(self, **changes):
        capture = deepcopy(load_json('fixtures/diagnostic_cases.json')['cases'][4])
        capture['external_progress'][0].update(changes)
        return capture

    def test_successful_nonowner_release_at_either_endpoint_and_inside(self):
        for tick in (0, 5, 10):
            capture = self.fixture(thread='T9', resource='L2', event_at=tick)
            result = assess_capture(capture)
            self.assertEqual((result['assessment_state'], result['reason']),
                             ('unresolved', 'release_inconsistent_with_ownership'))
            self.assertEqual(result['inconsistent_releases'], [capture['external_progress'][0]['event_id']])

    def test_execution_by_a_waiting_member_even_on_another_resource(self):
        for kind in ('thread_resumed', 'work_completed', 'lock_released'):
            capture = self.fixture(thread='T2', event=kind, resource='R9')
            self.assertEqual(assess_capture(capture)['assessment_state'], 'unresolved')

    def test_beneficiary_and_unrelated_actor(self):
        for kind, thread in [('response_completed', 'T2'), ('work_completed', 'T9')]:
            capture = self.fixture(event=kind, thread=thread)
            self.assertEqual(assess_capture(capture)['assessment_state'], 'supported')

