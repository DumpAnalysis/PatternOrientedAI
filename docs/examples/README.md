# Experiments to repeat

Run these commands from the repository root. Start in an unchanged copy.

## A9 and A8 · What can a timeout tell us?

```bash
python companion/card_labs.py --card A9 --json
python companion/book_history.py
python companion/card_labs.py --card A8 --json
```

The A9 histories contain either a send followed by commitment or a send
alone. In the near miss, inspect the two views at storage and again at
rendering. The first loss occurs at rendering. A better display can recover
the distinction from storage. If capture dropped the event, editing the
display cannot recover it from that record.

In the B17-LOOKUP history, read the fields in this order.

| Tick | Evidence | What it licenses |
| ---: | --- | --- |
| 0 | A1 sent and accepted | A request exists |
| 1 | OP-301 commits JOB-301 privately | The service has one job |
| 2 | Caller timeout | The caller still has two unknown counts |
| 3 | Authoritative lookup | The observed total and matching counts are both one |

The expiry control is a separate history. At tick 10 it has one matching
job and another operation pending. At tick 11 it has two jobs and one
match. Why would a filter for matching jobs alone conceal the failing
postcondition?

## A5 and A14 · Can the score travel?

```bash
python companion/card_labs.py --card A5 --json
python companion/card_labs.py --card A14 --json
```

A5 gives two answers in four cases. One answer is wrong. The answer coverage
and selective risk are both 0.5. Remove the outcome label of the first
answered case and only coverage remains computable for the answered set.
The route decision still has enough evidence to be assessed.

Run this example in a Python interpreter from the companion directory.

```python
from card_labs import envelope

for errors in ([False] * 5, [True] * 5):
    result = envelope("C31-OBS-02", errors)
    print(result["assessment_state"], result["simulated_error_rate"])
```

The two lines are `supported 0.0` and `supported 1.0`. The checked claim is
structural compatibility. A guarantee about performance would need evidence
from the operating population. Five invented outcomes cannot supply it.

## Change a fixture without changing the release

Start Python in the companion directory. Make the edit in memory.

```python
from record_io import load_json
from card_labs import selective

case = load_json("experiments/cards.json")["A5"][0]["inputs"]
case["capacity"] = 1
result = selective(**case)
print(result["over_capacity"], result["assessment_state"])
```

The two deferred cases exceed capacity. The result is `True refuted`.
Try changing the threshold and explain each routed case before recomputing
the two denominators.

## A4 · Did the selector read evaluation material before the freeze?

From the companion directory, try the following in Python.

```python
from card_labs import feedback
from record_io import load_json

case = load_json("experiments/cards.json")["A4"][0]["inputs"]
print(feedback(**case)["assessment_state"])
case["inspections"][1]["at"] = 4
print(feedback(**case)["evaluation_paths"])
case["parents"].update(E=["capture"], capture=[])
print(feedback(**case)["evaluation_paths"])
del case["parents"]["summary"]
print(feedback(**case)["assessment_state"])
```

The freeze comes first at tick 5. The initial result is `supported`.
At tick 4 the note leads through the summary to E. Adding the capture
keeps the same witness. Removing the summary's ancestry makes the
result `unresolved`. The log tells us what the selector read.
To establish an effect on its choice, we would need further evidence.

## A3 and A12 · What survived the change?

```python
from card_labs import projection, delivery_demo

pair = projection(["text"], {"text": "other"})
print(pair["witness"], pair["missing_rows"])
report = delivery_demo(change=True, omit=False)
print(report["stale"], report["fresh_checks"])
```

The pair still identifies rows 0 and 2. Row 3 lacks a release. In the
delivery example both earlier checks refer to the old file. The fresh
locator succeeds and the fresh click fails. The two examples differ in
what changed. Adding a row leaves the first three rows in place. Editing
a link changes the very file whose identity the two checks recorded.
