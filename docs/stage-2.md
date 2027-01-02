# Plan for stage 2: the simulator on a coarser grid

Task 6, written on 31 December 2026 as a plan only, before anything was built or run. jaksy9 approved it on 1 January 2027, and step 1 is done: [hotspot.md](hotspot.md) has the settings and how close they come. It answers points 1, 2, 3 and 5 under "Settings we lack" and every "no" in the table below. Steps 2 and 3 wait for a second OK. The text below is the plan as it was approved.

**In short.** HotSpot's licence allows our use. Most settings are public after all: ATPlace2.5D had them, with a HotSpot 6.0 program, until 7 November 2026, and its history still does. A reply for the benchmark says that its data "largely follows" them, but not what was changed. We can test that ourselves on the known packages.

## Simulator
HotSpot 6.0, from the [official repository](https://github.com/uvahotspot/HotSpot) at commit `a7a3286e368867c26381e0a23e36b3e273bdeda9`. The benchmark's paper names no version. Two signs point to 6.0: the program in the old ATPlace2.5D package was built in a folder `HotSpot-6.0` (text inside the file), and a [reply in the benchmark's issue 21](https://github.com/Day333/OpenTherm/issues/21) of 30 November 2026, by an account that writes "our data-generation procedure", names 6.0 and ATPlace2.5D. The newest version is 7.0 (tag `v7.0`, 2021).

## Licence, read in full
The file `LICENSE` in that repository; the [licence page](https://lava.cs.virginia.edu/HotSpot/license.htm) has the same text. Not legal advice.
- **Allowed, free of charge:** use, copy, change and pass on, for any purpose. No warranty, no liability.
- **Condition:** the copyright notice and four paragraphs (liability, warranty, names, citation) stay in every copy, also in a built program.
- **Only with written permission:** the names of the university or the contributors to endorse or promote a product made from it.
- **Asked for, not required:** cite one of six papers.

For us: fetch it at the fixed commit and build it; nothing of it enters this repository. The old ATPlace2.5D files had no licence file (MIT came on 8 November 2026, a day after they were removed), so we name their values here and copy no file.

## Settings we have
"Paper" is [arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5). `Thermal.py` and `hotspot.config` (in `thermal/`) are from [ATPlace2.5D](https://github.com/PKU-IDEA/ATPlace_pub) at `8185e159e049ee3a9203f34febe8b9b9174d98f5`. `W` and `H` are the sides of the interposer, the largest values of channels 1 and 2. What rests on task 2 stands in [data.md](data.md) once pull request 3 is merged.

| Setting | Value | Source | Sure for the benchmark? |
|---|---|---|---|
| Mode | steady state, grid 64 x 64, `detailed_3D` | paper, pages 3 and 8 | yes |
| Layers, bottom to top | substrate 200, C4 70, interposer 110, microbumps 10, chiplets 150, interface material 20 µm | paper, table IX, page 9; `Thermal.py:139-144` | yes |
| Conductivity of substrate, chiplets, filler, interface material | 0.30, 100, 0.2 to 5.0 (per sample), 4.0 W/(m K) | paper, table IX | yes |
| Ambient temperature, convection resistance | one value per sample | input channels 4 and 6 | yes |
| Heatsink side | 2 * (W + H) | `Thermal.py:149-150`; fits the resistances of S4 (task 2) | yes |
| Heatsink thickness, conductivity | 6.9 mm, 400 W/(m K) | `hotspot.config:21-23` | no |
| Spreader side, thickness, conductivity | W + H, 1 mm, 400 W/(m K) | `Thermal.py:149`, `hotspot.config:31-33` | no |
| Second path for heat, through the board | off | `hotspot.config:48` | no |
| Chiplets of Cases 1 to 10 | size and power of each | ATPlace2.5D, `cases/` | the powers, yes (task 2) |

## Settings we lack
The paper says that program, settings, layer files and conversion scripts "are released with the benchmark artifact" (page 8). One script was released: `datasets/tools/convert_csv_to_mat.py` in the data archive turns one CSV file per sample into the inputs and labels. The program, its settings, the layer files, those CSV files and the step from HotSpot's output to them are not in the benchmark's repository (all branches and commits), its data archive or the file list of its checkpoint archive. Its Zenodo entry is one zip of 141 kB, which we did not open.

1. **Conductivity of C4, interposer and microbumps.** The paper lists 1.6, 100 and 1.6 W/(m K). `Thermal.py:140-142` has the same numbers as defaults, but its floorplans override them with copper mixtures (39-60, 74-112): 70.8 for C4, 112 for the interposer, and 124.6 for microbumps under chiplets, with 1.6 between them. It also puts a frame of the 124.6 mixture, 0.05 mm wide, around the microbump and the chiplet layer.
2. **The layer that the labels show.** The paper says the chiplet layer (page 3), and the ATPlace2.5D README says that the old flow aimed at it too. But HotSpot 6.0 writes only layer 0, here the substrate, into its grid file (`temperature_grid.c:1038-1080`), and so does the program in the old package (seen in its machine code, not run). A map of the chiplet layer needs a small change to 6.0, which the licence allows, or 7.0, which writes all layers.
3. **Heatsink, spreader and second path:** the rows with "no" above.
4. **The layouts.** The files that name the chiplets of every sample (paper, page 8) are in none of the places above. For Cases 1 to 10 the sizes are known, and the power map shows the positions to about one cell. For Cases 11 to 15 the map is nearly all there is.
5. **The solver.** In `detailed_3D` mode HotSpot repeats a plain cell-by-cell solution until nothing changes by more than 0.000001 K, without its multigrid method (`temperature_grid.c:2663-2676`, `util.h:13`). Built with the library SuperLU it solves directly, which its authors recommend for this mode and which "could be 10x-100x faster" (`README-6.0`). The program in the old package has no SuperLU. For a runtime both must be timed. SuperLU's licence is not read yet.
6. **The networks' time per sample.** Known for three of eight. The checkpoint archive (`checkpoints/level4_ThermFM-*/test_metrics.json`) gives 727, 469 and 416 samples per second for Therm-FM-T, B and L on S4, so 1.4, 2.1 and 2.4 ms each, in batches of 40. That counts the whole test loop with loading the data, so the network alone is faster. It does not name the machine; the paper names one RTX A6000 card (page 5). For the other five there is only the time for training.

## How it would go
1. **Find the settings.** Run a few S4 `train` samples at 64 x 64 with each variant of points 1 to 3, let all layers be written, and see which one gives the labels back. The labels are in kelvin, first axis `grid_x`, second `grid_y`; HotSpot 6.0 writes kelvin too, but row by row from the top edge down. The power map of the same sample shows whether a map is turned. How close is close enough is written down before the first run. If none fits: stop.
2. **Freeze the coarse solver like a rule.** Grids of 32, 16 and 8 (without SuperLU only powers of two work, `temperature_grid.c:670-673`) and the way back to 64 x 64 are chosen on S4 `val`, written into [rules.md](rules.md) and merged.
3. **Score it once on S5 and time it.** This opens the S5 inputs, so it waits until rules 1 to 3 are scored.

**What it will not show.** The truth is the same program on a finer grid, so the coarse one has the largest home advantage of all. It tells whether a network is worth it beside a coarse simulation, not what a real chip does. The ATPlace2.5D authors have replaced HotSpot and [report](https://github.com/PKU-IDEA/ATPlace_pub/blob/fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df/README.md) that the new simulator agrees better with a detailed one (COMSOL).

## What jaksy9 has to decide
**1. Start stage 2?**
- *Only step 1, once stage 1 is finished (recommended).* Free, and it shows whether the rest is possible. The rest then needs a second OK.
- *All of it.* One OK less, but no plan yet for the case that the settings cannot be found.
- *No.* Stage 1 stands alone; accuracy per millisecond stays open.

**2. Ask the benchmark's authors for the settings?**
- *Only if step 1 fails (recommended).* The question can then be exact. Step 1 may take several tries.
- *Now.* Could save step 1. But the same question (issue 21) was closed on 8 December 2026 with a plan to add examples, and the repository has none yet.

**3. How to time the networks?**
- *On the same processor as HotSpot, with the published times of Therm-FM beside them (recommended).* Free, and one machine for both. The trained weights (27.5 GB, no licence named) are not needed: a network does the same arithmetic with any weights, and its accuracy is published. Networks are made for graphics cards and will look slower than in practice; the published times show by how much for three of them.
- *Only the published times.* Free and no work, but for three networks only, in batches, and on another machine than HotSpot.
- *On a rented graphics card.* Fair to all eight networks, but it costs money, and HotSpot still runs on a processor.
