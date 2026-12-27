/** The page: four drones over Talisay, with a brain in each of them or with Lupad's files. The scene is in world.js, what the brains think in minds.js. */
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { minds } from "./minds.js";
import { COLOURS, THREE, camera, eyeCamera, fleet, footprint, load, marks, town, tracksOf } from "./world.js";

const $ = (s) => document.querySelector(s),
  canvas = $("#view"),
  phone = matchMedia("(max-width:760px)").matches || /Android|iPhone|iPad|Mobile/.test(navigator.userAgent);
const S = { t: 24, speed: 15, play: true, who: 0, all: true, view: "map", mind: true };
/* how long each step of loading takes on this device, for "What is real" */
const steps = [],
  step = (name) => steps.push([name, performance.now(), document.hidden]);

function stop(why) {
  $("#load").hidden = false;
  $("#load").replaceChildren(Object.assign(document.createElement("p"), { textContent: why }));
}
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: !phone, powerPreference: "high-performance" });
} catch {
  stop(
    "This browser cannot draw in 3D. Chrome, Edge, Firefox and Safari of the last years can. Sometimes it is only switched off: look for hardware acceleration in the browser's settings.",
  );
  throw new Error("no WebGL");
}
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.98;
renderer.autoClear = false;

/* a bar shows how much has come */
let got = 0;
const ALL = $("#load").dataset.mb,
  seen = (n) => {
    got += n / 1e6;
    $("#load i").style.setProperty("--p", Math.min(98, (98 * got) / ALL));
    $("#mb").textContent = `${Math.min(got, ALL).toFixed(1)} of ${ALL} MB`;
  };

let D, W, brains, X; // the town, the scene, the flight with brains, and which of the two flights is on the screen
const F = {};
try {
  step("page and three.js");
  [D, brains] = await Promise.all([load("", "town.json", seen), load("", "minds.json", seen)]);
  step("town file");
  W = await town(D, renderer, { big: !phone, step, seen });
} catch (e) {
  stop(`The town did not load: ${e.message}. Reload the page to try again.`);
  throw e;
}
for (const [name, D_] of [
  ["file", D],
  ["mind", { ...D, ...brains, a: (k) => (brains.has(k) ? brains : D).a(k) }],
]) {
  const tracks = tracksOf(D_);
  F[name] = {
    drones: D_.drones,
    tracks,
    ships: fleet(D_, W.scene, tracks),
    M: name === "mind" ? minds(brains, W.scene, tracks, W.heightAt) : marks(D_, W.scene, tracks, W.heightAt),
    end: Math.max(...tracks.map((t) => t.end)),
  };
}
step("drones");
/** Puts one of the two flights on the screen. */
function show() {
  X = F[S.mind ? "mind" : "file"];
  for (const f of Object.values(F))
    if (f !== X) for (const s of f.ships) s.group.visible = s.trail.visible = s.lines.visible = false;
  if (S.mind) F.file.M.mesh.visible = false;
  else F.mind.M.hide();
  if (!S.mind) X.M.mesh.visible = true;
  S.t = Math.min(S.t, X.end);
  $("#t").max = X.end.toFixed(1);
}
show();

/* ---------- controls ---------- */
const ICON = {
    true: '<svg viewBox="0 0 18 18"><path d="M3 2h4v14H3zM11 2h4v14h-4z"/></svg>',
    false: '<svg viewBox="0 0 18 18"><path d="M4 2l12 7-12 7z"/></svg>',
  },
  clock = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
$("#who").innerHTML =
  `<button data-i="-1" style="--c:#fff" aria-label="All drones">All</button>` +
  X.tracks
    .map((_, i) => `<button data-i="${i}" style="--c:${COLOURS[i]}" aria-label="Drone ${i + 1}">${i + 1}</button>`)
    .join("");
$("#names").innerHTML =
  D.labels.map(([, , , w], i) => `<span data-l="${i}" class="${w ? "w" : ""}"></span>`).join("") +
  X.tracks
    .map(
      (_, i) => `<button data-i="${i}" style="--c:${COLOURS[i]}" aria-label="Follow drone ${i + 1}">${i + 1}</button>`,
    )
    .join("");
D.labels.forEach(([n], i) => ($(`[data-l="${i}"]`).textContent = n));
$("#flights").innerHTML =
  "<tr><th>Drone</th><th>Flew</th><th>Squares</th><th>Battery used</th></tr>" +
  D.drones
    .map(
      (d, i) =>
        `<tr><td>${i + 1}</td><td>${Math.round(d.secs / 60)} min, ${d.km} km</td><td>${d.squares.length}</td><td>${Math.round(d.used)}%</td></tr>`,
    )
    .join("");
$("#brains").innerHTML =
  "<tr><th>Drone</th><th>Flew</th><th>Squares</th><th>Route changed</th><th>Battery used</th></tr>" +
  brains.drones
    .map(
      (d, i) =>
        `<tr><td>${i + 1}</td><td>${Math.round(d.secs / 60)} min, ${d.km} km</td><td>${d.squares.length}</td><td>${F.mind.M.heads[i].turns.length}x</td><td>${Math.round(d.used)}%</td></tr>`,
    )
    .join("");
const orbit = new OrbitControls(camera(50, 1, 5, 40000), canvas);
orbit.enableDamping = true;
orbit.maxPolarAngle = 1.45;
orbit.minDistance = 40;
orbit.maxDistance = 12000;
if (phone) {
  orbit.object.position.set(-560, -5000, 6300);
  orbit.target.set(-560, 1500, 0);
} else {
  orbit.object.position.set(0, -2900, 2700);
  orbit.target.set(260, 1050, 0);
}
orbit.enabled = false;
const main = camera(50, 1, 0.4, 40000),
  eye = camera(50, 16 / 9, 2, 3000);

function press() {
  $("#play").innerHTML = ICON[S.play];
  $("#play").setAttribute("aria-label", S.play ? "Pause" : "Play");
  $("#speed").textContent = `${S.speed}x`;
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === S.view)));
  document
    .querySelectorAll("#mind button")
    .forEach((b) => b.setAttribute("aria-pressed", String(!!+b.dataset.m === S.mind)));
  const all = S.mind && S.view === "map";
  $("#who [data-i='-1']").hidden = !all;
  document
    .querySelectorAll("#who button")
    .forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.i === (all && S.all ? -1 : S.who))));
  $("header p").textContent = TEXT[S.mind ? "mind" : "file"];
  $("#cam span").textContent = S.mind
    ? `${phone ? "The" : "What the"} eye of drone ${S.who + 1}${phone ? "" : " sees"}`
    : "What the crew sees";
  $("#cam").hidden = S.view === "camera";
  $("#names").hidden = S.view !== "map";
  orbit.enabled = S.view === "map";
  $("header").hidden = S.view === "camera" && phone;
}
/** What this device is and how it copes, in words. */
function machine() {
  const gl = renderer.getContext(),
    x = gl.getExtension("WEBGL_debug_renderer_info"),
    card = String(gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER)).replace(
      /^ANGLE \([^,]*, *([^,(]*).*$/,
      "$1",
    ),
    s = (a, b) => `${((b - a) / 1000).toFixed(1)} s`;
  cost();
  $("#machine").textContent =
    `${card.trim()}. Ready after ${s(0, steps.at(-1)[1])}. One picture of ${Math.round(w * ratio)} x ${Math.round(h * ratio)} ` +
    `takes ${spent < 10 ? spent.toFixed(1) : Math.round(spent)} thousandths of a second, water ${mirror ? "with" : "without"} a mirror.`;
  $("#steps").textContent =
    steps
      .map(([n, t, away], i) => `${n} ${s(i ? steps[i - 1][1] : 0, t)}${away ? " (tab in the background)" : ""}`)
      .join(", ") + ".";
}
const TEXT = {
  mind: "Nobody steers them. Each has a brain and an eye for water of its own, tells the others by radio what it saw, and changes its route in the air. ArduPilot flew them in the Webots simulator, against a 10 m/s wind.",
  file: "The flood of 4 November 2025, where a satellite saw it. The flights are Lupad's files, flown by ArduPilot in the Webots simulator against a 10 m/s wind.",
};
const view = (v) => {
  if (v === "about") {
    machine();
    $("#about").hidden = false;
  } else S.view = v;
  press();
};
document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => view(b.dataset.v)));
$("#shut").onclick = () => ($("#about").hidden = true);
document.querySelectorAll("#who button,#names button").forEach(
  (b) =>
    (b.onclick = () => {
      if (+b.dataset.i < 0) S.all = true;
      else {
        S.who = +b.dataset.i;
        S.all = false;
      }
      if (b.closest("#names")) view("follow");
      press();
    }),
);
document.querySelectorAll("#mind button").forEach(
  (b) =>
    (b.onclick = () => {
      S.mind = !!+b.dataset.m;
      show();
      press();
    }),
);
$("#play").onclick = () => {
  S.play = !S.play;
  if (S.play && S.t >= X.end - 1) S.t = 0;
  press();
};
$("#speed").onclick = () => {
  S.speed = { 1: 4, 4: 15, 15: 60, 60: 1 }[S.speed];
  press();
};
$("#t").oninput = (e) => (S.t = +e.target.value);
addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.metaKey || e.ctrlKey) return;
  if (e.key === " " && e.target.tagName !== "BUTTON") $("#play").click();
  else if (e.key >= "1" && e.key <= "4") {
    S.who = +e.key - 1;
    S.all = false;
    press();
  } else if (e.key === "Escape") $("#about").hidden = true;
  else return;
  e.preventDefault();
});

/* ---------- drawing ---------- */
let ratio = Math.min(devicePixelRatio, phone ? 1.6 : 2),
  w = 0,
  h = 0;
function size() {
  w = innerWidth;
  h = innerHeight;
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  for (const c of [main, orbit.object]) {
    c.aspect = w / h;
    c.updateProjectionMatrix();
  }
  for (const f of Object.values(F)) for (const s of f.ships) s.trail.material.resolution.set(w, h);
  F.mind.M.size(w, h);
}
addEventListener("resize", size);
const foot = new ResizeObserver(([e]) =>
  document.documentElement.style.setProperty("--f", `${e.target.offsetHeight}px`),
);
foot.observe($("footer"));
new ResizeObserver(([e]) => document.documentElement.style.setProperty("--h", `${e.target.offsetHeight}px`)).observe(
  $("header"),
);
const A = new THREE.Vector3(),
  B = new THREE.Vector3(),
  fact = (n, l) => `<div><span class="n">${n}</span> ${l}</div>`;

export function follow(T, t, cam, { back = 5.6, up = 2.7, side = 0, ahead = 15, down = 8.2, r = 1.6 } = {}) {
  const y = T.calmYaw(t, r),
    c = Math.cos(y),
    s = Math.sin(y);
  T.pos(t, A);
  cam.up.set(0, 0, 1);
  cam.position.set(A.x - c * back - s * side, A.y - s * back + c * side, A.z + up);
  cam.lookAt(A.x + c * ahead, A.y + s * ahead, A.z - down);
  return cam;
}
function draw(cam, x, y, ww, hh, inset) {
  renderer.setViewport(x, y, ww, hh);
  renderer.setScissor(x, y, ww, hh);
  renderer.setScissorTest(true);
  const map = S.view === "map" && !inset,
    { u } = X.M;
  if (!S.mind) u.only.value = map ? -1 : S.who;
  u.soon.value = map ? 0.55 : 1;
  u.fill.value = map ? 0.6 : inset ? 0.06 : S.view === "camera" ? 0.05 : 0.11;
  u.thick.value = map ? 0.6 : inset || S.view === "camera" ? 0.16 : 0.3;
  X.ships.forEach((s, i) => {
    s.group.visible = !inset || i !== S.who;
    s.trail.visible = map;
    s.lines.visible = !inset && S.view === "follow" && i === S.who;
  });
  W.mirror.on.value = 0;
  if (mirror && !inset) {
    W.reflect(cam, 5);
    renderer.setViewport(x, y, ww, hh);
    renderer.setScissor(x, y, ww, hh);
    renderer.setScissorTest(true);
  }
  renderer.clear(true, true, true);
  renderer.render(W.scene, cam);
}
let mirror = !phone;
/** Draws the state S. Gives back what every drone does at that moment. */
function picture() {
  const T = X.tracks[S.who],
    st = X.ships.map((s) => s.set(S.t));
  if (S.mind)
    X.M.set(S.t, S.view === "map" && S.all ? -1 : S.who, {
      hold: Math.max(0.7, S.speed * 0.24),
      near: S.view !== "map",
    });
  else X.M.u.t.value = S.t;
  let cam = main;
  if (S.view === "map") {
    orbit.update();
    cam = orbit.object;
    const d = cam.position.distanceTo(orbit.target);
    W.aim(orbit.target.x, orbit.target.y, 0, Math.min(1500, Math.max(200, d * 0.6)));
  } else if (S.view === "camera") {
    eyeCamera(T, S.t, main, w / h);
    T.pos(S.t, A);
    W.aim(A.x, A.y, 0, 170);
  } else {
    main.fov = 52;
    main.near = 0.4;
    main.far = 40000;
    main.aspect = w / h;
    main.updateProjectionMatrix();
    follow(T, S.t, main);
    const y = T.calmYaw(S.t);
    W.aim(A.x + Math.cos(y) * 210, A.y + Math.sin(y) * 210, 0, 330);
    footprint(T, S.t, X.ships[S.who].lines, W.heightAt);
  }
  draw(cam, 0, 0, w, h, false);
  if (S.view !== "camera") {
    const r = $("#cam").getBoundingClientRect();
    eyeCamera(T, S.t, eye);
    T.pos(S.t, B);
    if (S.view === "map") W.aim(B.x, B.y, 0, 170);
    draw(eye, r.left, h - r.bottom, r.width, r.height, true);
  }
  return st;
}

/* ---------- how fast is this device? ---------- */
const SLOW = 28; // milliseconds that a picture may cost
let spent = 0;
/** Milliseconds for one picture, found by drawing some. The browser's own clock says nothing when another window covers this one. */
function cost(ms = 250) {
  const gl = renderer.getContext(),
    dot = new Uint8Array(4),
    one = () => {
      picture();
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, dot); // waits until it is really drawn
    };
  one();
  const a = performance.now();
  let n = 0;
  for (; !n || (performance.now() - a < ms && n < 60); n++) one();
  return (spent = (performance.now() - a) / n);
}
/** A slow device gets water without a mirror, then a coarser picture, not a slower one. */
function fit() {
  let ms = cost();
  if (ms > SLOW && mirror) {
    mirror = false;
    ms = cost();
  }
  while (ms > SLOW && ratio > 0.7) {
    ratio = Math.max(0.7, ratio * Math.max(0.6, Math.sqrt(SLOW / ms) * 0.95));
    size();
    ms = cost();
  }
}

/** The numbers under the picture, when the drones think for themselves. */
function thoughts(s) {
  const all = S.view === "map" && S.all,
    c = F.mind.M.count(S.t, all ? -1 : S.who);
  $("#facts").classList.toggle("four", phone);
  if (phone)
    return all
      ? fact(c.all, "squares seen") +
          fact(c.water, "with water") +
          fact(c.wrong, "times wrong") +
          fact(c.turns, "route changes")
      : fact(`${c.own + c.heard} of ${c.all}`, "squares known") +
          fact(c.own, "its own") +
          fact(c.heard, "by radio") +
          fact(c.turns, "route changes");
  if (all)
    return (
      fact(c.all, "squares seen") +
      fact(c.water, "with water, say the drones") +
      fact(c.wrong, "times wrong") +
      fact(c.turns, "route changes") +
      fact(c.mail.toLocaleString("en"), "messages heard") +
      fact(clock(S.t), "since the first take-off")
    );
  const knows =
    fact(`${c.own + c.heard} of ${c.all}`, `squares known, ${c.own} its own, ${c.heard} by radio`) +
    fact(c.turns, "route changes");
  return S.view === "map"
    ? knows + fact(c.mail.toLocaleString("en"), "messages heard") + fact(clock(S.t), "since the first take-off")
    : fact(`${Math.max(0, s.up).toFixed(0)} m`, "up") +
        fact(`${s.speed.toFixed(0)} m/s`, "fast") +
        fact(`${s.battery.toFixed(0)}%`, "battery") +
        knows;
}
let last = performance.now(),
  slow = 0,
  frames = 0,
  words = 0;
function frame(now) {
  const gap = now - last,
    dt = Math.min(0.1, gap / 1000);
  last = now;
  if (!document.hidden && $("#about").hidden) {
    if (S.play) S.t = Math.min(X.end, S.t + dt * S.speed);
    if (S.t >= X.end && S.play) {
      S.play = false;
      press();
    }
    W.time.value += dt;
    const st = picture(),
      T = X.tracks[S.who];
    if (S.view === "map")
      for (const o of $("#names").children) {
        const l = o.dataset.l;
        if (l !== undefined) A.set(D.labels[l][1], D.labels[l][2], 0);
        else X.tracks[o.dataset.i].pos(S.t, A);
        A.project(orbit.object);
        const show = A.z < 1 && Math.abs(A.x) < 1.1 && Math.abs(A.y) < 1.1;
        o.style.display = show ? "" : "none";
        if (show)
          o.style.transform = `translate(-50%,-50%) translate(${((A.x + 1) / 2) * w}px,${((1 - A.y) / 2) * h}px)`;
      }
    if (now - words > 200) {
      words = now;
      const s = st[S.who],
        sq = T.squares.findLast ? T.squares.findLast((q) => q[2] <= S.t) : null,
        all = st.reduce((a, b) => [a[0] + b.seen, a[1] + b.water], [0, 0]);
      $("#facts").className = S.view === "map" ? "map" : "fly";
      $("#facts").innerHTML = S.mind
        ? thoughts(s)
        : S.view === "map"
          ? fact(`${all[0]} of ${X.tracks.reduce((a, b) => a + b.squares.length, 0)}`, "squares seen") +
            fact(all[1], "with water") +
            fact(clock(S.t), "since the first take-off")
          : fact(`${Math.max(0, s.up).toFixed(0)} m`, "up") +
            fact(`${s.speed.toFixed(0)} m/s`, "fast") +
            fact(`${s.wind.toFixed(0)} m/s`, "wind") +
            fact(`${s.battery.toFixed(0)}%`, "battery") +
            fact(`${s.seen} of ${T.squares.length}`, `squares, ${s.water} with water`);
      $("#t").value = S.t;
      $("#time").textContent = clock(S.t);
      const g = $("#tag");
      g.hidden = !(sq && S.t - sq[2] < 5);
      if (!g.hidden) {
        const wrong = S.mind && sq[3] !== sq[4];
        g.textContent = (sq[3] > 0.05 ? "Water" : "Dry") + (wrong ? "? Wrong" : "");
        g.className = wrong ? "x" : sq[3] > 0.05 ? "w" : "";
      }
      const news = S.mind && S.view !== "map" && F.mind.M.news(S.who, S.t, Math.max(4, S.speed * 1.2));
      $("#news").hidden = !news;
      if (news)
        $("#news").textContent =
          (phone ? "New route: " : `Drone ${S.who + 1} changes its route: `) +
          ([news.in && `${news.in} new square${news.in > 1 ? "s" : ""}`, news.out && `${news.out} dropped`]
            .filter(Boolean)
            .join(", ") || "another order");
    }
    /* a phone that gets hot slows down later: look again when pictures come late */
    if (gap < 250 && !window.HOLD) {
      slow += gap;
      if (++frames === 120) {
        if (slow / frames > 45) fit();
        frames = slow = 0;
      }
    }
  }
  if (!window.HOLD) requestAnimationFrame(frame);
}
size();
press();
await renderer.compileAsync?.(W.scene, main);
step("programs for the graphics card");
if (!window.HOLD) fit();
step("first pictures");
$("#load").hidden = true;
/* the sharper ground comes while you watch */
window.LATER = phone ? null : W.sharper().catch((e) => console.warn("the sharper ground did not load:", e.message));
Object.assign(window, {
  LUPAD: {
    S,
    D,
    W,
    F,
    X: () => X,
    show,
    renderer,
    main,
    eye,
    orbit,
    follow,
    eyeCamera,
    footprint,
    frame,
    size,
    press,
    THREE,
  },
});
requestAnimationFrame(frame);
