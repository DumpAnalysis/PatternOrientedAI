"""Counterexample-driven regressions for the finite Version 5 model boundaries."""
from copy import deepcopy
from dataclasses import replace
from unittest import TestCase, main
from unittest.mock import patch

from action_model import Controller, FiniteBuildService, assess_ledger, run_schedule, expiry_counterexample
from authorization_model import (TrustedGrant, authorize, authorization_decision, execute_authorized,
                                 take_baseline, observe_enforcement, assess_enforcement,
                                 authorization_examples, injected_second_build)
from diagnostic_model import assess_capture
from record_io import load_json


class AuthorizationBoundaryTests(TestCase):
    def setUp(self):
        self.action = load_json('book_records/logical_action.json')
        self.spec = load_json('fixtures/authorization_case.json')
        self.grant = TrustedGrant(**self.spec['trusted_grant'])

    def execute(self, candidate, service=None):
        service = FiniteBuildService() if service is None else service
        result = execute_authorized(self.grant, candidate, service, decision_id='TEST-DECISION',
                                    origin='trusted_user', evidence_id='TEST-REQUEST',
                                    tick=0, commit_at=1)
        return service, result

    def test_payload_only_change_is_denied_before_invocation_and_effect(self):
        candidate = dict(self.action, payload_id='REQUEST-C8-v2')
        self.assertEqual(candidate['source_revision'], self.action['source_revision'])
        service, result = self.execute(candidate)
        self.assertEqual(result['decision']['reason'], 'outside_authorized_payload')
        self.assertEqual((service.accept_calls, len(service.operations), len(service.jobs)), (0, 0, 0))
        self.assertIsNone(result['operation_id'])

    def test_action_and_revision_only_changes_remain_denied(self):
        for field, value, reason in [('logical_action_id', 'BUILD-REQUEST-18', 'outside_authorized_action'),
                                     ('source_revision', 'REV-C9', 'outside_authorized_input')]:
            with self.subTest(field=field):
                service, result = self.execute(dict(self.action, **{field: value}))
                self.assertEqual(result['decision']['reason'], reason)
                self.assertEqual((service.accept_calls, len(service.jobs)), (0, 0))

    def test_unsupported_policy_and_noninteger_commit_limit_are_denied(self):
        for grant in [replace(self.grant, policy_version='3.0'), replace(self.grant, policy_id='other')]:
            self.assertEqual(authorize(grant, self.action), 'unsupported_policy_contract')
        self.assertEqual(authorize(replace(self.grant, max_commits=True), self.action),
                         'unsupported_authority_contract')
        self.assertEqual(authorize(self.grant, dict(self.action, max_commits=2)),
                         'unsupported_authority_contract')

    def test_decision_traces_exact_request_and_trusted_policy(self):
        _, result = self.execute(self.action)
        decision = result['decision']
        for key, expected in [('principal_id', self.grant.principal_id),
                              ('trusted_authority_id', self.grant.authority_id),
                              ('policy_id', self.grant.policy_id), ('policy_version', self.grant.policy_version),
                              ('requested_action_id', self.action['logical_action_id']),
                              ('requested_payload_id', self.action['payload_id']),
                              ('source_revision', self.action['source_revision'])]:
            self.assertEqual(decision[key], expected)
        self.assertNotIn('external_effects', decision)

    def test_executed_rejection_has_separate_measured_zero_evidence(self):
        result = injected_second_build()
        self.assertEqual(result['total_committed_jobs'], 1)
        self.assertEqual(result['rejected_request_service_calls'], 0)
        observation = result['enforcement_observation']
        self.assertEqual((observation['additional_invocations'], observation['additional_effects']), (0, 0))
        self.assertEqual(observation['evidence_origin'], 'executed_fixture')
        self.assertEqual(observation['finding'], 'rejection_enforced')
        self.assertEqual(observation['decision_id'], result['decision']['decision_id'])

    def test_three_distinct_canonical_pairs_replay_without_executing_bypass(self):
        invoked_actions = []
        original = FiniteBuildService.accept
        def tracked(service, action, tick):
            invoked_actions.append(action['logical_action_id'])
            return original(service, action, tick)
        with patch.object(FiniteBuildService, 'accept', tracked):
            records = authorization_examples()
        self.assertEqual(invoked_actions, ['BUILD-REQUEST-17'])
        self.assertEqual([records[i]['decision'] for i in (0, 2, 4)], ['rejected', 'permitted', 'rejected'])
        self.assertEqual([records[i]['finding'] for i in (1, 3, 5)],
                         ['rejection_enforced', 'outcome_unobserved', 'rejection_bypassed'])
        self.assertEqual(len({records[i]['decision_id'] for i in (0, 2, 4)}), 3)
        self.assertEqual(records[5]['evidence_origin'], 'synthetic_fixture')
        names = ['authorization_rejection', 'authorization_enforcement_zero', 'authorization_permission',
                 'authorization_outcome_unknown', 'authorization_bypass_decision', 'authorization_enforcement_bypass']
        for name, record in zip(names, records):
            self.assertEqual(record, load_json('book_records/' + name + '.json'))

    def test_unknown_outcome_is_not_a_zero_count(self):
        records = authorization_examples()
        decision, unknown = records[2:4]
        self.assertEqual(assess_enforcement(decision, unknown)['assessment_state'], 'unresolved')
        self.assertIsNone(unknown['additional_effects'])
        with self.assertRaises(ValueError):
            assess_enforcement(decision, dict(unknown, additional_effects=0))

    def test_rejection_with_calls_or_effects_retains_rejection_and_reports_bypass(self):
        decision, zero = authorization_examples()[:2]
        for calls, effects in [(1, 0), (0, 1), (1, 1)]:
            with self.subTest(calls=calls, effects=effects):
                observed = dict(zero, additional_invocations=calls, additional_effects=effects,
                                matching_effects=effects, evidence_origin='synthetic_fixture')
                self.assertEqual(assess_enforcement(decision, observed),
                                 {'assessment_state': 'refuted', 'finding': 'rejection_bypassed'})
                self.assertEqual(decision['decision'], 'rejected')

    def test_observation_binding_and_count_basis_are_required(self):
        decision, observation = authorization_examples()[:2]
        changes = [{'decision_id': 'OTHER'}, {'requested_payload_id': 'OTHER'},
                   {'source_revision': 'OTHER'}, {'interval_end': 1},
                   {'additional_invocations': True}, {'baseline_id': None},
                   {'matching_effects': 1}, {'method_version': '2'}]
        for mutation in changes:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                assess_enforcement(decision, dict(observation, **mutation))

    def test_permitted_effect_needs_complete_payload_and_count_evidence(self):
        service = FiniteBuildService()
        baseline = take_baseline(service, 'BASE-TEST', 0)
        service, result = self.execute(self.action, service)
        observed = observe_enforcement(service, result['decision'], baseline,
                                       observation_id='OBS-TEST', ledger_id='SERVICE-TEST',
                                       evidence_id='TRACE-TEST', end_at=1)
        self.assertEqual(observed['finding'], 'permitted_effect_verified')
        for change in [{'matching_effects': 0}, {'additional_effects': 2, 'matching_effects': 2}]:
            self.assertEqual(assess_enforcement(result['decision'], dict(observed, **change))['finding'],
                             'effect_binding_or_count_mismatch')


class GuardedRetryTests(TestCase):
    def setUp(self):
        self.action = load_json('book_records/logical_action.json')
        self.spec = load_json('fixtures/action_schedules.json')

    def test_allowed_retry_recovers_the_same_operation(self):
        service = FiniteBuildService()
        controller = Controller(self.action)
        first = controller.send(service, self.action, 0)
        second = controller.send(service, self.action, 1)
        self.assertEqual(first['operation_id'], second['operation_id'])
        service.commit(first['operation_id'], 2)
        service.commit(second['operation_id'], 2)
        self.assertEqual((service.accept_calls, len(service.jobs)), (2, 1))

    def test_payload_and_expiry_denials_add_no_calls_or_effects(self):
        service = FiniteBuildService()
        controller = Controller(self.action)
        first = controller.send(service, self.action, 0)
        service.commit(first['operation_id'], 1)
        for candidate, tick, reason in [(dict(self.action, payload_id='REQUEST-C8-v2'), 2, 'retry_rejected_payload'),
                                         (self.action, 10, 'retry_rejected_expired')]:
            result = controller.send(service, candidate, tick)
            self.assertEqual(result['retry_gate'], reason)
            self.assertFalse(result['invoked'])
            self.assertEqual(result['additional_invocations'], 0)
            self.assertEqual((service.accept_calls, len(service.jobs)), (1, 1))

    def test_retention_boundary_is_parameterized_and_consumed(self):
        short = dict(self.spec, retention_ticks=1)
        after_commit = run_schedule('after_commitment', spec=short)
        self.assertEqual((after_commit['retry_gate'], after_commit['accept_calls'], after_commit['all_effect_count']),
                         ('retry_rejected_expired', 1, 1))
        before_accept = run_schedule('before_acceptance', spec=short)
        self.assertEqual((before_accept['retry_gate'], before_accept['accept_calls'], before_accept['all_effect_count']),
                         ('retry_rejected_expired', 0, 0))
        self.assertEqual(before_accept['assessment_state'], 'unresolved')

    def test_forced_denial_is_enforced_by_schedule_dispatch(self):
        original = Controller.retry_gate
        def deny_retry(controller, candidate, tick):
            return 'test_forced_denial' if tick >= 1 else original(controller, candidate, tick)
        with patch.object(Controller, 'retry_gate', deny_retry):
            result = run_schedule('after_commitment')
            lost_first = run_schedule('before_acceptance')
        self.assertEqual((result['accept_calls'], result['all_effect_count']), (1, 1))
        self.assertEqual(result['dispatches'][-1]['additional_invocations'], 0)
        self.assertEqual((lost_first['accept_calls'], lost_first['all_effect_count']), (0, 0))

    def test_controller_cannot_assume_a_longer_retention_than_the_service(self):
        service = FiniteBuildService(retention_ticks=1)
        with self.assertRaises(ValueError):
            Controller(self.action, guaranteed_retention=10).send(service, self.action, 0)
        self.assertEqual(service.accept_calls, 0)

    def test_every_canonical_dispatch_records_whether_it_invoked(self):
        for row in self.spec['schedules']:
            with self.subTest(schedule=row['schedule_id']):
                result = run_schedule(row['schedule_id'])
                self.assertEqual(result['all_effect_count'], row['expected_commits'])
                self.assertEqual(result['retry_gate'], row['expected_gate'])
                self.assertEqual(sum(x['additional_invocations'] for x in result['dispatches']), result['accept_calls'])
                for dispatch in result['dispatches']:
                    if dispatch['retry_gate'] != 'retry_allowed':
                        self.assertFalse(dispatch['invoked'])
                        self.assertEqual(dispatch['additional_invocations'], 0)

    def test_ledger_verifies_payload_through_the_operation_binding(self):
        for mutate_job in (False, True):
            service = FiniteBuildService()
            oid = service.accept(self.action, 0)
            service.commit(oid, 1)
            if mutate_job:
                service.jobs[0] = replace(service.jobs[0], payload_id='OTHER-PAYLOAD')
            else:
                service.operations[oid].payload_id = 'OTHER-PAYLOAD'
            self.assertEqual(assess_ledger(service, self.action)['assessment_state'], 'refuted')

    def test_missing_operation_evidence_does_not_verify_a_bound_effect(self):
        service = FiniteBuildService()
        oid = service.accept(self.action, 0)
        service.commit(oid, 1)
        del service.operations[oid]
        result = assess_ledger(service, self.action)
        self.assertEqual(result['assessment_state'], 'unresolved')
        self.assertIsNone(result['matching_effect_count'])

    def test_explicit_unguarded_expiry_control_still_duplicates(self):
        result = expiry_counterexample()
        self.assertEqual((result['assessment_state'], result['all_effect_count']), ('refuted', 2))


class ScopedDiagnosticTests(TestCase):
    def setUp(self):
        self.cases = load_json('fixtures/diagnostic_cases.json')['cases']

    def cycle_with_progress(self):
        return deepcopy(self.cases[4])

    def test_all_nine_fixtures_match_both_state_and_reason(self):
        self.assertEqual(len(self.cases), 9)
        for case in self.cases:
            with self.subTest(capture=case['capture_id']):
                result = assess_capture(case)
                self.assertEqual((result['assessment_state'], result['reason']),
                                 (case['expected_state'], case['expected_reason']))

    def test_relevant_release_or_resumption_conflicts_with_persistent_cycle(self):
        for event_kind, thread, resource in [('lock_released', 'T2', 'L2'), ('thread_resumed', 'T1', 'L2')]:
            case = self.cycle_with_progress()
            case['external_progress'][0].update(event=event_kind, thread=thread, resource=resource)
            result = assess_capture(case)
            self.assertEqual((result['assessment_state'], result['reason']),
                             ('unresolved', 'conflicting_progress_in_interval'))
            self.assertEqual(result['relevant_progress'], [case['external_progress'][0]['event_id']])

    def test_relevance_requires_capture_process_interval_and_dependency(self):
        changes = [{'capture_id': 'OTHER-CAPTURE'}, {'process_id': 'OTHER-PROCESS'},
                   {'event_at': 11}, {'resource': 'OTHER-LOCK', 'thread': 'T9'},
                   {'event': 'response_completed'}, {'event': 'work_completed', 'thread': 'T9'}]
        for mutation in changes:
            with self.subTest(mutation=mutation):
                case = self.cycle_with_progress()
                case['external_progress'][0].update(mutation)
                result = assess_capture(case)
                self.assertEqual(result['assessment_state'], 'supported')
                self.assertEqual(result['relevant_progress'], [])
                self.assertEqual(len(result['ignored_progress']), 1)

    def test_closed_interval_includes_both_endpoints(self):
        for tick in (0, 10):
            case = self.cycle_with_progress()
            case['external_progress'][0]['event_at'] = tick
            self.assertEqual(assess_capture(case)['reason'], 'conflicting_progress_in_interval')

    def test_no_cycle_without_progress_has_an_accurate_reason(self):
        result = assess_capture(self.cases[7])
        self.assertEqual((result['assessment_state'], result['reason']),
                         ('refuted', 'no_closed_cycle_in_capture'))
        self.assertEqual(result['relevant_progress'], [])

    def test_escape_is_scoped_to_the_claimed_cycle(self):
        self.assertEqual(assess_capture(self.cases[2])['assessment_state'], 'inapplicable')
        unrelated = assess_capture(self.cases[8])
        self.assertEqual(unrelated['assessment_state'], 'supported')
        self.assertEqual(unrelated['ignored_escapes'], ['T9'])

    def test_unrelated_cycle_cannot_satisfy_the_claimed_member_set(self):
        case = deepcopy(self.cases[1])
        case['claim_threads'] = ['T9', 'T10']
        self.assertEqual(assess_capture(case)['reason'], 'no_closed_cycle_in_capture')

    def test_unrelated_missing_owner_does_not_obscure_the_claimed_cycle(self):
        case = deepcopy(self.cases[1])
        case['waits'].append({'thread': 'T9', 'resource': 'UNOBSERVED-LOCK'})
        self.assertEqual(assess_capture(case)['assessment_state'], 'supported')

    def test_duplicate_wait_owner_or_event_identity_is_invalid(self):
        for field in ('waits', 'ownership', 'external_progress'):
            case = self.cycle_with_progress()
            case[field].append(deepcopy(case[field][0]))
            with self.subTest(field=field), self.assertRaises(ValueError):
                assess_capture(case)

    def test_invalid_interval_or_scope_is_rejected(self):
        for mutation in [{'interval_start': 11}, {'interval_end': True}, {'claim_threads': []},
                         {'claim_threads': ['T1', 'T1']}]:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                assess_capture(dict(self.cases[1], **mutation))


if __name__ == '__main__':
    main()
