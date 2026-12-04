"""Exact hard-bound audit for one shared additive calibration bias."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import combinations
import argparse
import json


@dataclass(frozen=True)
class Bound:
    lo: Q
    hi: Q

    def __post_init__(self):
        object.__setattr__(self, "lo", Q(self.lo))
        object.__setattr__(self, "hi", Q(self.hi))
        if self.lo > self.hi:
            raise ValueError("reversed interval")


@dataclass(frozen=True)
class Line:
    intercept: Q
    slope: Q

    def __call__(self, b):
        return self.intercept + self.slope * b


@dataclass(frozen=True)
class Quantity:
    weight: Q
    lower: tuple
    upper: tuple


def cut(domain, h, k):
    """Intersect domain with h + k*b <= 0."""
    if domain is None:
        return None
    lo, hi = domain.lo, domain.hi
    if k > 0:
        hi = min(hi, -h / k)
    elif k < 0:
        lo = max(lo, -h / k)
    elif h > 0:
        return None
    return Bound(lo, hi) if lo <= hi else None


def quantity(spec):
    lows, highs = [], []
    for m in spec.get("reports", []):
        y, k, e = Q(m["reading"]), Q(m["loading"]), Q(m["radius"])
        if e < 0:
            raise ValueError("negative report radius")
        lows.append(Line(y - e, -k))
        highs.append(Line(y + e, -k))
    if "physical" in spec:
        bounds = Bound(*spec["physical"])
        lows.append(Line(bounds.lo, Q(0)))
        highs.append(Line(bounds.hi, Q(0)))
    if not lows:
        raise ValueError("each quantity needs a report or physical bounds")
    return Quantity(Q(spec["weight"]), tuple(lows), tuple(highs))


def solve(spec):
    quantities = {name: quantity(row) for name, row in spec["quantities"].items()}
    if not quantities:
        raise ValueError("provide at least one quantity")
    prior = Bound(*spec["bias"])
    fixed = Q(spec.get("fixed_cost", 0))
    threshold = Q(spec.get("threshold", 0))
    feasible = prior
    for q in quantities.values():
        for lo in q.lower:
            for hi in q.upper:
                feasible = cut(feasible, lo.intercept-hi.intercept, lo.slope-hi.slope)
    if feasible is None:
        return {"status": "inconsistent"}

    knots = {feasible.lo, feasible.hi}
    for q in quantities.values():
        for side in (q.lower, q.upper):
            for a, b in combinations(side, 2):
                if a.slope != b.slope:
                    x = (b.intercept-a.intercept)/(a.slope-b.slope)
                    if feasible.lo < x < feasible.hi:
                        knots.add(x)

    def endpoint(b, upper):
        x = {}
        for name, q in quantities.items():
            x[name] = (min(line(b) for line in q.upper)
                       if (q.weight >= 0) == upper
                       else max(line(b) for line in q.lower))
        return {"net": sum(quantities[name].weight*v for name, v in x.items())-fixed,
                "bias": b, "quantities": x}

    xs = sorted(knots)
    lows = [endpoint(b, False) for b in xs]
    highs = [endpoint(b, True) for b in xs]
    low = min(lows, key=lambda p: p["net"])
    high = max(highs, key=lambda p: p["net"])
    # The lower envelope of feasible net outcomes at fixed b is convex.
    # Find its closed sublevel set, including singleton and flat cases.
    bad = [p["bias"] for p in lows if p["net"] <= threshold]
    for a, b in zip(lows, lows[1:]):
        da, db = a["net"]-threshold, b["net"]-threshold
        if da*db < 0:
            bad.append(a["bias"]-da*(b["bias"]-a["bias"])/(db-da))
    result = {"status": ("above" if low["net"] > threshold else
                         "at_or_below" if high["net"] <= threshold else "unresolved"),
              "bias": [feasible.lo, feasible.hi], "low": low, "high": high,
              "threshold": threshold,
              "nonpassing_bias": [min(bad), max(bad)] if bad else None}
    if "anchor_radius" in spec:
        r = Q(spec["anchor_radius"])
        if r < 0:
            raise ValueError("negative anchor radius")
        result["compatible_anchor_readings"] = [feasible.lo-r, feasible.hi+r]
        result["noncertifying_compatible_readings"] = [min(bad)-r, max(bad)+r] if bad else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON audit specification")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as f:
            spec = json.load(f, parse_float=Q)
        print(json.dumps(solve(spec), default=str, indent=2))
    except (ValueError, TypeError, KeyError, ZeroDivisionError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
