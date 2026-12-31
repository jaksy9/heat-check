# Rule 2

Made by `python -m heat_check.score --rule 2 --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision 104ea6090fc757f047f441cc0ca7bd20e7870075` at commit `28a5f0dccd837dd97fddff13fb4fe8b5f3c52198`, with the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae`. The rule: [docs/rules.md](../docs/rules.md). All values in kelvin but R2 (higher is better).

The networks' scores are the published ones: tables XVII, XVIII and VI of the benchmark's paper (arXiv 2608.23977v5, pages 12, 13 and 6).

Read the scores with two things in mind. The rule gets the total power of a package, and rules 2 and 3 the area of its chiplets, from many of its power maps (1,080 for a known package, all 1,000 for an unseen one), a network sees only the map of the sample. And the truth is a simplified simulator, so a physics rule has home advantage.

## Known packages (S4 test, Cases 1 to 10), 3,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 2** | 8.503 | 7.482 | 0.883 | 16.098 | 9.967 | 10.316 |
| FNO | 1.291 | 0.994 | 0.998 | 5.436 | 0.636 | 0.693 |
| U-Net | 1.271 | 0.976 | 0.998 | 7.017 | 0.818 | 0.838 |
| U-FNO | 0.939 | 0.724 | 0.999 | 5.011 | 0.518 | 0.573 |
| SAU-FNO | 0.953 | 0.739 | 0.999 | 4.137 | 0.650 | 0.683 |
| DeepOHeat | 4.739 | 3.903 | 0.970 | 11.755 | 4.795 | 5.924 |
| Therm-FM-T | 1.050 | 0.794 | 0.999 | 4.843 | 0.599 | 0.643 |
| Therm-FM-B | 0.846 | 0.618 | 0.999 | 4.260 | 0.409 | 0.461 |
| Therm-FM-L | 0.811 | 0.585 | 0.999 | 4.035 | 0.370 | 0.431 |

Rule 2 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case1 | 780.0 | 6.969 | 6.120 | 0.900 | 13.112 | 6.999 | 6.866 |
| Case2 | 370.0 | 3.575 | 3.043 | 0.917 | 7.580 | 5.316 | 5.331 |
| Case3 | 680.0 | 9.600 | 7.757 | 0.820 | 20.086 | 13.318 | 15.007 |
| Case4 | 1535.0 | 13.477 | 12.597 | 0.783 | 22.746 | 16.042 | 15.882 |
| Case5 | 1020.0 | 12.098 | 10.413 | 0.864 | 21.562 | 9.081 | 10.231 |
| Case6 | 852.0 | 7.836 | 6.782 | 0.839 | 16.293 | 8.539 | 8.979 |
| Case7 | 260.0 | 3.896 | 3.218 | 0.938 | 8.635 | 6.980 | 7.550 |
| Case8 | 240.0 | 3.281 | 2.663 | 0.962 | 7.478 | 6.213 | 6.454 |
| Case9 | 1548.0 | 14.721 | 13.687 | 0.749 | 25.114 | 17.110 | 16.855 |
| Case10 | 1006.0 | 9.581 | 8.536 | 0.852 | 18.378 | 10.071 | 10.007 |

Time: 0.107 ms per sample, one by one; 0.9 s once per package to get its total power and power densities from its maps. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## Unseen packages (S5, Cases 11 to 15), 5,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 2** | 5.468 | 4.826 | 0.957 | 11.798 | 8.752 | 8.506 |
| FNO | 42.175 | 39.358 | -1.643 | 65.918 | 59.922 | 39.713 |
| U-Net | 18.854 | 17.374 | 0.378 | 32.432 | 24.019 | 18.064 |
| U-FNO | 28.154 | 27.060 | -0.240 | 39.489 | 31.627 | 26.647 |
| SAU-FNO | 26.121 | 25.055 | -0.124 | 36.358 | 31.793 | 26.902 |
| DeepOHeat | 23.974 | 23.141 | 0.076 | 33.433 | 25.622 | 24.078 |
| Therm-FM-T | 8.673 | 8.003 | 0.910 | 15.535 | 10.452 | 9.045 |
| Therm-FM-B | 13.055 | 12.339 | 0.692 | 21.286 | 16.742 | 15.746 |
| Therm-FM-L | 15.336 | 14.633 | 0.683 | 24.088 | 17.117 | 13.768 |

Rule 2 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case11 | 596.4 | 5.560 | 5.302 | 0.759 | 8.729 | 6.698 | 6.596 |
| Case12 | 1227.6 | 9.706 | 8.700 | 0.916 | 18.485 | 9.309 | 9.019 |
| Case13 | 148.3 | 1.977 | 1.584 | 0.952 | 8.193 | 6.784 | 6.257 |
| Case14 | 308.0 | 7.489 | 6.174 | 0.802 | 18.494 | 18.459 | 18.245 |
| Case15 | 339.9 | 2.605 | 2.370 | 0.952 | 5.090 | 2.512 | 2.413 |

Time: 0.121 ms per sample, one by one; 0.9 s once per package to get its total power and power densities from its maps. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## RMSE for each unseen package

| Method | Case11 | Case12 | Case13 | Case14 | Case15 |
|---|---:|---:|---:|---:|---:|
| **Rule 2** | 5.56 | 9.71 | 1.98 | 7.49 | 2.60 |
| FNO | 94.58 | 20.02 | 50.96 | 20.19 | 25.12 |
| U-Net | 16.17 | 3.25 | 40.36 | 17.44 | 17.05 |
| U-FNO | 59.79 | 6.21 | 15.68 | 19.17 | 39.91 |
| SAU-FNO | 55.46 | 4.71 | 37.18 | 9.88 | 23.38 |
| DeepOHeat | 4.79 | 20.76 | 10.01 | 44.63 | 39.69 |
| Therm-FM-T | 8.42 | 9.94 | 11.17 | 7.50 | 6.33 |
| Therm-FM-B | 4.48 | 15.33 | 9.03 | 18.07 | 18.36 |
| Therm-FM-L | 6.15 | 13.05 | 12.76 | 18.80 | 25.92 |
