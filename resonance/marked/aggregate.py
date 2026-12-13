"""Regenerate the compact marginal and incidence tables from the historical receipt directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

MODULI = (1004535809, 754974721, 1224736769)
STRIDE = 1025


def receipt(path, dimension, expected_digest, expected_coverage):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_digest:
        raise ValueError(f"Receipt digest differs for {path}")
    header, *body = data.split(b"\n", 1)
    if header.split()[:3] != [b"RESONANCE", str(dimension).encode(), b"coloop"]:
        raise ValueError(f"Receipt header differs for {path}")
    # Each C++ worker writes S, W, B, M and I in this order, with sorted,
    # unique keys. Parse the possibly large incidence table as an integer array.
    contents = b"\n" + body[0]
    tables = {}
    for label, width in [(b"I", 5), (b"M", 4), (b"B", 4), (b"W", 2), (b"S", 6)]:
        marker = b"\n" + label + b" "
        chunks = contents.partition(marker)
        contents = chunks[0]
        values = chunks[2].replace(marker, b" ")
        tables[label] = np.fromstring(values or b"", sep=" ", dtype=np.int64).reshape(-1, width)
    s_rows = tables[b"S"].tolist()
    if s_rows != [[s, *row] for s, row in enumerate(expected_coverage, 7)]:
        raise ValueError(f"Coverage differs for {path}")
    return tables[b"B"], tables[b"M"], tables[b"I"]


def aggregate(run, phase, output, workers):
    manifest = json.loads((run / "manifest.json").read_text())
    result = json.loads((run / f"{phase}.json").read_text())
    dim = result["n"] + 1
    tags = sorted(manifest["original"]["shards"])
    digests = result["receipts"]
    if set(digests) != {f"{tag}.out" for tag in tags} or len(tags) != 8192:
        raise ValueError("Incomplete tag manifest")

    def read(tag):
        name = f"{tag}.out"
        if phase == "control":
            coverage = manifest["control"][tag]
        else:
            by_support = manifest["original"]["shards"][tag]["covered"]
            coverage = [by_support[str(s)] for s in range(7, 13)]
        return receipt(run / phase / name, dim, digests[name], coverage)

    totals = [np.zeros((length, 3), dtype=np.int64) for length in (10, STRIDE, STRIDE**2)]
    # One reduced residue per cell per shard gives a sum < 8192 * max(MODULI).
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for first in range(0, len(tags), 32):
            for tables in pool.map(read, tags[first:first+32]):
                for matrix, total in zip(tables, totals):
                    if not len(matrix):
                        continue
                    indices = matrix[:, 0]
                    if matrix.shape[1] == 5:
                        indices = STRIDE*indices + matrix[:, 1]
                    if np.any(indices < 0) or np.any(indices >= len(total)) or np.any(np.diff(indices) <= 0):
                        raise ValueError("Unordered or out-of-range row key")
                    total[indices] += matrix[:, -3:]
            if (first + 32) % 1024 == 0:
                print(f"{phase}: read {first + 32} receipts", flush=True)
    with output.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as out:
        for letter, total in zip("BMI", totals):
            for i in np.nonzero(total.any(axis=1))[0]:
                key = divmod(int(i), STRIDE) if letter == "I" else (int(i),)
                row = tuple(int(x) % p for x, p in zip(total[i], MODULI))
                out.write((" ".join(map(str, (letter, *key, *row))) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("production", "control"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    aggregate(args.run, args.phase, args.output, args.workers)
