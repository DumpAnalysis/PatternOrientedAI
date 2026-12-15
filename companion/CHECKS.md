# Version 7 verification

The delivered report is the Python 3.12.16 run with jsonschema 4.26.0 and
PyYAML 6.0.3. A separate working copy was checked under Python 3.13.5 using
the standard library. The suite contains 158 earlier tests and 20 new
tests. The 42 card cases, 64 feedback graphs and 90 legal orderings are
exercised within the 178 tests. The repository verifier also tries twelve
record changes outside this count.

## Repeat from this directory

First use `python release_manifest.py --check`. In a separate working copy,
run `python run_checks.py`. This writes `results/check_results.json`, a hashed
payload file. For optional independent checks add `--jsonschema --audit-yaml`
with the versions in requirements-dev.txt. The report names each test and
records the outputs, card cases, interpreter and checked source hashes.

## Repeat from the repository root

`python tools/verify.py` uses a temporary copy. It compares all six replayed
records with the printed source files, matches the card guide to passing tests,
and checks 12 single-field mutations in memory. `python tools/verify.py --audit`
also checks the full Draft 2020-12 schema and parses all YAML views independently.
The original companion manifest must still verify when the run finishes.

## Interpretation

The examples check 28 canonical JSON documents with 36 records including
nested records. Nineteen generated YAML views fit in 42 columns. The
experiments directory contains separate teaching inputs. Each report covers its recorded interpreter.
A grammar check with the 3.10 feature setting is a parsing check. For
separate executions on Python 3.10 through 3.13, consult the
[workflow runs](https://github.com/DumpAnalysis/PatternOrientedAI/actions)
for the commit you are testing. The 3.12 job also performs the full audit.
