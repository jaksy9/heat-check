# Rule 1

Made by `python -m heat_check.score --rule 1 --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision f8a1db750acc37811bb377bc9fcef209f1b26b5b` at commit `93e6068a53af342f1336a9f534e6f175f3417f64`, with the data set at `f8a1db750acc37811bb377bc9fcef209f1b26b5b` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae`. The rule: [docs/rules.md](../docs/rules.md). All values in kelvin but R2 (higher is better).

The networks' scores are the published ones: tables XVII, XVIII and VI of the benchmark's paper (arXiv 2608.23977v5, pages 12, 13 and 6).

Read the scores with two things in mind. The rule gets the total power of a package from many of its power maps (1,080 for a known package, all 1,000 for an unseen one), a network sees only the map of the sample. And the truth is a simplified simulator, so a physics rule has home advantage.

## Known packages (S4 test, Cases 1 to 10), 3,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 1** | 30.626 | 29.095 | -0.341 | 47.538 | 47.538 | 47.108 |
| FNO | 1.291 | 0.994 | 0.998 | 5.436 | 0.636 | 0.693 |
| U-Net | 1.271 | 0.976 | 0.998 | 7.017 | 0.818 | 0.838 |
| U-FNO | 0.939 | 0.724 | 0.999 | 5.011 | 0.518 | 0.573 |
| SAU-FNO | 0.953 | 0.739 | 0.999 | 4.137 | 0.650 | 0.683 |
| DeepOHeat | 4.739 | 3.903 | 0.970 | 11.755 | 4.795 | 5.924 |
| Therm-FM-T | 1.050 | 0.794 | 0.999 | 4.843 | 0.599 | 0.643 |
| Therm-FM-B | 0.846 | 0.618 | 0.999 | 4.260 | 0.409 | 0.461 |
| Therm-FM-L | 0.811 | 0.585 | 0.999 | 4.035 | 0.370 | 0.431 |

Rule 1 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case1 | 780.0 | 30.889 | 29.060 | -0.710 | 46.187 | 46.187 | 45.986 |
| Case2 | 370.0 | 13.582 | 12.103 | -0.112 | 25.992 | 25.992 | 25.806 |
| Case3 | 680.0 | 28.722 | 26.263 | -0.624 | 51.974 | 51.974 | 51.447 |
| Case4 | 1535.0 | 46.820 | 44.498 | -1.368 | 69.085 | 69.085 | 68.750 |
| Case5 | 1020.0 | 42.703 | 40.615 | -0.624 | 64.909 | 64.909 | 64.463 |
| Case6 | 852.0 | 29.503 | 28.056 | -1.149 | 47.896 | 47.896 | 47.351 |
| Case7 | 260.0 | 15.605 | 14.941 | 0.003 | 25.308 | 25.308 | 24.956 |
| Case8 | 240.0 | 15.744 | 15.284 | 0.144 | 23.579 | 23.579 | 23.206 |
| Case9 | 1548.0 | 45.836 | 44.377 | -1.195 | 67.310 | 67.310 | 66.576 |
| Case10 | 1006.0 | 36.855 | 35.752 | -1.072 | 53.138 | 53.138 | 52.543 |

Time: 0.020 ms per sample, one by one; 0.8 s once per package to count its total power. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## Unseen packages (S5, Cases 11 to 15), 5,000 samples

| Method | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| **Rule 1** | 21.039 | 19.777 | 0.323 | 33.845 | 33.845 | 33.266 |
| FNO | 42.175 | 39.358 | -1.643 | 65.918 | 59.922 | 39.713 |
| U-Net | 18.854 | 17.374 | 0.378 | 32.432 | 24.019 | 18.064 |
| U-FNO | 28.154 | 27.060 | -0.240 | 39.489 | 31.627 | 26.647 |
| SAU-FNO | 26.121 | 25.055 | -0.124 | 36.358 | 31.793 | 26.902 |
| DeepOHeat | 23.974 | 23.141 | 0.076 | 33.433 | 25.622 | 24.078 |
| Therm-FM-T | 8.673 | 8.003 | 0.910 | 15.535 | 10.452 | 9.045 |
| Therm-FM-B | 13.055 | 12.339 | 0.692 | 21.286 | 16.742 | 15.746 |
| Therm-FM-L | 15.336 | 14.633 | 0.683 | 24.088 | 17.117 | 13.768 |

Rule 1 for each package:

| Package | Total power (W) | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case11 | 596.4 | 15.568 | 14.911 | -0.547 | 23.281 | 23.281 | 22.927 |
| Case12 | 1227.6 | 51.933 | 50.631 | -0.999 | 69.845 | 69.845 | 69.437 |
| Case13 | 148.3 | 5.443 | 4.949 | 0.646 | 14.198 | 14.198 | 12.498 |
| Case14 | 308.0 | 17.421 | 13.865 | -0.083 | 42.492 | 42.492 | 42.161 |
| Case15 | 339.9 | 14.833 | 14.527 | -0.172 | 19.409 | 19.409 | 19.305 |

Time: 0.017 ms per sample, one by one; 0.9 s once per package to count its total power and to check its inputs. On Intel(R) Xeon(R) Processor @ 2.30GHz.

## RMSE for each unseen package

| Method | Case11 | Case12 | Case13 | Case14 | Case15 |
|---|---:|---:|---:|---:|---:|
| **Rule 1** | 15.57 | 51.93 | 5.44 | 17.42 | 14.83 |
| FNO | 94.58 | 20.02 | 50.96 | 20.19 | 25.12 |
| U-Net | 16.17 | 3.25 | 40.36 | 17.44 | 17.05 |
| U-FNO | 59.79 | 6.21 | 15.68 | 19.17 | 39.91 |
| SAU-FNO | 55.46 | 4.71 | 37.18 | 9.88 | 23.38 |
| DeepOHeat | 4.79 | 20.76 | 10.01 | 44.63 | 39.69 |
| Therm-FM-T | 8.42 | 9.94 | 11.17 | 7.50 | 6.33 |
| Therm-FM-B | 4.48 | 15.33 | 9.03 | 18.07 | 18.36 |
| Therm-FM-L | 6.15 | 13.05 | 12.76 | 18.80 | 25.92 |
