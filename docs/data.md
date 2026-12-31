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
Every number here is printed by one command (about 20 seconds). It reads S2 to S4 in full. Of S5 it reads `manifest.json` and fetches the first 2,048 bytes of the two other files, which hold the shape and no value:

    python tools/check_data.py --data DATASETS --cases ATPLACE/cases --repo NAME --revision SHA

Made with the code at `f7e37230a9163aff690150bbc4dea11b05899b0c`, the data set at `ceeb8bcaba970391fb369d222bd3c0db5d970913` and the benchmark at `ed7d3121c981c83316333741b32654c16d277dae`. `ATPLACE` is the [ATPlace2.5D package](https://github.com/PKU-IDEA/ATPlace_pub) at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`: it lists the size and power of every chiplet of Cases 1 to 10. "Paper" is [arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5), saved in the data set under `papers/` since its version `1d37460a1f357dbf3e6d22e0ea65144d8ee1e264`.

**Confirmed for S2 to S4:** shapes, float32, sample counts, no missing numbers. Sample `i` belongs to Case `(i mod 10) + 1`, so train (10,800), val (1,200) and test (3,000) hold every case equally. **For S5:** the shapes, and 1,000 samples each of Case 11 to 15, stacked one after the other. The channel order of S5 is not checked: that needs a look into the file, which waits until a rule is frozen.

| Channel | Unit (inputs: paper, table XI, page 9) | What the files show |
|---|---|---|
| 0 `chiplet_power` | W, **the total of the whole chiplet, written into each of its cells** (paper, page 4) | the values are exactly the chiplet powers in the ATPlace2.5D case files, which are in W (its README) |
| 1 `grid_x`, 2 `grid_y` | mm | they run from 0 to the interposer size in the case files, in 63 equal steps; `grid_x` runs along the first of the two 64-cell axes |
| 3 `local_thermal_k` | W/(m K) | 100 on every chiplet, one filler value per sample elsewhere (0.20 to 5.00). The unit itself rests on the paper (also page 4) |
| 4 `ambient_K` | K | one value per sample, 298.15 to 328.14; no cell of S4 train is colder |
| 5 `h_w_m2k` | W/(m² K) | one value per sample, 500 to 19,992 |
| 6 `r_convec_k_per_w` | K/W | one value per sample; equals 1 / (h * A) within 0.06 %, with A the heatsink area in m², side 2 * (width + height) as in the ATPlace2.5D package |
| output | K (dataset guide; paper, page 3) | see `ambient_K` |

**Does the mean temperature rise follow total power times convection resistance? Only in part.** On S4 train the mean rise is 43.1 K, power times resistance gives 13.7 K. The rise is larger in all 10,800 samples, on average by 29.4 K. A wrong unit is not the reason: where `R` is large, one more K/W adds 1.04 to 1.24 K per W, and a wrong power of ten would show here as the same factor. This takes for granted that all heat leaves through `R`; the source for that is in [rules.md](rules.md). Where `R` is small it adds 1.92 to 6.05. (Slopes over the largest and the smallest fifth of `R`, per case.)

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
- Rule 1 is 29.4 K too cold on average on S4 train.
- The rest is not one constant, as rule 3 assumed at that time (its new form: [rule-3.md](rule-3.md)): it grows with `R` in every case and differs between packages (0.017 to 0.055 K/W in the smallest fifth, 0.040 to 0.072 in the largest). Why is not settled here.
- No file states the total power. Adding up all cells of S4 train gives 47 to 659 times the total power. Counting connected areas in one map is right in only 1,587 of the 10,800 samples and too low in all others: touching chiplets of equal power look like one. For the known packages the case files give it. For Cases 11 to 15 there are none, so rule 1 needs a written way to get it. It stands in [rules.md](rules.md) now.
- One way that works on all ten known packages: take the largest count of each power value over many samples of the same package. It took between 2 and 248 samples to reach the right total, and the files do not state when it is reached.

**What does not match the guide or the paper**
- `manifest.json` holds `case` and `index`. The guide promises the source file of every sample; it is not there.
- The coordinates have steps of size / 63. The paper gives the cell size as size / 64 (0.36 to 0.95 mm, page 3).
- S2 and S3 name neither ambient temperature nor cooling. The lowest temperature in them is 302.0 K, so the default of ATPlace2.5D, 45 °C, was not used.
- The chiplets of S2 cover about 2 % more cells than the same chiplets in S3 and S4.

**A slip, for the record.** The first version of the command, and a trial script before it, read the shape of the S5 files through a block of 4,096 bytes. So the first 514 values of each file came along into memory, among them temperatures. They were not printed, looked at or used. Now only the 2,048 bytes of the header are fetched.
