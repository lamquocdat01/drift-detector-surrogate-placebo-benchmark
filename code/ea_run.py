"""E-A extension run (specs/EA_SPEC_EN.md): surrogate ladder A/D/E/B on public streams, 0/1 prequential error
of a default Hoeffding tree, monitored by the eight detectors of the paper.

Usage: python -I ea_run.py [check | PM25 BIKE METRO]
  check : the pre-run check of spec section 9 (run_full reduced to first alarms == bench_lib.run_all)
Environment: H15_EA_DATA (prepared streams), H15_EA_CACHE (per-task parts), EA_WORKERS (processes).
Writes results/ea/ea_raw_<stream>.npz and results/ea/ea_run_meta.json.
"""
import os, sys, json, time, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "..", "results", "ea")
CACHE = os.environ.get("H15_EA_CACHE", os.path.join(HERE, "..", "data", "streams_EA", "parts"))
SEED = 20261220; R = 200; SEG_DAYS = 60; WARM = 30; REF = (15, 30); MON14 = 14
CODE = {"PM25": 1, "BIKE": 2, "METRO": 3}
DETS = ["ADWIN", "KSWIN", "PageHinkley", "HDDM_A", "HDDM_W", "CUSUM", "CTM_power", "CTM_day"]
_D = {}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def stream(name):
    if name not in _D:
        import ea_data
        f, y, d = ea_data.load(name); _D[name] = (f, y, d)
    return _D[name]


def n_segments(name):
    return (len(stream(name)[1]) // 24) // SEG_DAYS


def prequential(feats, y, order):
    """0/1 error of a new default Hoeffding tree visiting rows in `order` (test, then train)."""
    from river import tree
    m = tree.HoeffdingTreeClassifier(); e = np.empty(order.size)
    for i, j in enumerate(order):
        p = m.predict_one(feats[j]); yy = int(y[j])
        e[i] = 0.0 if (p is not None and int(p) == yy) else 1.0
        m.learn_one(feats[j], yy)
    return e


def task(args):
    """(stream, segment, rung). Returns dict: det -> object array of alarm-time arrays (main), det|14 -> (S14)."""
    import bench_lib as B, m1_lib
    from h15lib import make_stream
    name, s, k = args; feats, y, _ = stream(name); c = CODE[name]
    base = s * SEG_DAYS * 24
    idx = (base + np.arange(SEG_DAYS * 24)).reshape(SEG_DAYS, 24).astype(float)
    h720, h336 = B.cusum_h(720), B.cusum_h(MON14 * 24)
    nrun = 1 if k == "A" else R
    out = {d: [] for d in DETS}; out.update({f"{d}|14": [] for d in DETS}); err_mean = []
    for r in range(nrun):
        rng = np.random.default_rng([SEED, c, ord(k), s, r])
        order = make_stream(idx, k, rng).ravel().astype(np.int64)
        E = prequential(feats, y, order).reshape(SEG_DAYS, 24)
        Str, Sg = E[REF[0]:REF[1]], E[WARM:]
        ks = 0 if k == "A" else r
        res = m1_lib.run_full(Str, Sg, "A", rng, ks, h720, 1)
        for d in DETS: out[d].append(res[d])
        rng14 = np.random.default_rng([SEED, c, ord(k), s, r, 14])
        res14 = m1_lib.run_full(Str, Sg[:MON14], "A", rng14, ks, h336, 1)
        for d in DETS: out[f"{d}|14"].append(res14[d])
        err_mean.append([E[:WARM].mean(), Sg.mean()])
    o = {key: np.array(v + [None], dtype=object)[:-1] for key, v in out.items()}
    o["err_mean"] = np.array(err_mean)
    return args, o


def check():
    """Spec section 9: run_full reduced to (count, first day, first point) must equal bench_lib.run_all."""
    import bench_lib as B, m1_lib
    g = np.random.default_rng(99); ok = 0
    for i in range(5):
        p = g.uniform(.1, .4)
        Str = (g.random((15, 24)) < p).astype(float); Sg = (g.random((30, 24)) < p).astype(float)
        if i % 2: Sg[10:] = (g.random((20, 24)) < p + .3).astype(float)
        h = B.cusum_h(720)
        a = B.run_all(Str, Sg, "A", np.random.default_rng([7, i]), i, h, 1)
        b = m1_lib.run_full(Str, Sg, "A", np.random.default_rng([7, i]), i, h, 1)
        same = all(tuple(a[d]) == m1_lib.first_tuple(b[d], 24) for d in DETS)
        ok += same
    print(f"check: {ok}/5 synthetic streams identical"); return ok == 5


def main(names):
    from multiprocessing import Pool
    os.makedirs(RES, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    t0 = time.time()
    tasks = [(n, s, k) for n in names for s in range(n_segments(n)) for k in "DEBA"]
    pf = lambda a: os.path.join(CACHE, "_".join(map(str, a)) + ".npz")
    res = {}
    for a in tasks:
        if os.path.exists(pf(a)):
            z = np.load(pf(a), allow_pickle=True); res[a] = {q: z[q] for q in z.files}
    todo = [a for a in tasks if a not in res]
    print(f"{len(tasks)} tasks, cached {len(res)}, to run {len(todo)}", flush=True)
    with Pool(int(os.environ.get("EA_WORKERS", "7"))) as pool:
        for i, (a, o) in enumerate(pool.imap_unordered(task, todo, chunksize=1)):
            np.savez_compressed(pf(a), **o); res[a] = o
            if i == max(1, len(todo) // 10):
                el = time.time() - t0; proj = el / (i + 1) * len(todo) / 3600
                print(f"[budget] {i+1}/{len(todo)} after {el:.0f}s, projected wall {proj:.2f} h", flush=True)
                if proj > 20: print("STOP: projected wall time > 20 h (spec section 9)"); pool.terminate(); return
            if i % 40 == 0: print(f"[{time.time()-t0:6.0f}s] {i+1}/{len(todo)} {a}", flush=True)
    for n in names:
        arr = {}
        for (n2, s, k), o in res.items():
            if n2 == n:
                for q, v in o.items(): arr[f"{s}|{k}|{q}"] = v
        np.savez_compressed(os.path.join(RES, f"ea_raw_{n}.npz"), **arr)
    import river
    meta = {"spec_sha256": "3585203945f31398c15647edd35b0b97afa62af7acbb7b2eb9d9cdc0717fe512",
            "code_sha256": {f: sha(os.path.join(HERE, f)) for f in ("ea_data.py", "ea_run.py", "m1_lib.py", "bench_lib.py", "h15lib.py", "pa1_pilot.py")},
            "prepared_info": json.load(open(os.path.join(os.environ.get("H15_EA_DATA", os.path.join(HERE, "..", "data", "streams_EA")), "prepared", "prepared_info.json"))),
            "river": river.__version__, "numpy": np.__version__, "python": sys.version.split()[0],
            "seed": SEED, "R": R, "segments": {n: n_segments(n) for n in names},
            "wall_s": round(time.time() - t0, 1), "finished": time.strftime("%Y-%m-%d %H:%M:%S %z")}
    json.dump(meta, open(os.path.join(RES, "ea_run_meta.json"), "w"), indent=1)
    print("done", meta["wall_s"], "s", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a == ["check"]:
        sys.exit(0 if check() else 1)
    import ea_data
    missing = [n for n in (a or ["PM25", "BIKE", "METRO"]) if not os.path.exists(os.path.join(ea_data.OUT, f"{n}.npz"))]
    if missing:
        sys.exit(f"STOP: prepared stream(s) not found in {ea_data.OUT}: {', '.join(missing)}. Download the UCI files (README.md, section 'Extension') and run ea_data.py first.")
    if not check():
        print("STOP: pre-run check failed"); sys.exit(1)
    main(a or ["PM25", "BIKE", "METRO"])
