# The Resonance Arrangement in Dimension Ten and at Rank Five

Vardan Grigoryants · grig.var@gmail.com

This repository accompanies the paper of the same title. It provides the manuscript and the complete computational records for the ten-dimensional resonance arrangement. The chamber count is **36,057,925,982,575,783,792**. The same number counts vertices of the ten-dimensional White Whale. Two finite enumerations also determine the fifth unsigned Whitney number in every dimension. [Manuscript source](papers/r/main.tex)

## Verify the published tables

From the repository root, run the following commands on 64-bit Linux with Python 3.10 or later. The Python checks use the standard library.

```sh
sha256sum --check SHA256SUMS
python3 -B resonance/review.py quick --source papers/r
python3 -B resonance/check_small_flats.py
```

The quick replay checks all 3,824 recorded field receipts, reconstructs the polynomial and compares the printed results to the data. The rational-flat check derives the three smallest support formulas directly. To regenerate the higher-support field counts or either entire rank-five enumeration, use the full-computation instructions. The original seven-field run used about 37 summed worker-hours. [Computation guide](resonance/README.md)

## Build the paper and arXiv source

Install pdfLaTeX with the packages listed in the manuscript preamble, including TikZ, Latin Modern, microtype and the AMS packages. Then run:

```sh
python3 -B make_arxiv.py dist
```

This produces `dist/resonance.pdf` and `dist/resonance-arxiv.tar.gz`. The arXiv archive contains the three TeX files and an ancillary ZIP with the replay code and data. The packaging directory preserves the license notice and download instructions of the reviewed ancillary edition. The builder fixes archive timestamps. Exact PDF bytes also depend on the TeX distribution and fonts.

## Citation and license

Cite Vardan Grigoryants, *The Resonance Arrangement in Dimension Ten and at Rank Five*, and identify the repository commit used for your calculations. The MIT license covers the author's original software, including the Python and C implementations. [Citation metadata](CITATION.cff) · [License](LICENSE)
