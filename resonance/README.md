# Resonance chambers and rank five

Run these commands from the repository root. The quick replay needs Python 3.10 or newer and the standard library. Fresh enumeration uses a C11 compiler named `cc` with unsigned 128-bit integer support on an x86 machine with POPCNT.

```sh
python3 -B resonance/review.py quick --source papers/r
python3 -B resonance/check_small_flats.py
```

The quick replay verifies all 3,824 field receipts, reconstructs the characteristic polynomial twice, and checks the printed polynomial, field values, power table, region count and teaching fraction against the manuscript. It also compares all 27 rank-five coefficients from the two saved enumerations. The second command independently computes the small-support profiles over the rationals. If checking an unpacked arXiv manuscript, pass its source directory after `--source`.

The expected ten-dimensional count is **36,057,925,982,575,783,792** and the reduced average teaching number is
**36,923,316,206,157,602,603,008 / 2,364,330,458,638,009,923,359**.

## Fresh enumeration

```sh
python3 -B resonance/review.py controls
python3 -B resonance/review.py rank-five
work=$(mktemp -d)
python3 -B resonance/review.py full --field-run "$work/fields" --workers 4
```

The controls recompute one original shard at each of the seven primes, the three smallest support classes, signed-prefix subdomains, nine-dimensional and small-field counts, and 108,000 bitset updates. The rank-five command rebuilds both C enumerators and recomputes the residues and broken-circuit histograms. Full mode includes those controls and regenerates every field score. The original field computation used about 37 summed worker-hours. To resume, rerun full mode with the same persistent field directory. Choose a worker count appropriate for available cores.

`replay.tar.gz` contains the source, field receipts, predictions and two rank-five certificates. The outer and inner archive checksums are pinned in the corresponding replay programs. The release removes filesystem ownership metadata and updates the container hashes. Individual numerical receipts and their archived modification times (to the second) are retained. The prediction and receipt times describe the author's local files.
