# poai/4: record semantics and validation boundaries

Schema identity: `urn:poai:record-schema:4.0`.
Dialect: JSON Schema Draft 2020-12.
Artifact: `poai-4.schema.json`.

This is the closed structural profile of the supplied finite companion. It is
not a standard adopted by OpenTelemetry, MCP, a service provider, or a standards
body. In the proposed telemetry mapping, the event name is
`gen_ai.evaluation.result` and the evaluator-name value remains
`poai.scoped_evidence.v2`. Neither is a custom attribute key.
`example.poai.*` attribute names are illustrative application attributes.
No live exporter, MCP server, or telemetry collector is deployed by this code.

## Independent version identities

| Identity | Meaning in this release |
| --- | --- |
| Manuscript Version 7 | Book edition |
| `pattern_version: "4.0"` | Revision of the working pattern card |
| `profile: poai/4` | Incompatible record and semantic contract revision |
| Resolver `2.0` | Traversal implementation; unchanged in this edition |
| `source-scope-v1` | Resolver terminal-check rule; unchanged |
| `source-scope-check/2` | Claim-assessment method with explicit deciding evidence |
| Source `revision: "1"` | Revision of one fixture source |
| `finite-build-v2` | Finite service contract with configured key retention and full input binding |
| Caller assessment | `caller-observation-v1` |
| Ledger assessment | `effect-ledger-v1` |
| Enforcement assessment | `decision-effect-check` version 1 |
| `one-bound-build` | Exactly one ledger commitment matching the authorized payload and source revision |
| `build-authorization/2.0` | Trusted-grant authorization policy |
| `decision-effect-check/1` | Separate assessment of observed enforcement or permitted effects |
| `restricted-wait-cycle/3` | Diagnostic checking method with scoped progress events |
| Evaluator name `poai.scoped_evidence.v2` | Proposed telemetry value, independently versioned and retained |

Changing a card revision does not alter a historical source revision. A rule's
identifier is distinct from the predicate it evaluates and the evidence
needed to justify applying it. In particular, resolver `source-scope-v1` is
not the assessment method `source-scope-check/2`. The evaluator-name value is
also independent: this release changes no implemented telemetry adapter and
retains the overall four-state vocabulary.

## Application checks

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

## Record families

Every canonical top-level document names its profile and `record_type`. The
schema's `oneOf` discriminates nineteen shapes, with local definitions and
closed properties. Unknown fields, malformed types, unsupported profile names,
and out-of-vocabulary values are rejected. Fixtures remain JSON values; a
missing field is not silently replaced by `null`, `false`, or a favorable
state.

| Record type | Core obligation |
| --- | --- |
| `scoped_assessment` | Scoped claim, checking method, retained and deciding evidence, result and conflict history |
| `inference_reference` | Target identity, expected kind/revision, fixed question/scope, checking-rule ID and budget |
| `reference_resolution` | Traversal path, stop reason, lookup count and returned recorded bearing |
| `logical_action` | One authorized logical intent with bound payload, revision, contract and postcondition |
| `action_attempt` | One sending attempt linked to that logical action |
| `action_observation` | Caller or service boundary; event and observation times; payload/revision when commitment is observed |
| `action_assessment` | Postcondition assessment based on observations and named verification scope |
| `conflict_resolution` | Retained prior assessment, policy, evidence and resulting assessment |
| `authorization_decision` | Trusted principal/policy/authority, bound request and gate decision |
| `enforcement_observation` | Linked decision, baseline/ledger/interval, coverage, effect evidence and its assessment |
| `resolver_scenarios` | Scenario-scoped immutable resolver record mappings |
| `record_collection` | Additional typed records, including independent positive and metadata-only assessment controls |
| `evidence_catalog` | Supplied checks bound to a fixture, question, claim, target scope and source reference |
| `action_schedules` | Seven named finite fault schedules and expected results |
| `authorization_case` | Trusted grant separated from retrieved content and its claimed role |
| `group_cases` | Group identifiers, partitions and finite expected assessments |
| `availability_cases` | Dependency graphs, availability metadata and decision cutoff |
| `diagnostic_cases` | Captured process/interval, claimed threads, waits, owners, model semantics and structured progress |
| `operating_cases` | Evaluation envelope, limited promotion and later observations |

## The scoped-assessment contract

The overall assessment vocabulary remains supported, refuted, unresolved and
inapplicable. The finite task declared by `source-scope-check/2` is in-domain,
so this particular method emits only supported, refuted or unresolved. An
out-of-scope source is a rejected candidate; it does not make the checking
method inapplicable or refute the claim.

`source` is an optional retained candidate. It is not necessarily the source
that decides the assessment, nor a claim that every relevant source has been
listed in that field. `evidence_ids` retains checks; `deciding_evidence_ids`
names the checks used for a supported or refuted assessment. Unresolved
assessments have an empty deciding list. Each deciding ID must also be retained
and identify a qualifying `content_inspection` for exactly the same claim
text, question and target scope in the same fixture. Exact claim-text equality
is a local fixture binding, not a natural-language equivalence test.

A supported result requires supporting deciding inspections and no retained
qualifying contrary inspection. A refuted result requires contradicting
deciding inspections and no retained qualifying supporting inspection.
Recovery, scope metadata, provenance, undetermined bearing and
does_not_address bearing cannot decide either terminal result. Valid
independent deciding evidence remains usable when `source` is null or retains
an out-of-scope candidate. `assessment-31` expressly retains rejected D4 and
is supported by an independent D5 inspection.

Every evidence item records its `check_kind`, `question_id`, `claim`, target
`scope`, `fixture_id`, qualification flag and source reference. Recovery,
scope-metadata and content-inspection checks name a source ID, revision and
location. Provenance checks have a null source reference. Non-content checks
have undetermined bearing. A qualified content inspection must bind to a
canonical source of the expected kind and revision, with established fixture
validity and source scope/question matching the evidence's target. The
declared location identifies the passage checked; this finite package does
not independently recover or authenticate real passages.

### Recovery, applicability and bearing

For a retained candidate, resolved recovery requires a retained qualifying
recovery or content-inspection check bound to that source reference and this
claim. Conversely, such a recovery check cannot coexist with an unresolved
recovery label. A definite applicability label requires a qualifying
scope-metadata or content-inspection check. Both applicable and out_of_scope
are checked against the canonical source's actual scope and question.

The method permits independently checked, known scope metadata to establish
applicability before passage recovery. `assessment-32` records unrecovered D4
as out of scope; `assessment-33` records unrecovered D5 as applicable. Both
retain the corresponding metadata check, keep source bearing undetermined and
remain unresolved. Invented applicability without a checked basis is rejected.
Metadata-only fit never supplies supporting or contradicting content bearing.

Source bearing must agree with its retained qualifying content inspections.
Any non-undetermined source bearing requires resolved recovery and applicable
scope. A stored resolver `recorded_bearing` annotation is not itself a content
inspection. The resolver returns that annotation only after its declared
terminal checks; it does not create an assessment of the claim.

## Conflict and history

`conflict_state` is no_conflict_found, open, or resolved. No conflict found is
bounded by the checked evidence. An absent field is not a negative finding.
Retained qualifying supporting and contradicting inspections cannot be hidden
behind no_conflict_found. An open qualifying conflict requires an unresolved
assessment. A resolved conflict requires predecessor, policy and
resolution-record IDs. The supplied policy preserves the unresolved claim
while recording how the conflict is handled. Both evidence sides and the open
predecessor remain. Reassessment must preserve its subject and previous
evidence; dangling and cyclic histories are rejected.

## Action, authorization and observation

An action observation's `event_at` identifies the recorded event time;
`observed_at` records when that evidence became available to the observer.
The timeout and later observation can coexist without rewriting history.
Timeout observations have null payload and source revision; commitment
observations must match both bindings of their linked attempt. The
`one-bound-build` assessment is qualified by the complete finite ledger
assumption. A single receipt from an unspecified remote service does not
establish that assumption. `matching_effect_count: null` denotes an unresolved
count, not zero.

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

An `authorization_decision` contains the policy's decision and input bindings,
with no effect count. A permitted decision is not evidence that an effect
happened. A rejected decision is not evidence that enforcement succeeded.
The separate `enforcement_observation` links that decision to a named
baseline, ledger and observation interval. Complete coverage requires
nonnegative invocation/effect counts and identified evidence. Unknown
coverage uses null counts and null evidence/baseline/ledger IDs, with
unresolved/outcome_unobserved. The semantic checker verifies the bindings,
interval and computed result; it does not infer a zero from rejection.

The companion includes an executed rejection with observed zero additional
effects, an unexecuted permission with unknown outcome, and a separately
labeled synthetic rejection-bypass observation. The synthetic record is a
contract counterexample; it is not a report of a real service incident.

The application authenticates the requester and checks the grant binding.
The example trusts that input and copies the principal from the grant.
`observe_enforcement` rejects a baseline that already has pending work for
the requested action. Otherwise an old acceptance could produce a late job
and be counted against a new decision. Concurrent writers are excluded in
this fixture. An externally supplied count pair cannot prove attribution.

The result `rejection_enforced` is local to the requested action and interval.
`assess_allowance` checks the one-commit limit independently using a trusted
map from every job ID to its charged authority. Missing or extra IDs leave
the result unresolved. A second job billed to that authority refutes the
limit even under a different action ID. Work charged elsewhere is excluded.
This tests cardinality alone. The grant's scope is checked separately.

`diagnostic_model.py` implements `restricted-wait-cycle/3`. Check
the capture, process and closed interval first. Within that scope the thread
denotes an actor for a successful release, resumption or completion of work.
A persistent wait and execution by a member are inconsistent. A successful
release of a claimed lock by someone other than its recorded owner conflicts
with ownership. The result is unresolved and `inconsistent_releases` retains
the event ID. A failed release attempt is outside this event vocabulary.
For `response_completed` the thread denotes a beneficiary. A response for
a waiting thread can complete without that thread running. The model
retains unrelated events as context and considers escapes only for the
claimed members. The nine canonical D32 captures distinguish incomplete
evidence, an exact cycle, a missing cycle and unsupported lock assumptions.
No debugger or external capture participates in these checks.

## Three checking layers

1. **Structural profile check.** The standard-library implementation checks
   only the shipped schema's local `$ref`, type, const, enum, minLength,
   pattern, minimum, minItems, properties, required, additionalProperties,
   items, oneOf, anyOf, allOf, and if/then/else constraints. Descriptive and
   schema-identification keywords are read as metadata. An unsupported
   operational keyword causes an error. This is not a generic JSON Schema
   engine and does not implement arbitrary formats, remote references, other
   dialects, or every Draft 2020-12 keyword.
2. **Full optional JSON Schema validation.** `jsonschema.Draft202012Validator`
   checks the schema against its metaschema and all canonical documents. This
   independent development dependency is optional; ordinary execution does
   not require it. Exact executed version is in the check report.
3. **Finite semantic and cross-record checks.** `semantic_checks` resolves
   local references, checks source/claim/evidence bindings and terminal-state
   coherence, rejects dangling/cyclic histories, preserves predecessor
   evidence, checks bound action content and timing, compares printed results
   with actual traversals, checks authorization-observation links, and executes
   the named finite models. It does not merely test field types.

These checks cannot establish that real evidence is sound or that the declared
policy ought to govern a real decision. Evidence/provenance labels are fixture
data; their origin is not authenticated. No validator establishes source truth,
actual authorization, evidence independence, correct natural-language
interpretation, actual observation completeness, or the behavior of an
unspecified remote service.

## Vocabulary extension

The overall four assessment states, four bearing values, three conflict states,
and fifteen resolver return codes are closed for this profile/implementation.
Individual methods may use a documented subset, as source-scope-check/2 does.
They are not a reason to close every vocabulary in the book. Maturity,
context-transition and relationship vocabularies require their own explicit
extension decisions. Introduce a new profile or a documented compatible
extension rather than silently accepting a new meaning under an old identity.

## Record links and printed replay

`semantic_checks` checks the profile. A scoped assessment using
`source-scope-check/2` has card A6. An action assessment has card A8.
Each `reference_resolution` has a unique `resolution_id`. Each
`conflict_resolution` has a unique `resolution_record_id` in its own
namespace. It must link an open scoped predecessor to a resolved scoped
outcome on the same subject. The outcome must point back to this decision,
use the same predecessor, preserve the policy and evidence, and retain an
unresolved claim for the supplied policy.

For a reference resolution, the linked assessment must match the fixture,
question and scope. This allows different evidence about the same question.
In the wrong-release case, `assessment-27` records recovery and the scope
check. `assessment-32` records the scope check using metadata alone. The
claim stays unresolved in both. Only the former reproduces the evidence
printed in the book. `printed_resolution_checks` enforces this binding and
the cycle example's link to `assessment-28`. Both command-line validators
apply it after the profile checks.
