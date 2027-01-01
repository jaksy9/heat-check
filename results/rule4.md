# Rule 4

Made by `python -m heat_check.score --rule 4 --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision 104ea6090fc757f047f441cc0ca7bd20e7870075` at commit `f9de49a8a6b2857eb22b4bad8d3efdd0615fe912`, with the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae`. The rule: [docs/rules.md](../docs/rules.md). All values in kelvin but R2 (higher is better).

The networks' scores are the published ones: tables XVII, XVIII and VI of the benchmark's paper (arXiv 2608.23977v5, pages 12, 13 and 6).

The rule sees only the power map of the sample, like a network. Its fitted numbers are those of rule 2 or 3, fitted with the total power from many maps of the known packages. It gets nothing from the other maps of the package. They are used for the checks before the temperatures are opened, and for the total power in the tables, to compare with. The truth is a simplified simulator, so a physics rule has home advantage.

## Known packages (S4 test, Cases 1 to 10), 3,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 4** | 10.073 | 8.961 | 0.787 | 18.241 | 12.556 | 12.978 |
| FNO | 1.291 | 0.994 | 0.998 | 5.436 | 0.636 | 0.693 |
| U-Net | 1.271 | 0.976 | 0.998 | 7.017 | 0.818 | 0.838 |
| U-FNO | 0.939 | 0.724 | 0.999 | 5.011 | 0.518 | 0.573 |
| SAU-FNO | 0.953 | 0.739 | 0.999 | 4.137 | 0.650 | 0.683 |
| DeepOHeat | 4.739 | 3.903 | 0.970 | 11.755 | 4.795 | 5.924 |
| Therm-FM-T | 1.050 | 0.794 | 0.999 | 4.843 | 0.599 | 0.643 |
| Therm-FM-B | 0.846 | 0.618 | 0.999 | 4.260 | 0.409 | 0.461 |
| Therm-FM-L | 0.811 | 0.585 | 0.999 | 4.035 | 0.370 | 0.431 |

Rule 4 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case1 | 780.0 | 13.562 | 12.402 | 0.518 | 21.372 | 17.893 | 18.180 |
| Case2 | 370.0 | 3.566 | 3.038 | 0.918 | 7.538 | 5.266 | 5.279 |
| Case3 | 680.0 | 9.605 | 7.766 | 0.820 | 20.109 | 13.430 | 15.131 |
| Case4 | 1535.0 | 17.504 | 16.480 | 0.521 | 27.575 | 21.443 | 21.420 |
| Case5 | 1020.0 | 15.919 | 14.039 | 0.646 | 27.083 | 16.003 | 17.228 |
| Case6 | 852.0 | 8.216 | 7.144 | 0.812 | 16.923 | 9.392 | 9.883 |
| Case7 | 260.0 | 4.116 | 3.388 | 0.928 | 9.168 | 7.666 | 8.229 |
| Case8 | 240.0 | 3.269 | 2.652 | 0.963 | 7.458 | 6.206 | 6.446 |
| Case9 | 1548.0 | 15.640 | 14.518 | 0.694 | 26.698 | 18.626 | 18.433 |
| Case10 | 1006.0 | 9.335 | 8.183 | 0.846 | 18.480 | 9.631 | 9.550 |

Time: 1.483 ms per sample, one by one; with reading its map. On Intel(R) Xeon(R) Processor @ 2.10GHz.

Total power as single maps show it. The rule works with this, not with the total power above:

| Package | Mean (W) | Maps that show too little | too much |
|---|---:|---:|---:|
| Case1 | 599.4 | 61.0% | 0.0% |
| Case2 | 369.2 | 1.7% | 0.0% |
| Case3 | 677.3 | 3.3% | 0.0% |
| Case4 | 1347.7 | 40.3% | 0.0% |
| Case5 | 935.2 | 33.0% | 1.7% |
| Case6 | 836.8 | 14.3% | 3.0% |
| Case7 | 253.8 | 26.7% | 3.7% |
| Case8 | 240.2 | 2.7% | 5.7% |
| Case9 | 1513.5 | 11.7% | 39.7% |
| Case10 | 1042.7 | 6.0% | 94.0% |

## Unseen packages (S5, Cases 11 to 15), 5,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 4** | 5.460 | 4.815 | 0.957 | 11.783 | 8.763 | 8.513 |
| FNO | 42.175 | 39.358 | -1.643 | 65.918 | 59.922 | 39.713 |
| U-Net | 18.854 | 17.374 | 0.378 | 32.432 | 24.019 | 18.064 |
| U-FNO | 28.154 | 27.060 | -0.240 | 39.489 | 31.627 | 26.647 |
| SAU-FNO | 26.121 | 25.055 | -0.124 | 36.358 | 31.793 | 26.902 |
| DeepOHeat | 23.974 | 23.141 | 0.076 | 33.433 | 25.622 | 24.078 |
| Therm-FM-T | 8.673 | 8.003 | 0.910 | 15.535 | 10.452 | 9.045 |
| Therm-FM-B | 13.055 | 12.339 | 0.692 | 21.286 | 16.742 | 15.746 |
| Therm-FM-L | 15.336 | 14.633 | 0.683 | 24.088 | 17.117 | 13.768 |

Rule 4 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case11 | 596.4 | 5.549 | 5.296 | 0.759 | 8.641 | 6.699 | 6.591 |
| Case12 | 1227.6 | 9.716 | 8.708 | 0.916 | 18.487 | 9.310 | 9.025 |
| Case13 | 148.3 | 1.958 | 1.567 | 0.953 | 8.146 | 6.781 | 6.240 |
| Case14 | 308.0 | 7.471 | 6.133 | 0.803 | 18.547 | 18.516 | 18.300 |
| Case15 | 339.9 | 2.605 | 2.370 | 0.952 | 5.096 | 2.508 | 2.408 |

Time: 1.455 ms per sample, one by one; with reading its map. On Intel(R) Xeon(R) Processor @ 2.10GHz.

Total power as single maps show it. The rule works with this, not with the total power above:

| Package | Mean (W) | Maps that show too little | too much |
|---|---:|---:|---:|
| Case11 | 596.4 | 0.0% | 0.0% |
| Case12 | 1227.6 | 0.0% | 0.0% |
| Case13 | 148.3 | 0.0% | 0.0% |
| Case14 | 307.2 | 5.9% | 0.4% |
| Case15 | 339.9 | 0.0% | 0.0% |

## RMSE for each unseen package

| Method | Case11 | Case12 | Case13 | Case14 | Case15 |
|---|---:|---:|---:|---:|---:|
| **Rule 4** | 5.55 | 9.72 | 1.96 | 7.47 | 2.61 |
| FNO | 94.58 | 20.02 | 50.96 | 20.19 | 25.12 |
| U-Net | 16.17 | 3.25 | 40.36 | 17.44 | 17.05 |
| U-FNO | 59.79 | 6.21 | 15.68 | 19.17 | 39.91 |
| SAU-FNO | 55.46 | 4.71 | 37.18 | 9.88 | 23.38 |
| DeepOHeat | 4.79 | 20.76 | 10.01 | 44.63 | 39.69 |
| Therm-FM-T | 8.42 | 9.94 | 11.17 | 7.50 | 6.33 |
| Therm-FM-B | 4.48 | 15.33 | 9.03 | 18.07 | 18.36 |
| Therm-FM-L | 6.15 | 13.05 | 12.76 | 18.80 | 25.92 |
