# The data

All of this is the benchmark's data, not ours: OpenTherm S2 to S5, made with the open-source simulator HotSpot, licence CC BY 4.0. It never goes into this repository.

**How to name it:** OpenTherm: A Unified and Progressive Benchmark for 2.5D/3D-IC Thermal Prediction, The OpenTherm Authors, https://doi.org/10.5281/zenodo.21992816, data under CC BY 4.0. We changed nothing in it.

## Where it is
- Original: the links in the benchmark's [dataset guide](https://github.com/Day333/OpenTherm/blob/main/docs/DATASETS.md) (about 4.8 GB unpacked).
- Our copy: the private Hugging Face data set that the project instructions name, in the folder `datasets/`. Fetch single files: `hf download NAME "datasets/level5_steady/input.mat" --repo-type dataset --revision SHA`.

## What the guide says (to be confirmed in task 2)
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
Not done yet.
