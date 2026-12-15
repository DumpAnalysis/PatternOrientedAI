# Version 5 execution record

On 15 December 2026 the full set of **132 tests passed** on Python 3.12.16
and again on Python 3.13.5. Failures and errors were zero in both runs.
These counts refer to the same test inventory, not 264 distinct checks.

| Test module | Tests |
| --- | ---: |
| test_examples | 18 |
| test_v3 | 38 |
| test_v4_records | 28 |
| test_v4_models | 29 |
| test_v5 | 19 |

The included `results/check_results.json` records the 3.12.16 run with
`--jsonschema --audit-yaml`. It validates 28 JSON documents with 36 records
including those nested in collections. Draft 2020-12 validation used
jsonschema 4.26.0. PyYAML 6.0.3 independently parsed all 19 generated views.
Their longest line is 42 characters. Nine demonstration modules ran.
The complete book package also contains the independent 3.13.5 report,
which used the standard library only. The 18 Python files passed a grammar
check for 3.10. This release was not executed under Python 3.10 or 3.11.

## Claim and check map

| Check | Evidence in test_v5 |
| --- | --- |
| Named history and contradictory substitutions | PrintedHistory |
| Identical stopping reason with a different target | SharedScope |
| Principal, pending work, local decisions and grant charges | DecisionAndAllowance |
| Event roles and closed-interval endpoints | EventRoles |

`Card_evidence.csv` gives the associated card examples. The complete package
also reports 12 single-field changes to separate JSON copies. All 12 were
rejected by record validation and by the test run after regeneration and
comparison of the generated views with the canonical inputs.
These trials check the named fixtures and selected changes. They provide no
measurement of occurrence rates or production reliability.

## Repeating the checks

First run `python release_manifest.py --check` in the original extracted
directory. Run `python run_checks.py` in a separate working copy because it
rewrites the hashed file `results/check_results.json`. To repeat the optional
checks, use the versions in requirements-dev.txt and include both flags.
The code makes no network requests and installs no packages.
