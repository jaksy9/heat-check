# Rule 3

Made by `python -m heat_check.score --rule 3 --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision 104ea6090fc757f047f441cc0ca7bd20e7870075` at commit `423cb36af7d142f494440facaf9661b2e853dfec`, with the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae`. The rule: [docs/rules.md](../docs/rules.md). All values in kelvin but R2 (higher is better).

The networks' scores are the published ones: tables XVII, XVIII and VI of the benchmark's paper (arXiv 2608.23977v5, pages 12, 13 and 6).

Read the scores with two things in mind. The rule gets the total power of a package, and rules 2 and 3 the area of its chiplets, from many of its power maps (1,080 for a known package, all 1,000 for an unseen one), a network sees only the map of the sample. And the truth is a simplified simulator, so a physics rule has home advantage.

## Known packages (S4 test, Cases 1 to 10), 3,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 3** | 4.178 | 3.446 | 0.975 | 10.892 | 4.193 | 4.904 |
| FNO | 1.291 | 0.994 | 0.998 | 5.436 | 0.636 | 0.693 |
| U-Net | 1.271 | 0.976 | 0.998 | 7.017 | 0.818 | 0.838 |
| U-FNO | 0.939 | 0.724 | 0.999 | 5.011 | 0.518 | 0.573 |
| SAU-FNO | 0.953 | 0.739 | 0.999 | 4.137 | 0.650 | 0.683 |
| DeepOHeat | 4.739 | 3.903 | 0.970 | 11.755 | 4.795 | 5.924 |
| Therm-FM-T | 1.050 | 0.794 | 0.999 | 4.843 | 0.599 | 0.643 |
| Therm-FM-B | 0.846 | 0.618 | 0.999 | 4.260 | 0.409 | 0.461 |
| Therm-FM-L | 0.811 | 0.585 | 0.999 | 4.035 | 0.370 | 0.431 |

Rule 3 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case1 | 780.0 | 3.599 | 2.970 | 0.977 | 9.082 | 3.239 | 3.032 |
| Case2 | 370.0 | 2.298 | 1.966 | 0.967 | 5.233 | 1.698 | 1.753 |
| Case3 | 680.0 | 4.314 | 3.569 | 0.964 | 11.454 | 3.483 | 3.708 |
| Case4 | 1535.0 | 6.322 | 5.209 | 0.953 | 15.507 | 7.841 | 8.970 |
| Case5 | 1020.0 | 5.912 | 4.922 | 0.969 | 14.880 | 5.480 | 4.505 |
| Case6 | 852.0 | 3.866 | 3.158 | 0.963 | 11.312 | 3.799 | 5.166 |
| Case7 | 260.0 | 2.770 | 2.299 | 0.969 | 7.003 | 2.145 | 2.604 |
| Case8 | 240.0 | 2.424 | 1.975 | 0.980 | 6.437 | 1.445 | 1.840 |
| Case9 | 1548.0 | 6.250 | 5.121 | 0.956 | 16.425 | 8.672 | 11.367 |
| Case10 | 1006.0 | 4.020 | 3.276 | 0.975 | 11.588 | 4.129 | 6.096 |

Time: 0.105 ms per sample, one by one; 0.9 s once per package to get its total power and power densities from its maps. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## Unseen packages (S5, Cases 11 to 15), 5,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 3** | 2.761 | 2.236 | 0.991 | 7.899 | 4.002 | 3.868 |
| FNO | 42.175 | 39.358 | -1.643 | 65.918 | 59.922 | 39.713 |
| U-Net | 18.854 | 17.374 | 0.378 | 32.432 | 24.019 | 18.064 |
| U-FNO | 28.154 | 27.060 | -0.240 | 39.489 | 31.627 | 26.647 |
| SAU-FNO | 26.121 | 25.055 | -0.124 | 36.358 | 31.793 | 26.902 |
| DeepOHeat | 23.974 | 23.141 | 0.076 | 33.433 | 25.622 | 24.078 |
| Therm-FM-T | 8.673 | 8.003 | 0.910 | 15.535 | 10.452 | 9.045 |
| Therm-FM-B | 13.055 | 12.339 | 0.692 | 21.286 | 16.742 | 15.746 |
| Therm-FM-L | 15.336 | 14.633 | 0.683 | 24.088 | 17.117 | 13.768 |

Rule 3 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case11 | 596.4 | 2.861 | 2.342 | 0.943 | 6.962 | 4.546 | 5.452 |
| Case12 | 1227.6 | 5.121 | 4.325 | 0.980 | 12.482 | 4.157 | 4.016 |
| Case13 | 148.3 | 1.398 | 0.956 | 0.977 | 7.370 | 5.996 | 5.388 |
| Case14 | 308.0 | 2.747 | 2.044 | 0.973 | 9.120 | 3.855 | 3.246 |
| Case15 | 339.9 | 1.678 | 1.512 | 0.984 | 3.559 | 1.456 | 1.237 |

Time: 0.121 ms per sample, one by one; 0.9 s once per package to get its total power and power densities from its maps. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## RMSE for each unseen package

| Method | Case11 | Case12 | Case13 | Case14 | Case15 |
|---|---:|---:|---:|---:|---:|
| **Rule 3** | 2.86 | 5.12 | 1.40 | 2.75 | 1.68 |
| FNO | 94.58 | 20.02 | 50.96 | 20.19 | 25.12 |
| U-Net | 16.17 | 3.25 | 40.36 | 17.44 | 17.05 |
| U-FNO | 59.79 | 6.21 | 15.68 | 19.17 | 39.91 |
| SAU-FNO | 55.46 | 4.71 | 37.18 | 9.88 | 23.38 |
| DeepOHeat | 4.79 | 20.76 | 10.01 | 44.63 | 39.69 |
| Therm-FM-T | 8.42 | 9.94 | 11.17 | 7.50 | 6.33 |
| Therm-FM-B | 4.48 | 15.33 | 9.03 | 18.07 | 18.36 |
| Therm-FM-L | 6.15 | 13.05 | 12.76 | 18.80 | 25.92 |
