# Version 7 book record selection: poai/4

Each YAML view is generated from its same-named canonical JSON file by
`python record_io.py`. All emitted lines fit within 42 columns. Typesetting
may add line/page breaks, but must preserve the complete record text.

| Suggested heading | Generated YAML | Identity |
| --- | --- | --- |
| A scoped evidence assessment | scoped_assessment.yaml | assessment-27 |
| An inference reference and its lookup budget | inference_reference.yaml | ref-M-1 |
| A retrieved source outside the requested release | wrong_release_resolution.yaml | resolution-wrong-release |
| A cycle in the provenance path | cyclic_resolution.yaml | resolution-cycle |
| One authorized logical build action | logical_action.yaml | BUILD-REQUEST-17 |
| The first attempt of that action | action_attempt.yaml | A1 |
| A caller-side timeout observation | timeout_observation.yaml | OBS-TIMEOUT-A1 |
| A later observation of authoritative commitment | commit_observation.yaml | OBS-COMMIT-301 |
| The initial unresolved outcome assessment | action_assessment_timeout.yaml | assessment-action-1 |
| A linked reassessment after effect verification | action_assessment_verified.yaml | assessment-action-2 |
| Applicable supporting and contrary evidence | conflict_open.yaml | assessment-conflict-1 |
| A conflict-handling decision | conflict_resolution.yaml | resolution-conflict-1 |
| A resolved conflict with an unresolved claim | conflict_resolved.yaml | assessment-conflict-2 |
| Rejection of an injected second-build request | authorization_rejection.yaml | AUTHZ-SECOND-BUILD |
| Complete observation of the enforced rejection | authorization_enforcement_zero.yaml | ENF-SECOND-BUILD |
| Permission with an unobserved outcome | authorization_permission.yaml | AUTHZ-FIRST-PENDING |
| Unknown post-decision invocation and effect coverage | authorization_outcome_unknown.yaml | ENF-FIRST-PENDING |
| A separate rejection in the synthetic bypass control | authorization_bypass_decision.yaml | AUTHZ-BYPASS |
| Synthetic evidence of an observed bypass | authorization_enforcement_bypass.yaml | ENF-BYPASS |

The two action assessments refer to observations of one finite constructed
service history. The caller timeout is not a finding of no commitment. The
later assessment relies on the complete authoritative ledger stipulated in
that model; a single receipt alone would not prove the absence of duplicates.

The conflict policy records that the unresolved claim is retained pending
controlling evidence. Handling a conflict does not certify the claim. The
prior assessment and both evidence annotations remain present.

Each authorization decision states the principal, policy, authority, bound
request, and decision time. Its linked enforcement observation has a separate
identity, interval, evidence origin, and coverage. The rejection/zero pair
uses the actually executed fixture's complete zero-call/effect evidence. The
permission/unknown pair leaves all effect counts unknown. The distinct
rejection/bypass pair uses synthetic observed-bypass evidence and refutes the
enforcement claim; the program never invokes that bypass. A decision alone
cannot supply the observation's result.

Scoped assessments name qualified deciding inspections through
`deciding_evidence_ids` under `source-scope-check/2`. The candidate source's
recovery, fit, and bearing remain separate fields. Additional positive,
mixed-source, and metadata-only controls live in `fixtures/additional_records.json`
and the linked evidence/scenario fixtures; they are checked without implying
external source authenticity.

For resolver records, `fixture_id` scopes local M/R/D4/D5 identifiers to one
immutable scenario. `assessment_id` associates the traversal with separate
assessment work; the resolver does not calculate the claim assessment.

## Named replay

The history `B17-LOOKUP` contains one send, A1 at tick 0. OP-301 commits
JOB-301 at tick 1. The caller times out at tick 2. At tick 3 the authoritative
lookup reveals one bound job. The caller counts are unknown and the ledger
counts are 1 and 1. A2 in `fixtures/additional_records.json` belongs to a
separate retry variant, sent at tick 2. Neither attempt identifier is a card
identifier. The fields `attempt_id` and `pattern_id` distinguish these uses.

`book_history.py` constructs the expected history without reading the six
records it checks. `python book_history.py --export replay` writes its six
JSON records to a new directory. Its controls demonstrate that an operation
can still be pending at tick 10 when the current snapshot has one matching
job. A deliberately unguarded acceptance at expiry commits at tick 11.
Two jobs, only one matching, refute the condition. The guarded send at
expiry is denied. These examples assume a complete finite ledger.

## Printed reference links

The example on pages 271–272 binds `ref-M-1` to `assessment-27`. The
cyclic example binds `ref-M-cycle` to `assessment-28`. Run
`python validate_records.py` from the companion directory for both
the general profile check and this narrower printed replay. A fresh
resolution ID is allowed if unique. See [the profile](../schema/PROFILE.md)
for the distinction between recovery and a metadata-only scope check.
