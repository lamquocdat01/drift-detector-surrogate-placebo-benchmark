"""E-A extension summary (specs/EA_SPEC_EN.md sections 5-8). Reads results/ea/ea_raw_<stream>.npz.
Writes results/ea/ea_summary.json (all quantities, with CIs and the reading of section 7) and P5/numbers_ea.json
(flat keys for the manuscript; each value names its source in ea_summary.json). No detector is run here.
"""
import os, sys, json, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from h15lib import cp  # noqa: E402
RES = os.path.join(HERE, "..", "results", "ea"); P5 = os.path.join(HERE, "..", "P5")
STREAMS = ["PM25", "BIKE", "METRO"]
DETS = ["ADWIN", "KSWIN", "PageHinkley", "HDDM_A", "HDDM_W", "CUSUM", "CTM_power", "CTM_day"]
DAYGRP = ["ADWIN", "PageHinkley", "HDDM_A", "CTM_power"]
NB = 2000; MON = {"": 720, "|14": 336}; PLC = (48, 72); THR = 0.15


def r4(x):
    return None if x is None else round(float(x), 4)


def boot(v, idx):
    """Mean over segments and percentile 95 % CI from the shared resample index matrix."""
    v = np.asarray(v, float); b = v[idx].mean(axis=1)
    return {"est": r4(v.mean()), "ci": [r4(np.percentile(b, 2.5)), r4(np.percentile(b, 97.5))]}


def per_seg(z, s, k, key, f):
    return float(np.mean([f(t) for t in z[f"{s}|{k}|{key}"]]))


def main():
    out = {"spec_sha256": "3585203945f31398c15647edd35b0b97afa62af7acbb7b2eb9d9cdc0717fe512",
           "raw_sha256": {}, "streams": {}}
    for st in STREAMS:
        p = os.path.join(RES, f"ea_raw_{st}.npz"); out["raw_sha256"][st] = hashlib.sha256(open(p, "rb").read()).hexdigest()
        z = np.load(p, allow_pickle=True)
        nseg = 1 + max(int(q.split("|")[0]) for q in z.files)
        idx = np.random.default_rng(0).integers(0, nseg, (NB, nseg))
        S = {"n_segments": nseg, "err": {}}
        for k in "ADEB":
            e = np.array([z[f"{s}|{k}|err_mean"].mean(axis=0) for s in range(nseg)])
            S["err"][k] = {"warmup": r4(e[:, 0].mean()), "monitoring": r4(e[:, 1].mean())}
        for d in DETS:
            D = {}
            for suf, N in MON.items():
                key = d + suf; blk = {}
                anyal = {k: [per_seg(z, s, k, key, lambda t: t.size > 0) for s in range(nseg)] for k in "ADEB"}
                lam = {k: [per_seg(z, s, k, key, lambda t: 1000.0 * t.size / N) for s in range(nseg)] for k in "ADEB"}
                ka = int(sum(anyal["A"])); lo, hi = cp(ka, nseg)
                blk["A"] = {"k": ka, "n": nseg, "rate": r4(ka / nseg), "ci": [r4(lo), r4(hi)], "lam": r4(np.mean(lam["A"]))}
                for k in "DEB":
                    blk[k] = dict(boot(anyal[k], idx), lam=boot(lam[k], idx))
                for a, b in (("D", "B"), ("E", "B"), ("D", "E")):
                    blk[f"{a}-{b}"] = boot(np.subtract(anyal[a], anyal[b]), idx)
                    blk[f"lam {a}-{b}"] = boot(np.subtract(lam[a], lam[b]), idx)
                if suf == "":
                    inwin = lambda t: bool(((t >= PLC[0]) & (t < PLC[1])).any())
                    pl = {k: [per_seg(z, s, k, key, inwin) for s in range(nseg)] for k in "DB"}
                    blk["placebo"] = {"D": boot(pl["D"], idx), "B": boot(pl["B"], idx), "D-B": boot(np.subtract(pl["D"], pl["B"]), idx)}
                D["main" if suf == "" else "S14"] = blk
            S[d] = D
        cnt = [d for d in DAYGRP if S[d]["main"]["D-B"]["est"] >= THR and S[d]["main"]["D-B"]["ci"][0] > 0]
        S["reading"] = {"day_group_meeting": cnt, "count": len(cnt), "stream_repeats": len(cnt) >= 3}
        out["streams"][st] = S
    rep = [st for st in STREAMS if out["streams"][st]["reading"]["stream_repeats"]]
    out["reading"] = {"rule": "R-repeat if >= 3 of {ADWIN, PageHinkley, HDDM_A, CTM_power} have pi(D) - pi(B) >= 0.15 with CI lower bound > 0, on >= 2 of 3 streams",
                      "streams_repeating": rep, "verdict": "R-repeat" if len(rep) >= 2 else "R-null"}
    json.dump(out, open(os.path.join(RES, "ea_summary.json"), "w"), indent=1)
    # flat numbers for the manuscript
    num = {"_source": "results/ea/ea_summary.json", "verdict": out["reading"]["verdict"], "n_streams_repeating": len(rep)}
    for st in STREAMS:
        S = out["streams"][st]; num[f"{st}.nseg"] = S["n_segments"]
        for d in DETS:
            m = S[d]["main"]
            num[f"{st}.{d}.A"] = m["A"]["rate"]
            for k in "DEB": num[f"{st}.{d}.{k}"] = m[k]["est"]
            for c in ("D-B", "E-B"):
                num[f"{st}.{d}.{c}"] = m[c]["est"]; num[f"{st}.{d}.{c}.lo"] = m[c]["ci"][0]; num[f"{st}.{d}.{c}.hi"] = m[c]["ci"][1]
            for k in ("D", "B", "D-B"): num[f"{st}.{d}.plc.{k}"] = m["placebo"][k]["est"]
            num[f"{st}.{d}.S14.D-B"] = S[d]["S14"]["D-B"]["est"]
        num[f"{st}.daygroup.count"] = S["reading"]["count"]
    json.dump(num, open(os.path.join(P5, "numbers_ea.json"), "w"), indent=1)
    print(json.dumps(out["reading"], indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
