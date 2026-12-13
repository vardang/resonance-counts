# Computational supplement for the resonance arrangement in dimensions ten and eleven

Extract this supplement beside the manuscript sources. Run the examples from the directory containing `main.tex`. The quick replay uses Python 3.10 or newer and the standard library.

```sh
python3 -B resonance/review.py quick --source .
python3 -B resonance/check_small_flats.py
```

The first command reconstructs the two characteristic polynomials and obtains **36,057,925,982,575,783,792** and **2,658,575,838,185,420,164,312,512** chambers. With the optional `--source` argument it also verifies all eleven rows of the chamber-count table. The origin cuts the real line into two rays. Dimensions two through nine use the published White Whale vertex counts, and the last two rows use the reconstructed polynomials. [Deza, Hao and Pournin, Table 1](https://arxiv.org/pdf/2205.13309#page=8)

The source check also compares both printed polynomials and specification averages with their reconstructed values, checks the field and power tables, and verifies the eight dense-support coefficients. The eleven-input specification average uses the companion threshold count quoted in the manuscript. The second command independently computes the small-support finite-field profiles over the rationals.

## What the quick replay checks

- The finite-field replay checks the addresses and masses of all 3,824 recorded field receipts. It recovers the ten-dimensional polynomial both by interpolation with known leading terms and by using the seven field totals, elementary leading coefficients and centrality.
- The rank-five replay compares all 27 Stirling coefficients from the rational sum over broken-circuit histograms and from inversion on closed supports. Both dimensions use this formula.
- The marked replay starts with the summed rows from 8,192 control receipts and 8,192 production receipts. The four B rows give ranks six through nine. Each M row checks an independently accumulated margin of the two-index I table. Division by the terminal weights and signed-frame normalization gives rank ten. The coatom recurrence recovers the dimension-eleven top coefficient from the terminal sizes. The zero at one gives a second determination. The checker verifies the factor 66 both for the largest terminal size and for its individual parent-size rows. Three-prime reconstruction recovers the bounded integers.
- The marked calculation uses established low-rank formulas through rank four. At dimension ten its rank-six through rank-ten output is compared with the independent finite-field polynomial and all eleven assembled coefficients are checked. At dimension eleven the production and control share the worker. Their 1,024-point boundary comparison uses the finite-field result.
- The exact small-matroid checker exercises mark-specific transitions, root weights and coloop cases using directly enumerated integer row spaces.

`marked/control.tsv.gz` and `marked/production.tsv.gz` contain sums modulo the three arithmetic primes, grouped by row type and key, in the order recorded by the reducer. They omit individual high-rank receipt rows. To build these tables for this release, each individual receipt was re-read, its SHA-256, dimension, selector and six coverage rows were checked, and its B, M and I entries were summed. The two original result reports, including the 16,384 individual receipt SHA-256 digests and the worker binary fingerprint, are in `marked/inputs.tar.gz` under `recorded/`. The optional `marked/aggregate.py` rebuilds a table from the historical run directory and requires NumPy. The quick replay and fresh worker enumeration use the standard library.

## Fresh finite-field and rank-five calculations

```sh
python3 -B resonance/review.py controls
python3 -B resonance/review.py rank-five
python3 -B resonance/review.py full --field-run /path/to/fresh/fields --workers 4
```

Fresh finite-field and rank-five enumeration uses a C11 compiler named `cc` with unsigned 128-bit integer support on an x86 processor with POPCNT. Controls regenerate one original shard at each of the seven primes, the three smallest support classes, signed-prefix subdomains, nine-dimensional and small-field evaluations, and 108,000 bitset transitions. The full field sweep used about 37 summed worker-hours. To resume, reuse the same field-run directory.

## Fresh marked-contraction calculation

The input archive supplies the 8,192 weighted root shards, their SHA-256 manifest, the ordinary weight table, the universal rank-seven flat lattice, the C++17 marked worker and its geometry headers, the two original reducer reports, and the frozen production reducer. It permits offline regeneration from the supplied rank-seven root catalog. A fresh derivation of that upstream catalog is a separate computation. The source snapshot includes later optional terminal-kernel experiments. The replay explicitly selects the direct kernel and the original coloop selector. The historical binary hash identifies the executable used in the original run.

Choose a new directory on a filesystem with at least 12 GiB available for a full replay. The worker uses Linux/POSIX facilities, unsigned 128-bit integers and x86 POPCNT. A C++17 compiler named `g++` and GNU Make are required. From the unpacked journal supplement run

```sh
python3 -B resonance/marked/rebuild.py prepare /path/to/new/marked-run
python3 -B resonance/marked/rebuild.py spot /path/to/new/marked-run
```

The spot check compares the complete integer payload of a fresh dimension-ten shard and six dimension-eleven single-configuration pilot receipts, one per support size from seven through twelve, with the corresponding recorded payload hashes. Elapsed CPU times are excluded. Each marked worker consumes one core.

```sh
python3 -B resonance/marked/rebuild.py shards /path/to/new/marked-run control --workers 4
python3 -B resonance/marked/rebuild.py reduce /path/to/new/marked-run control
python3 -B resonance/marked/rebuild.py shards /path/to/new/marked-run production --workers 4
python3 -B resonance/marked/rebuild.py reduce /path/to/new/marked-run production
```

The control took 20.29 summed worker CPU-hours and the eleven-dimensional run took 12,870.75. On a cluster, distribute disjoint zero-based intervals using `--start A --stop B` (inclusive start, exclusive stop, last stop 8192). All workers for a phase share its output directory. The worker atomically publishes each receipt and rerunning an interval skips completed outputs. Invoke the reducer after the whole phase has finished. It checks each shard's support coverage, runs the modular incidence and reconstruction tests, and compares the fresh polynomial, terminal residues and chamber count with the archived result.
