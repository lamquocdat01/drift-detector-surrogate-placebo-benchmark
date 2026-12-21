"""Figures 1-3 of the paper, drawn from the stored result files (no number is computed beyond reading).

Fig1.pdf  (a) schematic of the surrogate ladder; (b, c) mean alarm probability on the real stream A and on the fully
          shuffled stream B, from P4/numbers_bench.json.
Fig2.pdf  mean alarm probability on every rung of the ladder, from P4/numbers_bench.json.
Fig3.pdf  placebo control: probability of an alarm within one day of the injection point against the size of a level
          shift, from P1/numbers_m1.json.

Widths: 174 mm (Fig1, Fig3) and 84 mm (Fig2). All lettering is 9 pt (rung letters 10 pt bold), so it stays above 8 pt
when the figures are set at a text width of 160 mm or a column width of 76 mm.
Writes to the folder given as first argument (default: $PAPER_DIR/fig, PAPER_DIR default <repository>/manuscript).
"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                      os.path.join(os.environ.get("PAPER_DIR", os.path.join(ROOT, "manuscript")), "fig"))
os.makedirs(OUT, exist_ok=True)
MM = 1 / 25.4
FS = 9
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": FS, "axes.titlesize": FS, "axes.labelsize": FS, "xtick.labelsize": FS,
                     "ytick.labelsize": FS, "legend.fontsize": FS, "pdf.fonttype": 42, "axes.linewidth": 0.6})
SHORT = {"ADWIN": "ADWIN", "KSWIN": "KSWIN", "PageHinkley": "PH", "HDDM_A": "HDDM-A", "HDDM_W": "HDDM-W",
         "CUSUM": "CUSUM", "CTM_power": "CTM", "CTM_day": "CTM-day"}
ALPHA = 0.05
NB = json.load(open(os.path.join(ROOT, "P4", "numbers_bench.json"), encoding="utf-8"))["table1"]
M = json.load(open(os.path.join(ROOT, "P1", "numbers_m1.json"), encoding="utf-8"))["table_m1"]


def fig1():
    dets = ["ADWIN", "PageHinkley", "HDDM_A", "CTM_power", "KSWIN", "CUSUM", "HDDM_W", "CTM_day"]
    fig = plt.figure(figsize=(174 * MM, 104 * MM))
    ax0 = fig.add_axes([0.01, 0.66, 0.98, 0.33])
    ax0.set_xlim(0, 10); ax0.set_ylim(0, 2.6); ax0.axis("off")
    rungs = [("A", "real stream", "keeps all"), ("D", "permute days", "no day order"), ("F", "rotate days", "no phase"),
             ("E", "shuffle in day", "no order in day"), ("B", "shuffle all", "no day effects")]
    for i, (r, t1, t2) in enumerate(rungs):
        x = 0.05 + i * 2.0
        ax0.add_patch(FancyBboxPatch((x, 0.1), 1.8, 1.5, boxstyle="round,pad=0.02", fc="white" if i else "0.9",
                                     ec="black", lw=0.8))
        ax0.text(x + 0.9, 1.32, r, ha="center", va="center", fontsize=10, weight="bold")
        ax0.text(x + 0.9, 0.83, t1, ha="center", va="center")
        ax0.text(x + 0.9, 0.37, t2, ha="center", va="center", style="italic")
    # bracket over D..B: four surrogates, each made directly from A (parallel, not nested)
    ax0.plot([2.05, 2.05, 9.85, 9.85], [1.7, 1.85, 1.85, 1.7], color="black", lw=0.8)
    ax0.text(5.95, 2.08, "four surrogates of A, each made directly from A", ha="center", va="center")
    ax0.text(0.03, 2.4, "(a) Surrogate ladder", ha="left", va="center")
    xs = range(len(dets)); w = 0.38
    for j, ds in enumerate(("UNSW", "CIC")):
        ax = fig.add_axes([0.085 + j * 0.465, 0.235, 0.44, 0.345])
        a = [NB[ds][d]["A"]["mean_pi"] for d in dets]
        b = [NB[ds][d]["B"]["mean_pi"] for d in dets]
        ax.bar([x - w / 2 for x in xs], a, w, color="0.25", label="real stream A")
        ax.bar([x + w / 2 for x in xs], b, w, color="white", edgecolor="black", lw=0.7, label="full shuffle B")
        # mark bars of height zero so that an empty bar is visible
        for x, v in zip(xs, b):
            if v < 0.005:
                ax.plot([x, x + w], [0.006, 0.006], color="black", lw=1.2)
        ax.axhline(ALPHA, color="0.4", lw=0.8, ls="--")
        ax.set_xticks(list(xs)); ax.set_xticklabels([SHORT[d] for d in dets], rotation=40, ha="right", rotation_mode="anchor")
        ax.set_ylim(0, 1.22); ax.set_yticks([0, .25, .5, .75, 1.0])
        for v in (3.5, 5.5):
            ax.axvline(v, color="0.6", lw=0.6)
        for x, t in ((1.5, "mechanism (a)"), (4.5, "(b)"), (6.5, "quiet")):
            ax.text(x, 1.1, t, ha="center", va="center")
        ax.set_title(f"({'bc'[j]}) {ds}", loc="left", pad=3)
        if j == 0:
            ax.set_ylabel("mean alarm probability")
        else:
            ax.set_yticklabels([])
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, borderaxespad=0.1)
    fig.savefig(os.path.join(OUT, "Fig1.pdf")); plt.close(fig)


DETS = ["ADWIN", "KSWIN", "PageHinkley", "HDDM_A", "HDDM_W", "CUSUM", "CTM_power", "CTM_day"]


def fig2():
    streams = ("A", "D", "F", "E", "B")
    styles = [("-", "o"), ("--", "s"), (":", "^"), ("-.", "v"), ("-", "D"), ("--", "x"), (":", "*"), ("-.", "P")]
    fig, axs = plt.subplots(2, 1, figsize=(84 * MM, 140 * MM), sharex=True)
    for ax, ds in zip(axs, ("UNSW", "CIC")):
        for (ls, mk), d in zip(styles, DETS):
            ax.plot(range(5), [NB[ds][d][s]["mean_pi"] for s in streams], color="black", ls=ls, marker=mk, ms=4.5, lw=0.9,
                    label=SHORT[d])
        ax.axhline(ALPHA, color="gray", lw=.8); ax.set_xticks(range(5)); ax.set_xticklabels(list(streams))
        ax.set_title(ds, pad=3); ax.set_ylabel("mean alarm probability")
    axs[1].set_xlabel("surrogate rung")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, handlelength=2.6, columnspacing=1.0, borderaxespad=0.1)
    fig.tight_layout(pad=0.3, h_pad=0.8, rect=(0, 0.10, 1, 1))
    fig.savefig(os.path.join(OUT, "Fig2.pdf")); plt.close(fig)


def fig3():
    deltas = (0, 1, 2, 4)
    fig, axs = plt.subplots(2, 4, figsize=(174 * MM, 105 * MM), sharex=True, sharey=True)
    for ax, d in zip(axs.ravel(), DETS):
        for ds, mk in (("UNSW", "o"), ("CIC", "s")):
            for b, ls in (("D", "-"), ("B", "--")):
                ax.plot(deltas, [M[ds][d][b]["level"]["TDR"][str(x)] for x in deltas], color="black", ls=ls, marker=mk, ms=4,
                        lw=0.9, mfc="black" if b == "D" else "white", label=f"{ds}, background {b}")
        ax.set_title(SHORT[d], pad=3); ax.set_xticks(deltas); ax.set_ylim(-0.03, 1.03)
    for ax in axs[1]:
        ax.set_xlabel("shift size \u03b4 (\u03c3)")
    for ax in axs[:, 0]:
        ax.set_ylabel("P(alarm within one day)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, borderaxespad=0.1)
    fig.tight_layout(pad=0.3, w_pad=0.8, h_pad=0.8, rect=(0, 0.06, 1, 1))
    fig.savefig(os.path.join(OUT, "Fig3.pdf")); plt.close(fig)


fig1(); fig2(); fig3()
print("wrote Fig1.pdf, Fig2.pdf, Fig3.pdf to", OUT)
