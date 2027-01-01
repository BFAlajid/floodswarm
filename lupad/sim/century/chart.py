"""Draws docs/tino.png from results/: eight towns, three times each, against the targets.
python3 chart.py [out.png] [tall]       needs matplotlib. FONTS=<folder with Overpass*.ttf> for the typeface of the app"""

import json, os, sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from replay import HERE, ROOT, hm

R, S, B = (dict(weight=w) for w in ("normal", "semibold", "bold"))
if os.environ.get("FONTS"):
    for w in (400, 600, 800):
        fm.fontManager.addfont(f"{os.environ['FONTS']}/Overpass{w}.ttf")
    R, S, B = (dict(family=f"Overpass{w}") for w in (400, 600, 800))
INK, SOFT, GRID, PAPER = "#191919", "#5f5f5f", "#e6e6e1", "#ffffff"
HUE = ("#8cbcf0", "#257de0", "#0f3f7d")  # light to dark: 50, 85, 99 of 100
GOAL, SAY, INF = (60, 120, 240), ("half", "85 of 100", "99 of 100"), float("inf")
tall = "tall" in sys.argv
out = next((a for a in sys.argv[1:] if a.endswith(".png")), str(ROOT / "docs/tino.png"))
tino, exam = (json.loads((HERE / f"results/{n}.json").read_text()) for n in ("tino", "exam_final"))
rows = [("Tuned on these towns", None)]
rows += [
    (n, tino[f"{t} | four Matrice 30T"]["times"])
    for n, t in (("Talisay", "talisay"), ("Minglanilla", "minglanilla"), ("Naga", "naga"), ("Compostela", "compostela"))
]
rows += [("Not tuned on these", None)]
rows += [
    (n, exam[k]["times"])
    for n, k in (
        ("Consolacion", "consolacion | 4 Matrice 30T"),
        ("Liloan", "liloan | 4 Matrice 30T"),
        ("Mandaue", "mandaue | 4 Matrice 30T"),
        ("Cebu City, 12 drones", "cebu | 12 Matrice 30T"),
    )
]
met = sum(v < INF and round(v) <= g for _, t in rows if t for v, g in zip(t, GOAL))
LAST = max(6, int(max(v for _, t in rows if t for v in t if v < INF) / 60) + 1)  # hours on the axis
END = LAST + (0.85 if any(INF in t for _, t in rows if t) else 0.15)  # "never" stands to the right of the last hour
W, H = (10.8, 13.5) if tall else (16, 10.4)
k = 1.0 if tall else 0.92  # letters a little smaller on the wide one
fig = plt.figure(figsize=(W, H), dpi=100 if not tall else 200, facecolor=PAPER)
ax = fig.add_axes([0.315, 0.1, 0.655, 0.65] if tall else [0.215, 0.115, 0.76, 0.63], facecolor=PAPER)
ax.set_xlim(0, END)
ax.set_ylim(len(rows) - 0.35, -0.75)
for h in range(0, LAST + 1):
    ax.axvline(h, color=GRID, lw=1, zorder=0)
for g, c, s in zip(GOAL, HUE, SAY):
    ax.axvline(g / 60, color=c, lw=3, zorder=1, alpha=0.9, dashes=(4, 2.5))
    ax.text(g / 60, -0.86, s, color=INK, fontsize=17 * k, ha="center", va="bottom", **S)
for i, (name, t) in enumerate(rows):
    if t is None:
        ax.text(
            -0.02,
            i + 0.05,
            name,
            color=INK,
            fontsize=19 * k,
            ha="right",
            va="center",
            transform=ax.get_yaxis_transform(),
            **B,
        )
        continue
    ax.text(
        -0.02, i, name, color=INK, fontsize=19 * k, ha="right", va="center", transform=ax.get_yaxis_transform(), **R
    )
    at = [min(v / 60, LAST + 0.5) for v in t]
    ax.plot(at, [i] * 3, color="#cfd6dd", lw=3, zorder=2, solid_capstyle="round")
    said = []
    for v, h, g, c in zip(t, at, GOAL, HUE):
        good = v < INF and round(v) <= g
        ax.plot(
            [h],
            [i],
            "o",
            ms=17 * k,
            color=c if good else PAPER,
            mec=PAPER if good else c,
            mew=2 if good else 4.5,
            zorder=4,
        )
        said.append(
            ax.text(
                h,
                i - 0.27,
                hm(v),
                color=INK,
                fontsize=16 * k,
                ha="center",
                va="bottom",
                zorder=5,
                bbox=dict(facecolor=PAPER, edgecolor="none", pad=1.2),
                **(R if good else B),
            )
        )
    for a, b in zip(said, said[1:]):  # two times close together step aside
        one, two = (z.get_window_extent(fig.canvas.get_renderer()) for z in (a, b))
        push = (one.x1 + 0.09 * fig.dpi - two.x0) / 2 / ax.bbox.width * END
        if push > 0:
            a.set_x(a.get_position()[0] - push)
            b.set_x(b.get_position()[0] + push)
ax.set_yticks([])
ax.set_xticks(range(0, LAST + 1))
ax.set_xticklabels(["take-off"] + [f"{h} h" for h in range(1, LAST + 1)], color=SOFT, fontsize=16 * k, **R)
ax.tick_params(length=0, pad=8)
for s in ax.spines.values():
    s.set_visible(False)
x = 0.045
top = 0.957 if tall else 0.95
fig.text(
    x,
    top,
    f"Finding the flooded streets: {met} of {3 * 8} targets met",
    color=INK,
    fontsize=(31 if tall else 33),
    va="center",
    **B,
)
fig.text(
    x,
    top - (0.066 if tall else 0.066),
    "Typhoon Tino, 4 November 2025, four Matrice 30 drones a town.\nHours of daylight after the first take-off until the command post\nknows half, 85 and 99 of every 100 flooded streets."
    if tall
    else "Typhoon Tino, 4 November 2025, four Matrice 30 drones a town. Hours of daylight after the first take-off until the\ncommand post knows half, 85 and 99 of every 100 flooded streets.",
    color=SOFT,
    fontsize=17.5 if tall else 18.5,
    va="center",
    linespacing=1.25,
    **R,
)
y = top - (0.128 if tall else 0.128)
px = x + 0.008
for good, s in ((True, "inside the target (dashed line)"), (False, "missed")):
    fig.add_artist(
        plt.Line2D(
            [px],
            [y],
            marker="o",
            ms=13,
            color=HUE[1] if good else PAPER,
            mec=PAPER if good else HUE[1],
            mew=1 if good else 4,
            ls="",
        )
    )
    z = fig.text(px + 0.016, y - 0.001, s, color=INK, fontsize=16.5 * (1 if tall else 0.98), va="center", **R)
    fig.canvas.draw()
    px = z.get_window_extent().x1 / fig.bbox.width + 0.03
fig.text(
    x,
    0.036 if tall else 0.033,
    "Computer replay, 100 runs each, with that day's wind, rain and nightfall, flooded roads, and hills that block radio.\nThe flood comes from the EOS-RS satellite map, which the planner did not see. No real drone has flown this.",
    color=SOFT,
    fontsize=14.2 if tall else 15,
    va="center",
    linespacing=1.25,
    **R,
)
fig.savefig(out, facecolor=PAPER)
print(out)
