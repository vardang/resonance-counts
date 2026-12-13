"""Build a marked worker, check sample receipts, or replay numbered production shards."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import base64
import json
import os
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent


def prepare(dest):
    archive = HERE / "inputs.tar.gz"
    sums = dict(reversed(line.split()) for line in (HERE / "SHA256SUMS").read_text().splitlines())
    if sha256(archive.read_bytes()).hexdigest() != sums[archive.name]:
        raise ValueError("Input archive digest differs")
    dest.mkdir(parents=True, exist_ok=False)
    with tarfile.open(archive, mode="r|gz") as bundle:
        for item in bundle:
            rel = Path(item.name)
            if rel.is_absolute() or ".." in rel.parts or not item.isfile():
                raise ValueError("Unexpected input archive member")
            path = dest / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.extractfile(item).read())
    for phase in ("control", "production"):
        (dest / "run" / phase).mkdir()
    subprocess.run(["make", "-C", str(dest / "studies/resonance11"), f"OUT={dest / 'run'}"],
                   check=True)


def worker(dest, n, input_path, output_path):
    args = [dest / "run/resonance-worker", str(n+1), "coloop",
            dest / "studies/20261204_rank10_full/inputs/integer.bin",
            dest / "studies/20261203_rank7_full/runs/flats.bin", input_path, output_path]
    env = dict(os.environ, RESONANCE_TERMINAL="direct")
    subprocess.run(args, env=env, check=True)


def spot(dest):
    directory = dest / "spot"
    directory.mkdir(exist_ok=True)
    checks = json.loads((HERE / "spot.json").read_text())
    for case in checks:
        tag = case["tag"]
        if "sample" in case:
            input_path = directory / (tag + ".sample")
            input_path.write_bytes(base64.b64decode(case["sample"], validate=True))
        else:
            input_path = dest / "studies/20261204_rank11_full/inputs" / (tag + ".groups")
        out = directory / (tag + ".out")
        worker(dest, case["n"], input_path, out)
        head, body = out.read_bytes().split(b"\n", 1)
        if head.split()[:3] != [b"RESONANCE", str(case["n"]+1).encode(), b"coloop"]:
            raise ValueError(f"Worker header differs: {tag}")
        if sha256(body).hexdigest() != case["body_sha256"]:
            raise ValueError(f"Fresh receipt data differ: {tag}")
        print(f"All recorded integer rows matched for {tag}.", flush=True)


def shards(dest, phase, start, stop, workers):
    n = 10 if phase == "control" else 11
    inputs = dest / "studies/20261204_rank11_full/inputs"
    manifest = json.loads((inputs/"manifest.json").read_text())["shards"]
    tags = sorted(manifest)
    if not 0 <= start < stop <= len(tags) or workers < 1:
        raise ValueError("Invalid shard interval or worker count")
    def execute(tag):
        out = dest / "run" / phase / (tag + ".out")
        if out.is_file() and out.stat().st_size:
            return
        group = inputs / (tag + ".groups")
        if sha256(group.read_bytes()).hexdigest() != manifest[tag]["input_sha256"]:
            raise ValueError(f"Root input digest differs: {tag}")
        worker(dest, n, group, out)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in pool.map(execute, tags[start:stop]):
            pass


def reduce(dest, phase):
    subprocess.run([sys.executable, "-B", str(dest/"studies/resonance11/pipeline.py"),
                    str(dest/"run"), phase], check=True)
    observed = json.loads((dest / "run" / (phase+".json")).read_text())
    expected = json.loads((dest / "recorded" / (phase+".json")).read_text())
    for k in ("coefficients", "moduli", "verified_shards", "terminal_residues_unnormalized",
              f"R{expected['n']}"):
        if observed[k] != expected[k]:
            raise ValueError(f"Regenerated {phase} differs at {k}")
    print(f"Regenerated {phase} reduction agrees with the original.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "spot", "shards", "reduce"):
        sub = commands.add_parser(name)
        sub.add_argument("destination", type=Path)
        if name in ("shards", "reduce"):
            sub.add_argument("phase", choices=("control", "production"))
        if name == "shards":
            sub.add_argument("--start", type=int, default=0)
            sub.add_argument("--stop", type=int, default=8192)
            sub.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    dest = args.destination.resolve()
    if args.command == "prepare":
        prepare(dest)
    elif args.command == "spot":
        spot(dest)
    elif args.command == "shards":
        shards(dest, args.phase, args.start, args.stop, args.workers)
    else:
        reduce(dest, args.phase)
