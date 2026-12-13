"""Compare the eight dense-support coefficients with the power expansion in the manuscript."""
import argparse
from math import factorial, perm
from pathlib import Path
import re

def check(tex_path):
    source = tex_path.read_text()
    table = source.split(r"\label{tab:coefficients}", 1)[1].split(r"\end{tabular}", 1)[0]
    powers = {}
    for line in table.splitlines():
        if not re.match(r"^\s*\d+\s*&", line):
            continue
        cells = line.split(r"\\", 1)[0].split("&")
        if len(cells) != 6:
            raise ValueError("Expected three pairs in the power table row.")
        numbers = list(map(int, cells))
        for m, coefficient in zip(numbers[::2], numbers[1::2]):
            if m in powers:
                raise ValueError(f"Duplicate power {m}.")
            powers[m] = coefficient
    if len(powers) != 21:
        raise ValueError("Expected 21 occupied powers in the published table.")
    for k in range(25, 33):
        numerator = sum(a * perm(m - 1, k - 1) for m, a in powers.items())
        coefficient, remainder = divmod(numerator, 5760)
        if remainder or coefficient * factorial(5) != perm(31, k - 1):
            raise ValueError(f"The geometric prediction failed at k={k}.")
    print("Verified all eight dense-support coefficients for k = 25 through 32.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex", type=Path, nargs="?", default=Path("fixed-rank.tex"))
    check(parser.parse_args().tex)
