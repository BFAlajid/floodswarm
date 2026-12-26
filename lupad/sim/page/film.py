"""Films the page, 47 seconds, 1920 x 1080. python3 film.py <out.mp4>          the whole film, scene by scene
python3 film.py <folder> 100,330,700                 single frames, to look at
Without a graphics card a frame takes two to three seconds."""

import base64, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from serve import DRAW, serve

out = Path(sys.argv[1])
still = sys.argv[2] if len(sys.argv) > 2 else ""
with sync_playwright() as p:
    b = p.chromium.launch(args=DRAW + (["--no-proxy-server"] if os.environ.get("NPM") else []))
    g = b.new_page(viewport=dict(width=800, height=450))
    g.on("pageerror", lambda e: print("ERR", str(e)[:900]))
    g.goto(serve() + "film.html")
    g.wait_for_function("window.READY", timeout=300000)
    start = g.evaluate("STARTS")
    frame = lambda i: base64.b64decode(g.evaluate(f"film({i})").split(",", 1)[1])
    if still:
        out.mkdir(parents=True, exist_ok=True)
        for i in still.split(","):
            (out / f"{int(i):04d}.jpg").write_bytes(frame(int(i)))
    else:
        parts = []
        for k, (a, z) in enumerate(zip(start, start[1:])):
            f = out.with_suffix(f".{k}.mp4")
            parts.append(f)
            if f.exists():
                continue  # a scene that is done is not drawn again
            tmp = out.with_suffix(f".{k}.part.mp4")
            colour = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
            pipe = subprocess.Popen(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-f",
                    "image2pipe",
                    "-framerate",
                    "30",
                    "-c:v",
                    "mjpeg",
                    "-i",
                    "-",
                ]
                + [
                    "-vf",
                    "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                ]
                + [*colour, "-movflags", "+faststart", str(tmp)],
                stdin=subprocess.PIPE,
            )
            t = time.time()
            for i in range(a, z):
                pipe.stdin.write(frame(i))
            pipe.stdin.close()
            if pipe.wait():
                raise SystemExit("ffmpeg stopped")
            tmp.replace(f)
            print(f"scene {k + 1}: {z - a} frames in {time.time() - t:.0f} s", flush=True)
        names = out.with_suffix(".txt")
        names.write_text("".join(f"file '{f.name}'\n" for f in parts))
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(names),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(out),
            ]
        )
        names.unlink()
    b.close()
