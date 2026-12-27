"""Train the spotter on one flood. python3 train.py <name> <minutes> <set> ... [from=<name>] [n=<photos>] [seed=1] [steps=<number>]
Sets: jiujiang (412 photos of July floods on the Yangtze, 2020s, Science Data Bank), harvey_val and harvey_test (450 and 448 photos of FloodNet, Houston 2017)."""

import sys, time, glob, random, cv2, numpy as np, torch, torch.nn.functional as F
from concurrent.futures import ThreadPoolExecutor
from net import Spotter, MEAN, STD

torch.set_num_threads(2)
cv2.setNumThreads(0)
opt = dict(a.split("=") for a in sys.argv[3:] if "=" in a)
name, minutes, sets = sys.argv[1], float(sys.argv[2]), [a for a in sys.argv[3:] if "=" not in a]
seed = int(opt.get("seed", 1))
random.seed(seed)
np.random.seed(seed)
torch.manual_seed(seed)
# to: 0 something else, 1 water, 2 dry street
# to 255: left out. The twelve streets that carry the mark "flooded" in the photos of Jiujiang are mostly the dry ends of
# streets that lead into the water. Taught as water, they gave a network that saw water on 66 of 416 dry streets in Houston
MAP = {
    "jiujiang": np.array([0, 2, 255, 0, 0, 1, 0, 0, 0, 0], "u1"),
    "harvey": np.array([0, 0, 0, 1, 2, 1, 0, 0, 255, 0], "u1"),
}
DIR = {"jiujiang": "data/small2", "harvey_val": "data/small/val", "harvey_test": "data/small/test"}


def photos(s):
    """harvey_dry: only those photos of harvey_val in which there is no water anywhere, as on a dry day before the flood. A number behind it takes so many of them at random"""
    m = MAP[s.split("_")[0]]
    d, n = s.split(":") if ":" in s else (s, 0)
    P = sorted(glob.glob(f"{DIR['harvey_val' if d == 'harvey_dry' else d]}/*.jpg"))
    if d == "harvey_dry":
        P = [
            p
            for p in P
            if not np.isin(cv2.imread(p[:-3] + "png", 0), (1, 3, 5, 8)).any()
            and (cv2.imread(p[:-3] + "png", 0) == 4).mean() > 0.01
        ]
    if n:
        P = random.sample(P, int(n))
    return [(cv2.imread(p), m[cv2.imread(p[:-3] + "png", 0)]) for p in P]


if __name__ == "__main__":
    data, few = [], []  # few: the photos of the place itself. They make up four of ten crops
    for s in sets:
        n = len(data)
        data += photos(s)
        if n:
            few += range(n, len(data))
    if "n" in opt:
        data = random.sample(data, int(opt["n"]))
    # a fifth of the crops: photos with a flooded street or water beside streets; another fifth: dry streets
    wet = [i for i, (_, l) in enumerate(data) if 0.02 < (l == 1).mean() < 0.7 and (l == 2).mean() > 0.005] or list(
        range(len(data))
    )
    dry = [i for i, (_, l) in enumerate(data) if (l == 2).mean() > 0.04] or list(range(len(data)))
    print(
        name, sets, len(data), "photos,", len(wet), "with water and streets,", len(dry), "with dry streets", flush=True
    )
    N = 384

    def crop(_):
        r = random.random()
        im, la = data[
            random.choice(few if few and r > 0.6 else wet if r < 0.2 else dry if r < 0.4 else range(len(data)))
        ]
        s = 2 ** random.uniform(-0.8, 0.6)
        n = min(int(N / s), *im.shape[:2])
        y = random.randint(0, im.shape[0] - n)
        x = random.randint(0, im.shape[1] - n)
        a = random.choice((0, 0, 1)) * random.uniform(-45, 45)
        M = cv2.getRotationMatrix2D((x + n / 2, y + n / 2), a, N / n)
        M[:, 2] += N / 2 - np.array([x + n / 2, y + n / 2])
        I = cv2.warpAffine(
            im, M, (N, N), flags=cv2.INTER_AREA if N < n else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
        )
        L = cv2.warpAffine(la, M, (N, N), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT_101)
        k = random.randint(0, 3)
        I, L = np.rot90(I, k), np.rot90(L, k)
        if random.random() < 0.5:
            I, L = I[:, ::-1], L[:, ::-1]
        # another day, another camera: light, colour, haze, blur, noise
        f = I.astype("f4")
        f = f * np.array([random.uniform(0.8, 1.2) for _ in range(3)], "f4") * random.uniform(0.6, 1.4)
        g = f.mean(2, keepdims=True)
        f = g + (f - g) * random.uniform(0.3, 1.6)
        m = f.mean()
        f = m + (f - m) * random.uniform(0.6, 1.4) + random.uniform(-25, 25)
        if random.random() < 0.2:
            h = random.uniform(0, 0.4)
            f = f * (1 - h) + 215 * h
        if random.random() < 0.3:
            f = cv2.GaussianBlur(f, (0, 0), random.uniform(0.4, 1.6))
        if random.random() < 0.3:
            f = f + np.random.randn(N, N, 1).astype("f4") * random.uniform(2, 14)
        return np.clip(f, 0, 255).astype("u1")[..., ::-1].copy(), cv2.resize(
            L.copy(), (N // 4, N // 4), interpolation=cv2.INTER_NEAREST
        )

    net = Spotter(3, "enc.pt")  # ImageNet weights of timm: mobilenetv3_large_100.ra_in1k, saved with torch.save
    if "from" in opt:
        net.load_state_dict(torch.load(f"{opt['from']}.pt"))
    net = net.to(memory_format=torch.channels_last)
    lr = float(opt.get("lr", 2e-3))
    B = 8
    o = torch.optim.AdamW(
        [
            {"params": net.enc.parameters(), "lr": lr / 4},
            {"params": [p for n, p in net.named_parameters() if not n.startswith("enc")], "lr": lr},
        ],
        weight_decay=0.02,
    )
    ema = {k: v.clone() for k, v in net.state_dict().items()}
    W = torch.tensor([1.0, 1.5, 1.5])
    t0 = time.time()
    step = 0
    hist = []
    net.train()
    T, S = minutes * 60, int(opt.get("steps", 0))  # steps=1700 is 24 minutes on two cores, and does not mind company
    with ThreadPoolExecutor(2) as ex:
        nxt = [ex.submit(crop, 0) for _ in range(B)]
        while step < S if S else time.time() - t0 < T:
            now = [f.result() for f in nxt]
            nxt = [ex.submit(crop, 0) for _ in range(B)]
            x = torch.from_numpy(np.stack([a for a, _ in now])).permute(0, 3, 1, 2).float() / 255
            x = ((x - MEAN) / STD).contiguous(memory_format=torch.channels_last)
            y = torch.from_numpy(np.stack([b for _, b in now])).long()
            q = step / S if S else (time.time() - t0) / T
            w = min(1, step / 100) * (0.02 + 0.98 * 0.5 * (1 + np.cos(np.pi * q)))
            for g, b in zip(o.param_groups, (lr / 4, lr)):
                g["lr"] = b * w
            z = net(x)
            l = F.cross_entropy(z, y, W, ignore_index=255)
            p = z.softmax(1)
            for c in (1, 2):
                m = y != 255
                a = p[:, c][m]
                b = (y == c)[m].float()
                l = l + 0.5 * (1 - (2 * (a * b).sum() + 50) / (a.sum() + b.sum() + 50))
            o.zero_grad()
            l.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 2.0)
            o.step()
            step += 1
            hist.append(float(l.detach()))
            d = min(0.995, (1 + step) / (10 + step))
            for k, v in net.state_dict().items():
                ema[k].mul_(d).add_(v, alpha=1 - d) if v.dtype.is_floating_point else ema[k].copy_(v)
            if step % 200 == 0:
                print(
                    f"{(time.time() - t0) / 60:.1f} min, {step * B} crops, loss {np.mean(hist[-200:]):.3f}", flush=True
                )
    torch.save(ema, f"{name}.pt")
    print("done", step * B, "crops", flush=True)
