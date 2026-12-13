"""Build the resonance paper's arXiv source archive and preview PDF."""

import argparse
import gzip
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "papers/r"
EPOCH = 1797120000
ZIP_DATE = (2026, 12, 13, 0, 0, 0)
TEX_FILES = ("main.tex", "field-count.tex", "marked-contraction.tex", "fixed-rank.tex")
REPLAY_FILES = (
    "README.md",
    "check_marked.py",
    "check_marked_small.py",
    "check_small_flats.py",
    "dense_support.py",
    "marked/SHA256SUMS",
    "marked/aggregate.py",
    "marked/control.tsv.gz",
    "marked/inputs.tar.gz",
    "marked/production.tsv.gz",
    "marked/rebuild.py",
    "marked/spot.json",
    "replay.tar.gz",
    "review.py",
)


def make_supplement():
    """Use the handoff and license texts distributed with this preprint edition."""
    members = {
        "JOURNAL-CHECK.txt": ROOT / "packaging/journal-check.txt",
        "LICENSE": ROOT / "packaging/ancillary-license.txt",
        "ONLINE-RESOURCE-1.txt": ROOT / "packaging/online-resource-1.txt",
        "START-HERE.txt": ROOT / "packaging/ancillary-readme.txt",
    }
    for filename in REPLAY_FILES:
        name = "resonance/" + filename
        members[name] = ROOT / name
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, path in sorted(members.items()):
            info = zipfile.ZipInfo(name, ZIP_DATE)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def add_member(archive, name, contents):
    member = tarfile.TarInfo(name)
    member.mode = 0o644
    member.mtime = EPOCH
    member.size = len(contents)
    archive.addfile(member, io.BytesIO(contents))


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        source_archive = work / "resonance-arxiv.tar.gz"
        with source_archive.open("wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=EPOCH) as gz:
                with tarfile.open(mode="w|", fileobj=gz) as archive:
                    for name in TEX_FILES:
                        data = (SOURCE / name).read_bytes()
                        (work / name).write_bytes(data)
                        add_member(archive, name, data)
                    add_member(archive, "anc/resonance-replay.zip", make_supplement())

        env = dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH), FORCE_SOURCE_DATE="1", TZ="UTC")
        for _ in range(3):
            subprocess.run(["pdflatex", "-no-shell-escape", "-halt-on-error", "-interaction=batchmode", "main.tex"],
                           cwd=work, env=env, check=True)
        log = (work / "main.log").read_text(errors="replace")
        for diagnostic in ("undefined references", "undefined citations", "multiply defined",
                           "Overfull \\hbox"):
            if diagnostic in log:
                raise ValueError(f"Manuscript build reported {diagnostic!r}")
        shutil.copyfile(source_archive, output / source_archive.name)
        shutil.copyfile(work / "main.pdf", output / "resonance.pdf")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for the archive and PDF")
    build(parser.parse_args().output)
