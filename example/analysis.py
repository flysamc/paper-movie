"""Example analysis for paper-movie: four plots of an invented experiment with bean plants.

    python analysis.py                      run; write results/ and compare the numbers with expected_numbers.csv
    python analysis.py --accept             store the current numbers as the accepted ones
    python analysis.py --view final-height  also record the steps of one plot and build its page (--view all for every plot)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
for p in (ROOT / ".agents" / "skills" / "paper-movie" / "scripts", ROOT.parent / "skills" / "paper-movie" / "scripts"):
    if p.exists():
        sys.path.insert(0, str(p))
        break
from stepviewer import View, bars, dots, heat, hist, lines, panel, ranges  # noqa: E402  does nothing without --view ITEM

EXPECTED = ROOT / "expected_numbers.csv"
LIGHT = ["low light", "high light"]
PERMUTATIONS, SEED = 9999, 1


class Results:
    def __init__(self):
        self.numbers, self.tables = [], {}

    def num(self, item, key, value, digits=2):
        self.numbers.append(dict(item_id=item, key=key, value=round(float(value), digits)))


def perm_test(y, treated, block):
    """Two-sided permutation test of the difference of medians; labels are shuffled within blocks."""
    y, t, block = np.asarray(y, float), np.asarray(treated, bool), np.asarray(block)
    observed = np.median(y[t]) - np.median(y[~t])
    rng, shuffled = np.random.default_rng(SEED), []
    for _ in range(PERMUTATIONS):
        s = t.copy()
        for b in np.unique(block):
            i = np.where(block == b)[0]
            s[i] = rng.permutation(t[i])
        shuffled.append(np.median(y[s]) - np.median(y[~s]))
    p = (np.sum(np.abs(shuffled) >= abs(observed) - 1e-12) + 1) / (PERMUTATIONS + 1)
    return observed, p, shuffled


# ================================================================================ growth over four weeks
def run_growth(R):
    V = View("growth-curve", question="How do bean plants grow in low and in high light?")
    d = pd.read_csv(ROOT / "data" / "heights.csv")
    if V.on:
        n_pl = d.drop_duplicates("plant").groupby(["light", "variety"]).size()
        one = "P01"
        o = d[d.plant == one].set_index("day").height_cm
    V.step("start", "What we start from",
           say="60 bean plants, half in low light and half in high light, two varieties. Each plant was measured once a week for four weeks. "
               "The numbers are invented for this example. The plot shows how many plants started in each group.",
           after=V.on and (len(d), "height measurements"),
           explain=V.on and {"pd.read_csv(": dict(say="Read the table. One row is one plant on one day.", formula=r"60 \text{ plants} \times 5 \text{ days} = 300 \text{ rows}",
                                                  example=f"{d.plant.nunique()} plants × {d.day.nunique()} days = {len(d)} rows. In the next steps we follow plant {one}: {', '.join(f'{v:.1f}' for v in o)} cm.")} or None,
           picture=V.on and bars([f"{a}, variety {b}" for a, b in n_pl.index], n_pl.values, groups=[a for a, _ in n_pl.index], unit="plants"))
    have = d.dropna(subset=["height_cm"])
    if V.on:
        c_all, c_have = d.groupby(["light", "day"]).size().unstack(0), have.groupby(["light", "day"]).size().unstack(0)
    V.step("filter", "Keep the weeks that were measured",
           say="Some plants died or broke before the end. Their last weeks have no height. Only these missing weeks are left out; the earlier weeks of the same plant stay.",
           before=V.on and (len(d), "rows"), after=V.on and (len(have), "measured heights"),
           explain={"d.dropna(": dict(say="Leave out rows without a height.", formula=r"\text{keep the row if } h \text{ was measured}", where={"h": "height in cm"},
                                      function=dict(name="dropna()", does="Removes rows with a missing value in the named column. Nothing is filled in.", settings={'subset=["height_cm"]': "Only the height column is looked at."},
                                                    choice="Leave out the missing weeks, or the whole plant?", other="The next plot leaves out the whole plant. There the choice matters more.",
                                                    why="DECISIONS.md, 3 March: the curve should use every measured height."))},
           picture=V.on and bars([f"{l}, day {x}" for l in LIGHT for x in c_all.index], [c_have[l][x] for l in LIGHT for x in c_all.index],
                                 totals=[c_all[l][x] for l in LIGHT for x in c_all.index], groups=[l for l in LIGHT for _ in c_all.index], unit="plants"),
           seen=V.on and [("More plants are missing in low light", f"On day 28, {c_have['low light'][28]} of {c_all['low light'][28]} plants remain in low light and {c_have['high light'][28]} of {c_all['high light'][28]} in high light.", ["low light, day 28"])] or (),
           ask=[("Were the lost plants the weak ones?", "If small plants die first, the plants that remain look taller than the group really was.")])
    q = have.groupby(["light", "day"]).height_cm.quantile([0.25, 0.5, 0.75]).unstack()
    for li in LIGHT:
        R.num("growth-curve", f"{li}, day 28: median height (cm)", q.loc[(li, 28), 0.5], 1)
    R.tables["growth-curve"] = q.reset_index()
    if V.on:
        m = {li: q.loc[li] for li in LIGHT}
        day0 = sorted(have[(have.light == "low light") & (have.day == 28)].height_cm)
    V.step("result", "Fig 1a: the typical plant of each week",
           say="The line is the middle plant of each group. The shaded range holds the middle half of the plants.",
           before=V.on and (len(have), "heights"), after=V.on and (len(q), "points"),
           explain=V.on and {".quantile([0.25, 0.5, 0.75])": dict(
               say="Sort the heights of one group and one day. Take the value in the middle, and the values a quarter from each end.", formula=r"H_{g,t} = \op{median}_{i}(h_{i,t})",
               where={"h_{i,t}": "height of plant i on day t", "H_{g,t}": "one point of the line for light group g"},
               example=f"Low light, day 28: {len(day0)} plants from {day0[0]:.1f} to {day0[-1]:.1f} cm. The middle value is {np.median(day0):.1f} cm.",
               function=dict(name="quantile()", does="Gives the value below which a given part of the data lies. 0.5 is the median.", choice="Median or mean?",
                             other=f"With means, day 28 would be {have[have.day == 28].groupby('light').height_cm.mean()['low light']:.1f} and {have[have.day == 28].groupby('light').height_cm.mean()['high light']:.1f} cm instead of {m['low light'].loc[28, 0.5]:.1f} and {m['high light'].loc[28, 0.5]:.1f} cm (extra check).", why=None))} or None,
           picture=V.on and panel([x for li in LIGHT for x in (dict(kind="band", x=m[li].index, lo=m[li][0.25], hi=m[li][0.75], group=li), dict(kind="line", x=m[li].index, y=m[li][0.5], group=li, width=2.5),
                                                                dict(kind="dots", x=m[li].index, y=m[li][0.5], group=li, labels=[f"{li}, day {t}: {v:.1f} cm" for t, v in m[li][0.5].items()]))],
                                  xlab="Day", ylab="Height (cm)", xlim=(-1, 29), ylim=(0, 50), xticks=[0, 7, 14, 21, 28], title="Growth over four weeks", sub="Median and middle half of the plants",
                                  legend=[(li, li.capitalize()) for li in LIGHT]),
           seen=V.on and [("The groups separate after day 7", "Difference of the medians: " + ", ".join(f"{m['high light'].loc[t, 0.5] - m['low light'].loc[t, 0.5]:.1f} cm on day {t}" for t in (7, 14, 21, 28)) + ".")] or (),
           checks=V.on and [(abs(np.median(day0) - q.loc[("low light", 28), 0.5]) < 1e-9, "The worked example gives the same median as the code.")] or ())
    V.finish(R.numbers, EXPECTED)
    return d


# ================================================================================ height at the end
def run_final_height(R, d):
    V = View("final-height", question="Are plants in high light taller at the end?")
    w = d.pivot_table(index=["plant", "variety", "light", "block"], columns="day", values="height_cm", dropna=False).dropna(how="all").reset_index()
    if V.on:
        gaps = w.assign(weeks=w[[0, 7, 14, 21, 28]].notna().sum(axis=1)).groupby(["light", "weeks"]).size().unstack(fill_value=0)
        n0 = w.groupby("light").size()
    V.step("start", "One row for each plant",
           say="The weekly heights are placed side by side, so that each plant has one row with up to five heights. The plot shows how many plants were measured in how many weeks.",
           after=V.on and (len(w), "plants"),
           explain={"d.pivot_table(": dict(say="Turn the list of measurements into a table: one row per plant, one column per day.", formula=r"h_{i,t} \to \text{row } i, \text{ column } t", where={"i": "plant", "t": "day"})},
           picture=V.on and heat(list(gaps.index), [f"{c} weeks" for c in gaps.columns], gaps.values, low="0 plants", high="30 plants", digits=0, limits=(0, 30)))
    full = w.dropna(subset=[0, 7, 14, 21, 28])
    if V.on:
        n1 = full.groupby("light").size()
        lost = (1 - n1 / n0) * 100
        all28 = d[d.day == 21].dropna(subset=["height_cm"]).groupby("light").height_cm.median()
    V.step("filter", "Keep plants with all five weeks",
           say="A plant stays only if it was measured in every week. The dashed outline is the number of plants before.",
           before=V.on and (len(w), "plants"), after=V.on and (len(full), "plants"),
           explain=V.on and {"w.dropna(": dict(say="Leave out every plant that has at least one missing week.", formula=r"\text{keep plant } i \text{ if } h_{i,0}, h_{i,7}, h_{i,14}, h_{i,21}, h_{i,28} \text{ exist}",
                                               function=dict(name="dropna()", does="Removes every row with at least one missing value in the named columns. One gap is enough to lose the whole plant.", settings={"default how='any'": "One missing value is enough."},
                                                             choice="Only complete plants, or every plant while it lived?", other=f"On day 21, the last day with more plants, the medians of all living plants are {all28['low light']:.1f} and {all28['high light']:.1f} cm (extra check).", why=None))} or None,
           picture=V.on and bars(LIGHT, [n1[x] for x in LIGHT], totals=[n0[x] for x in LIGHT], groups=LIGHT, unit="plants"),
           seen=V.on and [("The filter is not fair to both groups", f"{lost['low light']:.0f}% of the plants in low light are left out, and {lost['high light']:.0f}% in high light.", ["low light"])] or (),
           checks=V.on and [(abs(lost["low light"] - lost["high light"]) <= 5, "Both groups lose about the same share of plants (at most 5 percentage points apart).")] or (),
           ask=[("Does this change the answer?", "If the lost plants were small, low light is worse for beans than this plot shows.")])
    y, high = full[28].values, (full.light == "high light").values
    diff, p, shuffled = perm_test(y, high, full.block.values)
    R.num("final-height", "difference of medians, high minus low light (cm)", diff, 1)
    R.num("final-height", "P, permutation within blocks", p, 4)
    if V.on:
        mh, ml = np.median(y[high]), np.median(y[~high])
        more = int(np.sum(np.abs(shuffled) >= abs(diff) - 1e-12))
        _, p_free, _ = perm_test(y, high, np.zeros(len(y)))
    V.step("test", "Could chance make this difference?",
           say=f"Imagine light has no effect. Then the labels 'low' and 'high' mean nothing and can be shuffled. This was done {PERMUTATIONS:,} times, always within the same block of the greenhouse. "
               "The bars show the differences that chance makes. The line is the real difference.",
           before=V.on and (len(full), "plants"), after=V.on and (PERMUTATIONS, "shuffled experiments"),
           explain=V.on and {"perm_test(y, high": dict(
               say="Take the difference between the medians. Count how many shuffled experiments give a difference at least as large.", formula=r"P = \frac{b + 1}{N + 1}",
               where={"b": "shuffled experiments with a difference at least as large as the real one", "N": "number of shuffled experiments"},
               example=f"Real difference: {mh:.1f} - {ml:.1f} = {mh - ml:.1f} cm. {more} of {PERMUTATIONS:,} shuffled experiments reach it: P = ({more} + 1) / ({PERMUTATIONS:,} + 1) = {(more + 1) / (PERMUTATIONS + 1):.4f}",
               function=dict(name="perm_test()", does="Shuffles the labels, calculates the difference again, and repeats. It needs no assumption about the shape of the data.", choice="Shuffle within blocks, or freely?",
                             other=f"Shuffling freely gives P = {p_free:.4f} (extra check).", why="DECISIONS.md, 3 March: plants in one block share the same place in the greenhouse.", source=perm_test))} or None,
           picture=V.on and hist(shuffled, observed=diff, xlab="difference of the medians (cm)"),
           checks=V.on and [(abs(mh - ml - diff) < 1e-9 and abs((more + 1) / (PERMUTATIONS + 1) - p) < 1e-9, "The worked example gives the same difference and P as the code.")] or ())
    R.tables["final-height"] = full[["plant", "light", "variety", "block", 28]].rename(columns={28: "height_cm"})
    if V.on:
        jit = np.random.default_rng(2).uniform(-0.16, 0.16, len(full))
        X = np.where(high, 1.0, 0.0) + jit
    V.step("result", "Fig 1b: height on day 28", say="Each point is one plant. The thick line is the median of the group.",
           before=V.on and (len(full), "plants"), after=V.on and (2, "groups"),
           picture=V.on and panel([x for li, k in zip(LIGHT, (~high, high)) for x in (
               dict(kind="dots", x=X[k], y=y[k], group=li, labels=[f"{a}: {b:.1f} cm" for a, b in zip(full.plant[k], y[k])], alpha=0.85),
               dict(kind="seg", x=[LIGHT.index(li) - 0.27], x2=[LIGHT.index(li) + 0.27], y=[np.median(y[k])], y2=[np.median(y[k])], width=4))] +
               [dict(kind="text", x=[0.5], y=[54], text=["P < 0.001" if p < 0.001 else f"P = {p:.3f}"], anchor="middle", bold=True)],
               ylab="Height on day 28 (cm)", xlim=(-0.6, 1.6), ylim=(15, 57), xticks={0: "Low light", 1: "High light"}, yticks=[20, 30, 40, 50], title="Height at the end", sub="Plants measured in all weeks"),
           seen=V.on and [("High light gives taller plants", f"The medians are {mh:.1f} and {ml:.1f} cm."), ("The groups overlap" if y[~high].max() > y[high].min() else "The groups do not overlap", f"The tallest plant in low light has {y[~high].max():.1f} cm, the smallest in high light {y[high].min():.1f} cm.")] or ())
    V.finish(R.numbers, EXPECTED)
    return full


# ================================================================================ leaves
def run_leaves(R, full):
    V = View("chlorophyll-height", question="Do tall plants have more chlorophyll in their leaves?")
    t = full.merge(pd.read_csv(ROOT / "data" / "leaves.csv"), on="plant")
    V.step("start", "Join the leaf measurements to the heights",
           say="Chlorophyll, the green pigment, was measured once in each plant. The two tables are joined by the plant number.",
           after=V.on and (len(t), "plants with both values"),
           explain=V.on and {"full.merge(": dict(say="Find the same plant in both tables and put the values in one row.", example=f"Plant {t.plant[0]}: {t[28][0]:.1f} cm and chlorophyll {t.chlorophyll[0]:.1f}.",
                                                 function=dict(name="merge()", does="Joins two tables by a shared column.", settings={'on="plant"': "The shared column.", "default how='inner'": "A plant that is in only one table is dropped without a message."},
                                                               other=f"Nothing was lost: {len(full)} plants before, {len(t)} after."))} or None,
           picture=V.on and ranges(LIGHT, {li: ([t[t.light == li].chlorophyll.median() if x == li else None for x in LIGHT], [t[t.light == li].chlorophyll.min() if x == li else None for x in LIGHT],
                                                [t[t.light == li].chlorophyll.max() if x == li else None for x in LIGHT]) for li in LIGHT}, ylab="chlorophyll (meter units): median, lowest, highest"))
    rho = t[28].rank().corr(t.chlorophyll.rank())
    R.num("chlorophyll-height", "rank correlation of height and chlorophyll", rho, 2)
    R.tables["chlorophyll-height"] = t[["plant", "light", 28, "chlorophyll"]].rename(columns={28: "height_cm"})
    if V.on:
        inside = {li: t[t.light == li][28].rank().corr(t[t.light == li].chlorophyll.rank()) for li in LIGHT}
    V.step("result", "Fig 2a: chlorophyll against height",
           say="Each point is one plant. The number rho compares two rankings: +1 means the taller plant always has more chlorophyll, 0 means no order.",
           before=V.on and (len(t), "plants"), after=V.on and (1, "correlation"),
           explain=V.on and {"t[28].rank().corr(": dict(say="Give each plant a rank by height and a rank by chlorophyll, and correlate the ranks.", formula=r"\rho = \frac{\sum_{i} (r_i - m)(s_i - m)}{\sqrt{\sum_{i} (r_i - m)^2} \sqrt{\sum_{i} (s_i - m)^2}}",
                                                        where={"r_i": "rank of plant i by height", "s_i": "rank of plant i by chlorophyll", "m": "the middle rank"}, example=f"All plants together: rho = {rho:.2f}",
                                                        function=dict(name="rank().corr()", does="Correlates the order of the plants, not their values. One extreme plant has little influence.", choice="Ranks, or the values themselves?",
                                                                      other=f"With the values themselves r = {t[28].corr(t.chlorophyll):.2f} (extra check).", why=None))} or None,
           picture=V.on and panel([dict(kind="dots", x=t[t.light == li][28], y=t[t.light == li].chlorophyll, group=li, labels=list(t[t.light == li].plant)) for li in LIGHT], xlab="Height on day 28 (cm)", ylab="Chlorophyll (meter units)",
                                  xlim=(20, 54), ylim=(30, 50), title="Chlorophyll and height", sub=f"ρ = {rho:.2f}", legend=[(li, li.capitalize()) for li in LIGHT]),
           seen=V.on and [("The order is weaker inside each group", f"rho is {rho:.2f} for all plants, {inside['low light']:.2f} in low light and {inside['high light']:.2f} in high light (extra check).")] or (),
           ask=[("Does light cause both?", "Light can make plants taller and greener at the same time. Then height and chlorophyll go together without one causing the other.")])
    V.finish(R.numbers, EXPECTED)


# ================================================================================ varieties
def run_varieties(R, full):
    V = View("variety-gain", question="Does one variety gain more from high light?")
    med = full.groupby(["variety", "light"])[28].median().unstack()
    if V.on:
        n = full.groupby(["variety", "light"]).size().unstack()
        rg = full.groupby(["variety", "light"])[28].agg(["median", "min", "max"])
    V.step("summarize", "The typical height of each variety", say="The middle plant of each variety in each light, with the smallest and the tallest plant.",
           before=V.on and (len(full), "plants"), after=V.on and (4, "groups"),
           explain=V.on and {".median()": dict(say="Sort the plants of one variety and one light, and take the middle one.", formula=r"H_{v,g} = \op{median}_{i}(h_i)", where={"v": "variety", "g": "light"},
                                              example=f"Variety A in low light: {n.loc['A', 'low light']} plants, median {med.loc['A', 'low light']:.1f} cm")} or None,
           picture=V.on and ranges([f"Variety {v}" for v in "AB"], {li: tuple([rg.loc[(v, li), k] for v in "AB"] for k in ("median", "min", "max")) for li in LIGHT}, ylab="height on day 28 (cm): median, lowest, highest"),
           seen=V.on and [("Small groups", f"The groups have {int(n.values.min())} to {int(n.values.max())} plants.")] or ())
    low, high = med["low light"], med["high light"]
    gain = 100 * (high - low) / low
    for v in "AB":
        R.num("variety-gain", f"variety {v}: gain in high light (%)", gain[v], 0)
    R.tables["variety-gain"] = gain.rename("gain_pct").reset_index()
    V.step("result", "Fig 2b: gain in high light", say="How much taller the typical plant is in high light, as a percentage of low light.",
           before=V.on and (4, "medians"), after=V.on and (2, "gains"),
           explain=V.on and {"100 * (high - low) / low": dict(say="The difference between the lights, divided by the height in low light.", formula=r"G = 100 \times \frac{H_{\text{high}} - H_{\text{low}}}{H_{\text{low}}}",
                                                              where={"G": "gain in %", "H": "median height of the variety"}, example=f"Variety A: G = 100 × ({high['A']:.1f} - {low['A']:.1f}) / {low['A']:.1f} = {gain['A']:.0f}%")} or None,
           picture=V.on and panel([dict(kind="rect", x=[0, 0], x2=[gain["A"], gain["B"]], y=[0.72, -0.28], y2=[1.28, 0.28], group="gain", labels=[f"Variety {v}: {gain[v]:.0f}%" for v in "AB"]),
                                   dict(kind="text", x=[gain["A"] + 1, gain["B"] + 1], y=[1, 0], text=[f"{gain[v]:.0f}%" for v in "AB"], bold=True)], yticks={1: "Variety A", 0: "Variety B"}, xlab="Gain in high light (%)",
                                  xlim=(0, 60), ylim=(-0.6, 1.6), yaxis=False, title="Gain in high light"),
           seen=V.on and [(f"Variety {gain.idxmax()} gains slightly more" if abs(gain["A"] - gain["B"]) < 5 else f"Variety {gain.idxmax()} gains more", f"{gain.max():.0f}% against {gain.min():.0f}%.")] or (),
           ask=[("Is the difference between the varieties real?", "The plot shows two numbers without a test. A test of the difference between the gains is still missing.")])
    V.finish(R.numbers, EXPECTED)


def main():
    R = Results()
    d = run_growth(R)
    full = run_final_height(R, d)
    run_leaves(R, full)
    run_varieties(R, full)
    new = pd.DataFrame(R.numbers)
    (ROOT / "results").mkdir(exist_ok=True)
    new.to_csv(ROOT / "results" / "numbers.csv", index=False)
    for k, t in R.tables.items():
        t.to_csv(ROOT / "results" / f"{k}.csv", index=False)
    if "--accept" in sys.argv or not EXPECTED.exists():
        new.to_csv(EXPECTED, index=False)
        print(f"{len(new)} numbers stored in {EXPECTED.name}")
        return
    m = new.merge(pd.read_csv(EXPECTED), on=["item_id", "key"], how="outer", suffixes=("", "_accepted"))
    bad = m[~np.isclose(m.value, m.value_accepted)]
    print(f"{len(new)} numbers, {len(bad)} differ from {EXPECTED.name}")
    if len(bad):
        sys.exit(bad.to_string(index=False))


if __name__ == "__main__":
    main()
