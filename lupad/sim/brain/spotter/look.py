"""How often does a network see water on a street, photo by photo? python3 look.py <network> <set> ...
The drone knows from the map where the streets are. So only street pixels count: what share of them does the network paint as water? A photo is wet when at least 1% of it is flooded street, dry when at least 1% is dry street and nothing is flooded street."""

import sys, glob, cv2, numpy as np, torch
from net import Spotter, MEAN, STD

DIR = {"jiujiang": "data/small2", "harvey_val": "data/small/val", "harvey_test": "data/small/test"}
torch.set_num_threads(1)
ROAD = {"harvey": (3, 4), "jiujiang": (2, 1)}  # the class of a flooded and of a dry street


def scores(net, s):
    w, d = ROAD[s.split("_")[0]]
    out = []
    for p in sorted(glob.glob(f"{DIR[s]}/*.jpg")):
        la = cv2.imread(p[:-3] + "png", 0)
        wet, dry = (la == w).mean(), (la == d).mean()
        if max(wet, dry) < 0.01:
            continue
        im = cv2.imread(p)[..., ::-1].copy()
        h, v = im.shape[0] // 32 * 32, im.shape[1] // 32 * 32
        x = ((torch.from_numpy(im[:h, :v]).permute(2, 0, 1).float() / 255 - MEAN) / STD)[None]
        with torch.no_grad():
            z = net(x).softmax(1)[0]
        q = z[1].numpy()
        L = cv2.resize(la[:h, :v], (q.shape[1], q.shape[0]), interpolation=cv2.INTER_NEAREST)
        S = (L == w) | (L == d)
        W = L == w
        D = L == d
        out.append(
            (
                int("".join(c for c in p.split("/")[-1] if c.isdigit())),
                wet,
                dry,
                (q[S] > 0.5).mean() if S.any() else 0,
                (q[W] > 0.5).mean() if W.any() else -1,
                (q[D] > 0.5).mean() if D.any() else -1,
            )
        )
    return np.array(out, float)


def report(a, name, cut=0.15):
    wet, dry = a[a[:, 1] >= 0.01], a[(a[:, 1] == 0) & (a[:, 2] >= 0.01)]
    hit, false = (wet[:, 3] >= cut).mean(), (dry[:, 3] >= cut).mean()
    auc = (wet[:, 3][:, None] > dry[:, 3][None]).mean() + 0.5 * (wet[:, 3][:, None] == dry[:, 3][None]).mean()
    roc = [
        f"{100 * (wet[:, 3] >= c).mean():.0f}/{100 * (dry[:, 3] >= c).mean():.0f}"
        for c in (0.02, 0.05, 0.1, 0.15, 0.25, 0.4, 0.6)
    ]
    print(
        f"{name:34} wet {len(wet):3} dry {len(dry):3} | finds {100 * hit:.0f}%, invents {100 * false:.1f}% | area {auc:.3f} | found/invented at 2 5 10 15 25 40 60% of the street:",
        *roc,
        f"| median share of a flooded street painted {np.median(wet[:, 4]):.2f}",
        flush=True,
    )


if __name__ == "__main__":
    net = Spotter(3)
    net.load_state_dict(torch.load(sys.argv[1] + ".pt"))
    net.eval()
    for s in sys.argv[2:]:
        a = scores(net, s)
        np.save(f"scores_{sys.argv[1]}_{s}.npy", a)
        report(a, f"{sys.argv[1]} on {s}")
