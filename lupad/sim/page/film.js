/** The film, drawn frame by frame: window.film(i) gives frame i as a JPEG. 1920 x 1080, 30 frames a second. */
import { COLOURS, THREE, camera, eyeCamera, fleet, footprint, load, marks, town, tracksOf } from "./world.js";

const X = 1920,
  Y = 1080,
  FPS = 30;
const gl = document.createElement("canvas"),
  out = document.querySelector("#out"),
  g = out.getContext("2d");
out.width = X;
out.height = Y;
const renderer = new THREE.WebGLRenderer({ canvas: gl, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(X, Y, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.98;
renderer.autoClear = false;
const D = await load(),
  W = await town(D, renderer, { big: true, treesTo: 2100 }),
  tracks = tracksOf(D),
  ships = fleet(D, W.scene, tracks),
  M = marks(D, W.scene, tracks, W.heightAt),
  cam = camera(45, X / Y, 0.4, 40000),
  eye = camera(50, 16 / 9, 2, 3000),
  A = new THREE.Vector3();
await W.sharper();
await document.fonts.load('600 40px "Barlow Semi Condensed"');
await document.fonts.load("500 40px Barlow");
await document.fonts.load("600 40px Barlow");
for (const s of ships) s.trail.material.resolution.set(X, Y);

const ease = (u) => (u = Math.min(1, Math.max(0, u))) * u * u * (u * (6 * u - 15) + 10),
  mix = (a, b, u) => a + (b - a) * u,
  NUM = '"Barlow Semi Condensed"',
  TXT = "Barlow";

function render(
  c,
  {
    who = -1,
    map = false,
    soon = 0,
    fill = 0.1,
    thick = 0.3,
    hide = -1,
    lines = false,
    frames = true,
    mirror = 5,
  } = {},
  box = [0, 0, X, Y],
) {
  renderer.setViewport(...box);
  renderer.setScissor(...box);
  renderer.setScissorTest(true);
  M.mesh.visible = frames;
  M.u.only.value = who;
  M.u.soon.value = soon;
  M.u.fill.value = fill;
  M.u.thick.value = thick;
  ships.forEach((s, i) => {
    s.group.visible = i !== hide;
    s.trail.visible = map;
    s.lines.visible = lines && i === who;
  });
  if (mirror === null) W.mirror.on.value = 0;
  else {
    W.reflect(c, mirror, 960, 540);
    renderer.setViewport(...box);
    renderer.setScissor(...box);
    renderer.setScissorTest(true);
  }
  renderer.clear(true, true, true);
  renderer.render(W.scene, c);
}
const look = (at, to, fov = 45, near = 0.4) => {
  cam.fov = fov;
  cam.near = near;
  cam.far = 40000;
  cam.aspect = X / Y;
  cam.up.set(0, 0, 1);
  cam.position.set(...at);
  cam.lookAt(...to);
  cam.updateProjectionMatrix();
  return cam;
};
const at = (t) => {
  M.u.t.value = t;
  W.time.value = t;
  return ships.map((s) => s.set(t));
};

/* ---------- words ---------- */
function shade(y0, y1, a) {
  const s = g.createLinearGradient(0, y0, 0, y1);
  s.addColorStop(0, "rgba(22,17,13,0)");
  s.addColorStop(1, `rgba(22,17,13,${a})`);
  g.fillStyle = s;
  g.fillRect(0, Math.min(y0, y1), X, Math.abs(y1 - y0));
}
function words(lines, u, y = Y - 96, x = 84) {
  /* two lines at most, large: most people see this on a phone, without sound */
  const a = ease(u * 3);
  g.save();
  g.globalAlpha = a;
  g.textBaseline = "alphabetic";
  g.fillStyle = "#fff";
  g.font = `600 58px ${TXT}`;
  lines.forEach((l, i) => g.fillText(l, x, y - (lines.length - 1 - i) * 70 + (1 - a) * 14));
  g.restore();
}
function label(n, l, x, y) {
  g.textBaseline = "alphabetic";
  g.fillStyle = "#fff";
  g.font = `600 64px ${NUM}`;
  g.fillText(n, x, y);
  const w = g.measureText(n).width;
  g.font = `500 34px ${TXT}`;
  g.fillText(l, x + w + 14, y);
  return x + w + 14 + g.measureText(l).width + 52;
}
function inset(T, t, x, y, w) {
  const h = (w * 9) / 16;
  eyeCamera(T, t, eye);
  T.pos(t, A);
  W.aim(A.x, A.y, 0, 170);
  const i = tracks.indexOf(T);
  render(eye, { who: i, soon: 0.8, fill: 0.05, thick: 0.18, hide: i }, [x, Y - y - h, w, h]);
  return () => {
    g.strokeStyle = "#fff";
    g.lineWidth = 4;
    g.strokeRect(x, y, w, h);
    g.beginPath();
    g.moveTo(x + w / 2 - 18, y + h / 2);
    g.lineTo(x + w / 2 + 18, y + h / 2);
    g.moveTo(x + w / 2, y + h / 2 - 18);
    g.lineTo(x + w / 2, y + h / 2 + 18);
    g.stroke();
    g.font = `500 34px ${TXT}`;
    g.fillStyle = "#fff";
    g.fillText("What the crew sees", x, y - 16);
    const s = T.squares.filter((q) => q[2] <= t).at(-1);
    if (s && t - s[2] < 4.5) {
      const wet = s[3] > 0.05,
        v = wet ? "Water" : "Dry";
      g.font = `600 42px ${TXT}`;
      const m = g.measureText(v).width + 44;
      g.fillStyle = wet ? "#2f82f0" : "#f2f0ea";
      g.fillRect(x + w - m - 16, y + h - 78, m, 62);
      g.fillStyle = wet ? "#fff" : "#221b14";
      g.fillText(v, x + w - m + 6, y + h - 33);
    }
  };
}

/* ---------- scenes: [seconds, function of 0..1 and seconds] ---------- */
const scenes = [
  [
    7,
    (u) => {
      const e = ease(u) * 0.5 + u * 0.5;
      at(632 + u * 7);
      const c = look(
        [mix(-420, -150, e), mix(-640, -470, e), mix(176, 128, e)],
        [mix(60, 110, e), mix(40, 90, e), 0],
        46,
        4,
      );
      W.aim(60, 40, 0, 620);
      render(c, { frames: false });
      return () => {
        shade(Y * 0.52, Y, 0.72);
        words(["Talisay, Cebu, 4 November 2025."], u * 7 * 0.5, Y - 166);
        words(["The water stands where a satellite saw it."], (u * 7 - 1.3) * 0.5);
      };
    },
  ],
  [
    14,
    (u, s) => {
      const t = 641 + s,
        T = tracks[0],
        st = at(t)[0],
        y = T.calmYaw(t, 1.8),
        k = 5.4 + 1.2 * Math.sin(u * 2.4);
      T.pos(t, A);
      const c = Math.cos(y),
        n = Math.sin(y),
        side = mix(-1.1, -2.3, ease(u)),
        a = A.clone();
      look([a.x - c * k - n * side, a.y - n * k + c * side, a.z + 2.4], [a.x + c * 15, a.y + n * 15, a.z - 7.4], 52);
      W.aim(a.x + c * 210, a.y + n * 210, 0, 340);
      footprint(T, t, ships[0].lines, W.heightAt);
      render(cam, { who: 0, soon: 1, fill: 0.1, thick: 0.32, lines: true });
      const f = inset(T, t, X - 84 - 620, 118, 620);
      return () => {
        shade(Y * 0.62, Y, 0.78);
        f();
        if (s < 6.8)
          words(["Each crew gets a flight file from Lupad.", "ArduPilot, a real autopilot, flies it here."], s * 0.5);
        else words(["The crew watches the screen", "and taps: water, or dry."], (s - 6.8) * 0.5);
        g.globalAlpha = 1;
      };
    },
  ],
  [
    7,
    (u, s) => {
      const t = 703 + s * 1.6,
        T = tracks[0];
      at(t);
      eyeCamera(T, t, cam, X / Y);
      T.pos(t, A);
      W.aim(A.x, A.y, 0, 190);
      render(cam, { who: 0, soon: 0.7, fill: 0.05, thick: 0.18, hide: 0 });
      return () => {
        shade(Y * 0.55, Y, 0.8);
        words(["From straight above, houses hide little:", "98% of the street is in view."], s * 0.5);
      };
    },
  ],
  [
    13,
    (u, s) => {
      const t = Math.min(956, 956 * ease(Math.min(1, s / 11.4)) * 0.35 + 956 * Math.min(1, s / 11.4) * 0.65),
        st = at(t),
        a = mix(-0.32, 0.1, ease(u)),
        R = mix(3650, 3250, u);
      look([-560 + Math.sin(a) * R * 0.8, 740 - Math.cos(a) * R * 0.8, R * 0.9], [-560, 800, 0], 47, 60);
      W.aim(-150, 1300, 0, 2300);
      render(cam, { map: true, soon: 0.5, fill: 0.62, thick: 0.9 });
      const seen = st.reduce((q, v) => q + v.seen, 0),
        wet = st.reduce((q, v) => q + v.water, 0);
      const where = tracks.map((T) => T.pos(t, new THREE.Vector3()).project(cam));
      return () => {
        where.forEach((p, i) => {
          const x = ((p.x + 1) / 2) * X,
            y = ((1 - p.y) / 2) * Y;
          g.beginPath();
          g.arc(x, y, 23, 0, 7);
          g.fillStyle = "#fff";
          g.fill();
          g.beginPath();
          g.arc(x, y, 19, 0, 7);
          g.fillStyle = COLOURS[i];
          g.fill();
          g.fillStyle = "#fff";
          g.font = `600 27px ${TXT}`;
          g.textAlign = "center";
          g.fillText(i + 1, x, y + 10);
          g.textAlign = "left";
        });
        shade(Y * 0.7, Y, 0.88);
        let x = 84;
        g.globalAlpha = ease(s);
        x = label(`${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`, "minutes", x, Y - 176);
        x = label(String(seen), "squares seen", x, Y - 176);
        label(String(wet), "with water", x, Y - 176);
        g.globalAlpha = 1;
        words(["Four drones. No internet needed."], s * 0.4);
      };
    },
  ],
  [
    6,
    (u, s) => {
      at(956);
      const a = 0.1 + u * 0.02,
        R = 3250 - u * 60;
      look([-560 + Math.sin(a) * R * 0.8, 740 - Math.cos(a) * R * 0.8, R * 0.9], [-560, 800, 0], 47, 60);
      W.aim(-150, 1300, 0, 2300);
      render(cam, { map: true, soon: 0.5, fill: 0.62, thick: 0.9 });
      return () => {
        g.fillStyle = `rgba(34,27,20,${0.86 * ease(s * 1.6)})`;
        g.fillRect(0, 0, X, Y);
        g.globalAlpha = ease(s * 1.4 - 0.3);
        g.fillStyle = "#fff";
        g.font = `600 150px ${NUM}`;
        g.fillText("Lupad", 84, 330);
        g.font = `500 52px ${TXT}`;
        g.fillText("Flood maps from the drones a town already has. Free, open source.", 84, 420);
        g.fillStyle = "#ffc08a";
        g.font = `600 52px ${TXT}`;
        g.fillText("github.com/BFAlajid/floodswarm", 84, 510);
        g.fillStyle = "#e9dfcf";
        g.font = `500 34px ${TXT}`;
        [
          "A simulation: Webots and ArduPilot. No real drone has flown this yet.",
          "House heights, water depth and most trees are made up.",
          "Houses and streets: OpenStreetMap contributors. Flood: EOS-RS, contains modified Copernicus Sentinel data 2025.",
        ].forEach((l, i) => g.fillText(l, 84, 800 + i * 52));
        g.globalAlpha = 1;
      };
    },
  ],
];
const FADE = 12; // frames in which one scene melts into the next
const starts = scenes.reduce((a, [s]) => [...a, a.at(-1) + Math.round(s * FPS)], [0]);
function scene(k, i) {
  const n = Math.round(scenes[k][0] * FPS),
    after = scenes[k][1](i / (n - 1), i / FPS);
  return after;
}
window.FRAMES = starts.at(-1);
window.STARTS = starts;
window.film = (i, q = 0.93) => {
  const k = starts.findIndex((s, j) => i >= s && i < starts[j + 1]),
    f = i - starts[k];
  g.globalAlpha = 1;
  const after = scene(k, f);
  g.drawImage(gl, 0, 0);
  after();
  const left = starts[k + 1] - i;
  if (k < scenes.length - 1 && left <= FADE && scenes[k + 1][0] !== 6) {
    const keep = g.getImageData(0, 0, X, Y),
      c = new OffscreenCanvas(X, Y);
    c.getContext("2d").putImageData(keep, 0, 0);
    const next = scene(k + 1, 0);
    g.drawImage(gl, 0, 0);
    next();
    g.globalAlpha = 1 - ease((FADE - left + 1) / (FADE + 1));
    g.drawImage(c, 0, 0);
    g.globalAlpha = 1;
  }
  return out.toDataURL("image/jpeg", q);
};
window.READY = true;
