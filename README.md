# What shuffling hides: surrogate and placebo controls for benchmarking concept-drift detectors on IoT device streams

Code, specifications and result files of the paper with this title.

**Authors:** Dat Lam Quoc (corresponding author), Truong Nguyen Xuan, Quang Le Nhut Thanh, Trung Lam Van, Dung Le Trung, Loi Truong Nguyen Thang. FPT School of Business and Technology (FSB), FPT University, Ho Chi Minh City, Vietnam.

The package contains no raw data; every dataset is public (see [Data](#data)). All numbers, tables of results and figures of the paper can be rebuilt from the stored result files without any data.

## Contents

| Folder | What |
|---|---|
| `code/` | Analysis code (list below) and the scripts that format numbers, tables and figures for the paper |
| `results/` | Result files of the benchmark (`bench_*`), the placebo study (`m1_*`), the repair pilots (`pa1_*`, `q1p_*`), the post hoc analyses (`r3_*`), the simulation checks (`s1c2_selfcheck.json`), the dataset sizes and constants (`design_numbers.json`) and, in `results/ea/`, the extension to prequential error. `*_raw_*.npz` are per-run summaries |
| `P4/`, `P1/`, `P5/` | Flat summaries read by the formatting scripts: `P4/numbers_bench.json` (benchmark), `P1/numbers_m1.json` (placebo study), `P5/numbers_ea.json` (extension), and the figure written by the benchmark run |
| `manuscript/` | Default output folder of the formatting scripts. `design_constants.json` lists the constants fixed in the specifications, with their sources |
| `specs/` | Public versions of the hashed specifications and of their deviation logs. Each states the SHA-256 of the hashed original and what differs from it; the originals are available on request. "Prereg v1/v2" refers to the two design specifications: the documents were hashed before the runs and were not lodged with an external registry |
| `SHA_MAP.md` | SHA-256 of each script as recorded in the result files and as shipped here |

Analysis code: `pilot_aggregate.py` (UNSW per-minute aggregates), `cic_aggregate.py` and `cic_confirm.py` (CIC per-minute aggregates), `s1d2_main.py` (CESNET scores), `h15lib.py` (Isolation Forest scores, surrogate streams), `ctm_lib.py` (conformal p-values and martingales), `bench_*` (benchmark), `m1_*` (placebo study), `pa1_*` (repairs 1–2), `q1p_*` (repairs 3–5 and the diagnostic), `r3_run.py` (post hoc and sensitivity analyses), `s1c2_selfcheck.py` (simulation checks), `design_numbers.py` (dataset sizes, dates and constants), `ea_data.py`, `ea_run.py`, `ea_summary.py` (extension), `reproduce_*` (checks).

## Environment

Python 3.11.9 with the pinned packages:

```
python -m venv venv
venv/Scripts/python -m pip install -r requirements.txt      # Linux/macOS: venv/bin/python
```

## Numbers, tables and figures from the result files (no data needed)

From `code/`:

```
python -I paper_numbers.py
python -I paper_extra_numbers.py
python -I ea_numbers.py
python -I paper_figs.py
python -I reproduce_from_json.py
```

The first four write to `manuscript/`, or to the folder given by `PAPER_DIR`; that folder must contain `design_constants.json`. They run in seconds and do no analysis: each printed value is read from a result file and rounded once, half away from zero, from the most precise stored value. `numbers_keys.json` gives the source of every number.

| In the paper | Script | Output | Read from |
|---|---|---|---|
| Table 1 (related studies), Table 2 (detectors) | – | written by hand; the constants of Table 2 are in `manuscript/design_constants.json` | – |
| Table 3 (surrogate ladder) | `paper_numbers.py` | `tables/tab1_ladder.tex` | `P4/numbers_bench.json`, `results/bench_*` |
| Table 4 (components) | `paper_numbers.py` | `tables/tab2_decomp.tex` | same |
| Table 5 (positive control) | `paper_numbers.py` | `tables/tab3_poscontrol.tex` | same |
| Table 6 (placebo control) | `paper_numbers.py` | `tables/tab5_placebo.tex` | `P1/numbers_m1.json`, `results/m1_*` |
| Table 7 (extension) | `ea_numbers.py` | `tables/tab_ea.tex` | `P5/numbers_ea.json` |
| Supplement tables | `paper_numbers.py`, `ea_numbers.py` | `tables/tab4_cesnet.tex`, `tables/tab6_repairs.tex`, `tables/tabS_*.tex`, `sup_posthoc.tex` | `results/` |
| Numbers in the text | `paper_numbers.py`, `paper_extra_numbers.py`, `ea_numbers.py` | `numbers_main.tex`, `numbers_extra.tex`, `numbers_ea.tex` | `results/`, `P1/`, `P4/`, `P5/` |
| Figures 1, 2 and 3 | `paper_figs.py` | `fig/Fig1.pdf`, `fig/Fig2.pdf`, `fig/Fig3.pdf` | `P4/numbers_bench.json`, `P1/numbers_m1.json` |

The two design specifications and the raw hash records are not in this package. `paper_numbers.py` then uses the hashes and times printed in Table S1 of the Supplement and prints a note for each.

`reproduce_from_json.py` recomputes the ladder and the components with their bootstrap intervals from the per-device values and compares them with `results/bench_summary.json`. Expected: `120/120` and `96/96` cells match and `RESULT: MATCH`. It also redraws the figure of the benchmark run and reports the pixel difference to `P4/fig/fig1_ladder_published.png` (0 with the pinned versions; other matplotlib versions can give small differences).

## Rerun one detector on UNSW (needs the UNSW aggregate)

Set `H15_ROOT_UNSW` to the folder containing `agg_1min.npz` and `H15_CACHE` to a writable folder, then run `python -I reproduce_ph_unsw.py 200 7` in `code/` (200 replications, 7 processes). It fits the Isolation Forest scores again and reruns Page–Hinkley on all five rungs with the benchmark seeds. Expected: `RESULT: MATCH`.

To build the aggregate, download the daily CSV files of the UNSW IoT traces (`YY-MM-DD.csv.zip`, 23 September to 11 October 2016) into `$H15_DATA/UNSW_IoT_traces/csv/`, run `python -I pilot_aggregate.py`, and compare the SHA-256 of `agg_1min.npz` with `results/bench_summary.json` → `data_sha256.UNSW`. This rebuild from the raw captures has not been repeated for this release. The CIC aggregate is built from the benign *Active* captures with `cic_aggregate.py` followed by `cic_confirm.py`, the CESNET scores with `s1d2_main.py`.

## Full reruns

| Step | Command (from `code/`) | Notes |
|---|---|---|
| Benchmark | `python -I bench_run.py UNSW CIC CESNET`, then `python -I bench_tables.py` | about 4 h on 7 processes (`BENCH_WORKERS`) |
| Placebo study | `python -I m1_regress.py`, `python -I m1_run.py`, `python -I m1_tables.py` | about 2.2 h on 7 processes (`M1_WORKERS`) |
| Repairs 1–2 | `python -I pa1_pilot.py`, `python -I pa1_gates.py` | data under `$H15_DATA/UNSW_IoT_traces` and `$H15_DATA/CIC_IoT_2022/agg_main` |
| Repairs 3–5 | `python -I q1p_v.py`, `q1p_a.py`, `q1p_f.py`, `q1p_gates.py` | |
| Post hoc analyses | `python -I r3_run.py e1 e2 e4 e5 e6` | `R3_WORKERS` processes; e4 takes about 45 min. E3 is implemented but was stopped at its time budget and is not reported (`specs/R3_ADDENDUM_DEVIATIONS.md`) |
| Design numbers | `python -I design_numbers.py` | |
| Extension | see below | about 12 min on 7 processes (`EA_WORKERS`) |

Environment variables: `H15_ROOT_UNSW`, `H15_ROOT_CIC`, `H15_ROOT_CESNET` (data folders), `H15_CACHE` (score cache and per-task results), `H15_DATA` (parent folder used by the aggregation and pilot scripts).

## Extension: prequential error of a learner on three public streams

From `code/`:

| Command | Role |
|---|---|
| `python -I ea_data.py` | builds the three hourly streams (complete days, labels, features) from the raw UCI files |
| `python -I ea_run.py` | runs the surrogate ladder with a default Hoeffding tree and the eight detectors; `python -I ea_run.py check` runs only the pre-run check, which needs no data |
| `python -I ea_summary.py` | alarm shares, bootstrap intervals, placebo rates and the prespecified reading, from `results/ea/ea_raw_*.npz` (no data needed) |

The first two scripts stop with a message when the data are missing. Environment variables: `H15_EA_DATA` (data folder, default `data/streams_EA` in the repository) and `H15_EA_CACHE` (per-task results). Download each file into `$H15_EA_DATA/raw/` under the name given:

| Dataset | DOI | Download | Save as | SHA-256 of the file used |
|---|---|---|---|---|
| Beijing PM2.5 (Chen) | 10.24432/C5JS49 | <https://archive.ics.uci.edu/static/public/381/data.csv> | `beijing_pm25.csv` | `670a47f8c76eb5de5936354a4c5de70ce5d5da76e2483c9df3884030aded8016` |
| Bike Sharing (Fanaee-T) | 10.24432/C5W894 | <https://archive.ics.uci.edu/static/public/275/data.csv> | `bike_sharing.csv` | `e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f` |
| Metro Interstate Traffic Volume (Hogue) | 10.24432/C5X60B | <https://archive.ics.uci.edu/static/public/492/data.csv> | `metro_traffic.csv` | `749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e` |

## Data

| Dataset | Source | Licence |
|---|---|---|
| UNSW IoT traffic traces | <https://iotanalytics.unsw.edu.au/iottraces.html> | MIT-0, as stated on the page |
| CIC IoT Dataset 2022 (benign captures only) | <https://www.unb.ca/cic/datasets/iotdataset-2022.html> | terms on the provider's page |
| CESNET-TimeSeries24 | <https://doi.org/10.5281/zenodo.13382427> | CC BY 4.0 |
| Beijing PM2.5, Bike Sharing, Metro Interstate Traffic Volume | UCI Machine Learning Repository (table above) | CC BY 4.0 |

The SHA-256 of every input file is recorded in `results/bench_summary.json` (`data_sha256`) and `results/ea/ea_run_meta.json`.

## What differs from the scripts that produced the results

Comments, docstrings and human-readable strings were translated into English, default data folders were made relative, and where a script hashed its own specification the expression was replaced by the hash it produced. `SHA_MAP.md` lists the changes script by script. The text fields of the result files (notes, rules, verdict words) were translated by a script that leaves every number unchanged.

For CESNET, three of the 322 series share a name with another series, so the per-device dictionary `pi_by_device` in `results/bench_CESNET_*.json` holds 319 entries. The summary fields of the same files were computed from all 322 series, and `reproduce_from_json.py` uses those.

## How to cite

Lam Quoc D., Nguyen Xuan T., Le Nhut Thanh Q., Lam Van T., Le Trung D., Truong Nguyen Thang L. *What shuffling hides: surrogate and placebo controls for benchmarking concept-drift detectors on IoT device streams*. Manuscript, 2026. Code: <https://github.com/lamquocdat01/drift-detector-surrogate-placebo-benchmark>, release `v1.0.1`.

Please also cite the datasets you use.

## Changelog

- `v1.0.1` (2026-12-21): corrected two sentences in the English specification translations that referred to a study no longer cited in the paper; no code, data or result changed.
- `v1.0` (2026-12-21): initial public release.

## Licence

The code and the result files are released under the MIT License (see `LICENSE`). The datasets keep their own licences.
