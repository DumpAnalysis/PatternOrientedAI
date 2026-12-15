# Pattern-Oriented AI

**Dmitry Vostokov · Software Diagnostics Institute**

A caller receives a timeout. The service may already have committed a job.
What would let us tell? Run the experiment, find the observation that changes
the answer, then remove that observation and see what the evidence still supports.

This is the executable companion to *Pattern-Oriented AI — A Language for
Building, Understanding, and Evolving Intelligent Systems*. Manuscript
Version 7 corresponds to the `book-v7` snapshot. The book is distributed
separately. The exercises work offline on constructed data.

## Start with one question

From the repository root, use Python 3.10 or later. These commands use the
standard library. Run the first command before editing the companion.

```bash
python companion/release_manifest.py --check
python companion/card_labs.py --card A9 --json
python companion/book_history.py
python tools/verify.py
```

A9 follows a commitment through capture, storage, rendering and consumption.
In the near miss, rendering hides commitment. Both histories now display
the same send. A8 asks what can be inferred when the complete job ledger
becomes available. Reproduce the sequence in the [worked example](docs/examples/README.md).

For the feedback experiment, run `python companion/card_labs.py --card A4 --json`.
Keep the development read fixed. When the note moves from tick 5 to tick 4,
`evaluation_paths` shows how the selector reached E before the freeze.
The worked example also adds an earlier source to E.

## Choose a route

| Goal | Start here |
| --- | --- |
| Find a chapter, printed page or example | [Book and chapter guide](BOOK.md) |
| Explore every working card | [Fourteen experiments](docs/patterns/README.md) |
| Follow a sequence through two cards | [Worked examples](docs/examples/README.md) |
| Inspect the source of a claim | [Record profile](companion/schema/PROFILE.md) and [printed records](companion/book_records/INDEX.md) |
| Inspect exact test names | [Evidence map](companion/Card_evidence.csv) |
| Repeat the release checks | [Verification procedure](companion/CHECKS.md) |
| Plan a study | [Research questions](docs/research/README.md) |
| Compare snapshots | [Changes](CHANGELOG.md) |

## Run all 42 cases

```bash
python companion/card_labs.py
python companion/card_labs.py --card A5 --json
```

Each of the 14 cards has a positive example, a near miss and a case with
incomplete evidence. A5 shows why a missing label leaves selective risk
unknown even when every route can be verified. No inference service,
network request, account, model download or GPU is needed.

## Verification

`python tools/verify.py` checks the untouched companion, reruns the 178 tests
in a fresh copy, compares the named history with the printed files and
tries twelve single-field changes. It also checks the map against actual
test identifiers. To add Draft 2020-12 validation and an independent YAML
parse, install the pinned development requirements in your own environment.

```bash
python -m pip install -r companion/requirements-dev.txt
python tools/verify.py --audit
```

The [workflow](.github/workflows/checks.yml) requests four Python versions.
Local execution and the scope of each run are recorded in [CHECKS.md](companion/CHECKS.md).
Examples check bounded claims on supplied inputs. The permission example
trusts the application to authenticate the requester. The service example
stipulates a complete finite ledger. Simulated labels do not measure a deployed model.

## Citation and use

See [CITATION.cff](CITATION.cff) for software citation metadata.
The [PolyForm Strict License 1.0.0 and additional exercise permission](LICENSE.md)
apply to the original companion material. The additional permission covers
private, noncommercial edits and new works required by the exercises.
Redistribution of the author's material requires separate permission.
