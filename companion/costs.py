"""Declared cost models for Chapter 24's constructed 100-case comparison.

The two functions distinguish an all-in deferral cost from a handling cost
plus residual downstream error. No cost or reviewer error rate is estimated
from data here. Correct answers have zero loss in these particular models.
"""

from math import isfinite
from numbers import Real


def _count(name, value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")


def _nonnegative(name, value):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")


def all_in_cost(*, wrong, deferred, error_cost, deferral_cost):
    """Expected total when deferral_cost already includes downstream effects."""
    _count("wrong", wrong)
    _count("deferred", deferred)
    _nonnegative("error_cost", error_cost)
    _nonnegative("deferral_cost", deferral_cost)
    return wrong * error_cost + deferred * deferral_cost


def review_pipeline_cost(
    *, wrong, deferred, error_cost, review_handling_cost, review_error_rate
):
    """Handling cost plus expected errors, using the same loss per error.

    review_error_rate concerns the deferred cases, not the overall population.
    The caller must supply it; no implicit perfect-review assumption is made.
    The model excludes extra delay and capacity costs.
    """
    _nonnegative("review_error_rate", review_error_rate)
    if review_error_rate > 1:
        raise ValueError("review_error_rate must be at most one")
    handling = all_in_cost(
        wrong=wrong,
        deferred=deferred,
        error_cost=error_cost,
        deferral_cost=review_handling_cost,
    )
    return handling + deferred * review_error_rate * error_cost


if __name__ == "__main__":
    baseline = all_in_cost(wrong=16, deferred=0, error_cost=10, deferral_cost=0)
    print("Always-answer cost:", baseline)
    print("review error rate | selective cost | difference from baseline")
    for rate in (0.0, 0.1, 0.2, 0.3):
        cost = review_pipeline_cost(
            wrong=8, deferred=20, error_cost=10,
            review_handling_cost=2, review_error_rate=rate,
        )
        print(f"{rate:.2f} | {cost:.1f} | {cost - baseline:+.1f}")
