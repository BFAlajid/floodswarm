"""Makes the photos small enough to learn from. python3 shrink.py <folder with the downloads>        Writes data/small/val, data/small/test and data/small2 beside this file.
val.zip and test.zip: the folders of FloodNet-Supervised v1.0, https://github.com/BinaLab/FloodNet-Supervised_v1.0. UAVflood.zip: https://doi.org/10.57760/sciencedb.j00001.01622"""

import sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2, numpy as np

IN, OUT = Path(sys.argv[1]), Path(__file__).resolve().parent / "data"


def one(job):
    pack, photo, label, to, size = job
    z = zipfile.ZipFile(IN / pack)
    im = cv2.imdecode(np.frombuffer(z.read(photo), "u1"), cv2.IMREAD_COLOR)
    la = cv2.imdecode(np.frombuffer(z.read(label), "u1"), cv2.IMREAD_UNCHANGED)
    if la.ndim == 3:  # Jiujiang paints its classes: 1 street 2 flooded street 3 house 4 flooded house 5 water
        la = (la[..., 2] > 64) + 2 * (la[..., 1] > 64).astype("u1") + 4 * (la[..., 0] > 64).astype("u1")
    size = (size, round(size * im.shape[0] / im.shape[1]))
    to.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(to) + ".jpg", cv2.resize(im, size, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(str(to) + ".png", cv2.resize(la.astype("u1"), size, interpolation=cv2.INTER_NEAREST))


if __name__ == "__main__":
    jobs = []
    for s in ("val", "test"):
        names = [i.filename for i in zipfile.ZipFile(IN / f"{s}.zip").infolist() if not i.is_dir()]
        label = {Path(n).stem.replace("_lab", ""): n for n in names if n.endswith(".png")}
        jobs += [
            (f"{s}.zip", n, label[Path(n).stem], OUT / "small" / s / Path(n).stem, 1024)
            for n in names
            if n.endswith(".jpg") and Path(n).stem in label
        ]
    for n in zipfile.ZipFile(IN / "UAVflood.zip").namelist():
        if n.startswith("UAVflood/origin/images/") and n.endswith(".jpg"):
            k = Path(n).stem
            jobs.append(("UAVflood.zip", n, f"UAVflood/origin/targets/{k}.png", OUT / "small2" / k, 1536))
    with ProcessPoolExecutor() as ex:
        list(ex.map(one, jobs, chunksize=4))
    print(len(jobs), "photos")
