# Migrating from poai/3 to poai/4

Retain the original records and their originating schema. This release checks
`poai-4.schema.json` with ID `urn:poai:record-schema:4.0`. No automatic
conversion is performed. A new profile label alone cannot supply evidence.

Each `action_assessment` has three additional required fields. `history_id`
names the replay. `as_of` is the assessment tick. `all_effect_count` counts
every committed job for that logical action through that tick. Only jobs
satisfying the operation, payload and revision bindings contribute to
`matching_effect_count`. Both counts are null for the caller's timeout.

A retrieval and its linked assessment must carry the same question and the
same product, release and configuration. Changing release 5 to 6 still
excludes D4 but breaks this link. Once a qualified metadata check establishes
the exclusion, its applicability cannot be downgraded to unknown. In this
in-domain source method the results are supported, refuted and unresolved.
Chapter 4 reserves inapplicable for a method whose preconditions fail.

1. Establish the history from its send, acceptance, commitment and observations.
   Keep the retry variant separate. Preserve assigned record IDs and predecessors.
2. Recover the ledger as of the assessment tick, including nonmatching jobs.
   A known matching count cannot supply the total. If the historical basis is
   missing, retain the old record and make a separately dated assessment when
   evidence becomes available. Do not invent a zero.
3. Bind the caller view to `caller-observation-v1` and the complete ledger to
   `effect-ledger-v1`. The supplied records use working cards 4.0. Validate
   the source-question link and keep any deciding evidence.
4. Check the actor and beneficiary conventions before remapping a capture
   to `restricted-wait-cycle/3`. A failed attempt is not a successful release.
5. Update the profile of every migrated record, including nested records.
   In a working copy regenerate the YAML and run `python run_checks.py`. The
   semantic validator tests these specific book fixtures. A different history
   requires its own reference replay and declared expectations.

## Historical path to poai/3

The following notes describe the earlier format. Apply those changes first
if reading poai/1 or poai/2 records, then use the steps above.


Version 4 introduces `poai/3`, schema identity
`urn:poai:record-schema:3.0`, and `source-scope-check/2`. It does not silently
reinterpret Version 3's `poai/2` assessments or overwrite their evidence.
The canonical files remain JSON, with generated human-readable YAML views.

## From poai/2

| Earlier shape/value | poai/3 treatment |
| --- | --- |
| `profile: poai/2` | Change to poai/3 only after explicit mapping and the new structural/semantic checks |
| `poai-2.schema.json` / schema identity 2.0 | Use `poai-3.schema.json` / identity 3.0; retain the old artifact with historical records |
| `source-scope-check`, version 1 | New assessments use version 2 and its declared evidence contract |
| Retained `evidence_ids` only | Add `deciding_evidence_ids`: empty for unresolved, nonempty qualified content inspections for supported/refuted |
| Evidence with only fixture, scope and bearing | Add exact question and claim binding, `check_kind`, and source ID/revision/location or explicit null provenance reference |
| Supporting/refuting assessment based on recovery, mismatch or cycle only | Do not preserve an unsupported terminal result; retain the old assessment and perform a new unresolved check unless other qualified evidence decides it |
| Single optional `source` field | Interpret the new field as a retained candidate; explicit deciding evidence can concern another source or accompany a null candidate |
| `inapplicable` under source-scope-check/1 | Do not auto-map: version 2 declares its finite task in-domain and emits supported/refuted/unresolved; use an appropriate separately declared method for method-fit judgments |
| Unrecovered source with definite applicability | Retain only when independently checked scope metadata is identified; bearing remains undetermined until applicable content is inspected |
| `authorization_decision.external_effects` | Remove from the new decision; create a separately evidenced, linked `enforcement_observation` when justified |
| Incomplete authorization binding | Add principal, policy ID/version, authority, requested payload, revision, contract and decision time |
| Unobserved authorization outcome | Preserve unknown coverage with null counts and unresolved/outcome_unobserved; do not invent zero effects |
| `finite-build-v1` / `one-commit-C8` | New service model uses finite-build-v2 and one-bound-build, matching both payload and revision with explicitly configured key retention |
| Commitment observation with revision only | New observations include payload_id; both bindings match the linked attempt; timeout payload/revision remain null |
| `restricted-wait-cycle/1` and bare progress strings | New capture method /2 requires process, interval, claimed threads and identified, typed progress events; do not invent missing timing or identity |
| Card `pattern_version: "3.0"` | Preserve on historical records; use 4.0 for a newly performed assessment of the revised card |

Metadata-only applicability is a documented local policy. `assessment-32` and
`assessment-33` demonstrate it for known wrong-release and matching metadata
before intended passage recovery. This is different from changing recovery to
unresolved while retaining evidence that explicitly records successful
recovery. The latter is contradictory under the new contract.

`assessment-29` and `assessment-30` are constructed positive supporting and
contradicting inspection controls. `assessment-31` retains rejected D4 while
independent D5 evidence decides the same claim. These additions are new finite
fixture checks; they do not upgrade old retrieval annotations into inspected
content or claim real-source authentication.

The resolver remains version `2.0`, using `source-scope-v1` and the same fifteen
return-code spellings. In particular, `invalid_relation_value` retains its
legacy spelling while reporting an invalid `recorded_bearing` annotation.
Newly packaged references and result wrappers name poai/3, but the traversal
does not become a claim-assessment method. Keep the printed lookup budget of
four and execute `run_reference` against the explicitly selected scenario to
verify the five traversal fields. Its wrapper `assessment_id` associates
independent assessment work; traversal does not generate that assessment.

The proposed telemetry evaluator-name value remains `poai.scoped_evidence.v2`;
the event name is separately `gen_ai.evaluation.result`. These names and custom
`example.poai.*` attribute keys must not be collapsed into one identity. The
evaluator-name value has an independent version axis: no implemented telemetry
adapter changed here, and the overall four-state result vocabulary is retained.
This package does not claim that custom attributes are standard semantic
conventions or that a live integration has been executed.

## Earlier poai/1 records

The Version 2 release retains its four original YAML records. The earlier
mapping still has to be made explicitly before applying the new requirements.

| poai/1 shape/value | Required interpretation before poai/3 checks |
| --- | --- |
| No record discriminator | Add the appropriate `record_type` |
| `status` in a claim assessment | Rename to `assessment_state` without treating the rename as new evidence |
| `recorded_relation` in traversal data/code | Rename to `recorded_bearing` |
| `validity_rule` | Rename to `validity_rule_id`; preserve its meaning as a named check |
| `conflict_state: none` | Use no_conflict_found only if the earlier field recorded that bounded negative finding |
| Missing/null conflict state | Preserve the uncertainty; do not infer no_conflict_found |
| Implicit M/R/D4 scenario | Identify the correct explicit fixture and retain the evidence for that mapping |
| Unprofiled resolution output | Regenerate with a supported explicit reference and scenario; add result identity, profile and record type |

Migration is not a new evidence check. Retain the original bytes and record
the mapping and context used. Do not invent a fixture identity or change a
source revision just to make validation pass. Do not conflate an unread field,
an absent value, a null count and a negative finding.

The Version 4 fixture records are illustrative records in a separate published
release. Their IDs are scoped by that release and profile. They are not
silently overwritten production assessments. A real reassessment should have
a new assessment ID and a predecessor link, retaining the prior evidence and
the prior result. A no-error migration does not make an old assertion
supported, an incomplete path complete, a reference authoritative, or a gate
decision successfully enforced.
