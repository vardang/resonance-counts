"""Offline referee replay for the resonance chamber and rank-five calculations."""

import argparse
import hashlib
import json
from fractions import Fraction
from math import comb, factorial
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

from check_marked import verify as verify_marked
from dense_support import check as check_dense_support


BUNDLE_SHA256 = "734a93190111fb99ee1d92c43a7bf975c295fcfe59c0e3e1eb9d57e2842bf7b6"
WHITNEY_SHA256 = "9acb5bce9b27505e932566422c0be605b3938424068b0c96e63cd3fed53d71c5"
PRIMES = (269, 277, 281, 293, 307, 311, 313)
# R(1) is the two rays. R(2) through R(9) are tabulated in
# Deza, Hao and Pournin, Sizing the White Whale, arXiv:2205.13309, Table 1.
EARLIER_CHAMBERS = (2, 6, 32, 370, 11_292, 1_066_044, 347_326_352,
                    419_172_756_930, 1_955_230_985_997_140)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def extract_pinned(archive, expected, destination):
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == expected,
            f"SHA-256 differs for {archive.name}")
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            if member.isdir():
                continue
            require(member.isfile() and not Path(member.name).is_absolute()
                    and ".." not in Path(member.name).parts, "unexpected archive member")
            path = destination / member.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.extractfile(member).read())


def python(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *map(str, args)], check=True)


def direct_vector(direct):
    result = [0] * 6
    rows = direct["weight_histogram"]
    for size in range(5, 32):
        counts = [(nbc, bases, cols[size - 5]) for nbc, bases, *cols in rows]
        require(sum(count for _, _, count in counts) == direct["supports_by_size"][size - 5],
                f"support total at size {size}")
        value = sum(Fraction(nbc * count, bases) for nbc, bases, count in counts)
        value *= factorial(size) // factorial(5)
        require(value.denominator == 1, f"nonintegral coefficient at size {size}")
        result.append(int(value))
    return result


def power_vector(stirling):
    # Expand S(n+1,k) by inclusion-exclusion in the basis m**n.
    return {m: m * sum(Fraction((-1)**(k-m) * comb(k, m) * stirling[k], factorial(k))
                       for k in range(m, 33)) for m in range(1, 33)}


def check_polynomial(main, n, coefficients):
    form = main.split(r"\chi_{" + str(n) + "}(q)={}", 1)[1].split(r"\end{align*}", 1)[0]
    form = re.sub(r"[\s&{}]|\\\\", "", form)
    expected = ""
    for degree, value in zip(range(n, -1, -1), coefficients):
        expected += "-" if value < 0 else "+" if expected else ""
        if abs(value) != 1 or degree == 0:
            expected += str(abs(value))
        expected += "q^" + str(degree) if degree > 1 else "q" if degree == 1 else ""
    require(form.rstrip(".,") == expected, f"printed dimension-{n} characteristic polynomial differs")


def check_typeset(source, result, fields, powers, marked):
    main = (source / "main.tex").read_text().replace("{,}", "")
    geo = (source / "field-count.tex").read_text().replace("{,}", "")
    rank = (source / "fixed-rank.tex").read_text().replace("{,}", "")
    for n, record in marked.items():
        check_polynomial(main, n, record["coefficients"])
        require(f"R({n})={record[f'R{n}']}" in re.sub(r"\s+", "", main),
                f"printed dimension-{n} chamber count differs")

    tables = re.findall(r"\\begin{table}(.*?)\\end{table}", main, re.DOTALL)
    chamber_tables = [table for table in tables if r"\label{tab:chambers}" in table]
    require(len(chamber_tables) == 1, "expected one chamber-count table")
    body = re.search(r"\\midrule(.*?)\\bottomrule", chamber_tables[0], re.DOTALL)
    require(body, "missing chamber-count table body")
    data = re.sub(r"\\addlinespace(?:\[[^\]]*\])?", "", body.group(1))
    rows = data.strip().split(r"\\")
    expected_counts = (*EARLIER_CHAMBERS, marked[10]["R10"], marked[11]["R11"])
    require(len(rows) == len(expected_counts) + 1 and not rows[-1].strip(),
            "expected eleven rows in the chamber-count table")
    for n, count in enumerate(expected_counts, 1):
        row = re.fullmatch(r"\s*(\d+)\s*&\s*(\d+)\s*", rows[n - 1])
        require(row and (int(row[1]), int(row[2])) == (n, count),
                f"chamber-count table differs at dimension {n}")

    num, den = result["teaching_average"]
    t11 = 626073967870080286005233336  # Companion threshold enumeration, an external input.
    mean11 = Fraction(2**12 * marked[11]["R11"], t11)
    compact = re.sub(r"\s+", "", main)
    require(f"T(11)={t11}" in compact and
            rf"\frac{{{mean11.numerator}}}{{{mean11.denominator}}}" in compact,
            "printed eleven-input teaching fraction differs")
    require(r"\frac{" + str(num) + "}{" + str(den) + "}" in re.sub(r"\s+", "", main),
            "printed teaching fraction differs")
    require(str(-result["coefficients"][5]) in rank, "printed middle coefficient differs")
    tab = rank.split(r"\midrule", 1)[1].split(r"\bottomrule", 1)[0]
    printed = {}
    for line in tab.strip().splitlines():
        row = list(map(int, re.findall(r"-?\d+", line)))
        require(len(row) == 6, "invalid power-table row")
        for m, a in zip(row[::2], row[1::2]):
            require(m not in printed, "duplicated power coefficient")
            printed[m] = a
    require(printed == {m: 5760*v for m, v in powers.items() if v}, "printed power table differs")
    require(r"\frac1{5760}\sum_{m=1}^{32}A_mm^n" in re.sub(r"\s+", "", rank),
            "printed denominator of the power expansion differs")
    # The field certificate lists low-support totals separately. Check the printed
    # polynomial at all seven fields, more than its degree.
    for size in (1, 2, 3):
        match = re.search(rf"N_{size}\(p\)&=\(p-1\)\((.*?)\)", geo, re.DOTALL)
        require(match, f"missing printed low-support formula {size}")
        inner = "".join(match.group(1).split())
        terms = re.findall(r"([+-]?\d*)(p(?:\^[0-9]+)?)|([+-]?\d+)", inner)
        require("".join(a+b+c for a,b,c in terms) == inner, f"invalid low-support formula {size}")
        for p in PRIMES:
            value = 0
            for coeff, monomial, constant in terms:
                if constant:
                    value += int(constant)
                else:
                    power = int(monomial[2:]) if "^" in monomial else 1
                    factor = int(coeff) if coeff not in ("", "+", "-") else -1 if coeff == "-" else 1
                    value += factor * p**power
            require((p-1) * value == fields[p]["classes"][str(size)],
                    f"printed support-{size} formula differs at {p}")
    for p in PRIMES:
        row = re.search(r"^" + str(p) + r" & [\s\S]*?\\\\", geo, re.MULTILINE)
        require(row, f"missing table row for {p}")
        numbers = list(map(int, re.findall(r"\d+", row.group())))
        field = fields[p]
        expected = [p, field["jobs"], field["value"]]
        if p in PRIMES[-2:]:
            expected.append(field["value"])
        require(numbers == expected, f"printed field row at {p} differs")


def run(args, scratch):
    packed = Path(__file__).resolve().with_name("replay.tar.gz")
    extract_pinned(packed, BUNDLE_SHA256, scratch)
    chamber = scratch / "resonance10-replay"
    fixed = scratch / "fixed"
    extract_pinned(chamber / "whitney-replay.tar.gz", WHITNEY_SHA256, fixed)
    ranks = fixed / "studies/resonance_whitney"
    region = chamber / "studies/resonance10"
    certificate = chamber / "certificate.tar.gz"
    python(region / "audit_certificate.py", certificate)
    python(ranks / "verify.py")
    direct = json.loads((ranks / "direct-certificate.json").read_text())["5"]
    closed = json.loads((ranks / "certificate.json").read_text())["ranks"]["5"]
    counts = direct_vector(direct)
    require(counts[6:] == list(map(int, closed["stirling_coefficients"])) ==
            list(map(int, direct["stirling_coefficients"])), "rank-five certificates disagree")
    powers = power_vector(counts)
    with tarfile.open(certificate, "r:gz") as ref:
        result = json.load(ref.extractfile("result.json"))
        fields = {p: json.load(ref.extractfile(f"field-10-{p}.json")) for p in PRIMES}
    require(sum(v * m**10 for m, v in powers.items()) == -result["coefficients"][5],
            "two paths to the middle coefficient disagree")
    leading = {m: a for m, a in powers.items() if m > 18 and a}
    require(leading == {20: Fraction(23, 72), 24: Fraction(-7, 48), 32: Fraction(1, 120)},
            "asymptotic expansion differs")
    marked = verify_marked(powers, result)
    python(packed.with_name("check_marked_small.py"))
    if args.source:
        check_typeset(args.source, result, fields, powers, marked)
        check_dense_support(args.source / "fixed-rank.tex")
        print("Checked both printed polynomials, all eleven chamber counts, the power and field tables, and both teaching fractions.")
    print("Both rank-five records give the middle coefficient and the three largest bases.", flush=True)

    if args.mode in ("controls", "full"):
        python(region / "audit_certificate.py", certificate, "--spot-check")
        python(region / "check_low_classes.py")
        controls = scratch / "controls"
        python(region / "replay.py", controls, "prepare")
        python(region / "controls.py", controls, "--all-controls")
    if args.mode in ("rank-five", "full"):
        python(ranks / "verify.py", "--recompute")
        python(ranks / "check_direct.py")
    if args.mode == "full":
        fresh = args.field_run.resolve()
        if not (fresh / "manifest.json").exists():
            python(region / "replay.py", fresh, "prepare")
        for p in PRIMES:
            if p == 311:
                python(region / "replay.py", fresh, "predict")
            python(region / "replay.py", fresh, "run", p, "--workers", args.workers)
            python(region / "replay.py", fresh, "collect", p)
        python(region / "replay.py", fresh, "check")
        python(region / "audit_certificate.py", certificate, "--compare-run", fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["quick", "controls", "rank-five", "full"])
    parser.add_argument("--source", type=Path, help="directory containing the article's TeX sources")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--field-run", type=Path, help="persistent directory for the full historical field rerun")
    args = parser.parse_args()
    if args.mode == "full" and (not args.field_run or args.workers < 1):
        parser.error("full mode requires --field-run and a positive worker count")
    with tempfile.TemporaryDirectory(prefix="resonance-review-") as work:
        run(args, Path(work))
