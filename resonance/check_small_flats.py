"""Recompute N_s(p)/(p-1) for s = 1, 2, 3 by rational flat enumeration.

For a partition of the nine prefix positions by residue class up to sign,
the normals are those of the block-variable arrangement in Section 4.
Proportional integer normals define the same hyperplane. The printed lists
give polynomial coefficients in descending order.
"""

from collections import Counter
from itertools import combinations, combinations_with_replacement, product
from math import factorial, gcd, prod


def canonical(row):
    """Give a primitive integer representative of a rational line."""
    divisor = gcd(*row)
    if not divisor:
        return ()
    if next(x for x in row if x) < 0:
        divisor = -divisor
    return tuple(x // divisor for x in row)


def normals(sizes):
    dim = len(sizes) + 1
    points = {canonical(a) for a in product(*(range(n + 1) for n in (*sizes, 1)))}
    points.remove(())
    # Positive pair sums already occur in the subset-sum grid.
    for i, j in combinations(range(len(sizes)), 2):
        points.add(tuple(int(k == i) - int(k == j) for k in range(dim)))
    return sorted(points)


def characteristic_quotient(sizes):
    # In dimensions at most four, the root at 1 determines the constant
    # coefficient once the contributions from proper flats are known.
    points = normals(sizes)
    dim = len(sizes) + 1
    quotient = [1, 1 - len(points)]
    if dim == 2:
        return quotient
    pairs = list(combinations(range(dim), 2))
    # Nonzero two-vectors up to scale identify rational rank-two spans.
    planes = {}
    for (i, a), (j, b) in combinations(enumerate(points), 2):
        minors = tuple(a[x] * b[y] - a[y] * b[x] for x, y in pairs)
        plane = canonical(minors)
        planes[plane] = planes.get(plane, 0) | (1 << i) | (1 << j)
    quotient.append(
        quotient[-1] + sum(mask.bit_count() - 1 for mask in planes.values())
    )
    if dim == 3:
        return quotient

    # For each rank-two span P, identify each rank-three H containing P
    # once by a nonzero exterior product of P with a point outside P.
    point_masks = {}
    plane_weights = Counter()
    for (p01, p02, p03, p12, p13, p23), mask in planes.items():
        containing = set()
        for i, (a, b, c, d) in enumerate(points):
            if mask >> i & 1:
                continue
            three_vector = (
                p01 * c - p02 * b + p12 * a,
                p01 * d - p03 * b + p13 * a,
                p02 * d - p03 * c + p23 * a,
                p12 * d - p13 * c + p23 * b,
            )
            containing.add(canonical(three_vector))
        for space in containing:
            point_masks[space] = point_masks.get(space, 0) | mask
            plane_weights[space] += mask.bit_count() - 1
    # mu(0,H) = -(1 - #points in H + sum_{P in H}(#points in P - 1)).
    b3 = sum(
        1 - mask.bit_count() + plane_weights[space]
        for space, mask in point_masks.items()
    )
    quotient.append(quotient[-1] - b3)
    return quotient


def count_label_partitions(sizes):
    return factorial(9) // (
        prod(factorial(n) for n in sizes)
        * prod(factorial(count) for count in Counter(sizes).values())
    )


def main():
    expected = {
        1: [1, -10],
        2: [255, -11118, 134472],
        3: [3025, -297286, 10741061, -139970738],
    }
    for support, published in expected.items():
        total = [0] * (support + 1)
        for sizes in combinations_with_replacement(range(1, 10), support):
            if sum(sizes) != 9:
                continue
            partitions = count_label_partitions(sizes)
            coefficients = characteristic_quotient(sizes)
            total = [
                current + partitions * value
                for current, value in zip(total, coefficients)
            ]
            print(sizes, partitions, coefficients, flush=True)
        if total != published:
            raise ValueError(
                f"Support size {support}: expected {published}, obtained {total}"
            )
        print(
            f"Support size {support}, summed quotient coefficients {total}.", flush=True
        )


if __name__ == "__main__":
    main()
