# The data

All of this is the benchmark's data, not ours: OpenTherm S2 to S5, made with the open-source simulator HotSpot, licence CC BY 4.0. It never goes into this repository.

**How to name it:** OpenTherm: A Unified and Progressive Benchmark for 2.5D/3D-IC Thermal Prediction, The OpenTherm Authors, https://doi.org/10.5281/zenodo.21992816, data under CC BY 4.0. We changed nothing in it.

## Where it is
- Original: the links in the benchmark's [dataset guide](https://github.com/Day333/OpenTherm/blob/main/docs/DATASETS.md) (about 4.8 GB unpacked).
- Our copy: the private Hugging Face data set that the project instructions name, in the folder `datasets/`. Fetch single files: `hf download NAME "datasets/level5_steady/input.mat" --repo-type dataset --revision SHA`.

## What the guide says (checked in task 2, see below)
| Folder | Scope | Samples | Packages | Input channels |
|---|---|---:|---|---|
| `level2_steady` | S2, layout | 15,000 | Cases 1 to 10 | `chiplet_power`, `grid_x`, `grid_y` |
| `level3_steady` | S3, material | 15,000 | Cases 1 to 10 | S2 + `local_thermal_k` |
| `level4_steady` | S4, cooling | 15,000 | Cases 1 to 10 | S3 + `ambient_K`, `h_w_m2k`, `r_convec_k_per_w` |
| `level5_steady` | S5, unseen packages | 5,000 | Cases 11 to 15 | as S4 |

- Files: `input.mat` holds `data` with the shape (samples, channels, 1, 64, 64), `output.mat` holds `data` with (samples, 1, 64, 64), the temperature in kelvin. Both are HDF5.
- Split of S2 to S4, by index and never shuffled: the last 20 % are `test`, of the rest the first 90 % are `train` and the last 10 % `val`. The samples are stored with the packages in turn, so each part holds every package equally. Do not sort them by package.
- S5 is for testing only. `manifest.json` names the package of every sample.
- The networks' published scores: [results](https://github.com/Day333/OpenTherm/blob/main/docs/RESULTS.md).

## What task 2 found
Every number here is printed by one command (about 15 seconds). It reads S2 to S4 in full, and of S5 only the shapes and `manifest.json`:

    python tools/check_data.py --data DATASETS --cases ATPLACE/cases --repo NAME --revision SHA

Made with the code at `3f350ba6ce94942d63987490358c69c9b226875d`, the data set at `ceeb8bcaba970391fb369d222bd3c0db5d970913` and the benchmark at `ed7d3121c981c83316333741b32654c16d277dae`. `ATPLACE` is the [ATPlace2.5D package](https://github.com/PKU-IDEA/ATPlace_pub) at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`: it lists the size and power of every chiplet of Cases 1 to 10. "Paper" is [arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5), saved in the data set under `papers/`.

**Confirmed for S2 to S4:** shapes, float32, sample counts, no missing numbers. Sample `i` belongs to Case `(i mod 10) + 1`, so train (10,800), val (1,200) and test (3,000) hold every case equally. **For S5:** the shapes, and 1,000 samples each of Case 11 to 15, stacked one after the other. The channel order of S5 is not checked: that needs a look into the file, which waits until a rule is frozen.

| Channel | Unit | Evidence besides the paper (table XI, page 9) |
|---|---|---|
| 0 `chiplet_power` | W, **the total of the whole chiplet, written into each of its cells** (paper, page 4) | the values are exactly the chiplet powers in the ATPlace2.5D case files, which are in W |
| 1 `grid_x`, 2 `grid_y` | mm | they run from 0 to the interposer size in the case files, in 63 equal steps; `grid_x` runs along the first of the two 64-cell axes |
| 3 `local_thermal_k` | W/(m K) | 100 on every chiplet, one filler value per sample elsewhere (0.20 to 5.00) |
| 4 `ambient_K` | K | one value per sample, 298.15 to 328.14; no cell of S4 train is colder |
| 5 `h_w_m2k` | W/(m² K) | one value per sample, 500 to 19,992 |
| 6 `r_convec_k_per_w` | K/W | one value per sample; equals 1 / (h * A) within 0.05 %, with A the heatsink area in m², side 2 * (width + height) as in the ATPlace2.5D package |
| output | K | the dataset guide; see `ambient_K` |

**Does the mean temperature rise follow total power times convection resistance? Only in part.** On S4 train the mean rise is 43.1 K, power times resistance gives 13.7 K. The rise is larger in all 10,800 samples, on average by 29.4 K. The units are not the reason: where `R` is large, one more K/W adds 1.04 to 1.24 K per W, close to the 1 that watt and K/W ask for. Where `R` is small it adds 1.92 to 6.05.

| Case | Total power (W) | Mean rise (K) | Mean P * R (K) | P * R / rise | Rest `rise / P - R` (K/W), smallest to largest fifth of `R` |
|---:|---:|---:|---:|---:|---|
| 1 | 780 | 44.2 | 14.7 | 33 % | 0.026 to 0.047 |
| 2 | 370 | 16.1 | 4.3 | 27 % | 0.020 to 0.044 |
| 3 | 680 | 41.6 | 14.5 | 35 % | 0.029 to 0.050 |
| 4 | 1535 | 60.8 | 15.2 | 25 % | 0.018 to 0.041 |
| 5 | 1020 | 66.0 | 24.4 | 37 % | 0.030 to 0.049 |
| 6 | 852 | 38.6 | 10.4 | 27 % | 0.021 to 0.045 |
| 7 | 260 | 26.1 | 11.2 | 43 % | 0.048 to 0.065 |
| 8 | 240 | 29.0 | 13.6 | 47 % | 0.055 to 0.072 |
| 9 | 1548 | 58.3 | 14.1 | 24 % | 0.017 to 0.040 |
| 10 | 1006 | 50.3 | 14.6 | 29 % | 0.024 to 0.046 |

**What this means for the planned [rules](rules.md)**
- Rule 1 will be about 29 K too cold on average on the known packages.
- The rest is not one constant, as rule 3 assumes: it grows with `R` in every case and differs between packages by a factor of up to 3. Why is not settled here.
- The total power is not in the files. Adding up all cells gives 48 to 625 times too much. Counting connected areas is right in only 132 of the first 1,000 samples and too low in the others, because touching chiplets of equal power look like one. For the known packages the case files give it. For Cases 11 to 15 there are none, so rule 1 needs a written way to get it.

**What does not match the guide or the paper**
- `manifest.json` holds `case` and `index`. The guide promises the source file of every sample; it is not there.
- The coordinates have steps of size / 63. The paper gives the cell size as size / 64 (0.36 to 0.95 mm, page 3).
- S2 and S3 name neither ambient temperature nor cooling. The lowest temperature in them is 302.0 K, so the default of ATPlace2.5D, 45 °C, was not used.
- The chiplets of S2 cover about 2 % more cells than the same chiplets in S3 and S4.
