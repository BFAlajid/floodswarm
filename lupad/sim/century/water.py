"""Depth of water on the street itself, per hour. The flood model runs on a ground with the river beds dug in; a street beside or over a river stands on the ground before digging, and a bridge is never wet."""

import numpy as np

P = np.load("data/pieces.npz")
M = P["M"]
bridge = np.load("data/pieces_town.npz", allow_pickle=True)["bridge"]
W, H = map(int, open("size.txt").read().split())
g = np.fromfile("g.raw", "f4").reshape(H, W)
low = np.load("terrain.npz")["low"]
j = np.clip(((M[:, 0] - 560010) // 30).astype(int), 0, W - 1)
i = np.clip(((1180020 - M[:, 1]) // 30).astype(int), 0, H - 1)
dug = np.maximum(0, low[i, j] - g[i, j])  # metres dug out under each street piece


def street(storm, box):
    s = np.load(f"street/{storm}_{box}.npz")
    k = s["piece"]
    d = s["depth"].astype("f4") / 100 - dug[k]
    d[:, bridge[k]] = 0
    return k, np.maximum(0, d)


if __name__ == "__main__":
    for t in ("City of Talisay", "Minglanilla", "City of Naga"):
        k = P["town"] == t
        print(
            t,
            "pieces on dug squares %.1f%%, by more than half a metre %.1f%%"
            % (100 * (dug[k] > 0.05).mean(), 100 * (dug[k] > 0.5).mean()),
            "bridges",
            bridge[k].sum(),
        )
    lev = np.maximum(np.maximum(P["l5"], P["l25"]), P["l100"])
    for s in (324,):
        k, d = street(s, 0)
        raw = np.load(f"street/{s}_0.npz")["depth"] / 100.0
        for t in ("City of Talisay", "Minglanilla", "City of Naga"):
            m = P["town"][k] == t
            a, b = raw[-1][m] >= 0.15, d[-1][m] >= 0.15
            print(
                t,
                "wet at the worst: before %.1f%% after %.1f%%" % (100 * a.mean(), 100 * b.mean()),
                "| on the 100-year map: before %.0f%% after %.0f%%"
                % (100 * (lev[k][m][a] > 0).mean(), 100 * (lev[k][m][b] > 0).mean()),
                "| satellite: before %.0f%% after %.0f%% of all %.0f%%"
                % (
                    100 * P["satnear"][k][m][a].mean(),
                    100 * P["satnear"][k][m][b].mean(),
                    100 * P["satnear"][k][m].mean(),
                ),
            )
