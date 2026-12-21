# SPEC E-A (H15, paper 1): surrogate ladder and placebo on public streams, prequential error of a learner

Written 2026-12-20, **before any detector was run on these data**. SHA-256 and time in `EA_SPEC.sha256`. No later change was logged.

Public version of the hashed specification `SPEC_EA_H15.md` (written in English). SHA-256 of the original file: 3585203945f31398c15647edd35b0b97afa62af7acbb7b2eb9d9cdc0717fe512 (recorded 2026-12-20 22:01:05 +0700). Differences from the original: local folders are replaced by environment-variable names or repository paths, the reference to an internal instruction file is omitted, the remark on access to OpenML is shortened, and the sentence on where changes would be logged is adapted. The original is available on request.

**Status.** Extension specified after the main benchmark. Exploratory: it is not a confirmation, and it is reported as an extension.

**What was seen before this spec.** For each candidate stream: column names, number of complete days and class balance of the labels defined below (`$H15_EA_DATA/prepared/prepared_info.json`). For timing only, the learner was run on the first 1,440 rows of PM25 without printing or storing its errors, and the eight detectors were timed on random Bernoulli bits. No detector output on any of these streams has been computed.

## 1. Question

The main benchmark found that four detectors (ADWIN, Page–Hinkley, HDDM_A, minute-level conformal test martingale) raise many more alarms on a background that keeps whole days (D) than on a fully shuffled one (B), on per-device anomaly scores of IoT testbeds. Does the D − B gap appear when the same detectors monitor the 0/1 prequential error of a standard learner on public streams?

On these streams no period is known to be free of change. Alarms on the real order (A) are therefore **not** called false alarms; A is reported descriptively, and the comparison is between B, D and E.

## 2. Data (gate passed: ≥ 2 streams with ≥ 30 complete days and known day boundaries)

| Stream | Source (licence CC BY 4.0, stated on the UCI page) | Rows used | Label (fixed here) | Features |
|---|---|---|---|---|
| PM25 | UCI 381 "Beijing PM2.5", DOI 10.24432/C5JS49, `https://archive.ics.uci.edu/static/public/381/data.csv`, SHA-256 670a47f8c76eb5de5936354a4c5de70ce5d5da76e2483c9df3884030aded8016 | 1,571 complete days × 24 h | 1 if pm2.5 > 75 µg/m³ (24-h Grade II limit of GB 3095-2012) | hour, DEWP, TEMP, PRES, cbwd (one-hot), Iws, Is, Ir |
| BIKE | UCI 275 "Bike Sharing", DOI 10.24432/C5W894, `https://archive.ics.uci.edu/static/public/275/data.csv`, SHA-256 e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f | 655 complete days × 24 h | 1 if cnt > median of cnt over the file | hr, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed |
| METRO | UCI 492 "Metro Interstate Traffic Volume", DOI 10.24432/C5X60B, `https://archive.ics.uci.edu/static/public/492/data.csv`, SHA-256 749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e | 1,214 complete days × 24 h (duplicate time stamps: first row kept) | 1 if traffic_volume > median over the file (after de-duplication) | hour, is_holiday (holiday name spread to its date), weekday, temp, rain_1h, snow_1h, clouds_all, weather_main (one-hot) |

- A **complete day** has the 24 hours 0–23 once each, with the label present. Incomplete days are dropped; the remaining days keep their chronological order. Calendar, season and year variables (and casual/registered counts for BIKE) are not features.
- Code: `code/ea_data.py` (paths from `H15_EA_DATA`).
- Not used: Elec2, NOAA weather and Rialto (no licence statement at the river, DataHub, MOA or GitHub sources read on 2026-12-20; Rialto also has 20 days only); OpenML (its robots.txt disallows automated access to the paths needed).

## 3. Units, learner, surrogate ladder

- **Unit = segment.** Each stream is cut into consecutive, non-overlapping segments of 60 complete days, from the first complete day; the remainder is dropped. PM25 26, BIKE 10, METRO 20 segments (56 units).
- In a segment: days 1–30 are warm-up for the learner; **monitoring = days 31–60** (720 hourly points); detector reference = days 16–30 (360 points; CUSUM mean and SD, reference days of the day-level CTM).
- **Ladder** on the 60 × 24 matrix of row indices of the segment, with `h15lib.make_stream`:
  A real order (1 run); D whole days permuted; E hours shuffled within each day, day order kept; B all 1,440 rows shuffled **before learning** (the criticized protocol). R = **200** runs each for D, E, B. The surrogate covers the whole segment (warm-up and monitoring).
- **Learner:** a new `river.tree.HoeffdingTreeClassifier()` with default parameters for every run (river 0.27.0, Python 3.11.9, numpy 2.4.6). Prequential: predict, record error e = 1{prediction ≠ label} (no prediction yet ⇒ e = 1), then learn. The monitored stream is the 0/1 error in surrogate order.
- **Randomness:** seed 20261220. Run r of rung k in segment s of stream c (PM25 1, BIKE 2, METRO 3): `rng = default_rng([20261220, c, ord(k), s, r])`, used first by `make_stream`, then by the detectors (as in `bench_run.task`). A uses r = 0. KSWIN seed = 0 for A, r otherwise.

## 4. Detectors (the eight of the paper, settings unchanged)

ADWIN, KSWIN, Page–Hinkley, HDDM_A, HDDM_W (river 0.27.0 defaults; KSWIN by the numba copy in `bench_lib`, checked against river on 30 synthetic 0/1 streams on 2026-12-20: 30/30 identical), two-sided CUSUM (k = 0.5, h by the paper's Siegmund rule for N = 720 monitoring points, `bench_lib.cusum_h(720)`), conformal test martingale with power betting ε = 0.92 on the points (CTM_power), and the day-level CTM (one block = one day of 24 h). All are called through `m1_lib.run_full` (same calls and random-number order as `bench_lib.run_all`, all alarm times kept), with `kind = "A"`: the reference days are not transformed again, because they already come from the same surrogate run. Every detector accepts 0/1 input; none is excluded. No parameter is tuned.

## 5. Quantities

- For segment s and rung k ∈ {D, E, B}: π_s(k) = share of the R runs with ≥ 1 alarm in monitoring; λ_s(k) = mean number of alarms per 1,000 monitoring points. For A: indicator of ≥ 1 alarm and alarms per 1,000 points.
- Stream level: mean over segments. 95 % CI: percentile bootstrap over segments (2,000 resamples, `default_rng(0)`); for A, Clopper–Pearson on (segments with an alarm)/(segments) (`h15lib.cp`).
- Paired contrasts by segment: D − B, E − B, D − E, with the same bootstrap.

## 6. Placebo (δ = 0)

- Injection of size zero at a fixed time: start of monitoring day 3 (point 48 of monitoring); window W = 1 day (points 48–71). Backgrounds D and B.
- TDR_W(0; background) = share of runs with ≥ 1 alarm in the window (alarm time of the day-level CTM = last point of its day, as in M1). Per detector and stream: mean over segments, bootstrap CI; difference D − B with paired bootstrap CI.
- Pairing as in the M1 pilot (`P1/M1_SPEC_H15.md` §2): the same background stream serves every δ; with δ = 0 only, the data are unchanged, so TDR_W(0) is read from the same D and B runs as the ladder.

## 7. Reading, written before the results

- **R-repeat:** on a stream, at least 3 of the 4 day-tracking detectors (ADWIN, Page–Hinkley, HDDM_A, CTM_power) have π(D) − π(B) ≥ 0.15 with the lower bound of the 95 % CI > 0; and this holds on **≥ 2 of the 3 streams** ⇒ the paper may write "the effect carries over to prequential-error monitoring on community streams".
- **R-null:** otherwise ⇒ the paper states that the phenomenon is shown only for anomaly-score streams of IoT devices, and narrows title, abstract and conclusion accordingly (decision on wording left to the authors).
- The placebo, E, λ and the other four detectors are reported but do not enter the reading.

## 8. Sensitivity (reported, not in the reading)

S14: monitoring = days 31–44 only (336 points, h = `cusum_h(336)`), same runs (same learner errors); detectors rerun with `default_rng([20261220, c, ord(k), s, r, 14])`. Gives a monitoring length in days close to the paper's 14–16 days.

## 9. Checks before the run, budget, outputs

- Before the run: `m1_lib.run_full` reduced by `first_tuple` equals `bench_lib.run_all` on 5 synthetic 0/1 streams (else STOP).
- Budget ≤ 1 machine-day. Timing estimate 2026-12-20: about 0.3 CPU hours for R = 200. Rule: if, after 10 % of the tasks, the projected wall time exceeds 20 h, stop and rerun everything with R = 100 (logged as a deviation).
- Code: `code/ea_data.py`, `code/ea_run.py`, `code/ea_summary.py` (English; paths from environment variables; explicit seeds). Raw: `results/ea/ea_raw_<stream>.npz`; summary `results/ea/ea_summary.json`; numbers for the paper `P5/numbers_ea.json`; report `P5/EA_REPORT_H15.md`.
- Words not to use: "first", "confirmatory"; no claim that shuffling gives wrong detector rankings.
