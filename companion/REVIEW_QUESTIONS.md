# Fourteen expanded review questions

These questions expand Appendix D's review obligations. They are not an
approval score, and a passing finite fixture is not a substitute for evidence
about a real application.

1. **Claim and acceptance.** What exactly is claimed, about which population,
   artifact or operation, and under which acceptance conditions? Separate
   procedural completion from useful performance. Chapters 1, 4, 24 and 31;
   A12.
2. **Experimental unit.** Which shared episodes, sources and transformations
   connect apparently separate records? Does the partition match the intended
   generalization claim? Chapters 5, 25 and 31; A1/A10. See group_cases.json.
3. **Availability.** Could a feature, correction, join or label reveal anything
   unavailable at decision time? Follow all dependencies. Keep model-exposure
   uncertainty separate from this boundary. Chapters 5, 24 and 25; A2.
4. **Preserved distinction.** Which distinction must survive the representation?
   Can two merged inputs require different answers? Do hashing and comparison
   satisfy the implementation contract? Chapters 6, 21 and 28; A3/A11.
5. **Selection feedback.** Which observations influenced development or choice,
   including reports read by humans or agents? Which assessment cases remained
   untouched until freezing? Chapters 7, 23 and 24; A4.
6. **Decision policy and loss.** When does the policy answer, seek evidence,
   route or defer? Are answer coverage, selective risk and downstream costs
   reported separately? Is downstream error counted once? Chapters 8, 9 and
   24; A5.
7. **Evidence path.** Does each reference resolve to inspectable material that
   fits the question's scope? Which recovery, metadata, or content inspection
   establishes each finding? Are stored annotations, assessed bearing, and
   claim assessment separate? Does each deciding-evidence link concern the
   same claim, question, scope, and source identity? Can another qualified
   source decide the claim when one candidate is rejected? What conflict
   remains? Chapters 11, 26 and 29; A6. See the stop reasons, budget-four
   records, and `source-scope-check/2` controls.
8. **Memory and reassessment.** Will later use recover the release, configuration,
   source and assessment history? Which change should trigger a new assessment
   or withdrawal? Chapters 10, 12 and 26; A7.
9. **Independence.** Are apparently corroborating records independent
   acquisitions, separate analyses of shared data, or copies? Which ancestry
   remains unknown? Chapters 5, 11 and 23; A10.
10. **Observation coverage.** What could filtering, capture timing, missing
    ownership, alignment, sampling or rendering fail to show? Distinguish an
    unobserved fact from a negative finding. Does a progress event identify
    the relevant thread, resource, time interval, and transition that breaks
    the claimed wait? Is a cycle still present elsewhere in the declared
    scope? Chapters 15, 19, 28 and 32; A9/A11. See the D32 captures and
    `restricted-wait-cycle/3`.
11. **Action and effect.** Can we distinguish logical identity, attempts,
    acceptance, commitment, reply delivery, visibility and assessment? What
    authority and service guarantees permit retry? Does every claimed guarded
    invocation actually pass through the controller? Are payload identity,
    retention, first-send time, and nondecreasing decision time bound to the
    same contract? What complete count or uniqueness guarantee establishes
    exactly one effect? Chapter 27; A8. Inspect the declared fault schedules,
    guarded-send controls and post-expiry counterexample. At tick 10 are there
    outstanding operations? What change at tick 11 could leave the matching
    count unchanged while invalidating the finding?
12. **Delivered state.** Did every required check execute on the actual delivered
    state? Which obligation remains untested and what change invalidates the
    recorded warrant? Chapters 18, 24 and 31; A12. Check generated records,
    execution evidence, the claim-to-check map in `CHECKS.md`, and the manifest.
    Keep the book, card, record-profile, resolver, and checking-method versions
    separate when deciding which artifact was actually checked. A printed locator
    and the outline agree on Appendix A. The contents title opens Chapter 31.
    What additional check would expose this? Save the PDF identity, selected
    text, intended heading and actual destination. Retest after export.
13. **Instruction authority.** Through which trusted interaction, principal and
    delegation path was an instruction authorized? Can retrieved content or
    a claimed role expand that authority? Is the decision bound to the principal,
    action, payload, and revision? What separately observed invocation/effect
    coverage supports a zero-effect claim? A13. Compare rejection/verified zero,
    permission/unknown outcome, and rejection/synthetic observed bypass.
    The bypass record is a constructed control, not an executed invocation.
    A decision alone does not establish its enforcement outcome.
14. **Operating applicability.** Do current input, acquisition, model, service
    and permission conditions fit the evaluated envelope and promotion? What
    new evidence narrows or withdraws present applicability while preserving
    the historical result? Chapter 31; A14. See C31-ENV-01 and its observations.
