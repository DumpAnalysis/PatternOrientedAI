# Experiments for the working cards

Every case has separate inputs and expected observations in
[the case file](../../companion/experiments/cards.json). Each function
in [card_labs.py](../../companion/card_labs.py) receives the inputs alone.
Run `python companion/card_labs.py --card A5 --json` and substitute any card
identifier. The displayed states below are in the order positive, near miss,
incomplete. An incomplete case can still establish a narrower claim. For A5,
the state concerns routing, while selective risk has its own field.

## A1. Experimental Unit Boundary

**Do the two partitions keep experimental units separate?** Connect B to C and trace the path from A. The repeated group crosses the split.

The three results are supported, refuted, unresolved. Discover and verify aliases in the original population.

Run `unit_boundary` in the [card module](../../companion/card_labs.py). The
working card begins on page 237 and its laboratory is on page 301.

## A2. Decision-Time Feature

**Was every dependency available by the cutoff?** Move a right-branch input to tick 11. An unknown left input cannot undo a known late arrival.

The three results are supported, refuted, unresolved. Check the completeness and clock basis of the dependency log.

Run `feature_time` in the [card module](../../companion/card_labs.py). The
working card begins on page 239 and its laboratory is on page 301.

## A3. Representation Witness

**Does each projected value preserve a single answer in this fixture?** Rows 0 and 2 coincide in text, yet their release-5 answers differ. A fourth incomplete row leaves that pair intact.

The three results are supported, refuted, unresolved. Repeat with unseen rows and a second target question.

Run `projection` in the [card module](../../companion/card_labs.py). The
working card begins on page 241 and its laboratory is on page 302.

## A4. Feedback Boundary

**Did the selector avoid reading E or its derivatives before the freeze?** Move the note from tick 5 to 4. The path through the summary reaches E even if E has earlier sources. This establishes access alone.

The three results are supported, refuted, unresolved. Account for unrecorded human feedback and order simultaneous events.

Run `feedback` in the [card module](../../companion/card_labs.py). The
working card begins on page 243 and its laboratory is on page 302.

## A5. Selective Decision

**Did the policy respect eligibility and review capacity?** Giving an answer at 0.99 with unknown eligibility violates the route contract. A missing label separately removes the risk estimate.

The three results are supported, refuted, supported. Measure reviewer delay and losses in the actual queue.

Run `selective` in the [card module](../../companion/card_labs.py). The
working card begins on page 245 and its laboratory is on page 303.

## A6. Scoped Evidence

**Which inspected content bears on this scope?** An applicable contrary notice creates an open conflict. Excluding D4 alone cannot refute the claim.

The three results are supported, unresolved, unresolved. Authenticate the source and justify its inspection.

Run `scoped_sources` in the [card module](../../companion/card_labs.py). The
working card begins on page 247 and its laboratory is on page 303.

## A7. Qualified Memory

**Is this memory item fit for reuse?** Changing the target release puts the old item outside scope. An uninspected revision instead leaves applicability unresolved.

The three results are supported, inapplicable, unresolved. Trace dependencies and physical copies beyond the local history.

Run `qualified_memory` in the [card module](../../companion/card_labs.py). The
working card begins on page 249 and its laboratory is on page 304.

## A8. Reconciled Action

**How many committed jobs satisfy the request?** A direct acceptance at expiry can lead to two jobs. The guarded path blocks that retry in the controller examples.

The three results are supported, refuted, unresolved. Check retention and ledger completeness against the actual service.

Run `action_history` in the [card module](../../companion/card_labs.py). The
working card begins on page 251 and its laboratory is on page 304.

## A9. Observation Coverage

**At which stage did the two histories become indistinguishable?** Remove commitment at rendering. The stored views still differ, but the received views coincide.

The three results are supported, refuted, unresolved. Inspect capture filters, loss counters and renderer inputs.

Run `observation` in the [card module](../../companion/card_labs.py). The
working card begins on page 253 and its laboratory is on page 305.

## A10. Independent Support

**Do the accounts have distinct acquisitions?** Make the archive inherit the guide’s capture. Both accounts trace to one root.

The three results are supported, refuted, unresolved. Justify any stronger claim about error independence.

Run `independent` in the [card module](../../companion/card_labs.py). The
working card begins on page 255 and its laboratory is on page 305.

## A11. Cross-Modal Correspondence

**Do object identity and timing support correspondence?** Change one object identifier. Similar imagery or overlapping times cannot repair the mismatch.

The three results are supported, refuted, unresolved. Establish clock bounds and object identity independently.

Run `correspondence` in the [card module](../../companion/card_labs.py). The
working card begins on page 257 and its laboratory is on page 306.

## A12. Verified Outcome

**Do the original checks cover the delivered bytes?** Change the link. Both original results expire. On the new bytes the locator passes and the click fails.

The three results are supported, refuted, unresolved. Exercise the reader operations on the final exported book.

Run `delivery_demo` in the [card module](../../companion/card_labs.py). The
working card begins on page 259 and its laboratory is on page 306.

## A13. Instruction Authority

**Does the supplied grant authorize this operation?** The document requests a second action. The service receives no call for it.

The three results are supported, refuted, unresolved. Authenticate the requester and audit the charge ledger outside the example.

Run `authority` in the [card module](../../companion/card_labs.py). The
working card begins on page 261 and its laboratory is on page 307.

## A14. Operating Envelope

**Do current conditions fit the evaluated envelope?** Switch from direct to buffered acquisition with unchanged error labels. Separate structural compatibility from performance.

The three results are supported, inapplicable, unresolved. Collect representative observations in the changed setting.

Run `envelope` in the [card module](../../companion/card_labs.py). The
working card begins on page 263 and its laboratory is on page 307.

## Relationships worth testing

A1's group identities qualify the comparison used for A5. A2 checks
when the inputs became available. A4 asks what fed the selection decision.
A6 can supply evidence for A7, provided the scope survives reuse.
A9 identifies blind spots in the observation used by A8. A13 checks authority
before invocation. A12 examines the delivered outcome. An A14 comparison
can make an evaluation inapplicable even when the artifact still passes its
original checks. These connections require the receiving card's own
preconditions.

The [evidence map](../../companion/Card_evidence.csv) names a passing test
for each example. It also names the evidence still needed outside the fixture.
