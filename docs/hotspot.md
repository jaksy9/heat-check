# Which settings of HotSpot give the benchmark's temperatures back?

Task 8, step 1 of the [plan for stage 2](stage-2.md#how-it-would-go). This page was started on 1 January 2027 **before the simulator was run for the first time**: the limits below were committed first, the results come after them.

## How close is close enough
Written down before the first run.

**Samples.** Only S4 `train`, so only known packages.
- *Search:* samples 0 to 19, two of each package. Variants are compared here, as often as needed.
- *Confirm:* samples 5000 to 5099, ten of each package. They are opened once, for the variant that was chosen. Nothing is changed after that. If it fails there, that is the result.

**Limits.** A tenth of the error of the best network on known packages (Therm-FM-L on S4 `test`, the benchmark's paper, table XVII, page 12). Then what the simulator gets wrong does not matter beside what a network gets wrong. All five must hold, as the mean over the 100 confirm samples, with the benchmark's own metric file:

| | RMSE | MAE | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|
| Best network (K) | 0.8113 | 0.5852 | 4.0345 | 0.3696 | 0.4314 |
| Limit (K) | 0.081 | 0.058 | 0.403 | 0.036 | 0.043 |

And no single package may have a mean MAE above 0.117 K, twice the limit.

**Where the chiplets lie.** The files do not say it. The power map shows it to about one cell (0.4 to 1 mm), and that alone could cost more than the limit. So there are two scores:
- *Moved:* every chiplet may move inside the gap that the power map leaves open, so that the sample's temperatures fit best. This score is held against the limits, because it asks about the settings.
- *From the map:* every chiplet lies in the middle of that gap, no temperature is used. This score has no limit. It says how good the simulator can be in step 2, where only the power map is known.

**Against fooling ourselves**
- No number is fitted for one sample alone, except the positions in *moved*.
- Moving must not hide a wrong setting: the variants that lose are scored with moved chiplets too, on the search samples.
- A setting comes from a source in the [plan](stage-2.md#settings-we-have). If none fits and a value has to be found by fitting, this page says so, and the value is one for all samples.
- Every variant that was run is listed here, also the ones that lose.

**What follows**
- *Close enough:* the settings are found. Steps 2 and 3 of the plan are possible and wait for jaksy9.
- *Not close enough:* stop. jaksy9 decides whether to ask the benchmark's authors.

## The open settings
From the [plan](stage-2.md#settings-we-lack), points 1 to 3 and 5:
1. **Conductivity of C4, interposer and microbumps:** as in the paper (1.6, 100, 1.6 W/(m K)), or the copper mixtures of ATPlace2.5D (70.8, 112, and 124.6 under chiplets with 1.6 between them), with or without its frame of 0.05 mm. Between the microbumps also the filler of the sample.
2. **The layer that the labels show:** each of the six.
3. **Heatsink, spreader and second path:** as in ATPlace2.5D, or changed.
4. **The solver:** HotSpot's own repetition until nothing changes by more than 0.000001 K, or a direct solution.

## Seen in the data before the first run
- Every label of S4 `train` is a number with two decimals (the rest is the rounding of single precision). HotSpot 6.0 writes its grid file in this format (`temperature_grid.c:1075-1076` at commit `a7a3286e368867c26381e0a23e36b3e273bdeda9`). So the labels look like that file, not like something computed from it.
- A cell of the power map belongs to a chiplet if the point `(i * W / 63, j * H / 63)` lies on it. In Case 2 the chiplet of 31.4 x 14.5 mm covers 35.8 x 17.5 cells on average, or 16.6 x 38.1 when turned. This rule gives 36.0 x 17.6 and 16.6 x 38.0. HotSpot itself uses 64 cells of size `W / 64`, so map and simulator are up to half a cell apart.
