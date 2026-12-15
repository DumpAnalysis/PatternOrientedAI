# Resolver 2.0: fifteen stopping reasons

This set is closed for `reference_resolver.py` version 2.0. A return code is a
traversal observation, not an assessment of the underlying claim.

| Code | What this resolver established |
| --- | --- |
| `cycle` | The next target has already been retrieved on this path. No repeat lookup is charged. |
| `budget_exhausted` | Another lookup would exceed the allowed count. |
| `unavailable` | The mapping lookup found no record at the target. |
| `identity_mismatch` | Retrieved record identity differs from the requested identity. |
| `kind_mismatch` | Retrieved record kind differs from the expected kind. |
| `revision_mismatch` | Retrieved revision differs from the expected revision. |
| `invalid_record` | The supplied validity finding is invalid. |
| `validity_unknown` | The supplied validity finding is unknown. |
| `invalid_validity_value` | The validity annotation lies outside the declared vocabulary. |
| `missing_reference` | A non-source terminal record supplies no next reference. |
| `question_mismatch` | The source is associated with a different question ID. |
| `scope_unknown` | The terminal source lacks the required scope record. |
| `out_of_scope` | Source scope differs from the fixed requested scope under exact equality. |
| `invalid_relation_value` | The recorded bearing annotation is invalid; the older code spelling is retained. |
| `source_checked` | The terminal source passed these checks; its supplied bearing is returned. |

The code checks a repeat before budget exhaustion. The path contains retrieved
targets; `stopped_at` can also identify an unread target or repeated reference.
Invalid negative, Boolean, or noninteger budgets raise input errors rather
than creating more stop reasons. General malformed Python objects are outside
the typed record preconditions; the schema and adapters check canonical JSON.

## Partial mapping to Chapter 29's analytical categories

| Analytical failure category | Relevant finite signals and limit |
| --- | --- |
| Unresolved target | `unavailable` or a lookup limit; these do not refute the claim. |
| Wrong kind | `kind_mismatch`; the expected kind must itself be justified. |
| Stale qualification | `revision_mismatch`, `out_of_scope` or `scope_unknown`; recency alone is not applicability. |
| Broken provenance | Missing link/identity findings can expose local breaks; reaching a source does not prove faithful summaries. |
| Cyclic justification | `cycle` exposes this one path's repetition; it does not search every alternative source. |
| Claim/evidence mismatch | A declared bearing may indicate mismatch after source checks, but this resolver does not calculate entailment. |

`source_checked` can return supports, contradicts, does_not_address or
undetermined. Supplied validity and bearing annotations remain fixture inputs.
The analytical categories are broader than these return codes; no one-to-one
equivalence is implied.
