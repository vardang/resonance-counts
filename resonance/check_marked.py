"""Reconstruct both marked polynomials from the modular sums over receipt rows."""
from collections import defaultdict
from hashlib import sha256
from math import comb, factorial, prod
from pathlib import Path
import gzip
import json
import tarfile

HERE = Path(__file__).resolve().parent / "marked"
PRIMES = (1004535809, 754974721, 1224736769)
NORMALIZATION = 64 * factorial(7)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def crt(residues):
    product = prod(PRIMES)
    return sum(value * (product // p) * pow(product // p, -1, p)
               for value, p in zip(residues, PRIMES)) % product


def lower(n, fifth):
    b2 = (4**n - 3**n - 2**n + 1) // 2
    b3 = (4*8**n - 15*6**n + 15*5**n - 14*4**n + 18*3**n - 7*2**n - 1) // 24
    weights = {16: 2, 12: -18, 10: 31, 9: 33, 8: -119, 7: 77, 6: 77, 5: -173,
               4: 155, 3: -113, 2: 64, 1: -16}
    b4 = sum(a*m**n for m, a in weights.items()) // 48
    require(fifth.denominator == 1, "fifth Whitney number must be integral")
    return [1, 2**n - 1, b2, b3, b4, int(fifth)]


def recorded_results():
    # The reader stops at the two original reducer reports; the binary root inputs
    # follow these members in the archive and are only needed to rerun the worker.
    records = {}
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split()
        require(sha256((HERE / filename).read_bytes()).hexdigest() == digest,
                f"bundle digest differs for {filename}")
    with tarfile.open(HERE / "inputs.tar.gz", "r|gz") as bundle:
        for member in bundle:
            if member.name in ("recorded/control.json", "recorded/production.json"):
                doc = json.load(bundle.extractfile(member))
                records[doc["n"]] = doc
            if 10 in records and 11 in records:
                break
    require(set(records) == {10, 11}, "missing historical result record")
    return records


def lift(row):
    return crt([value * pow(NORMALIZATION, -1, p) % p for value, p in zip(row, PRIMES)])


def reconstruct(n, record, fifth, finite_field_ten):
    label = "control" if n == 10 else "production"
    tables = {c: {} for c in "BMI"}
    with gzip.open(HERE / f"{label}.tsv.gz", "rt") as stream:
        for line in stream:
            kind, *tokens = line.split()
            values = tuple(map(int, tokens))
            key, row = values[:-3], values[-3:]
            require(len(key) == (2 if kind == "I" else 1) and key not in tables[kind],
                    "malformed or repeated aggregate row")
            require(all(0 <= value < p for value, p in zip(row, PRIMES)), "bad residue")
            tables[kind][key] = row
    require(set(tables["B"]) == {(i,) for i in range(6, 10)}, "missing rank sum")
    rows = defaultdict(lambda: [0, 0, 0])
    columns = defaultdict(lambda: [0, 0, 0])
    for (w, u), row in tables["I"].items():
        require(9 < w < u <= 1024, "bad cell")
        for j, p in enumerate(PRIMES):
            rows[w][j] = (rows[w][j] + row[j]) % p
            columns[u][j] = (columns[u][j] + row[j] * pow(u-1, -1, p)) % p
    for w in set(rows) | {k for (k,) in tables["M"]}:
        require(tuple(rows[w]) == tables["M"].get((w,), (0, 0, 0)), f"margin at {w}")
    terminal = [sum(col[j] for col in columns.values()) % p for j, p in enumerate(PRIMES)]
    require(terminal == record["terminal_residues_unnormalized"], "terminal sum differs")
    unsigned = lower(n, fifth) + [lift(tables["B"][i,]) for i in range(6, 10)] + [lift(terminal)]
    require(all(0 < b <= comb(2**n - 1, i) < prod(PRIMES)
                for i, b in enumerate(unsigned)), "coefficient lift exceeds the uniqueness bound")
    if n == 11:
        require(lift(columns[1024]) == 66 * finite_field_ten[-1], "1024-point boundary differs")
        # Average the coatom recurrence over the 2047 atoms of the restriction.
        top = [sum(col[j] * (2048-u) for u, col in columns.items())
               * pow(2047 * NORMALIZATION, -1, p) % p for j, p in enumerate(PRIMES)]
        b11 = crt(top)
        require(0 < b11 <= unsigned[-1], "top-rank lift exceeds the coatom sum")
        require(b11 == sum((-1)**i * b for i, b in enumerate(unsigned)), "two top-rank computations differ")
        print(f"Top-coatom residues {top} give b11 = {b11:,}.")
        unsigned.append(b11)
    coefficients = [(-1)**i * b for i, b in enumerate(unsigned)]
    chambers = sum(unsigned)
    require(sum(coefficients) == 0 and chambers == 2*sum(unsigned[::2]), "centrality")
    require(coefficients == record["coefficients"] and chambers == record[f"R{n}"], "result mismatch")
    require(record["verified_shards"] == len(record["receipts"]) == 8192 and
            tuple(record["moduli"]) == PRIMES, "recorded run scope differs")
    if n == 10:
        require(coefficients == finite_field_ten, "finite-field and marked polynomials differ")
    print(f"Marked reconstruction: R({n}) = {chambers:,}.")
    return {w: row for (w,u), row in tables["I"].items() if u == 1024}


def verify(powers, field_result):
    records = recorded_results()
    expected_tags = {f"{number:04}-{index}.out" for number in range(2048) for index in range(4)}
    boundaries = {}
    for n, record in sorted(records.items()):
        require(set(record["receipts"]) == expected_tags, "recorded shard names differ")
        fifth = sum(value*m**n for m, value in powers.items())
        boundaries[n] = reconstruct(n, record, fifth, field_result["coefficients"])
    require(boundaries[10].keys() == boundaries[11].keys(), "boundary support differs")
    for key, row in boundaries[10].items():
        require(tuple(66*x % p for x, p in zip(row, PRIMES)) == boundaries[11][key],
                f"boundary row differs at {key}")
    print(f"Verified the 66-fold boundary identity in {len(boundaries[10])} rows.")
    return records
