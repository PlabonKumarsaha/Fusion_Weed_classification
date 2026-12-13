"""
RES616 Assessment 1, Figure 4: prototyping the commercial offer at rising fidelity. Fidelity levels and the three test
outcomes follow the Week 3 slides (Lal, 2026, slides 3 and 28); content comes from Figures 3 and 5 and Table 2 of the plan.

    .venv/bin/python paper/res616/fig4_commercial_prototype.py   ->  paper/res616/fig4_commercial_prototype.png
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams["font.family"] = "Arial"
INK, LAB = "#1F2937", {"Build": "#1F3864", "Test": "#7A4B00", "Decide": "#0F5C4D", "My leadership": "#A61C1C"}
CARDS = [
    ("Prototype 1: Paper strategies", "Low fidelity · built for this plan", "#64748B", [
        ("Build", ["Four strategies written out: paid API,", "licensed on-device models, platform", "integration, open source"]),
        ("Test", ["Walked through four personas, two of", "them negative (Figure 5)"]),
        ("Decide", ["Which strategies deserve a mock-up;", "reactions remain hypotheses"]),
        ("My leadership", ["Frame the options; seek out objections"])]),
    ("Prototype 2: API mock-up", "High fidelity, digital · Nov 2026 – May 2027", "#2F5597", [
        ("Build", ["I build a mock-up showing what the", "identification API returns for a weed", "image, with honest benchmarks"]),
        ("Test", ["Pitch on 29 Nov 2026; 15 interviews with", "firms, growers and funders"]),
        ("Decide", ["One strategy, a combination, or a new", "one (Lal, 2026, slide 28)"]),
        ("My leadership", ["Interview them myself; follow the evidence"])]),
    ("Prototype 3: Working pilot", "High fidelity, working code · 2028 – 2029", "#1B7F6B", [
        ("Build", ["Working software from validated models;", "two engineers and a marketer join", "once funded"]),
        ("Test", ["One pilot with a robotics or irrigation", "firm: its own field images and latency"]),
        ("Decide", ["Whether the offer earns revenue or", "investment, or must change"]),
        ("My leadership", ["Delegate outcomes, not methods"])]),
]
W, H = 18.0, 6.75
fig, ax = plt.subplots(figsize=(W * 0.72, (H - 0.6) * 0.72)); ax.set_xlim(0, W); ax.set_ylim(0.6, H); ax.axis("off")
cw, gap, top, bottom = 5.75, 0.2, 6.65, 1.4
for i, (title, sub, col, rows) in enumerate(CARDS):
    x = 0.1 + i * (cw + gap)
    clip = FancyBboxPatch((x, bottom), cw, top - bottom, boxstyle="round,pad=0,rounding_size=0.14", fc="white", ec=col, lw=2.2)
    ax.add_patch(clip)
    head = Rectangle((x, top - 0.95), cw, 0.95, fc=col, ec="none"); ax.add_patch(head); head.set_clip_path(clip)
    ax.text(x + 0.2, top - 0.34, title, color="white", fontsize=12.5, weight="bold", va="center")
    ax.text(x + 0.2, top - 0.70, sub, color="#EEF2F7", fontsize=10, va="center")
    y = top - 1.2
    for lab, lines in rows:
        ax.text(x + 0.2, y, lab + ":", color=LAB[lab], fontsize=10.5, weight="bold", va="top"); y -= 0.32
        for ln in lines:
            ax.text(x + 0.2, y, ln, color=INK, fontsize=10.5, va="top"); y -= 0.30
        y -= 0.10
ax.add_patch(FancyBboxPatch((2.2, 0.7), 13.6, 0.5, boxstyle="round,pad=0,rounding_size=0.25", fc="#EEF1F5", ec="none"))
ax.text(9.0, 0.95, "Build the offer  →  test it with real people  →  decide from the results  →  revise the next prototype",
        ha="center", va="center", fontsize=11.5, color=INK)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig4_commercial_prototype.png")
plt.savefig(out, dpi=200, bbox_inches="tight", pad_inches=0.05); print("saved", out)
