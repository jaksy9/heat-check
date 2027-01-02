# Which settings of HotSpot give the benchmark's temperatures back?

Task 8, step 1 of the [plan for stage 2](stage-2.md#how-it-would-go). This page was started on 1 January 2027 **before the simulator was run for the first time**: the limits below were committed first, the results come after them. What came out: [Result](#result).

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

## Result
**The settings are found.** HotSpot 6.0 with the values of the old ATPlace2.5D gives the benchmark's temperatures back and keeps all five limits on samples that were not used to find it: mean error 0.008 K, the limit is 0.058 K. Steps 2 and 3 of the plan are possible and wait for jaksy9.

Everything above this heading was written before the first run. Made with commit `c41432a8e1ece8d0a0c3de8f21ef425196a94fd3` of this repository (the 100 confirm samples) and `50a3ceff6ab0b79fc90654bb6ea9d5a0f95618ab` (the 20 search samples), HotSpot at `a7a3286e368867c26381e0a23e36b3e273bdeda9`, version `104ea6090fc757f047f441cc0ca7bd20e7870075` of the data set, metric file of the benchmark at `ed7d3121c981c83316333741b32654c16d277dae`. Every number, also each package in every metric and R2, which has no limit here: [hotspot.json](../results/hotspot.json). Command: `python tools/find_settings.py`, its four steps.

### The settings
HotSpot 6.0 in the mode `detailed_3D` with the values of the old ATPlace2.5D (`Thermal.py:39-157` and `thermal/hotspot.config:19-48` at commit `8185e159e049ee3a9203f34febe8b9b9174d98f5`):

| | Value | Is that what the benchmark's paper says? |
|---|---|---|
| Layer that the labels show | the lowest one, the substrate | no, page 3 says the chiplet layer |
| C4, interposer | 70.8 and 112 W/(m K) | no, table IX lists 1.6 and 100 |
| Microbumps | 124.6 under the chiplets, 1.6 between them | no, table IX lists 1.6 |
| Frame of 0.05 mm around microbumps and chiplets | 124.6, but missing in some samples (below) | not mentioned |
| Substrate, chiplets, interface material | 0.30, 100 and 4.0 | yes |
| Heatsink | side 2 (W + H), 6.9 mm thick, 400 W/(m K) | thickness and conductivity not mentioned. Its area follows from the package, page 4, and the resistances of S4 fit this side ([data.md](data.md)) |
| Spreader | side W + H, 1 mm thick, 400 W/(m K) | not mentioned |
| Second path for heat, through the board | off | not mentioned |

No value was fitted. One thing comes from no source: **the frame is missing where a chiplet reaches into it**, that is, where one lies nearer than 0.05 mm to the edge. The old ATPlace2.5D code always writes the frame (`Thermal.py:88-106`). We saw it in the temperatures of the search samples: with the frame in every sample the mean error is 0.031 instead of 0.006 K. Where the power map leaves it open whether a chiplet reaches into the frame, *moved* tries both and keeps the better one. That is a yes or no chosen for one sample by its temperatures, so it departs from the rule above that only positions are. *From the map* cannot do that: it leaves the frame out only if the map shows a chiplet on the edge. The frame is missing in 4 of the 20 search samples and in 48 of the 100 confirm samples. In 11 of those 48 the map shows a chiplet on the edge. In the other 37 *moved* chose it, of 75 samples where both were possible. In each of the 37 a chiplet then lies nearer than 0.05 mm to the edge, mostly at 0.025 mm, although nothing in the fit forces that. So the rule holds on samples that it was not made from. Why the frame is missing there, no source says. Its strip then holds filler. Leaving it open fitted worse in an early trial that was not kept.

**The temperatures also chose how some maps are read.** Where chiplets touch, or stand alone but could be turned by 90 degrees, one power map fits several layouts. *Moved* begins with the likeliest one and takes another if the temperatures fit better. That happened in 12 of the 100 confirm samples (5019, 5029, 5038, 5049, 5058, 5059, 5069, 5078, 5079, 5087, 5088, 5099) and in 3 of the 20 search samples (8, 9, 19). The other reading turns chiplets by 90 degrees or arranges touching ones in another way. This too is more than the positions that the rule above allows. The limits do not hang on it: in the [first review](https://github.com/jaksy9/heat-check/pull/15#issuecomment-8295420966) the 12 samples were fitted again at the same commit with that choice switched off. All limits still hold, the one for MaxAE only just (0.393 K, limit 0.403 K; MAE 0.015 K). *From the map* always takes the likeliest layout and no temperature.

### Held against the limits
100 confirm samples, chiplets moved, the real program.

| Mean over the samples, in K | RMSE | MAE | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|
| **HotSpot with the settings above** | **0.018** | **0.008** | **0.260** | **0.005** | **0.006** |
| Limit | 0.081 | 0.058 | 0.403 | 0.036 | 0.043 |
| The same with our own copy of the equations | 0.018 | 0.009 | 0.260 | 0.005 | 0.007 |

**One thing was changed after they were opened, and it is not a setting.** The first run never ended: in sample 5019 the power map was first read with two pairs of chiplets that cannot lie like that, and our search for a better reading went round in circles. We repaired that function (`choose` in `heat_check/layout.py`) and ran all 100 again. It uses no temperature, and it reads the other 99 samples and the 20 search samples as before. The fitted temperatures of those 99 are the same in both runs to the last digit. The real program had run on five of the 100 before the repair, with the same maps as after it.

Mean MAE of each package: Case 1 0.013, Case 2 0.001, Case 3 0.005, Case 4 0.009, Case 5 0.002, Case 6 0.005, Case 7 0.004, Case 8 0.003, Case 9 0.018, Case 10 0.020. Limit 0.117 K.

74 % of all cells have the same two decimals as the label. The program writes two decimals too, so nothing better can be expected from them than equal numbers. 26 % do not, and two thirds of those differ by one in the last decimal. The large errors lie along the edges of chiplets (below).

### Every variant that was run
Twenty search samples, chiplets moved for each variant on its own (from the places of the chosen settings and from the middle of the gaps, the better one counts). The rows that begin with *paper's conductivities* take the three values of the paper and have no frame unless they say so. Every other row changes one thing in the chosen settings. A star marks the two that keep the limits too: the limits alone do not rule them out, but they are two and five times worse in the mean error, and no row is better than the chosen one in any column. The chosen settings have a small advantage: the best reading of the map was searched with them, and the others start from it. Made with our own copy of HotSpot's equations, which are solved directly (`heat_check/hotspot.py`). They and the program differ by at most 0.005 K in any cell of any layer. So the program's own repetition and a direct solution give the same, which settles point 4.

| Mean over the samples, in K | RMSE | MAE | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|
| **chosen** | **0.013** | **0.006** | **0.249** | **0.003** | **0.003** |
| frame in every sample | 0.068 | 0.031 | 0.701 | 0.010 | 0.009 |
| no frame | 0.462 | 0.234 | 2.937 | 0.049 | 0.058 |
| filler between the microbumps * | 0.024 | 0.014 | 0.278 | 0.009 | 0.009 |
| paper's conductivities | 0.383 | 0.209 | 2.598 | 0.083 | 0.085 |
| paper's conductivities, chiplet layer | 0.448 | 0.286 | 2.621 | 0.140 | 0.141 |
| paper's conductivities, with frame | 0.164 | 0.115 | 0.727 | 0.057 | 0.057 |
| paper's conductivities, mixture in the microbumps only | 0.391 | 0.224 | 2.649 | 0.121 | 0.123 |
| paper's C4 | 0.138 | 0.104 | 0.621 | 0.071 | 0.070 |
| paper's interposer * | 0.039 | 0.028 | 0.313 | 0.019 | 0.019 |
| label shows the layer C4 | 0.069 | 0.044 | 0.504 | 0.020 | 0.022 |
| label shows the layer interposer | 0.078 | 0.050 | 0.542 | 0.021 | 0.024 |
| label shows the layer microbumps | 0.110 | 0.069 | 0.717 | 0.030 | 0.035 |
| label shows the layer chiplets | 0.146 | 0.098 | 0.831 | 0.034 | 0.038 |
| label shows the layer interface | 1.821 | 1.367 | 6.595 | 1.599 | 1.601 |
| heatsink 1.5 times the sides | 7.176 | 7.084 | 9.749 | 8.462 | 8.480 |
| spreader 0.75 times the sides | 1.113 | 0.995 | 2.939 | 0.598 | 0.582 |
| heatsink 10 % thicker | 1.512 | 1.394 | 3.448 | 2.301 | 2.286 |
| heatsink conducts 10 % less | 1.942 | 1.840 | 3.957 | 2.719 | 2.594 |
| spreader 10 % thicker | 0.104 | 0.088 | 0.554 | 0.090 | 0.092 |
| spreader conducts 10 % less | 0.310 | 0.258 | 1.037 | 0.488 | 0.455 |

The second path was tried with the real program: in 12 of the 20 samples it writes no numbers or does not end within 180 s, in the other 8 the MAE is 0.8 to 3.1 K. Here the chiplets lie where the chosen settings put them and were not moved again, unlike in the table, because each try takes the real program.

Before this final run the chosen settings and the main variants were tried with earlier versions of the code, on search samples and once on sample 24, and the same settings won. Most of those trials were not kept. What was changed in between is how the chiplets are moved, the rule for the frame and the limit of 180 s for the second path. At first the frame was left out only where the map shows a chiplet on the edge. Samples 13 and 16 then stayed at 0.10 and 0.13 K, and that is how we found the rule above.

### How good is the simulator if only the power map is known?
That is the question for step 2. Each chiplet lies in the middle of its gap, no temperature is used, same 100 samples:

| Mean over the samples, in K | RMSE | MAE | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|
| HotSpot, places from the map | 0.500 | 0.310 | 2.825 | 0.136 | 0.173 |
| Best network (S4 `test`, not the same samples) | 0.811 | 0.585 | 4.035 | 0.370 | 0.431 |

So not knowing the places costs about 0.30 K, much more than everything else together. Part of it is the frame: in the 37 samples where the map does not show that it is missing, the MAE is 0.42 K, in the other 63 it is 0.25 K. Two cautions. Here the true sizes of the chiplets are known from ATPlace2.5D. For Cases 11 to 15 they are not, and have to be read from the map too. And this is the full grid of 64 x 64, not the coarse one of step 2.

### What does not fit
- **Cells along the edges of some chiplets**, up to 1.9 K off. In 27 of the 100 confirm samples there are cells that miss by 0.3 K or more, 1,158 in all. 83 % of them lie at most one cell from a cell that holds the edge of a chiplet (of all cells 40 % do), mostly several in a row. All 63 cells that miss by 1 K or more lie there, in 7 samples. One cause that we know: HotSpot wants the space between the chiplets cut into rectangles. Where one unit covers at least 95 % of a cell, the whole cell gets its conductivity (`temperature_grid.h:57`), so the way of cutting decides some cells. We cut as ATPlace2.5D does (`utils/fill_space.py` in the same old version). Other ways were tried with earlier versions of the code, most of them on two to four search samples only. Those trials were not kept, so no numbers of them stand here. The first review tried 7 other ways on all 20 search samples and 4 more on 16 of them: the best was 0.0002 K better in the mean error. So the way with a source stayed.
- **Four of the 100 confirm samples** are above 0.058 K on their own: 5008, 5030, 5089 and 5093, up to 0.092 K. The median is 0.002 K. We guess that a few chiplets were not found in their right places there. We did not look further, because nothing may be changed after the confirm run.
- **Fitting the places is part of this score.** It uses the temperatures: two numbers for each chiplet, and in some samples the frame and the reading of the map, as said above. That it does not hide wrong settings is what the table of variants shows.

### Time
One sample on one core of the cloud machine: the real program 15 s (four runs at a time), our direct solution about 0.6 s. Three of the networks need 1.4 to 2.4 ms on a graphics card ([plan](stage-2.md#settings-we-lack), point 6). A fair comparison is step 3.
