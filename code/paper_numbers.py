"""Generate numbers_main.tex and the LaTeX tables of the paper from the stored result files.

No analysis is run here: every number is read from a result file (or is a difference of two stored numbers).
Inputs (read only): P4/numbers_bench.json, results/bench_summary.json, results/bench_<testbed>_<detector>.json,
P1/numbers_m1.json, results/m1_gates.json, results/m1_regress.json, results/m1_run_meta.json,
results/q1p_gates.json, results/q1p_{V,A,F}_{UNSW,CIC}.json, results/pa1_gates.json, results/design_numbers.json,
<paper folder>/design_constants.json (paper folder = $PAPER_DIR, default <repository>/manuscript).
Differences such as P(4 sigma) - P(1 sigma) are subtractions of two stored numbers (labelled descriptive in the paper).
Rounding: each printed value is rounded once, half away from zero, from the most precise stored value
(k/n for the real stream, the mean of the stored per-device values for surrogates when they are complete).
Every number in the paper is called as \\jn{key}; a missing key stops the LaTeX build.
The original records carry Vietnamese labels (translated in the public package); the two places where they are
parsed are marked below.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(os.environ.get("PAPER_DIR", os.path.join(ROOT, "manuscript")))
TAB = os.path.join(OUT, "tables")
os.makedirs(TAB, exist_ok=True)


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


NB = J("P4/numbers_bench.json")
BS = J("results/bench_summary.json")
M1 = J("P1/numbers_m1.json")
M1G = J("results/m1_gates.json")
M1R = J("results/m1_regress.json")
M1M = J("results/m1_run_meta.json")
QG = J("results/q1p_gates.json")
QV = {d: J(f"results/q1p_V_{d}.json") for d in ("UNSW", "CIC")}
QA = {d: J(f"results/q1p_A_{d}.json") for d in ("UNSW", "CIC")}
QF = {d: J(f"results/q1p_F_{d}.json") for d in ("UNSW", "CIC")}
PA = J("results/pa1_gates.json")
DN = {r["key"]: r for r in J("results/design_numbers.json")["numbers"]}
DC = J(os.path.join(OUT, "design_constants.json"))

DS = {"UNSW": "U", "CIC": "C", "CESNET": "S"}
DET = ["ADWIN", "KSWIN", "PageHinkley", "HDDM_A", "HDDM_W", "CUSUM", "CTM_power", "CTM_day"]
DK = {"ADWIN": "ADWIN", "KSWIN": "KSWIN", "PageHinkley": "PH", "HDDM_A": "HDDMA", "HDDM_W": "HDDMW",
      "CUSUM": "CUSUM", "CTM_power": "CTMp", "CTM_day": "CTMd", "CTM_block180": "CTMb"}
DNAME = {"ADWIN": "ADWIN", "KSWIN": "KSWIN", "PageHinkley": "Page--Hinkley", "HDDM_A": "HDDM\\textsubscript{A}",
         "HDDM_W": "HDDM\\textsubscript{W}", "CUSUM": "CUSUM", "CTM_power": "CTM (minute)",
         "CTM_day": "CTM (day block)", "CTM_block180": "CTM (180-min block)"}

V = {}  # key -> latex string
SRC = {}  # key -> source


from decimal import Decimal, ROUND_HALF_UP
import re as _rf


def hround(x, nd):
    """Round once, half away from zero, after removing binary floating-point noise."""
    q = Decimal(1).scaleb(-nd)
    return Decimal(repr(round(float(x), 10))).quantize(q, rounding=ROUND_HALF_UP)


def neg(s):
    return s.replace("-", "\\ensuremath{-}", 1) if s.startswith("-") else s


def put(key, val, src, fmt=None):
    if key in V:
        raise SystemExit(f"duplicate key {key}")
    if val is None:
        s = "--"
    elif isinstance(val, str):
        s = val
    elif fmt is not None:
        m_ = _rf.fullmatch(r"\{:\.(\d)f\}", fmt)
        s = str(hround(val, int(m_.group(1)))) if m_ and isinstance(val, (int, float)) else fmt.format(val)
        if s.startswith("-") and float(s) == 0:
            s = s[1:]
        s = neg(s)
    elif isinstance(val, bool):
        s = "yes" if val else "no"
    elif isinstance(val, int):
        s = f"{val:,}".replace(",", "\\,") if abs(val) >= 10000 else str(val)
    else:
        s = neg(f"{val}")
    V[key] = s
    SRC[key] = src


f2, f3 = "{:.2f}", "{:.3f}"

# ---------------- design numbers (S3, reused) ----------------
for m in ["UnswN", "UnswListed", "UnswExclNum", "MinAct", "UnswDays", "UnswStart", "UnswEnd", "UnswTrainDays",
          "UnswMonDays", "CicN", "CicNtrain", "CicMonDays", "CicUsableDays", "CicPhaseHours", "CicPhaseStart",
          "Trees", "CesSeries", "Eps", "CicCutoff", "DayStart", "UnswDegenNum", "CicActiveFiles",
          "SimTfourPowerMax", "DevBTfourAlarms", "DevBTfourN", "NuOneCycle", "BoundNuOneZeroMone", "NAmend"]:
    r = DN[m]
    put("d." + m, r["display"], f"design_numbers.json {m} ({r['source']})")
for k, r in DC.items():
    if k.startswith("_"):
        continue
    v = r["value"]
    put("c." + k, f"{v:,}".replace(",", "\\,") if isinstance(v, int) and v >= 10000 else str(v), "design_constants.json: " + r["source"])

rm = BS["run_meta"][0]
put("run.R.U", rm["R"]["UNSW"], "bench_summary.run_meta.R")
put("run.R.C", rm["R"]["CIC"], "bench_summary.run_meta.R")
put("run.R.S", rm["R"]["CESNET"], "bench_summary.run_meta.R")
put("run.Rpc", rm["R_pc"], "bench_summary.run_meta.R_pc")
put("run.seed", str(rm["seed"]), "bench_summary.run_meta.seed")
put("run.wallh", rm["wall_s"] / 3600, "bench_summary.run_meta.wall_s/3600", "{:.1f}")
put("run.river", BS["versions"]["river"], "bench_summary.versions.river")
put("run.python", BS["versions"]["python"], "bench_summary.versions.python")
put("m1.seed", str(M1M["seed"]), "m1_run_meta.seed")
DV = J("results/bench_dev.json")
put("dev.kswin.match", DV["kswin_selfcheck"]["match"], "bench_dev.kswin_selfcheck.match")
put("dev.kswin.n", DV["kswin_selfcheck"]["n"], "bench_dev.kswin_selfcheck.n")
for _ds in ("UNSW", "CIC", "CESNET"):
    put(f"c.cusum_h_{_ds}", DV["cusum_h"][_ds], f"bench_dev.cusum_h.{_ds}", f3)
put("m1.Rpc", M1M["R_pc"], "m1_run_meta.R_pc")
put("m1.wallh", M1M["wall_s"] / 3600, "m1_run_meta.wall_s/3600", "{:.1f}")
put("m1.reg.match", sum(v["match"] for v in M1R["checks"].values()), "m1_regress.checks")
put("m1.reg.n", len(M1R["checks"]), "m1_regress.checks")

# ---------------- hypotheses ----------------
H = NB["hypotheses"]
for b in ("B1", "B2", "B4"):
    put(f"h.{b}.count", H[b]["count"], f"numbers_bench.hypotheses.{b}.count")
    put(f"h.{b}.verdict", "PASS" if H[b]["PASS"] else "FAIL", f"numbers_bench.hypotheses.{b}.PASS")
put("h.B3.viol", len(H["B3"]["violators"]), "numbers_bench.hypotheses.B3.violators")
put("h.B3.verdict", "PASS" if H["B3"]["PASS"] else "FAIL", "numbers_bench.hypotheses.B3.PASS")
for d in DET:
    put(f"h.B4.{DK[d]}.p", H["B4"]["per_detector"][d]["p"], f"numbers_bench.hypotheses.B4.{d}.p", f3)
    put(f"h.B4.{DK[d]}.ph", H["B4"]["per_detector"][d]["p_holm"], f"numbers_bench.hypotheses.B4.{d}.p_holm", f3)

# ---------------- table 1 ----------------
T1 = NB["table1"]


def _precise(ds, d, st, r):
    """Most precise stored value of mean_pi: k/n on the real stream, 0 when k = 0, else the mean of the
    stored per-device values when they are complete; otherwise the stored 4-digit value."""
    if r["k"] == 0 and r["mean_pi"] == 0:
        return 0.0, "k = 0"
    if st == "A" and abs(r["k"] / r["n"] - r["mean_pi"]) < 5e-5:
        return r["k"] / r["n"], "k/n"
    p = os.path.join(ROOT, f"results/bench_{ds}_{d}.json")
    if os.path.exists(p):
        pb = J(f"results/bench_{ds}_{d}.json")["ladder"][st]["pi_by_device"]
        if pb and len(pb) == r["n"]:
            m = sum(pb.values()) / len(pb)
            if abs(m - r["mean_pi"]) < 6e-5:
                return m, "mean of per-device values"
    return r["mean_pi"], "stored"


PREC = {}
for ds, c in DS.items():
    for d, rows in T1[ds].items():
        for st, r in rows.items():
            x, how = _precise(ds, d, st, r)
            PREC[(ds, d, st)] = (x, how)
            put(f"t1.{c}.{DK[d]}.{st}", x, f"numbers_bench.table1.{ds}.{d}.{st}.mean_pi ({how})", f2)
            put(f"t1.{c}.{DK[d]}.{st}.k", r["k"], f"numbers_bench.table1.{ds}.{d}.{st}.k")
            put(f"t1.{c}.{DK[d]}.{st}.apd", r["alarms_per_device_day"], f"numbers_bench.table1.{ds}.{d}.{st}.alarms_per_device_day",
                "{:.2f}" if r["alarms_per_device_day"] < 10 else "{:.1f}")
    put(f"t1.{c}.n", next(iter(T1[ds].values()))["A"]["n"], f"numbers_bench.table1.{ds}.*.A.n")

# ---------------- table 2 + ICC ----------------
T2 = NB["table2"]
for ds, c in DS.items():
    for d, r in T2[ds].items():
        for comp, key in (("E_minus_B", "EB"), ("F_minus_E", "FE"), ("D_minus_F", "DF"), ("A_minus_D", "AD")):
            a_, b_ = key[0], key[1]
            pa_, pb_ = PREC.get((ds, d, a_)), PREC.get((ds, d, b_))
            mval, how = r[comp]["mean"], "stored"
            if pa_ and pb_ and "stored" not in (pa_[1], pb_[1]) and abs(pa_[0] - pb_[0] - mval) < 1.2e-4:
                mval, how = pa_[0] - pb_[0], "difference of precise rung values"
            put(f"t2.{c}.{DK[d]}.{key}", mval, f"numbers_bench.table2.{ds}.{d}.{comp}.mean ({how})", f2)
            put(f"t2.{c}.{DK[d]}.{key}.lo", r[comp]["boot95"][0], f"numbers_bench.table2.{ds}.{d}.{comp}.boot95[0]", f2)
            put(f"t2.{c}.{DK[d]}.{key}.hi", r[comp]["boot95"][1], f"numbers_bench.table2.{ds}.{d}.{comp}.boot95[1]", f2)
IC = NB["icc_spearman"]
for ds, c in DS.items():
    for d, r in IC[ds].items():
        put(f"icc.{c}.{DK[d]}.A", r["piA"], f"numbers_bench.icc_spearman.{ds}.{d}.piA", f2)
        put(f"icc.{c}.{DK[d]}.D", r["piD"], f"numbers_bench.icc_spearman.{ds}.{d}.piD", f2)
for ds, c in DS.items():
    for d, r in NB["pi_D_distribution"][ds].items():
        for kk, nn in (("ge_0.9", "hi"), ("le_0.1", "lo"), ("between", "mid")):
            put(f"dist.{c}.{DK[d]}.{nn}", r[kk], f"numbers_bench.pi_D_distribution.{ds}.{d}.{kk}")

# ---------------- table 3 ----------------
T3 = NB["table3"]
for ds in ("UNSW", "CIC"):
    c = DS[ds]
    for d, forms in T3[ds].items():
        for form, fk in (("level", "lev"), ("cluster", "clu")):
            for dl in ("1", "2", "4"):
                r = forms[form][dl]
                base = f"t3.{c}.{DK[d]}.{fk}.{dl}"
                put(base + ".aft", r["P_after"], f"numbers_bench.table3.{ds}.{d}.{form}.{dl}.P_after", f2)
                put(base + ".ear", r["P_early"], f"numbers_bench.table3.{ds}.{d}.{form}.{dl}.P_early", f2)
                md = r["median_delay_min"]
                put(base + ".del", None if md is None else int(hround(md, 0)), f"numbers_bench.table3.{ds}.{d}.{form}.{dl}.median_delay_min")
            dlt = forms[form]["4"]["P_after"] - forms[form]["1"]["P_after"]
            put(f"t3.{c}.{DK[d]}.{fk}.d41", dlt, f"numbers_bench.table3 P_after(4)-P_after(1), descriptive", f2)


d41 = [float(V[k].replace("\\ensuremath{-}", "-")) for k in V if k.startswith("t3.") and k.endswith(".d41")]
put("t3.d41.max", max(d41), "max of t3.*.d41 (descriptive)", f2)
put("t3.d41.min", min(d41), "min of t3.*.d41 (descriptive)", f2)

# ---------------- table 4 ----------------
T4 = NB["table4"]
put("t4.nNP", T4["ADWIN"]["not_pass_n"], "numbers_bench.table4.*.not_pass_n")
put("t4.nP", T4["ADWIN"]["pass_n"], "numbers_bench.table4.*.pass_n")
for d in DET:
    r = T4[d]
    put(f"t4.{DK[d]}.np", r["piA_not_pass"], f"numbers_bench.table4.{d}.piA_not_pass", f2)
    put(f"t4.{DK[d]}.p", r["piA_pass"], f"numbers_bench.table4.{d}.piA_pass", f2)

# ---------------- UNSW n = 13 (benchmark) ----------------
for d, r in NB["unsw_n13"].items():
    for st, rr in r["ladder"].items():
        x13 = rr["k"] / rr["n"] if st == "A" and abs(rr["k"] / rr["n"] - rr["mean_pi"]) < 5e-5 else rr["mean_pi"]
        put(f"n13.{DK[d]}.{st}", x13, f"numbers_bench.unsw_n13.{d}.ladder.{st}.mean_pi", f2)
        put(f"n13.{DK[d]}.{st}.k", rr["k"], f"numbers_bench.unsw_n13.{d}.ladder.{st}.k")
    put(f"n13.{DK[d]}.EB", r["decomp"]["E_minus_B"], f"numbers_bench.unsw_n13.{d}.decomp.E_minus_B", f2)

# ---------------- M1 placebo ----------------
TM = M1["table_m1"]
for ds in ("UNSW", "CIC"):
    c = DS[ds]
    for d in DET:
        for bg in ("D", "B"):
            for form, fk in (("level", "lev"), ("cluster", "clu")):
                r = TM[ds][d][bg][form]
                base = f"m1.{c}.{DK[d]}.{bg}.{fk}"
                for dl in ("0", "1", "2", "4"):
                    put(f"{base}.tdr{dl}", r["TDR"][dl], f"numbers_m1.table_m1.{ds}.{d}.{bg}.{form}.TDR.{dl}", f2)
                put(f"{base}.far", r["FAR"], f"numbers_m1.table_m1.{ds}.{d}.{bg}.{form}.FAR", f2)
                put(f"{base}.dt4", r["dTDR"]["4"]["mean"], f"numbers_m1.table_m1.{ds}.{d}.{bg}.{form}.dTDR.4.mean", f2)
                put(f"{base}.dt4.lo", r["dTDR"]["4"]["boot95"][0], f"numbers_m1.table_m1 ... dTDR.4.boot95[0]", f2)
                put(f"{base}.dt4.hi", r["dTDR"]["4"]["boot95"][1], f"numbers_m1.table_m1 ... dTDR.4.boot95[1]", f2)
                put(f"{base}.f1.4", r["F1"]["4"], f"numbers_m1.table_m1.{ds}.{d}.{bg}.{form}.F1.4", f2)
                put(f"{base}.m1c.4", r["M1c"]["4"], f"numbers_m1.table_m1.{ds}.{d}.{bg}.{form}.M1c.4", f2)
    for form, fk in (("level", "lev"), ("cluster", "clu")):
        rk = M1["ranks"][ds][form]
        for d in DET:
            put(f"m1r.{c}.{fk}.{DK[d]}.rB", int(rk["rank_B"][d]) if float(rk["rank_B"][d]).is_integer() else rk["rank_B"][d], f"numbers_m1.ranks.{ds}.{form}.rank_B.{d}")
            put(f"m1r.{c}.{fk}.{DK[d]}.rD", int(rk["rank_D"][d]) if float(rk["rank_D"][d]).is_integer() else rk["rank_D"][d], f"numbers_m1.ranks.{ds}.{form}.rank_D.{d}")
            put(f"m1r.{c}.{fk}.{DK[d]}.sB", rk["score_B"][d], f"numbers_m1.ranks.{ds}.{form}.score_B.{d}", f2)
            put(f"m1r.{c}.{fk}.{DK[d]}.sD", rk["score_D"][d], f"numbers_m1.ranks.{ds}.{form}.score_D.{d}", f2)
        put(f"m1r.{c}.{fk}.tau", rk["tau_b"], f"numbers_m1.ranks.{ds}.{form}.tau_b", f2)
        put(f"m1r.{c}.{fk}.tauF1", rk["secondary"]["F1"]["tau_b"], f"numbers_m1.ranks.{ds}.{form}.secondary.F1.tau_b", f2)
        put(f"m1r.{c}.{fk}.tauM1", rk["secondary"]["M1c"]["tau_b"], f"numbers_m1.ranks.{ds}.{form}.secondary.M1c.tau_b", f2)
    cb = M1["CIC_CTM_block180"]
put("m1.cb.maxtdr", max(cb[bg][f]["TDR"][dl] for bg in ("D", "B") for f in ("level", "cluster") for dl in ("0", "1", "2", "4")),
    "numbers_m1.CIC_CTM_block180 max TDR", f2)
G = M1G
put("g.a.count", G["a"]["count"], "m1_gates.a.count")
put("g.a.U", G["a"]["count_by_dataset"]["UNSW"], "m1_gates.a.count_by_dataset.UNSW")
put("g.a.C", G["a"]["count_by_dataset"]["CIC"], "m1_gates.a.count_by_dataset.CIC")
put("g.b.count", G["b"]["count"], "m1_gates.b.count")
put("g.b.U", G["b"]["count_by_dataset"]["UNSW"], "m1_gates.b.count_by_dataset.UNSW")
put("g.b.C", G["b"]["count_by_dataset"]["CIC"], "m1_gates.b.count_by_dataset.CIC")
for d in DET:
    put(f"g.b.{DK[d]}.U", G["b"]["values"][d]["UNSW"], f"m1_gates.b.values.{d}.UNSW", f2)
    put(f"g.b.{DK[d]}.C", G["b"]["values"][d]["CIC"], f"m1_gates.b.values.{d}.CIC", f2)
put("g.c.U", G["c"]["tau_b"]["UNSW"], "m1_gates.c.tau_b.UNSW", f3)
put("g.c.C", G["c"]["tau_b"]["CIC"], "m1_gates.c.tau_b.CIC", f3)
# The public result file stores "STOP"; the original file stored the Vietnamese word "D\u1eeaNG".
assert G["verdict"] in ("STOP", "D\u1eeaNG", "PASS"), G["verdict"]
put("g.verdict", "PASS" if G["verdict"] == "PASS" else "STOP", "m1_gates.verdict (stored word = STOP)")
P13 = M1["posthoc_unsw_n13"]
put("m1n13.n", P13["n"], "numbers_m1.posthoc_unsw_n13.n")
put("n13.n", NB["unsw_n13"]["ADWIN"]["ladder"]["A"]["n"], "numbers_bench.unsw_n13.ADWIN.ladder.A.n")
for d in DET:
    put(f"m1n13.{DK[d]}.D0", P13["TDR0_D"][d], f"numbers_m1.posthoc_unsw_n13.TDR0_D.{d}", f2)
put("m1n13.tau", P13["ranks_level"]["tau_b"], "numbers_m1.posthoc_unsw_n13.ranks_level.tau_b", f2)
put("m1n13.cntA", sum(P13["TDR0_D"][d] >= 0.20 for d in DET), "count of numbers_m1.posthoc_unsw_n13.TDR0_D >= 0.20")

# ---------------- Q1P ----------------
for ds in ("UNSW", "CIC"):
    c = DS[ds]
    s = QV[ds]["summary"]["main"]
    for nu in ("3", "5", "7", "10"):
        put(f"qv.{c}.cov.{nu}", s["cov_fwd"][nu], f"q1p_V_{ds}.summary.main.cov_fwd.{nu}", f2)
        put(f"qv.{c}.covn.{nu}", s["cov_naive_fwd"][nu], f"q1p_V_{ds}.summary.main.cov_naive_fwd.{nu}", f2)
        put(f"qv.{c}.covp.{nu}", s["cov_perm"][nu], f"q1p_V_{ds}.summary.main.cov_perm.{nu}", f2)
        put(f"qv.{c}.nom.{nu}", s["nominal"][nu], f"q1p_V_{ds}.summary.main.nominal.{nu}", f2)
    for dl in ("1", "2", "4"):
        put(f"qv.{c}.catch.{dl}", s["catch"][dl], f"q1p_V_{ds}.summary.main.catch.{dl}", f2)
    for ik in ("icc_score", "icc_ind"):
        put(f"qv.{c}.{ik}.med", s[ik]["median"], f"q1p_V_{ds}.summary.main.{ik}.median", f3)
        put(f"qv.{c}.{ik}.min", s[ik]["min"], f"q1p_V_{ds}.summary.main.{ik}.min", f3)
        put(f"qv.{c}.{ik}.max", s[ik]["max"], f"q1p_V_{ds}.summary.main.{ik}.max", f3)
    put(f"qv.{c}.icc.nnan", s["icc_score"]["n_nan"], f"q1p_V_{ds}.summary.main.icc_score.n_nan")
    for how in ("0", "a", "b", "c"):
        for st in ("A", "D", "E"):
            r = s["diag"][how][st]
            put(f"qd.{c}.{how}.{st}", r["mean_pi"], f"q1p_V_{ds}.summary.main.diag.{how}.{st}.mean_pi", f2)
            put(f"qd.{c}.{how}.{st}.k", r["k"], f"q1p_V_{ds}.summary.main.diag.{how}.{st}.k")
    a = QA[ds]["summary"]["main"]
    for ver in ("prod", "avg"):
        for st in ("A", "D", "E", "F"):
            put(f"qa.{c}.{ver}.{st}", a[ver][st]["mean_pi"], f"q1p_A_{ds}.summary.main.{ver}.{st}.mean_pi", f3)
        for dl in ("1", "2", "4"):
            put(f"qa.{c}.{ver}.pc{dl}", a[ver]["pc"][dl]["P_within2"], f"q1p_A_{ds}.summary.main.{ver}.pc.{dl}.P_within2", f3)
    fsum = QF[ds]["summary"]["main"]
    put(f"qf.{c}.A", fsum["A"]["mean_pi"], f"q1p_F_{ds}.summary.main.A.mean_pi", f3)
    put(f"qf.{c}.A.k", fsum["A"]["k"], f"q1p_F_{ds}.summary.main.A.k")
    put(f"qf.{c}.D", fsum["D"]["mean_pi"], f"q1p_F_{ds}.summary.main.D.mean_pi", f3)
    put(f"qf.{c}.pc4", fsum["pc"]["4"]["P_within3"], f"q1p_F_{ds}.summary.main.pc.4.P_within3", f3)
put("qg.V", QG["V"]["verdict"], "q1p_gates.V.verdict")
put("qg.A", QG["A"]["verdict"], "q1p_gates.A.verdict")
put("qg.F", QG["F"]["verdict"], "q1p_gates.F.verdict")
qa_max = max(QA[ds]["summary"]["main"][v][st]["mean_pi"] for ds in ("UNSW", "CIC") for v in ("prod", "avg") for st in ("D", "E", "F"))
put("qa.maxsurr", qa_max, "max over q1p_A_*.summary.main.{prod,avg}.{D,E,F}.mean_pi", f3)
qa_pc = max(QA[ds]["summary"]["main"][v]["pc"][dl]["P_within2"] for ds in ("UNSW", "CIC") for v in ("prod", "avg") for dl in ("1", "2", "4"))
put("qa.maxpc", qa_pc, "max over q1p_A_*.summary.main.*.pc.*.P_within2", f3)

# ---------------- PA1 (CTM blocks, law) ----------------
for ds, key in (("UNSW", "U"), ("CIC", "C")):
    for L in ("15", "60", "180", "day"):
        for st in ("A", "D", "E", "F"):
            r = PA["block_summary"][ds][L][st]
            put(f"pa.{key}.{L}.{st}", r["mean_pi"], f"pa1_gates.block_summary.{ds}.{L}.{st}.mean_pi", f2)
            put(f"pa.{key}.{L}.{st}.k", r["k"], f"pa1_gates.block_summary.{ds}.{L}.{st}.k")
for nm, key in (("UNSW_n17", "U"), ("CIC_n41", "C")):
    s = PA["summaries"][nm]
    put(f"law.{key}.sp", s["law_main_b180"]["spearman"], f"pa1_gates.summaries.{nm}.law_main_b180.spearman", f2)
    put(f"law.{key}.mae", s["law_main_b180"]["mae"], f"pa1_gates.summaries.{nm}.law_main_b180.mae", f3)
    put(f"law.{key}.piE", s["pi_mean"]["E"], f"pa1_gates.summaries.{nm}.pi_mean.E", f2)
    put(f"law.{key}.piB", s["pi_mean"]["B"], f"pa1_gates.summaries.{nm}.pi_mean.B", f3)
    ka = s["kappa_A_min_q1_med_q3_max"]["180"]
    kb = s["kappa_B_min_q1_med_q3_max"]["180"]
    put(f"law.{key}.kA", ka[2], f"pa1_gates.summaries.{nm}.kappa_A_min_q1_med_q3_max.180[2]", "{:.1f}")
    put(f"law.{key}.kB", kb[2], f"pa1_gates.summaries.{nm}.kappa_B_min_q1_med_q3_max.180[2]", f2)
put("law.verdict", PA["G_LAW"]["verdict"], "pa1_gates.G_LAW.verdict")

# ---------------- post hoc analyses (addendum specification; results/r3_*.json) ----------------
def JO(p):
    q = os.path.join(ROOT, p)
    return J(p) if os.path.exists(q) else None


R1, R2_, R4, R5, R6, R3_ = (JO(f"results/r3_{e}.json") for e in ("e1", "e2", "e4", "e5", "e6", "e3"))
DSL = {"UNSW": "U", "CIC": "C", "CESNET": "S"}
put("r3.spec.sha", J("results/r3_e1.json")["meta"]["spec_sha256"][:12], "r3_e1.meta.spec_sha256")
put("r3.e1.ncon", len(R1["constant_devices"]), "r3_e1.constant_devices")
put("r3.e1.nnc", R1["n_nonconstant"], "r3_e1.n_nonconstant")
put("r3.e1.ceiling", R1["ceiling"], "r3_e1.ceiling", f2)
put("r3.e1.tau.lev", R1["tau_b_n13"]["level"], "r3_e1.tau_b_n13.level", f3)
put("r3.e1.tau.clu", R1["tau_b_n13"]["cluster"], "r3_e1.tau_b_n13.cluster", f3)
_cz = list(R1["cusum_constant"].values())
put("r3.e1.cusum.apd.const", _cz[0]["alarms_per_day_A"], "r3_e1.cusum_constant.*.alarms_per_day_A (equal for all four)", "{:.1f}")
assert len({c["alarms_A"] for c in _cz}) == 1
put("r3.e1.cusum.alarms.const", _cz[0]["alarms_A"], "r3_e1.cusum_constant.*.alarms_A")
put("r3.e1.cusum.z", _cz[0]["z"], "r3_e1.cusum_constant.*.z", "{:.4f}")
put("r3.e1.cusum.share.pct", R1["cusum_apd_A_constant_share"] * 100, "r3_e1.cusum_apd_A_constant_share x 100", "{:.0f}")
put("r3.e1.cusum.apd.n13", R1["cusum_apd_A_n13"], "r3_e1.cusum_apd_A_n13", "{:.1f}")
put("r3.e1.cusum.apd.all", R1["cusum_apd_A_all"], "r3_e1.cusum_apd_A_all", "{:.1f}")
for d in DET:
    for f in ("level", "cluster"):
        for k, kk in (("P_after", "aft"), ("P_early", "ear")):
            put(f"r3.e1.pc.{DK[d]}.{f[:3]}.{kk}", R1["poscontrol_n13"][d][f]["4"][k], f"r3_e1.poscontrol_n13.{d}.{f}.4.{k}", f2)
    put(f"r3.e1.const.tdr4.{DK[d]}", R1["const_tdr4_D_level"][d], f"r3_e1.const_tdr4_D_level.{d}", f2)
for ds, c in DSL.items():
    for k in R2_[ds]["mean_pi"]:
        put(f"r3.e2.{c}.{k.replace('_', '')}", R2_[ds]["mean_pi"][k], f"r3_e2.{ds}.mean_pi.{k}", f2)
    put(f"r3.e2.{c}.nzero", R2_[ds]["n_zero_train_sd"], f"r3_e2.{ds}.n_zero_train_sd")
for k in R2_["UNSW"]["mean_pi_nonzero_sd"]:
    put(f"r3.e2.U.{k.replace('_', '')}.nz", R2_["UNSW"]["mean_pi_nonzero_sd"][k], f"r3_e2.UNSW.mean_pi_nonzero_sd.{k}", f2)
put("r3.e2.R", R2_["R"], "r3_e2.R")
for ds, c in DSL.items():
    for d in DET:
        x = R6["cp95_piA"][ds][d]
        put(f"r3.e6.cp.{c}.{DK[d]}.k", x["k"], f"r3_e6.cp95_piA.{ds}.{d}.k")
        put(f"r3.e6.cp.{c}.{DK[d]}.lo", x["lo"], f"r3_e6.cp95_piA.{ds}.{d}.lo", f2)
        put(f"r3.e6.cp.{c}.{DK[d]}.hi", x["hi"], f"r3_e6.cp95_piA.{ds}.{d}.hi", f2)
for ds, c in (("UNSW", "U"), ("CIC", "C")):
    x = R6["tau_boot"][ds]
    put(f"r3.e6.tau.{c}.lo", x["lo"], f"r3_e6.tau_boot.{ds}.lo", f2)
    put(f"r3.e6.tau.{c}.hi", x["hi"], f"r3_e6.tau_boot.{ds}.hi", f2)
    put(f"r3.e6.tau.{c}.share", x["share_gt_0.5"], f"r3_e6.tau_boot.{ds}.share_gt_0.5", f2)
# operator arithmetic: 100 devices x alarms per device and day on stream A (UNSW)
for d, kk in (("ADWIN", "ADWIN"), ("KSWIN", "KSWIN"), ("CUSUM", "CUSUM")):
    put(f"r3.ops.U.{kk}.100", round(100 * T1["UNSW"][d]["A"]["alarms_per_device_day"]), f"100 x numbers_bench.table1.UNSW.{d}.A.alarms_per_device_day")
put("r3.ops.U.CUSUM13.100", round(100 * R1["cusum_apd_A_n13"]), "100 x r3_e1.cusum_apd_A_n13")
if R4:
    put("r3.e4.R", R4["R"], "r3_e4.R")
    for ds, c in DSL.items():
        for key, kk in (("KSWIN_aN", "KSWINaN"), ("CUSUM_emp", "CUSUMemp"), ("KSWIN_def", "KSWINdef"), ("CUSUM_def", "CUSUMdef")):
            for st in ("A", "D", "F", "E", "B"):
                put(f"r3.e4.{c}.{kk}.{st}", R4[ds][key][st]["mean_pi"], f"r3_e4.{ds}.{key}.{st}.mean_pi", f2)
        put(f"r3.e4.{c}.hmed", R4[ds]["h_emp_median"], f"r3_e4.{ds}.h_emp_median", "{:.1f}")
        put(f"r3.e4.{c}.hmin", R4[ds]["h_emp_min"], f"r3_e4.{ds}.h_emp_min", "{:.1f}")
        put(f"r3.e4.{c}.hmax", R4[ds]["h_emp_max"], f"r3_e4.{ds}.h_emp_max", "{:.1f}")
        put(f"r3.e4.{c}.kcrit", R4[ds]["kswin_kcrit_aN"], f"r3_e4.{ds}.kswin_kcrit_aN")
        put(f"r3.e4.{c}.kcritdef", R4[ds]["kswin_kcrit_default"], f"r3_e4.{ds}.kswin_kcrit_default")
if R5:
    put("r3.e5.R", R5["R"], "r3_e5.R")
    wm = {"60": [], "360": []}
    for ds, c in (("UNSW", "U"), ("CIC", "C")):
        W = str(R5[ds]["W_day"])
        for d in DET:
            a = R5[ds]["A"][d]
            put(f"r3.e5.{c}.{DK[d]}.A", a["pi"], f"r3_e5.{ds}.A.{d}.pi", f2)
            put(f"r3.e5.{c}.{DK[d]}.A.k", a["k"], f"r3_e5.{ds}.A.{d}.k")
            for w_ in ("60", "360"):
                put(f"r3.e5.{c}.{DK[d]}.tdr.{w_}", a[f"tdr_{w_}"], f"r3_e5.{ds}.A.{d}.tdr_{w_}", f2)
            put(f"r3.e5.{c}.{DK[d]}.tdr.1d", a[f"tdr_{W}"], f"r3_e5.{ds}.A.{d}.tdr_{W}", f2)
            for b in "DB":
                pb = R5[ds]["placebo_backgrounds"][b][d]
                for dl in ("0", "4"):
                    for w_, ww in (("60", "60"), ("360", "360"), (W, "1d")):
                        put(f"r3.e5.{c}.{DK[d]}.{b}.{dl}.{ww}", pb[dl][w_], f"r3_e5.{ds}.placebo_backgrounds.{b}.{d}.{dl}.{w_}", f2)
            for w_ in ("60", "360"):
                wm[w_].append(R5[ds]["placebo_backgrounds"]["D"][d]["0"][w_])
    put("r3.e5.Wmax.60", max(wm["60"]), "max over detectors and testbeds of r3_e5.*.placebo_backgrounds.D.*.0.60", f2)
    put("r3.e5.Wmax.360", max(wm["360"]), "max over detectors and testbeds of r3_e5.*.placebo_backgrounds.D.*.0.360", f2)
if R3_:
    for ds, c in DSL.items():
        put(f"r3.e3.R.{c}", R3_["R"][ds], f"r3_e3.R.{ds}")
    for ds, c in DSL.items():
        for d in DET:
            x = R3_[ds][d]
            put(f"r3.e3.{c}.{DK[d]}.FoD", x["FoD"]["mean_pi"], f"r3_e3.{ds}.{d}.FoD.mean_pi", f2)
            put(f"r3.e3.{c}.{DK[d]}.EoD", x["EoD"]["mean_pi"], f"r3_e3.{ds}.{d}.EoD.mean_pi", f2)
            put(f"r3.e3.{c}.{DK[d]}.DmFoD", x["D_minus_FoD"], f"r3_e3.{ds}.{d}.D_minus_FoD", f2)
            put(f"r3.e3.{c}.{DK[d]}.FoDmEoD", x["FoD_minus_EoD"], f"r3_e3.{ds}.{d}.FoD_minus_EoD", f2)
            put(f"r3.e3.{c}.{DK[d]}.EoDmB", x["EoD_minus_B"], f"r3_e3.{ds}.{d}.EoD_minus_B", f2)

# ---------------- write numbers_main.tex ----------------
with open(os.path.join(OUT, "numbers_main.tex"), "w", encoding="utf-8") as f:
    f.write("\\makeatletter\n\\newcommand{\\jnset}[2]{\\expandafter\\def\\csname jn@#1\\endcsname{#2}}\n")
    f.write("\\newcommand{\\jn}[1]{\\ifcsname jn@#1\\endcsname\\csname jn@#1\\endcsname\\else"
            "\\PackageError{numbers_main}{Undefined number key #1}{}\\textbf{??}\\fi}\n\\makeatother\n")
    for k in V:
        f.write(f"\\jnset{{{k}}}{{{V[k]}}}\n")
with open(os.path.join(OUT, "numbers_keys.json"), "w", encoding="utf-8") as f:
    json.dump({k: {"tex": V[k], "source": SRC[k]} for k in V}, f, ensure_ascii=False, indent=0)


# ---------------- tables ----------------
def jn(k):
    if k not in V:
        raise SystemExit("missing key " + k)
    return f"\\jn{{{k}}}"


NORESIZE = {"tab2_decomp.tex", "tab5_placebo.tex", "tab6_repairs.tex",
            "tabS_rank.tex", "tabS_placebo_cluster.tex", "tabS_blocks.tex"}


MAIN_TABLES = {"tab1_ladder.tex", "tab2_decomp.tex", "tab3_poscontrol.tex", "tab5_placebo.tex"}


def w(name, s):
    # main-text tables use the template's table font size (no \footnotesize); Supplement tables use \small
    if name in MAIN_TABLES:
        s = s.replace("\\centering\\footnotesize", "\\centering")
        # two-column template: these tables span both columns
        s = s.replace("\\begin{table}[!htbp]", "\\begin{table*}[!t]").replace("\\end{table}", "\\end{table*}")
    elif name.startswith("tab"):
        s = s.replace("\\centering\\footnotesize", "\\centering\\small")
    s = s.replace("\\resizebox{\\linewidth}{!}{%\n", "").replace("\\end{tabular}}", "\\end{tabular}")
    if name in MAIN_TABLES:
        for a, b in (("2.6pt", "4.5pt"), ("1.5pt", "4pt"), ("{4pt}\n\\begin{tabular}{l*{6}", "{9pt}\n\\begin{tabular}{l*{6}"),
                     ("{3pt}\n\\begin{tabular}{l*{10}", "{5pt}\n\\begin{tabular}{l*{10}")):
            s = s.replace(a, b)
    if name not in MAIN_TABLES and name.startswith("tab"):
        # Supplement: never scale up; scale down only a table wider than the text
        s = s.replace("\\begin{tabular}", "\\begin{adjustbox}{max width=\\linewidth}\n\\begin{tabular}", 1)
        s = s.replace("\\end{tabular}", "\\end{tabular}\n\\end{adjustbox}", 1)
    with open(os.path.join(TAB, name), "w", encoding="utf-8") as f:
        f.write(s)


# tab:ladder: one block per IoT testbed (UNSW also without the constant-score devices); CESNET in the Supplement
LADHEAD = r"""\toprule
 & \multicolumn{5}{c}{Mean alarm probability $\bar\pi$} & \multicolumn{5}{c}{Alarms per device and day}\\
\cmidrule(lr){2-6}\cmidrule(l){7-11}
Detector & A & D & F & E & B & A & D & F & E & B\\
\midrule
"""
LADCAP = (r"""Mean alarm probability $\bar\pi$ over devices; for the real stream A the number $k$ of devices with $\pi_d\ge""" + jn("c.majority")
          + r"""$ is given in parentheses. Right: mean number of alarms per device (per series for CESNET) and monitored day, counting every alarm with detectors restarted after each. A, real order; D, permutation of whole days; F, independent circular rotation of each day; E, shuffle within each day; B, full shuffle of the monitored minutes.""")


def ladder_rows(ds):
    c = DS[ds]
    out = []
    for d in DET + ["CTM_block180"]:
        if d not in T1[ds]:
            continue
        cells = [DNAME[d]]
        for st in ("A", "D", "F", "E", "B"):
            cell = jn(f"t1.{c}.{DK[d]}.{st}")
            if st == "A":
                cell += f"\\,({jn(f't1.{c}.{DK[d]}.A.k')})"
            cells.append(cell)
        cells += [jn(f"t1.{c}.{DK[d]}.{st}.apd") for st in ("A", "D", "F", "E", "B")]
        out.append(" & ".join(cells) + " \\\\")
    return out


rows = [r"\multicolumn{11}{l}{\emph{UNSW}, all devices ($n=" + jn("t1.U.n") + r"$, as specified)}\\"] + ladder_rows("UNSW")
rows.append(r"\addlinespace")
rows.append(r"\multicolumn{11}{l}{\emph{UNSW} without the " + jn("d.UnswDegenNum") + r" devices with constant scores ($n=" + jn("n13.n") + r"$, sensitivity)}\\")
for d in DET:
    if d not in NB["unsw_n13"]:
        continue
    cells = [DNAME[d]] + [jn(f"n13.{DK[d]}.{st}") + (f"\\,({jn(f'n13.{DK[d]}.A.k')})" if st == "A" else "") for st in ("A", "D", "F", "E", "B")]
    cells += ["--"] * 5
    rows.append(" & ".join(cells) + " \\\\")
rows.append(r"\addlinespace")
rows.append(r"\multicolumn{11}{l}{\emph{CIC} ($n=" + jn("t1.C.n") + r"$)}\\")
rows += ladder_rows("CIC")
w("tab1_ladder.tex", r"""\begin{table}[!htbp]
\centering
\caption{Alarms on the attack-free IoT streams by surrogate rung. Left: """ + LADCAP + r""" Alarms per device and day were not stored for the sensitivity block (--). The operational series (CESNET) are in the Supplement.}\label{tab:ladder}
\setlength{\tabcolsep}{2.6pt}
\begin{tabular}{@{}l*{10}{c}@{}}
""" + LADHEAD + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")
w("tabS_cesladder.tex", r"""\begin{table}[!htbp]
\centering\small
\caption{Unlabeled operational series (CESNET, $n=""" + jn("t1.S.n") + r"""$) by surrogate rung, as in Table~\ref{M-tab:ladder} of the main text. """ + LADCAP + r"""}\label{tab:s-cesladder}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}l*{10}{c}@{}}
""" + LADHEAD + "\n".join(ladder_rows("CESNET")) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

# tab:decomp
rows = []
for d in DET:
    cells = [DNAME[d]]
    for ds in ("UNSW", "CIC"):
        c = DS[ds]
        cells.append(f"{jn(f't2.{c}.{DK[d]}.EB')} [{jn(f't2.{c}.{DK[d]}.EB.lo')}, {jn(f't2.{c}.{DK[d]}.EB.hi')}]")
        cells.append(jn(f"t2.{c}.{DK[d]}.FE"))
        cells.append(jn(f"t2.{c}.{DK[d]}.DF"))
    for ds in ("UNSW", "CIC"):
        c = DS[ds]
        cells.append(jn(f"icc.{c}.{DK[d]}.A"))
    rows.append(" & ".join(cells) + " \\\\")
w("tab2_decomp.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Components of the alarm probability, as differences of $\bar\pi$ between rungs: day-to-day differences (E$-$B, with \jn{c.boot_B}-resample percentile bootstrap 95\,\% interval over devices), short-range dependence within the day (F$-$E) and alignment to the daily phase (D$-$F). Last two columns: Spearman correlation over devices between the intraclass correlation of the score by day (ICC$_d$) and $\pi_d$ on the real stream; ``--'' where $\pi_d$ is constant over devices.}\label{tab:decomp}
\setlength{\tabcolsep}{1.5pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{lcccccccc}
\toprule
 & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC} & \multicolumn{2}{c}{$\rho(\mathrm{ICC}_d,\pi_d)$}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-9}
Detector & E$-$B & F$-$E & D$-$F & E$-$B & F$-$E & D$-$F & UNSW & CIC\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

# tab:pc (positive control): one block per testbed
rows = []
for ds in ("UNSW", "CIC"):
    c = DS[ds]
    rows.append(r"\multicolumn{7}{l}{\emph{" + ds + r"}}\\")
    for d in DET + (["CTM_block180"] if ds == "CIC" else []):
        cells = [DNAME[d]]
        for fk in ("lev", "clu"):
            b = f"t3.{c}.{DK[d]}.{fk}"
            cells += [jn(b + ".4.aft"), jn(b + ".4.ear"), jn(b + ".d41")]
        rows.append(" & ".join(cells) + " \\\\")
    if ds == "UNSW":
        rows.append(r"\addlinespace")
w("tab3_poscontrol.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Positive control on the day-permuted background D, $\delta=4\sigma$: probability that the first alarm falls at or after the injection point (After) and before it (Early), averaged over devices; $\Delta$: After at $4\sigma$ minus After at $1\sigma$ (descriptive). Level: sustained shift of $\delta\sigma_{\mathrm{day}}$ from monitoring day \jn{c.pc_start_day}; cluster: \jn{c.cluster_min}-minute burst of $\delta\sigma_{60}$ repeated daily from the same day. \jn{run.Rpc} replications per device. Median delays are in the Supplement.}\label{tab:pc}
\setlength{\tabcolsep}{4pt}
\begin{tabular}{l*{6}{c}}
\toprule
 & \multicolumn{3}{c}{Level shift} & \multicolumn{3}{c}{Cluster}\\
\cmidrule(lr){2-4}\cmidrule(l){5-7}
Detector & After & Early & $\Delta$ & After & Early & $\Delta$\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

# tab:cesnet (Supplement)
rows = []
for d in DET:
    rows.append(" & ".join([DNAME[d], jn(f"t4.{DK[d]}.np"), jn(f"t4.{DK[d]}.p"), jn(f"h.B4.{DK[d]}.p"), jn(f"h.B4.{DK[d]}.ph")]) + " \\\\")
w("tab4_cesnet.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{CESNET: alarm probability $\bar\pi$ on the real stream for series that failed ($n=\jn{t4.nNP}$) and passed ($n=\jn{t4.nP}$) a weekly-periodicity diagnostic fixed before the benchmark, with one-sided Fisher exact $p$ (failed $>$ passed) and Holm-adjusted $p$ over the eight detectors. Hypothesis B4 required significance for at least \jn{c.b_min_det} detectors.}\label{tab:cesnet}
\begin{tabular}{lcccc}
\toprule
Detector & $\bar\pi$, failed & $\bar\pi$, passed & $p$ & $p_{\mathrm{Holm}}$\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

# tab:placebo
def t5panel(ds):
    c = DS[ds]
    rr = []
    for d in DET:
        cells = [DNAME[d]]
        for bg in ("D", "B"):
            b = f"m1.{c}.{DK[d]}.{bg}.lev"
            cells += [jn(f"{b}.tdr{dl}") for dl in ("0", "1", "2", "4")] + [jn(b + ".far")]
        rr.append(" & ".join(cells) + " \\\\")
    return "\n".join(rr)


w("tab5_placebo.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Placebo control. Probability of at least one alarm in the one-day window after the injection point (TDR$_W$), averaged over devices, for a sustained level shift of $\delta\sigma_{\mathrm{day}}$ injected from monitoring day \jn{c.pc_start_day}; $\delta=0$ is the placebo (same window, data unchanged). Backgrounds: D, permutation of whole days; B, full shuffle. FAR: probability of at least one alarm in the one-day window before the injection point. Paired design: the same background stream and detector randomness for every $\delta$; \jn{m1.Rpc} replications per device and background.}\label{tab:placebo}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{l*{10}{c}}
\toprule
 & \multicolumn{5}{c}{Background D (day permutation)} & \multicolumn{5}{c}{Background B (full shuffle)}\\
\cmidrule(lr){2-6}\cmidrule(lr){7-11}
Detector & $\delta=0$ & $1$ & $2$ & $4$ & FAR & $\delta=0$ & $1$ & $2$ & $4$ & FAR\\
\midrule
\multicolumn{11}{l}{\emph{UNSW} ($n=\jn{d.UnswN}$)}\\
""" + t5panel("UNSW") + r"""
\midrule
\multicolumn{11}{l}{\emph{CIC} ($n=\jn{d.CicN}$)}\\
""" + t5panel("CIC") + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

# tab:repairs (Supplement)
w("tab6_repairs.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Five repairs tried in exploratory pilots with decision thresholds written before each run. Entries are UNSW / CIC. ``Holds'': $\bar\pi\le\alpha$ and at most one device with $\pi_d\ge\jn{c.majority}$ on the stream named. Power: probability of an alarm within the stated horizon after a $4\sigma$ injection on background D. Full tables in Section~\ref{sup:repairs}.}\label{tab:repairs}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}p{0.235\linewidth}p{0.29\linewidth}p{0.25\linewidth}p{0.18\linewidth}@{}}
\toprule
Repair & False alarms ($\bar\pi$) & Power at $4\sigma$ & Outcome\\
\midrule
1. CTM on 15-, 60-, 180-minute block means & D: """ + f"{jn('pa.U.15.D')}, {jn('pa.U.60.D')}, {jn('pa.U.180.D')} / {jn('pa.C.15.D')}, {jn('pa.C.60.D')}, {jn('pa.C.180.D')}" + r""" & 180-min blocks, CIC: After """ + jn("t3.C.CTMb.lev.4.aft") + r""" & fails on D, except 180 min on CIC (no power)\\
2. CTM on day means & A: """ + f"{jn('pa.U.day.A')} / {jn('pa.C.day.A')}" + r"""; D: """ + f"{jn('pa.U.day.D')} / {jn('pa.C.day.D')}" + r""" & After """ + f"{jn('t3.U.CTMd.lev.4.aft')} / {jn('t3.C.CTMd.lev.4.aft')}" + r""" & holds, no power\\
3. Within-day contrast (two versions) & A: """ + f"{jn('qa.U.prod.A')} / {jn('qa.C.prod.A')}" + r"""; D, E, F $\le""" + jn("qa.maxsurr") + r"""$ & within """ + jn("c.q1p_A_days") + r""" days: $\le""" + jn("qa.maxpc") + r"""$ & holds, no power; gate """ + jn("qg.A") + r"""\\
4. Cross-device ranks & A: """ + f"{jn('qf.U.A')} / {jn('qf.C.A')}" + r""" ($k=""" + f"{jn('qf.U.A.k')} / {jn('qf.C.A.k')}" + r"""$); D: """ + f"{jn('qf.U.D')} / {jn('qf.C.D')}" + r""" & within """ + jn("c.q1p_F_days") + r""" days: """ + f"{jn('qf.U.pc4')} / {jn('qf.C.pc4')}" + r""" & gate """ + jn("qg.F") + r"""\\
5. Per-day threshold, $\nu=\jn{c.qv_nu_main}$ reference days & coverage """ + f"{jn('qv.U.cov.5')} / {jn('qv.C.cov.5')}" + r""" (nominal """ + jn("qv.U.nom.5") + r"""; pooled threshold """ + f"{jn('qv.U.covn.5')} / {jn('qv.C.covn.5')}" + r""") & share of a \jn{c.cluster_min}-minute burst above threshold: """ + f"{jn('qv.U.catch.4')} / {jn('qv.C.catch.4')}" + r""" & gate """ + jn("qg.V") + r"""\\
\bottomrule
\end{tabular}}
\end{table}
""")

# Supplement: placebo cluster form + ranks + delays
def sup_cluster(ds):
    c = DS[ds]
    rr = []
    for d in DET:
        cells = [DNAME[d]]
        for bg in ("D", "B"):
            b = f"m1.{c}.{DK[d]}.{bg}.clu"
            cells += [jn(f"{b}.tdr{dl}") for dl in ("0", "1", "2", "4")] + [jn(b + ".far")]
        rr.append(" & ".join(cells) + " \\\\")
    return "\n".join(rr)


w("tabS_placebo_cluster.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Placebo control, cluster form (reported alongside the level form; not part of the gate). Columns as in Table~\ref{M-tab:placebo} of the main text.}\label{tab:s-cluster}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{l*{10}{c}}
\toprule
 & \multicolumn{5}{c}{Background D} & \multicolumn{5}{c}{Background B}\\
\cmidrule(lr){2-6}\cmidrule(lr){7-11}
Detector & $\delta=0$ & $1$ & $2$ & $4$ & FAR & $\delta=0$ & $1$ & $2$ & $4$ & FAR\\
\midrule
\multicolumn{11}{l}{\emph{UNSW}}\\
""" + sup_cluster("UNSW") + r"""
\midrule
\multicolumn{11}{l}{\emph{CIC}}\\
""" + sup_cluster("CIC") + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

rows = []
for d in DET:
    cells = [DNAME[d]]
    for ds in ("UNSW", "CIC"):
        c = DS[ds]
        b = f"m1.{c}.{DK[d]}.D.lev"
        cells += [f"{jn(b + '.dt4')} [{jn(b + '.dt4.lo')}, {jn(b + '.dt4.hi')}]", jn(f"m1r.{c}.lev.{DK[d]}.sB"),
                  f"{jn(f'm1r.{c}.lev.{DK[d]}.rB')} / {jn(f'm1r.{c}.lev.{DK[d]}.rD')}"]
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_rank.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Ranks of the eight detectors under the two protocols (level form, $\delta=4$). Rank-D orders detectors by the paired gain $\Delta\mathrm{TDR}(4)=\mathrm{TDR}_W(4)-\mathrm{TDR}_W(0)$ on background D (with bootstrap 95\,\% interval over devices); rank-B orders them by TDR$_W(4)\,(1-\mathrm{FAR})$ on background B. Kendall $\tau_b$ between the two score vectors: UNSW \jn{g.c.U}, CIC \jn{g.c.C}.}\label{tab:s-rank}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{lcccccc}
\toprule
 & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
Detector & $\Delta$TDR(4), D & score, B & rank B / D & $\Delta$TDR(4), D & score, B & rank B / D\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

rows = []
for d in DET + ["CTM_block180"]:
    cells = [DNAME[d]]
    for ds in ("UNSW", "CIC"):
        c = DS[ds]
        for fk in ("lev", "clu"):
            b = f"t3.{c}.{DK[d]}.{fk}"
            if b + ".4.aft" not in V:
                cells += ["--"] * 3
                continue
            cells += [f"{jn(b + '.1.aft')} / {jn(b + '.2.aft')} / {jn(b + '.4.aft')}", f"{jn(b + '.4.del')}"]
    rows.append(" & ".join(c_ for c_ in cells) + " \\\\")
# fix rows where CTM180 on UNSW has 3 placeholders: rebuild cleanly
rows = []
for d in DET + ["CTM_block180"]:
    cells = [DNAME[d]]
    for ds in ("UNSW", "CIC"):
        c = DS[ds]
        for fk in ("lev", "clu"):
            b = f"t3.{c}.{DK[d]}.{fk}"
            if b + ".4.aft" not in V:
                cells += ["--", "--"]
            else:
                cells += [f"{jn(b + '.1.aft')} / {jn(b + '.2.aft')} / {jn(b + '.4.aft')}", jn(b + ".4.del")]
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_delay.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Positive control on background D: probability that the first alarm falls after the injection point at $\delta=1/2/4\sigma$, and median delay in monitored minutes at $4\sigma$ (over runs with a first alarm after injection). ``--'': not run or no alarm after injection.}\label{tab:s-delay}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{l*{8}{c}}
\toprule
 & \multicolumn{4}{c}{UNSW} & \multicolumn{4}{c}{CIC}\\
\cmidrule(lr){2-5}\cmidrule(lr){6-9}
 & \multicolumn{2}{c}{Level} & \multicolumn{2}{c}{Cluster} & \multicolumn{2}{c}{Level} & \multicolumn{2}{c}{Cluster}\\
Detector & After & Delay & After & Delay & After & Delay & After & Delay\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

rows = []
for nu in ("3", "5", "7", "10"):
    rows.append(" & ".join([f"$\\nu={nu}$" if False else nu, jn(f"qv.U.nom.{nu}"), jn(f"qv.U.cov.{nu}"), jn(f"qv.U.covn.{nu}"), jn(f"qv.U.covp.{nu}"),
                            jn(f"qv.C.cov.{nu}"), jn(f"qv.C.covn.{nu}"), jn(f"qv.C.covp.{nu}")]) + " \\\\")
w("tabS_cov.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Per-day threshold (repair 5): coverage, i.e.\ the mean over devices of the fraction of evaluated days on which the false-positive rate per minute is at most $\alpha$. Day rule, forward in time; pooled-minute threshold, forward in time; day rule on day-permuted data. Nominal coverage $\nu/(\nu+1)$ for $\nu$ reference days.}\label{tab:s-cov}
\begin{tabular}{lccccccc}
\toprule
 & & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC}\\
\cmidrule(lr){3-5}\cmidrule(lr){6-8}
$\nu$ & nominal & day rule & pooled & permuted & day rule & pooled & permuted\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

rows = []
for how, lab in (("0", "none"), ("a", "subtract day mean"), ("b", "standardize by day"), ("c", "rank within day")):
    cells = [lab]
    for c in ("U", "C"):
        for st in ("A", "D", "E"):
            cells.append(f"{jn(f'qd.{c}.{how}.{st}')}\\,({jn(f'qd.{c}.{how}.{st}.k')})")
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_diag.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Diagnostic (no gate): minute-level CTM on transformed scores, $\bar\pi$ ($k$). If day-to-day differences were only in location or scale, transformations (a) or (b) would remove the alarms.}\label{tab:s-diag}
\begin{tabular}{lcccccc}
\toprule
 & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
Transformation & A & D & E & A & D & E\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

rows = []
for L, lab in (("15", "15 min"), ("60", "60 min"), ("180", "180 min"), ("day", "1 day")):
    cells = [lab]
    for c in ("U", "C"):
        for st in ("A", "D", "E", "F"):
            cells.append(f"{jn(f'pa.{c}.{L}.{st}')}\\,({jn(f'pa.{c}.{L}.{st}.k')})")
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_blocks.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Block CTM (repairs 1--2): power martingale on conformal p-values of block means against blocks of the same phase in earlier days, $\bar\pi$ ($k$).}\label{tab:s-blocks}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{l*{8}{c}}
\toprule
 & \multicolumn{4}{c}{UNSW} & \multicolumn{4}{c}{CIC}\\
\cmidrule(lr){2-5}\cmidrule(lr){6-9}
Block & A & D & E & F & A & D & E & F\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}
""")



rows = []
for d in DET:
    cells = [DNAME[d]] + [f"{jn(f'n13.{DK[d]}.{st}')}\\,({jn(f'n13.{DK[d]}.{st}.k')})" for st in ("A", "D", "F", "E", "B")] + [jn(f"n13.{DK[d]}.EB")]
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_n13.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{UNSW without the \jn{d.UnswDegenNum} devices whose score is constant ($n=13$; sensitivity analysis named in the benchmark specification): $\bar\pi$ ($k$) by rung and the day-to-day component E$-$B.}\label{tab:s-n13}
\begin{tabular}{lcccccc}
\toprule
Detector & A & D & F & E & B & E$-$B\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")
rows = []
for d in DET:
    cells = [DNAME[d]]
    for c in ("U", "C", "S"):
        cells += [jn(f"dist.{c}.{DK[d]}.hi"), jn(f"dist.{c}.{DK[d]}.mid"), jn(f"dist.{c}.{DK[d]}.lo")]
    rows.append(" & ".join(cells) + " \\\\")
w("tabS_dist.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Distribution of $\pi_d$ over devices (series for CESNET) on background D: number with $\pi_d\ge\jn{c.dist_hi}$ (high), between (mid) and $\pi_d\le\jn{c.dist_lo}$ (low).}\label{tab:s-dist}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{l*{9}{c}}
\toprule
 & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC} & \multicolumn{3}{c}{CESNET}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}
Detector & high & mid & low & high & mid & low & high & mid & low\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
""")

# Supplement: specification history (from the hash files, the freeze records and the deviation logs)
# The two design specifications and their freeze records are not in the public package (see Table S1).
# When those files are absent, the hashes and times printed in the paper are used (SPEC_RECORDED below).
import re as _re
def _read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()
def _freeze(p, fname):
    t = _read(p)
    sha = _re.search(r"([0-9a-f]{64}) \*prereg/" + _re.escape(fname), t).group(1)
    # The freeze record labels the time with the Vietnamese word for "Time", "Th\u1eddi \u0111i\u1ec3m".
    tm = _re.search(r"Th\u1eddi \u0111i\u1ec3m: (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", t).group(1)
    return sha, tm
def _shafile(p):
    t = _read(p).strip().splitlines()
    sha = t[0].split()[0]
    m = _re.search(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", "\n".join(t))
    return sha, m.group(1)
def _ndev(p, pat):
    return len(_re.findall(pat, _read(p), flags=_re.M))
# Values as printed in Table S1, used only when a source file is not available (public package).
SPEC_RECORDED = {
    "v1": ("28799e76a363", "2026-11-22 12:00:25"), "v2": ("5e64723667a8", "2026-11-22 22:09:05"),
    "pilot": ("d473ea9ccc0e", "2026-12-10 08:19:29"), "q1p": ("2e2b2a71e351", "2026-12-12 15:19:17"),
    "bench": ("fbfaf7df9157", "2026-12-12 15:42:59"), "m1": ("a22bcf226da6", "2026-12-13 15:44:13"),
    "nA": 18, "nP": 6, "nQ": 1, "nB": 9, "nM": 4,
}
def _have(p):
    return os.path.exists(os.path.join(ROOT, p))
def _or(p, key, f, *a):
    if _have(p):
        return f(p, *a)
    print(f"note: {p} not available; using the value recorded in Table S1 ({key})")
    return SPEC_RECORDED[key]
H1 = _or("prereg/FREEZE.txt", "v1", _freeze, "PREREG_H15.md")
H2 = _or("prereg/FREEZE_v2.txt", "v2", _freeze, "PREREG_H15_v2.md")
HP = _or("P1/PILOT_SPEC_PA1_H15.sha256", "pilot", _shafile)
HQ = _or("P1/Q1P_SPEC_H15.sha256", "q1p", _shafile)
HB = _or("P4/BENCH_SPEC_H15.sha256", "bench", _shafile)
HM = _or("P1/M1_SPEC_H15.sha256", "m1", _shafile)
for h_, full in ((HB, BS["spec_sha256"]), (HM, M1G["meta"]["spec_sha256"]), (HQ, QG["spec_sha256"]), (HP, PA["spec_sha256"])):
    assert full.startswith(h_[0])  # the result file records the hash of its specification
nA = _or("prereg/AMENDMENT_LOG.md", "nA", _ndev, r"^\| *A\d+ ")
nP = _or("P1/PILOT_SPEC_PA1_DEVIATIONS.md", "nP", _ndev, r"^\| *D\d+ ")
nQ = _or("P1/Q1P_SPEC_DEVIATIONS.md", "nQ", _ndev, r"^\| *\d+ ")
nB = _or("P4/BENCH_SPEC_DEVIATIONS.md", "nB", _ndev, r"^\| *D\d+ ")
nM = _or("P1/M1_SPEC_DEVIATIONS.md", "nM", _ndev, r"^\| *\d+ ")
def _row(name, h, role, dev):
    return f"{name} & \\texttt{{{h[0][:12]}}} & {h[1]} & {role} & {dev}\\\\"
rows = [
    _row("Design specification v1 (UNSW)$^{*}$", H1, "pipeline, scores, surrogate streams", f"A1--A{nA} (one log for v1 and v2)"),
    _row("Design specification v2 (CIC)$^{*}$", H2, "CIC units, phase window, training days", "shared log"),
    _row("Pilot: block martingales", HP, "repairs 1--2; Section~S7", f"D1--D{nP}"),
    _row("Pilot: three repairs", HQ, "repairs 3--5; ICC; diagnostic", f"{nQ}"),
    _row("Benchmark", HB, "Tables~\\ref{M-tab:ladder}--\\ref{M-tab:pc}, Figures~\\ref{M-fig:overview}(b, c) and~\\ref{M-fig:ladder}, B1--B4", f"D1--D{nB}"),
    _row("Placebo pilot", HM, "Table~\\ref{M-tab:placebo}, Figure~\\ref{M-fig:placebo}, stopping rule (a)--(c)", f"{nM}"),
    _row("Post hoc addendum (English)", ("14a74e3c9698740bc2be0b408e9a296e2c9c80252f7ff3b45a09f6a0f8363434", "2026-12-14 07:00:09"), "Section~S8 (post hoc, sensitivity)", "1"),
]
w("tabS_history.tex", r"""\begin{table}[!htbp]
\centering\footnotesize
\caption{Specifications in time order. SHA-256 (leading twelve hexadecimal digits) of the specification file and the time at which the hash was recorded (UTC+7). Every result file records the hash of the specification it was produced under. $^{*}$Not part of the public package; available to editors and reviewers on request. The next four are public as English translations that state the SHA-256 of the hashed original; the post hoc addendum was written in English and is public, with one output file name replaced.}\label{tab:s-history}
\setlength{\tabcolsep}{3pt}
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}p{3.0cm}llp{4.2cm}p{2.0cm}@{}}
\toprule
Specification & SHA-256 & Hashed & Used here for & Deviations\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}}
\end{table}
""")

# ---------------- Supplement S8: post hoc and sensitivity analyses ----------------
def _tab(label, cap, colspec, head, body, resize=False):
    t = "\\begin{table}[!htbp]\n\\centering\\small\n\\caption{" + cap + "}\\label{" + label + "}\n\\setlength{\\tabcolsep}{3pt}\n"
    t += "\\begin{adjustbox}{max width=\\linewidth}\n\\begin{tabular}{" + colspec + "}\n\\toprule\n" + head + "\n\\midrule\n"
    t += "\n".join(body) + "\n\\bottomrule\n\\end{tabular}\n\\end{adjustbox}\n\\end{table}\n"
    return t


PH = []
PH.append(r"""\section{Post hoc and sensitivity analyses}\label{sup:posthoc}
The analyses in this section were specified after the benchmark and the placebo study, in a separate document hashed before they were computed (the post hoc addendum in Table~\ref{tab:s-history}, SHA-256 \texttt{""" + jn("r3.spec.sha") + r"""}\ldots). They are post hoc or sensitivity analyses; they change no hypothesis verdict, gate outcome or number reported in the benchmark and placebo tables.

\paragraph{Devices with constant scores.} On UNSW, \jn{r3.e1.ncon} devices sent no traffic during training. Their Isolation Forest returns the same score for every minute; the training standard deviation is a floating-point residue, so CUSUM standardizes every monitored minute to $z=\jn{r3.e1.cusum.z}$ and alarms \jn{r3.e1.cusum.alarms.const} times on each of these devices (\jn{r3.e1.cusum.apd.const} per day), which is \jn{r3.e1.cusum.share.pct}\,\% of all CUSUM alarms on UNSW stream A (\jn{r3.e1.cusum.apd.all} per device and day over all \jn{d.UnswN} devices, \jn{r3.e1.cusum.apd.n13} over the other \jn{r3.e1.nnc}). CUSUM's $\pi_d=1$ on these devices is therefore an artefact of the standardization, not a response to traffic. Because the injected shift is scaled by the variability of the device's scores, it has size zero on these devices: their After is 0 for every detector, and TDR$_W(4)$ on background D equals TDR$_W(0)$ (1 for CUSUM, 0 for the others). Hence After on UNSW is at most \jn{r3.e1.nnc}/\jn{d.UnswN} = \jn{r3.e1.ceiling} for any detector that holds the level, below the B3 threshold \jn{c.b3_power_thr}: B3 could not be violated on UNSW. Table~\ref{tab:s-ph-pc} repeats the positive control without them; the gate's $\tau_b$ without them was \jn{r3.e1.tau.lev} (level form) and \jn{r3.e1.tau.clu} (cluster form).
""")
body = []
for d in DET:
    body.append(" & ".join([DNAME[d]] + [jn(f"r3.e1.pc.{DK[d]}.{f}.{k}") for f in ("lev", "clu") for k in ("aft", "ear")]) + " \\\\")
PH.append(_tab("tab:s-ph-pc", r"Positive control at $\delta=4$ on UNSW without the \jn{r3.e1.ncon} devices with constant scores ($n=\jn{r3.e1.nnc}$): probability that the earliest alarm falls after (After) or before (Early) the injection point, background D.",
               "lcccc", r" & \multicolumn{2}{c}{Level shift} & \multicolumn{2}{c}{Cluster}\\ \cmidrule(lr){2-3}\cmidrule(lr){4-5} Detector & After & Early & After & Early\\", body, resize=False))
PH.append(r"""
\paragraph{Mechanism (b): standardization and calibration.} Table~\ref{tab:s-ph-cal} gives, for CUSUM and KSWIN, the benchmark values next to three post hoc variants with \jn{r3.e2.R} replications per surrogate (benchmark seeds for the rerun with other thresholds): CUSUM standardized by the mean and standard deviation of the stream it monitors (``own''); CUSUM with the threshold set to the 95\,\% quantile of its maximum statistic over 200 bootstrap resamples of the device's training scores (``empirical $h$''; median over devices \jn{r3.e4.U.hmed}, \jn{r3.e4.C.hmed} and \jn{r3.e4.S.hmed} against Siegmund's \jn{c.cusum_h_UNSW}, \jn{c.cusum_h_CIC} and \jn{c.cusum_h_CESNET}); and KSWIN with its per-step level divided by the number $N$ of monitored points (critical count \jn{r3.e4.U.kcrit} on UNSW instead of \jn{r3.e4.U.kcritdef}). A further variant B$^{*}$ shuffles training and monitored minutes together, so the training days no longer differ from the monitored ones: CUSUM had $\bar\pi$ \jn{r3.e2.U.CUSUMBstar}, \jn{r3.e2.C.CUSUMBstar} and \jn{r3.e2.S.CUSUMBstar} on B$^{*}$ against \jn{r3.e2.U.CUSUMB}, \jn{r3.e2.C.CUSUMB} and \jn{r3.e2.S.CUSUMB} on B in this rerun, and the day-block CTM \jn{r3.e2.U.CTMdayBstar}, \jn{r3.e2.C.CTMdayBstar} and \jn{r3.e2.S.CTMdayBstar} against \jn{r3.e2.U.CTMdayB}, \jn{r3.e2.C.CTMdayB} and \jn{r3.e2.S.CTMdayB}. Without the \jn{r3.e2.U.nzero} constant UNSW devices, own-standardized CUSUM had $\bar\pi^B=\jn{r3.e2.U.CUSUMownB.nz}$ and B$^{*}$ \jn{r3.e2.U.CUSUMBstar.nz}.
""")
body = []
rowsdef = [("CUSUM, benchmark", lambda c, st: jn(f"t1.{c}.CUSUM.{st}")),
           ("CUSUM, own $\\mu,\\sigma$", lambda c, st: jn(f"r3.e2.{c}.CUSUMown{st}")),
           ("CUSUM, empirical $h$", lambda c, st: jn(f"r3.e4.{c}.CUSUMemp.{st}")),
           ("KSWIN, benchmark", lambda c, st: jn(f"t1.{c}.KSWIN.{st}")),
           ("KSWIN, level $\\alpha/N$", lambda c, st: jn(f"r3.e4.{c}.KSWINaN.{st}"))]
for nm, fn in rowsdef:
    body.append(" & ".join([nm] + [fn(c, st) for c in ("U", "C", "S") for st in ("A", "D", "F", "E", "B")]) + " \\\\")
PH.append(_tab("tab:s-ph-cal", r"Mean alarm probability $\bar\pi$ of CUSUM and KSWIN by rung: benchmark settings and post hoc variants (see text).",
               "l*{15}{c}", r" & \multicolumn{5}{c}{UNSW} & \multicolumn{5}{c}{CIC} & \multicolumn{5}{c}{CESNET}\\ \cmidrule(lr){2-6}\cmidrule(lr){7-11}\cmidrule(lr){12-16} Variant & A & D & F & E & B & A & D & F & E & B & A & D & F & E & B\\", body))
if R3_:
    PH.append(r"""
    \paragraph{Nested surrogates.} The rungs F and E of the benchmark are applied to the real order of days, whereas D permutes days, so D$-$F mixes phase alignment with the order of days. Table~\ref{tab:s-ph-nest} applies the rotation and the within-day shuffle to a day permutation instead (F$\circ$D and E$\circ$D; \jn{r3.e3.R.U}, \jn{r3.e3.R.C} and \jn{r3.e3.R.S} replications), which gives nested components D$-$F$\circ$D (phase alignment), F$\circ$D$-$E$\circ$D (short-range dependence) and E$\circ$D$-$B (differences between days).
    """)
    body = []
    for d in DET:
        cells = [DNAME[d]]
        for c in ("U", "C", "S"):
            cells += [jn(f"r3.e3.{c}.{DK[d]}.EoDmB"), jn(f"r3.e3.{c}.{DK[d]}.FoDmEoD"), jn(f"r3.e3.{c}.{DK[d]}.DmFoD")]
        body.append(" & ".join(cells) + " \\\\")
    PH.append(_tab("tab:s-ph-nest", r"Components of $\bar\pi$ from nested surrogates: E$\circ$D$-$B (between days), F$\circ$D$-$E$\circ$D (within-day dependence) and D$-$F$\circ$D (phase alignment).",
                   "l*{9}{c}", r" & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC} & \multicolumn{3}{c}{CESNET}\\ \cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10} Detector & E$\circ$D$-$B & F$\circ$D$-$E$\circ$D & D$-$F$\circ$D & E$\circ$D$-$B & F$\circ$D$-$E$\circ$D & D$-$F$\circ$D & E$\circ$D$-$B & F$\circ$D$-$E$\circ$D & D$-$F$\circ$D\\", body))
PH.append(r"""
\paragraph{The real stream A.} The benchmark ran stream A once, so $\pi_d^A$ is 0 or 1 for every device. Table~\ref{tab:s-ph-A} gives 95\,\% Clopper--Pearson intervals for $\bar\pi^A$ and, for the three randomized detectors, the mean over \jn{r3.e5.R} reruns of stream A with other seeds (the deterministic detectors give the same value every time). A bootstrap over devices (2000 resamples) of the gate's Kendall $\tau_b$ gave 95\,\% intervals \jn{r3.e6.tau.U.lo}--\jn{r3.e6.tau.U.hi} on UNSW and \jn{r3.e6.tau.C.lo}--\jn{r3.e6.tau.C.hi} on CIC; the share of resamples with $\tau_b>\jn{c.gate_c_thr}$ was \jn{r3.e6.tau.U.share} and \jn{r3.e6.tau.C.share}.
""")
body = []
for d in DET:
    cells = [DNAME[d]]
    for c in ("U", "C"):
        cells += [jn(f"t1.{c}.{DK[d]}.A"), f"{jn(f'r3.e6.cp.{c}.{DK[d]}.lo')}--{jn(f'r3.e6.cp.{c}.{DK[d]}.hi')}", jn(f"r3.e5.{c}.{DK[d]}.A")]
    body.append(" & ".join(cells) + " \\\\")
PH.append(_tab("tab:s-ph-A", r"Real stream A: $\bar\pi^A$ of the benchmark (single run), its 95\,\% Clopper--Pearson interval, and the mean over \jn{r3.e5.R} reruns with other seeds.",
               "l*{6}{c}", r" & \multicolumn{3}{c}{UNSW} & \multicolumn{3}{c}{CIC}\\ \cmidrule(lr){2-4}\cmidrule(lr){5-7} Detector & Benchmark & 95\,\% CI & Mean of reruns & Benchmark & 95\,\% CI & Mean of reruns\\", body))
PH.append(r"""
\paragraph{Window length and the real stream in the placebo control.} Table~\ref{tab:s-ph-W} recomputes the placebo detection rate TDR$_W(0)$ from the stored alarm times with windows of one hour, six hours and one day, on backgrounds D and B of the placebo pilot and on the real stream A (reruns above, injection point at the start of monitoring day \jn{c.pc_start_day}). On CIC the daily window has six hours, so the 6\,h and one-day columns coincide.
""")
body = []
for c, nm in (("U", "UNSW"), ("C", "CIC")):
    body.append(f"\\multicolumn{{10}}{{l}}{{\\emph{{{nm}}}}}\\\\")
    for d in DET:
        cells = [DNAME[d]]
        for b in ("A", "D", "B"):
            for ww in ("60", "360", "1d"):
                cells.append(jn(f"r3.e5.{c}.{DK[d]}.tdr.{ww}") if b == "A" else jn(f"r3.e5.{c}.{DK[d]}.{b}.0.{ww}"))
        body.append(" & ".join(cells) + " \\\\")
PH.append(_tab("tab:s-ph-W", r"Placebo detection rate TDR$_W(0)$ for windows $W$ of 1\,h, 6\,h and one day, on the real stream A and on backgrounds D and B.",
               "l*{9}{c}", r" & \multicolumn{3}{c}{A (real)} & \multicolumn{3}{c}{D} & \multicolumn{3}{c}{B}\\ \cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10} Detector & 1\,h & 6\,h & 1 day & 1\,h & 6\,h & 1 day & 1\,h & 6\,h & 1 day\\", body))
with open(os.path.join(OUT, "sup_posthoc.tex"), "w", encoding="utf-8") as f:
    f.write("\n".join(PH))

print(f"wrote {len(V)} keys to numbers_main.tex and tables to {TAB}")
