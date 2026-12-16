"""The two figures of the example, drawn from results/. Run analysis.py first."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
C = {"low light": "#4C6A92", "high light": "#E08A00", "gain": "#2F7D5B"}
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlesize": 9})


def read(name):
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


def number(item, key):
    n = read("numbers")
    return float(n[(n.item_id == item) & (n.key == key)].value.iloc[0])


def save(fig, name):
    fig.tight_layout(w_pad=3)
    fig.savefig(ROOT / "viewer" / "panels" / f"{name}.png", dpi=220)


fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.2))
q = read("growth-curve")
for li, g in q.groupby("light"):
    a.fill_between(g.day, g["0.25"], g["0.75"], color=C[li], alpha=0.18, lw=0)
    a.plot(g.day, g["0.5"], "o-", color=C[li], label=li.capitalize())
a.set(title="a  Growth over four weeks", xlabel="Day", ylabel="Height (cm)", ylim=(0, 50), xticks=[0, 7, 14, 21, 28]); a.legend(frameon=False)
f = read("final-height")
for k, li in enumerate(("low light", "high light")):
    y = f[f.light == li].height_cm
    b.scatter(k + np.random.default_rng(k).uniform(-0.16, 0.16, len(y)), y, color=C[li], s=16, alpha=0.85)
    b.plot([k - 0.27, k + 0.27], [y.median()] * 2, color="black", lw=2)
p = number("final-height", "P, permutation within blocks")
b.text(0.5, 54, "P < 0.001" if p < 0.001 else f"P = {p:.3f}", ha="center", weight="bold")
b.set(title="b  Height at the end", ylabel="Height on day 28 (cm)", ylim=(15, 57), xlim=(-0.6, 1.6), xticks=[0, 1]); b.set_xticklabels(["Low light", "High light"])
save(fig, "Fig1")

fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.2))
t = read("chlorophyll-height")
for li in ("low light", "high light"):
    g = t[t.light == li]
    a.scatter(g.height_cm, g.chlorophyll, color=C[li], s=16, label=li.capitalize())
a.set(title=f"a  Chlorophyll and height (ρ = {number('chlorophyll-height', 'rank correlation of height and chlorophyll'):.2f})", xlabel="Height on day 28 (cm)", ylabel="Chlorophyll (meter units)", xlim=(20, 54), ylim=(30, 50))
a.legend(frameon=False)
g = read("variety-gain")
b.barh(["Variety " + v for v in g.variety][::-1], g.gain_pct[::-1], color=C["gain"], height=0.56)
for i, v in enumerate(g.gain_pct[::-1]):
    b.text(v + 1, i, f"{v:.0f}%", va="center", weight="bold")
b.set(title="b  Gain in high light", xlabel="Gain in high light (%)", xlim=(0, 60))
save(fig, "Fig2")
