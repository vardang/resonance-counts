# The Resonance Arrangement in Dimensions Ten and Eleven

Vardan Grigoryants · grig.var@gmail.com

The paper gives the characteristic polynomials of the resonance arrangement in dimensions ten and eleven. Table 1 lists the chamber counts through dimension eleven. The last two counts, which also count vertices of the White Whale zonotopes, are **36,057,925,982,575,783,792** and **2,658,575,838,185,420,164,312,512**. The paper compares finite-field interpolation with marked contraction in dimension ten and gives the fifth unsigned Whitney number in every dimension. [Paper PDF](papers/r/resonance.pdf) · [LaTeX source](papers/r/main.tex)

## Verify the manuscript tables

From the repository root, run these commands on 64-bit Linux with Python 3.10 or later. The Python checks use the standard library.

```sh
sha256sum --check SHA256SUMS
python3 -B resonance/review.py quick --source papers/r
python3 -B resonance/check_small_flats.py
```

The quick replay verifies both characteristic polynomials, all eleven chamber counts, and all 27 rank-five Stirling coefficients. It checks the 3,824 archived finite-field receipts and reconstructs the marked results from the aggregate tables of 8,192 control receipts and 8,192 production receipts. The rational-flat check derives the three smallest support formulas directly. The computation guide describes the archived records and commands for rerunning the original calculations. [Computation guide](resonance/README.md)

## Build the paper and arXiv source

Install pdfLaTeX with the packages listed in the manuscript preamble, including TikZ, Latin Modern, microtype and the AMS packages. Then run the builder from the repository root.

```sh
python3 -B make_arxiv.py dist
```

The builder produces `dist/resonance.pdf` and `dist/resonance-arxiv.tar.gz`. The arXiv archive contains the four TeX files and the computational supplement at `anc/resonance-replay.zip`. The builder fixes archive timestamps. Exact PDF bytes also depend on the TeX distribution and fonts.

## Citation and license

Cite Vardan Grigoryants, *The Resonance Arrangement in Dimensions Ten and Eleven*, and identify the repository commit used for your calculations. The MIT license covers the author's original software, including the Python and C implementations. [Citation metadata](CITATION.cff) · [License](LICENSE)
