"""Derived summary numbers for the abstract and introduction (no analysis is run here).

Reads (read only): P4/numbers_bench.json (benchmark ladder table) and P1/numbers_m1.json (placebo control).
Writes <paper folder>/numbers_extra.tex ($PAPER_DIR, default <repository>/manuscript) with \\jnset{ml.*}{...} keys,
loaded after numbers_main.tex.

Summary range: the four detectors of mechanism (a) (ADWIN, Page-Hinkley, HDDM_A and the minute-level CTM, all
prespecified benchmark detectors; the grouping itself is descriptive) on the real stream A of the two IoT testbeds.
On the real stream mean_pi = k/n, so percentages are computed from k/n and rounded once, half away from zero.
"""
import json, os
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.abspath(os.environ.get("PAPER_DIR", os.path.join(ROOT, "manuscript"))), "numbers_extra.tex")


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def hround(x, nd):
    return Decimal(repr(round(float(x), 10))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)


NB = J("P4/numbers_bench.json")["table1"]
TM = J("P1/numbers_m1.json")["table_m1"]
NAME = {"ADWIN": "ADWIN", "PageHinkley": "Page--Hinkley", "HDDM_A": "HDDM\\textsubscript{A}", "CTM_power": "minute-level CTM"}
DSN = {"UNSW": "UNSW", "CIC": "CIC"}
MECH_A = ["ADWIN", "PageHinkley", "HDDM_A", "CTM_power"]

cells = [(NB[ds][d]["A"]["k"] / NB[ds][d]["A"]["n"], NB[ds][d]["B"]["mean_pi"], d, ds) for ds in DSN for d in MECH_A]
lo, hi = min(cells), max(cells)
maxB = max(c[1] for c in cells)
V = {}
V["ml.A.lo.pct"] = str(hround(100 * lo[0], 0))
V["ml.A.lo.det"] = NAME[lo[2]]
V["ml.A.lo.ds"] = DSN[lo[3]]
V["ml.A.hi.pct"] = str(hround(100 * hi[0], 0))
V["ml.A.hi.det"] = NAME[hi[2]]
V["ml.A.hi.ds"] = DSN[hi[3]]
V["ml.B.max"] = str(hround(maxB, 2))  # largest mean alarm probability on stream B among the four
V["ml.mechA.n"] = str(len(MECH_A))
# alarms per device and monitored day on stream A: three window/statistic detectors and the minute-level CTM
apd3 = [NB[ds][d]["A"]["alarms_per_device_day"] for ds in DSN for d in MECH_A[:3]]
apdC = [NB[ds]["CTM_power"]["A"]["alarms_per_device_day"] for ds in DSN]
V["ml.apd3.lo"], V["ml.apd3.hi"] = str(hround(min(apd3), 2)), str(hround(max(apd3), 2))
V["ml.apdC.lo"], V["ml.apdC.hi"] = str(hround(min(apdC), 1)), str(hround(max(apdC), 1))
# placebo detection rate TDR_W(0), level form, for the four detectors on backgrounds D and B
pD = [TM[ds][d]["D"]["level"]["TDR"]["0"] for ds in DSN for d in MECH_A]
pB = [TM[ds][d]["B"]["level"]["TDR"]["0"] for ds in DSN for d in MECH_A]
V["ml.plc.D.lo"], V["ml.plc.D.hi"] = str(hround(min(pD), 2)), str(hround(max(pD), 2))
V["ml.plc.B.max"] = str(hround(max(pB), 2))

with open(OUT, "w", encoding="utf-8") as f:
    for k, v in V.items():
        f.write(f"\\jnset{{{k}}}{{{v}}}\n")
for k, v in V.items():
    print(k, v)
