# Research questions

These are proposed studies. The repository supplies constructed controls.
A study would need its own sampling frame, baseline, measurement protocol
and stopping rule. Keep event sources, dependent observations and unresolved
outcomes visible in the report.

| Question | Comparison and outcome | What could defeat the claim |
| --- | --- | --- |
| Can a candidate pattern be recognized in unseen incidents? | Split by incident family, then compare the candidate recognizer with a simple baseline. Report family-level errors. | Aliases or duplicated captures cross the split. |
| Does pattern-guided construction prevent a defect? | Give paired implementation tasks with and without a card. Blind the assessor and count postcondition failures and effort. | The card only improves the wording of reports. |
| Which missing observations change a diagnosis of an AI system? | Mask events at distinct stages in A9. Measure correct discrimination and appropriate abstention. | Two histories remain indistinguishable after the proposed repair. |
| How does an AI collaborator affect a diagnostic investigation? | Compare matched investigations with and without assistance. Score justified findings, unsupported claims and elapsed effort separately. | Apparent gains disappear after accounting for correlated cases. |
| When can a pattern network reuse an artifact? | Vary the condition bridging A6 to A7. Record stale reuse and avoided reinspection. | A transformed artifact loses a scope field required by the receiver. |
| How faithfully does a diagnostic instruction travel? | Compare a chain of handoffs with an independent rediscovery group. Freeze each instruction before presenting near misses. | Equivalent wording conceals different decisions. |
| How do admission and retirement policies affect a pattern collection? | Compare fixed and revisable catalogs on repeated tasks. Track redundant entries, missed cases and maintenance effort. | Added coverage is explained by greater review time alone. |
| What survives context reduction? | Apply A3 and A7 to the same histories. Count answer collisions, lost qualifications and context size. | Compression preserves answers but erases evidence for subsequent use. |
| Which observations support safe agent retries? | Vary acknowledgment loss, pending work and key expiry. Count calls and bound effects separately. | A hidden pending operation commits later. |
| Does scope checking improve decision quality? | Compare matched and mismatched releases and configurations with the same retrieval path. Measure false support and unresolved cases. | The comparator uses an easier population. |
| Can a method transfer across tasks? | Define the preserved question first, then test on unfamiliar tasks with matched budgets. | Success depends on domain-specific hints absent from the transferred instruction. |

## A first preregistered experiment

Select independent incident families before assigning cases to methods.
Specify whether the primary outcome is the fraction of cases with an
unsupported terminal conclusion. Declare a secondary coverage measure so a
method cannot improve the primary score simply by declining every case.
Preserve the case version, inspected evidence, decision, timing, evaluator
and any intervention. Report uncertainty at the family level. Release
data only where the underlying permissions allow it.
