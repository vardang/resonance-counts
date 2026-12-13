#!/usr/bin/env python3
"""Check marked contraction against exact small lattices over the rationals.

Run with Python 3.8 or newer. This file uses only the standard library.
"""

from collections import Counter
from fractions import Fraction
from itertools import product
from math import gcd


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def primitive(values):
    """Primitive integral representative with positive leading entry."""
    divisor = 0
    for value in values:
        divisor = gcd(divisor, value)
    if not divisor:
        return tuple(values)
    if next(value for value in values if value) < 0:
        divisor = -divisor
    return tuple(value // divisor for value in values)


def pivot(row):
    return next(i for i, value in enumerate(row) if value)


def eliminate(row, basis_row):
    i = pivot(basis_row)
    if row[i] == 0:
        return row
    return primitive([basis_row[i] * a - row[i] * b for a, b in zip(row, basis_row)])


def extend(basis, row):
    """Canonical reduced row space, with each rational row written in integers."""
    for basis_row in basis:
        row = eliminate(row, basis_row)
    if not any(row):
        return basis
    new_row = primitive(row)
    rows = [eliminate(basis_row, new_row) for basis_row in basis]
    return tuple(sorted(rows + [new_row], key=pivot))


def lattice(points):
    spaces = {()}
    for point in points:
        spaces |= {extend(basis, point) for basis in spaces}
    levels = [[] for _ in range(1 + max(map(len, spaces)))]
    for basis in spaces:
        flat = frozenset(i for i, row in enumerate(points) if extend(basis, row) == basis)
        levels[len(basis)].append(flat)
    return levels


def interval_weights(levels):
    ordinary = {frozenset(): 1}
    marked = {}
    for rank, flats in enumerate(levels[1:], 1):
        for flat in flats:
            smaller = [g for level in levels[:rank] for g in level if g <= flat]
            ordinary[flat] = -sum(ordinary[g] for g in smaller)
            for a in flat:
                marked[a, flat] = (1 if rank == 1 else
                                   -sum(marked[a, g] for g in smaller if a in g))
    return ordinary, marked


def distance_score(points, flat, i):
    score = 0
    for j in flat - {i}:
        h = sum(a != b for a, b in zip(points[i], points[j]))
        distance = min(h, len(points[i]) - h)
        score += 1 << (9 * (6 - distance))
    return score


def test_marks(points, levels, ordinary, marked):
    stats = Counter()
    for rank, flats in enumerate(levels[2:], 2):
        for flat in flats:
            covers = [g for g in levels[rank - 1] if g <= flat]
            coloops = {e for e in flat if flat - {e} in covers}
            scores = {e: distance_score(points, flat, e) for e in flat}
            ordered_scores = sorted(set(scores.values()), reverse=True)
            chosen = {e for e in flat if scores[e] == ordered_scores[0]}
            if len(chosen) == 1:
                chosen.update(e for e in flat if scores[e] == ordered_scores[1])
            for a in flat:
                target = abs(marked[a, flat])
                for pivots in (flat, chosen):
                    actual = sum(abs(marked[a, g]) * Fraction(len(pivots - g), len(pivots - {a}))
                                 for g in covers if a in g)
                    require(actual == target, ("marked Weisner", flat, a))
                stats["uniform and scored"] += 1
                if a not in chosen:
                    stats["mark outside selected pivots"] += 1
                if coloops:
                    best = max(scores[e] for e in coloops)
                    selected = {e for e in coloops if scores[e] == best}
                    total = 0
                    for e in selected:
                        g = flat - {e}
                        if e == a:
                            total += abs(ordinary[g])
                            stats["new coloop mark"] += 1
                        else:
                            total += abs(marked[a, g])
                            stats["retained mark"] += 1
                    require(Fraction(total, len(selected)) == target, ("coloop", flat, a))
    return stats


def test_root_seeds(points, levels):
    """Test the upper-lattice seed formula on every spanning restriction of P4."""
    ground = levels[-1][0]
    upper = {ground: 1}
    for level in reversed(levels[:-1]):
        for flat in level:
            upper[flat] = -sum(value for h, value in upper.items() if flat < h)
    checked = 0
    for mask in range(1 << len(points)):
        kept = sorted(i for i in ground if mask & (1 << i))
        support = frozenset(kept)
        sublevels = lattice([points[i] for i in kept])
        if len(sublevels) != len(levels):
            continue
        ordinary, marked = interval_weights(sublevels)
        top = sublevels[-1][0]
        scalar = sum(value for h, value in upper.items() if not h & support)
        require(scalar == ordinary[top], ("ordinary seed", support))
        for a, original in enumerate(kept):
            seed = sum(value for h, value in upper.items() if h & support == {original})
            require(seed == marked[a, top], ("marked seed", support, original))
            checked += 1
    print(f"Upper-lattice inversion agrees on {checked} marked spanning restrictions.")


def main():
    all_stats = Counter()
    for n, expected in ((3, [1, 7, 15, 9]), (4, [1, 15, 80, 170, 104])):
        points = [(1,) + row for row in product((-1, 1), repeat=n)]
        levels = lattice(points)
        ordinary, marked = interval_weights(levels)
        all_stats.update(test_marks(points, levels, ordinary, marked))
        if n == 3:
            test_root_seeds(points, levels)
        binary = [row for row in product((0, 1), repeat=n) if any(row)]
        binary_levels = lattice(binary)
        direct, _ = interval_weights(binary_levels)
        direct_coefficients = [sum(abs(direct[h]) for h in level) for level in binary_levels]
        require(direct_coefficients == expected, ("binary coefficients", n))
        for a in range(len(points)):
            coefficients = [sum(abs(marked[a, h]) for h in level if a in h)
                            for level in levels[1:]]
            require(coefficients == direct_coefficients, ("marked contraction", n, a))
        print(f"Dimension {n}: unsigned coefficients {expected}, R({n}) = {sum(expected)}")

    # A deletion exercises the transition on flats with fewer ambient symmetries.
    points = points[:-1]
    levels = lattice(points)
    ordinary, marked = interval_weights(levels)
    all_stats.update(test_marks(points, levels, ordinary, marked))
    for case in ("new coloop mark", "retained mark", "mark outside selected pivots"):
        require(all_stats[case] > 0, ("untested branch", case))
    print("Marked recurrence checks passed:", dict(sorted(all_stats.items())))


if __name__ == "__main__":
    main()
