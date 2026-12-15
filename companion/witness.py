"""Finite answer-preservation check used in Appendix C.

Preconditions: the rows and their relevant values remain fixed; project and
answer are deterministic and defined on every supplied row; projected keys
are hashable with equal, stable hashes for equal keys; key equality is
stable; and answer inequality is Boolean and expresses the intended
inequivalence. Python does not enforce these contracts for custom classes. Missing or
uncertain answers must be resolved or modeled explicitly by the caller.
"""


def first_conflict(rows, project, answer):
    seen = {}
    for i, row in enumerate(rows):
        key = project(row)
        value = answer(row)
        if key in seen:
            j, prior = seen[key]
            if prior != value:
                return (j, i, key,
                        prior, value)
        else:
            seen[key] = (i, value)
    return None


def example_rows():
    return [
        {"release": 4,
         "text": "supported"},
        {"release": 4,
         "text": "supported with detail"},
        {"release": 5,
         "text": "supported"},
    ]


if __name__ == "__main__":
    rows = example_rows()
    answer = lambda r: r["release"] == 5
    flat = lambda r: r["text"]
    keep = lambda r: r["release"]
    print(first_conflict(rows, flat, answer))
    print(first_conflict(rows, keep, answer))
