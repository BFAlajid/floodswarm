/** The page: drone crews over all of Metro Cebu. The scene is in world.js, the data comes from pack.py and pack_story.py. */
import { MapControls } from "three/addons/controls/MapControls.js";
import { H, THREE, W, dots, lines, load, metro, models } from "./world.js";

const $ = (s) => document.querySelector(s),
  canvas = $("#view"),
  phone = matchMedia("(max-width:760px)").matches || /Android|iPhone|iPad|Mobile/.test(navigator.userAgent),
  HOUR = 3600,
  END = 27 * HOUR,
  DUSK = 3 * HOUR,
  DAWN = 16 * HOUR,
  K = 1 / 0.94,
  DRONES = [12, 24, 48],
  BASES = [1, 4];
const S = { t: 0, speed: 240, play: true, view: "above", crew: -1, drones: 24, bases: 1, auto: true },
  key = () => `${S.drones}-${S.bases}`;
function stop(why) {
  $("#load").hidden = false;
  $("#load").replaceChildren(Object.assign(document.createElement("p"), { textContent: why }));
}
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
} catch {
  stop(
    "This browser cannot draw in 3D. Chrome, Edge, Firefox and Safari of the last years can. Sometimes it is only switched off: look for hardware acceleration in the browser's settings.",
  );
  throw new Error("no WebGL");
}
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NoToneMapping;

let part = 0;
const bar = (n) => $("#load i").style.setProperty("--p", (part = Math.max(part, n)));
const tick = setInterval(() => bar(part + (94 - part) * 0.04), 120);
let L, M;
const stories = new Map();

/* ---------- one replay ---------- */
const SHORT = (n) =>
  n
    .replace(/^City of | City$| City \(Opon\)$/g, "")
    .replace("Cebu City (Capital)", "Cebu City")
    .replace(/ \(.*\)$/, "");
async function story(name) {
  if (stories.has(name)) return stories.get(name);
  const D = await load(`story-${name}.json`),
    n = D.a("carN"),
    T = D.a("carT"),
    X = D.a("carX"),
    Y = D.a("carY"),
    crews = [];
  let at = 0;
  for (let c = 0; c < D.crews; c++) {
    crews.push({ i: at, n: n[c], flights: [] });
    at += n[c];
  }
  const ends = [],
    times = [],
    who = [];
  crews.forEach((c, k) => {
    for (let i = c.i; i < c.i + c.n - 1; i++)
      if (T[i + 1] - T[i] < 30) {
        ends.push(X[i] * K, Y[i] * K, -999, X[i + 1] * K, Y[i + 1] * K, -999);
        times.push(T[i], T[i + 1]);
        who.push(k, 0);
      }
  });
  const roads = lines(M.U, {
    ends: new Float32Array(ends),
    times: new Float32Array(times),
    who: new Float32Array(who),
    colour: [1, 0.6, 0.2],
    trail: 1500,
    width: 1.5,
    order: 4,
  });
  const fc = D.a("fCrew"),
    fs = D.a("fStart"),
    fd = D.a("fSecs"),
    fp = D.a("fSpot"),
    fe = D.a("fEnd"),
    fn = D.a("fN"),
    ft = D.a("fT"),
    P = D.a("fP"),
    Z = D.a("fZ"),
    sp = D.a("spotP"),
    sz = D.a("spotZ"),
    e2 = [],
    t2 = [],
    w2 = [];
  for (let f = 0, i = 0; f < fc.length; f++) {
    const s = fp[f],
      x0 = sp[s * 2] * K,
      y0 = sp[s * 2 + 1] * K,
      pts = [[0, x0, y0, sz[s] + 1]];
    pts.push([Math.max(4, (Z[i] - sz[s]) / 5), x0, y0, Z[i]]);
    for (let j = i; j < i + fn[f]; j++)
      pts.push([Math.max(pts.at(-1)[0] + 0.01, ft[j]), P[j * 2] * K, P[j * 2 + 1] * K, Z[j]]);
    pts.push([fd[f], x0, y0, sz[s] + 1]);
    i += fn[f];
    crews[fc[f]].flights.push({ start: fs[f] * 4, secs: fd[f], spot: s, end: fe[f], pts });
    for (let j = 1; j < pts.length; j++) {
      const a = pts[j - 1],
        b = pts[j];
      e2.push(a[1], a[2], a[3], b[1], b[2], b[3]);
      t2.push(fs[f] + a[0] / 4, fs[f] + b[0] / 4);
      w2.push(fc[f], fs[f]);
    }
  }
  const air = lines(M.U, {
    ends: new Float32Array(e2),
    times: new Float32Array(t2),
    who: new Float32Array(w2),
    colour: [1, 0.97, 0.9],
    trail: 420,
    ahead: 3000,
    width: 1.3,
    order: 5,
  });
  /* the clock of what is known */
  const heard = D.a("heard"),
    when = [];
  for (let i = 0; i < M.n; i++) if (M.wet[i] && M.kind[i] < 4 && heard[i] < 65000) when.push(heard[i] * 4);
  when.sort((a, b) => a - b);
  const wt = D.a("wetT"),
    wp = D.a("wetP"),
    wc = D.a("wetC"),
    stops = Array.from(wt, (t, i) => ({ t: t * 4, x: wp[i * 2] * K, y: wp[i * 2 + 1] * K, c: wc[i] })).sort(
      (a, b) => a.t - b.t,
    );
  const o = { D, name, crews, T, X, Y, roads, air, heard, when, stops, home: D.bases[0], bases: D.bases, spots: D.spots };
  /* how far the crews are out, for the view that pulls back by itself */
  o.out = [];
  let far = 0;
  for (let t = 0; t <= DUSK; t += 300) {
    crews.forEach((_, k) => {
      const s = state(o, k, t);
      far = Math.max(far, Math.hypot(s.x - o.home[0], s.y - o.home[1]));
    });
    o.out.push(far);
  }
  stories.set(name, o);
  return o;
}
const last = (n, less) => {
  /* index of the last of n that is not less(…) false */
  let a = 0,
    b = n;
  while (a < b) {
    const m = (a + b) >> 1;
    if (less(m)) a = m + 1;
    else b = m;
  }
  return a - 1;
};
/** Where a crew is at second t, and what it does. */
function state(o, k, t) {
  const c = o.crews[k],
    f = c.flights[last(c.flights.length, (i) => c.flights[i].start <= t)],
    i = last(c.n, (j) => o.T[c.i + j] * 4 <= t),
    a = c.i + Math.max(0, i),
    out = {
      do: "wait",
      x: c.n ? o.X[a] * K : o.home[0],
      y: c.n ? o.Y[a] * K : o.home[1],
      a: 0,
      up: 0,
      flight: f,
      next: c.flights[c.flights.indexOf(f) + 1],
    };
  if (i >= 0 && i + 1 < c.n && o.T[a + 1] - o.T[a] < 30) {
    const g = (t / 4 - o.T[a]) / Math.max(0.25, o.T[a + 1] - o.T[a]),
      dx = (o.X[a + 1] - o.X[a]) * K,
      dy = (o.Y[a + 1] - o.Y[a]) * K;
    out.do = "drive";
    out.x += dx * g;
    out.y += dy * g;
    out.a = Math.atan2(dy, dx);
  }
  if (f && t < f.start + f.secs) {
    const p = f.pts,
      s = t - f.start,
      j = Math.max(0, Math.min(p.length - 2, last(p.length, (q) => p[q][0] <= s))),
      u = p[j],
      v = p[j + 1],
      g = Math.max(0, Math.min(1, (s - u[0]) / Math.max(0.01, v[0] - u[0])));
    out.do = "fly";
    out.car = [out.x, out.y];
    out.x = u[1] + (v[1] - u[1]) * g;
    out.y = u[2] + (v[2] - u[2]) * g;
    out.z = u[3] + (v[3] - u[3]) * g;
    out.a = Math.atan2(v[2] - u[2], v[1] - u[1]);
    out.at = p[0];
  }
  return out;
}

/* ---------- start ---------- */
let O; // the replay on the screen
try {
  L = await load("land.json");
  bar(30);
  M = await metro(L, renderer, { small: phone, step: (s) => bar({ pictures: 50, ground: 62, streets: 76 }[s] ?? 80) });
  O = await story(key());
} catch (e) {
  clearInterval(tick);
  stop(`Metro Cebu did not load: ${e.message}. Reload the page to try again.`);
  throw e;
}
const cam = new THREE.PerspectiveCamera(42, 1, 10, 200000),
  ctl = new MapControls(cam, canvas),
  D0 = dots(160),
  { car, drone } = models();
ctl.enableDamping = true;
ctl.dampingFactor = 0.12;
ctl.maxPolarAngle = 1.36;
ctl.minDistance = 60;
ctl.maxDistance = 120000;
ctl.zoomToCursor = true;
M.scene.add(D0.mesh, car, drone);
car.visible = drone.visible = false;
/* what the camera of the drone sees on the ground */
const foot = lines(M.U, {
  ends: new Float32Array(24),
  times: new Float32Array(8),
  who: new Float32Array(8),
  colour: [1, 1, 1],
  trail: 1e9,
  width: 1.4,
  order: 6,
});
foot.visible = false;
M.scene.add(foot);
const show = (o) => {
  if (O !== o) M.scene.remove(O.roads, O.air);
  O = o;
  M.scene.add(o.roads, o.air);
  M.know(o.heard);
  if (S.crew >= o.crews.length) S.crew = 0;
};
show(O);

/* names */
const towns = L.names.map((n, i) => {
  const x = [],
    y = [];
  for (let k = 0; k < M.n; k++)
    if (M.town[k] === i && M.kind[k] <= 1) {
      x.push(M.A[k * 2]);
      y.push(M.A[k * 2 + 1]);
    }
  const mid = (a) => a.sort((p, q) => p - q)[a.length >> 1];
  return { n: SHORT(n), x: mid(x), y: mid(y) };
});
$("#names").innerHTML =
  towns.map(() => "<span></span>").join("") + '<span class="s"></span>'.repeat(4);
towns.forEach((t, i) => {
  t.e = $("#names").children[i];
  t.e.textContent = t.n;
});
const homes = [...document.querySelectorAll("#names .s")];

/* ---------- controls ---------- */
const ICON = {
    true: '<svg viewBox="0 0 18 18"><path d="M3 2h4v14H3zM11 2h4v14h-4z"/></svg>',
    false: '<svg viewBox="0 0 18 18"><path d="M4 2l12 7-12 7z"/></svg>',
  },
  /* the line of time shows the hours of light; the night is a narrow gap */
  NIGHT = 0.045,
  LIGHT = DUSK + END - DAWN,
  place = (t) =>
    t <= DUSK
      ? (t / LIGHT) * (1 - NIGHT)
      : t < DAWN
        ? (DUSK / LIGHT) * (1 - NIGHT) + ((t - DUSK) / (DAWN - DUSK)) * NIGHT
        : ((t - DAWN + DUSK) / LIGHT) * (1 - NIGHT) + NIGHT,
  time = (x) => {
    const a = (DUSK / LIGHT) * (1 - NIGHT);
    return x <= a
      ? (x / (1 - NIGHT)) * LIGHT
      : x < a + NIGHT
        ? DUSK + ((x - a) / NIGHT) * (DAWN - DUSK)
        : ((x - NIGHT) / (1 - NIGHT)) * LIGHT - DUSK + DAWN;
  },
  clock = (t) => {
    const m = Math.floor(t / 60) + 14 * 60,
      h = Math.floor(m / 60);
    return `${h < 24 ? "Tue 4 Nov" : "Wed 5 Nov"} ${String(h % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
  },
  known = (o, t) => (last(o.when.length, (i) => o.when[i] <= t) + 1) / o.D.near;
const SPEEDS = { above: [60, 240, 900], follow: [4, 15, 60, 240] };
$("#fleet").innerHTML = DRONES.map((n) => `<button data-n="${n}">${n}</button>`).join("") + "<span>drones</span>";
$("#bases").innerHTML = BASES.map((n) => `<button data-n="${n}">${n}</button>`).join("") + "<span>bases</span>";
function press() {
  $("#play").innerHTML = ICON[S.play];
  $("#play").setAttribute("aria-label", S.play ? "Pause" : "Play");
  $("#speed").textContent = S.speed < 60 ? `${S.speed}x` : `${S.speed / 60} min/s`;
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === S.view)));
  document
    .querySelectorAll("#fleet button")
    .forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.n === S.drones)));
  document
    .querySelectorAll("#bases button")
    .forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.n === S.bases)));
  $("#crew").hidden = S.view !== "follow";
  $("#sub").textContent =
    `${O.D.crews} drones, each with its own car and crew, leave from ${O.D.start} at 2 p.m. on 4 November 2025.`;
  curve();
}
let curves = {};
function curve() {
  const b = $("#line").getBoundingClientRect(),
    w = b.width,
    h = b.height,
    top = 18,
    low = h - 20,
    y = (s) => low - s * (low - top);
  if (!w) return;
  const path = (f) => {
    let d = "";
    for (let i = 0; i <= 240; i++) {
      const x = i / 240;
      d += `${i ? "L" : "M"}${(x * w).toFixed(1)} ${y(f(time(x))).toFixed(1)}`;
    }
    return d;
  };
  const a = place(DUSK) * w,
    c = place(DAWN) * w,
    mark = (t, s, al = "middle") =>
      `<path d="M${place(t) * w} ${low}v4" stroke="#e9dfcf99"/><text x="${place(t) * w}" y="${h - 3}" text-anchor="${al}">${s}</text>`,
    main = path((t) => known(O, t)),
    [d_, b_] = O.name.split("-"),
    rival = BASES.find((n) => String(n) !== b_),
    other = curves[`${d_}-${rival}`],
    at = other && ((t) => other[Math.min(other.length - 1, Math.floor(t / 600))] / 1000);
  $("#line svg").innerHTML =
    `<path d="M0 ${y(1)}H${w}M0 ${y(0.5)}H${w}" stroke="#ffffff30" stroke-dasharray="2 5"/><path d="M0 ${low}H${w}" stroke="#ffffff60"/>` +
    `<rect x="${a}" y="${top - 4}" width="${c - a}" height="${low - top + 4}" fill="#0b1220" opacity=".75"/>` +
    `<path d="${main}L${w} ${low}L0 ${low}Z" fill="#2f82f0" opacity=".34"/>` +
    (at
      ? `<path d="${path(at)}" fill="none" stroke="#ffffffa0" stroke-dasharray="5 4"/><text x="${place(DAWN + 5 * HOUR) * w}" y="${y(at(DAWN + 5 * HOUR)) + (rival > 1 ? -6 : 16)}" text-anchor="middle">${rival > 1 ? `with ${rival} bases` : "with 1 base"}</text>`
      : "") +
    `<path d="${main}" fill="none" stroke="#8cc2ff" stroke-width="2.5"/>` +
    `<text x="${w - 2}" y="${y(1) - 4}" text-anchor="end" opacity=".8">all flooded streets</text>` +
    mark(0, "14:00", "start") +
    (w > 520 ? mark(DUSK, "17:00", "end") : "") +
    mark(DAWN, w > 520 ? "6:00" : "6:00", "start") +
    mark(DAWN + 6 * HOUR, "12:00") +
    mark(END, "17:00", "end") +
    `<g id="now"><path d="M0 ${top - 6}V${low}" stroke="#fff" stroke-width="2"/><circle r="6" fill="#fff"/></g>`;
  now();
}
function now() {
  const g = $("#now"),
    b = $("#line").getBoundingClientRect();
  if (!g) return;
  const x = place(S.t) * b.width,
    low = b.height - 20;
  g.setAttribute("transform", `translate(${x.toFixed(1)} 0)`);
  g.lastChild.setAttribute("cy", (low - known(O, S.t) * (low - 18)).toFixed(1));
}
/** What this device is and how it copes, in words. */
function machine() {
  const gl = renderer.getContext(),
    x = gl.getExtension("WEBGL_debug_renderer_info"),
    card = String(gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER)).replace(
      /^ANGLE \([^,]*, *([^,(]*).*$/,
      "$1",
    ),
    ms = cost(),
    say = (v) => (v < 10 ? v.toFixed(1) : String(Math.round(v)));
  $("#machine").textContent =
    `${card.trim()}. Ready after ${say(ready / 1000)} s. One picture of ${Math.round(w * ratio)} x ${Math.round(h * ratio)} takes ` +
    `${say(ms)} thousandths of a second, with ${M.blocks.reduce((a, b) => a + (b.visible ? b.geometry.instanceCount : 0), 0).toLocaleString("en")} houses in it.`;
}
const view = (v) => {
  if (v === "about") {
    machine();
    $("#about").hidden = false;
    return;
  }
  if (v === S.view) {
    if (v === "above") S.auto = true;
    return;
  }
  S.view = v;
  if (v === "follow") {
    if (S.crew < 0) S.crew = pick();
    S.speed = 15;
    fly = { d: 620, el: 0.75 };
  } else {
    S.speed = 240;
    S.auto = true;
    S.crew = -1;
  }
  press();
};
/** A crew that is worth a look right now: one in the air. */
const pick = () => {
  const s = O.crews.map((_, k) => state(O, k, S.t).do);
  return Math.max(0, s.indexOf("fly") >= 0 ? s.indexOf("fly") : s.indexOf("drive"));
};
document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => view(b.dataset.v)));
$("#shut").onclick = () => ($("#about").hidden = true);
const turn = (d) => {
  S.crew = (S.crew + d + O.crews.length) % O.crews.length;
  press();
};
$("#prev").onclick = () => turn(-1);
$("#next").onclick = () => turn(1);
$("#play").onclick = () => {
  S.play = !S.play;
  if (S.play && S.t >= END - 1) {
    S.t = 0;
    S.auto = S.view === "above";
  }
  press();
};
$("#speed").onclick = () => {
  const l = SPEEDS[S.view];
  S.speed = l[(l.indexOf(S.speed) + 1) % l.length];
  press();
};
document.querySelectorAll("#fleet button,#bases button").forEach(
  (b) =>
    (b.onclick = async () => {
      S[b.closest("#bases") ? "bases" : "drones"] = +b.dataset.n;
      const text = b.textContent;
      b.textContent = "…";
      try {
        const o = await story(key());
        if (key() === o.name) show(o);
      } finally {
        b.textContent = text;
        press();
      }
    }),
);
$("#t").oninput = (e) => {
  S.t = time(+e.target.value / 1000);
  S.auto = false;
};
addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.metaKey || e.ctrlKey) return;
  if (e.key === " " && e.target.tagName !== "BUTTON") $("#play").click();
  else if (e.key === "Escape") $("#about").hidden = true;
  else return;
  e.preventDefault();
});
ctl.addEventListener("start", () => (S.auto = false));
canvas.addEventListener("wheel", () => (S.auto = false), { passive: true });
/* a tap on a crew follows it */
let down = null;
canvas.addEventListener("pointerdown", (e) => (down = [e.clientX, e.clientY, performance.now()]));
canvas.addEventListener("pointerup", (e) => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 8 || performance.now() - down[2] > 500) return;
  let best = 30,
    who = -1;
  const v = new THREE.Vector3();
  O.crews.forEach((_, k) => {
    const s = state(O, k, S.t);
    v.set(s.x, s.y, s.z ?? M.heightAt(s.x, s.y)).project(cam);
    const d = Math.hypot(((v.x + 1) / 2) * w - e.clientX, ((1 - v.y) / 2) * h - e.clientY);
    if (v.z < 1 && d < best) {
      best = d;
      who = k;
    }
  });
  if (who >= 0) {
    S.crew = who;
    if (S.view === "follow") press();
    else view("follow");
  }
});

/* ---------- drawing ---------- */
let ready = 0, // milliseconds from the start to the first picture
  ratio = Math.min(devicePixelRatio, 2),
  w = 0,
  h = 0,
  fly = null,
  tall = false;
function size() {
  w = innerWidth;
  h = innerHeight;
  tall = h > w * 1.15;
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  cam.aspect = w / h;
  /* what the camera looks at belongs in the middle of what the panels leave free */
  cam.setViewOffset(w, h, 0, Math.round(($("footer").offsetHeight - (tall ? 110 : 40)) / 2), w, h);
  D0.mesh.material.uniforms.ratio.value = ratio;
  curve();
}
addEventListener("resize", size);
new ResizeObserver(([e]) => {
  document.documentElement.style.setProperty("--f", `${e.target.offsetHeight}px`);
  size();
}).observe($("footer"));
const A = new THREE.Vector3(),
  T = new THREE.Vector3(),
  was = { crew: -1, p: new THREE.Vector3() },
  DIR = () => (tall ? [-0.6, -0.8] : [0.5, -0.866]);
/** The view that pulls back as the crews spread out. */
function whole(t) {
  const i = Math.max(0, Math.min(O.out.length - 1, t / 300)),
    r0 = O.out[Math.floor(i)],
    r1 = O.out[Math.min(O.out.length - 1, Math.floor(i) + 1)],
    r = Math.max(2600, r0 + (r1 - r0) * (i % 1)) * 1.12,
    k = Math.min(1, r / 24000),
    full = tall ? 92000 : Math.max(60000, 84000 / Math.max(1, w / h / 1.1));
  const d = Math.min(full, r * (tall ? 4.4 : 3.1)),
    x = O.home[0] * (1 - k) + (tall ? 1500 : -500) * k,
    y = O.home[1] * (1 - k) + (tall ? -6500 : -1500) * k;
  return { x, y, d, el: 0.95 };
}
function aim(x, y, z, d, el, dir, soft) {
  T.set(x, y, z);
  A.set(x + dir[0] * Math.cos(el) * d, y + dir[1] * Math.cos(el) * d, z + Math.sin(el) * d);
  ctl.target.lerp(T, soft);
  cam.position.lerp(A, soft);
}
/* the numbers carry the signs of the map, so they are its legend too */
const SIGN = {
    fly: '<svg viewBox="-9 -9 18 18"><circle r="8" fill="#ec781c" stroke="#fff" stroke-width="2"/><path d="M-4-4L4 4M4-4L-4 4" stroke="#fff" stroke-width="2.4"/></svg>',
    drive: '<svg viewBox="-9 -9 18 18"><path d="M-7-7H7V7H-7z" fill="#ec781c" stroke="#fff" stroke-width="3"/></svg>',
    water: '<svg viewBox="-9 -9 18 18"><circle r="6.5" fill="none" stroke="#bfeeff" stroke-width="3"/></svg>',
    blind: '<svg viewBox="-9 -9 18 18"><path d="M-8 0H8" stroke="#ff5c33" stroke-width="6"/></svg>',
  },
  fact = (n, l, id = "", sign = "") =>
    `<div${id ? ` id="${id}"` : ""}>${SIGN[sign] ?? ""}<span class="n">${n}</span> <small>${l}</small></div>`;
const PLACE = (s) => {
  const [n, t] = O.spots[s] ?? ["", 0];
  /* a place without a name of its own has only a word of the map: "pitch", "parking" */
  return /\p{Lu}/u.test(n) ? `${n}, ${SHORT(L.names[t])}` : SHORT(L.names[t]);
};
/** Draws the state S. */
function picture(soft = 1) {
  const st = O.crews.map((_, k) => state(O, k, S.t)),
    hour = (14 + S.t / HOUR) % 24;
  M.U.now.value = S.t / 4;
  M.U.over.value = Math.max(0, Math.min(1, (S.t - END + 1500) / 1500));
  M.U.wave.value = (performance.now() / 1000) % 1000;
  O.roads.material.uniforms.calm.value = O.air.material.uniforms.calm.value = S.view === "follow" ? 0.3 : 1;
  M.light(hour);
  O.roads.material.uniforms.sel.value = O.air.material.uniforms.sel.value = S.view === "follow" ? S.crew : -1;
  if (S.view === "above") {
    was.crew = -1;
    if (S.auto) {
      const v = whole(S.t);
      aim(v.x, v.y, 0, v.d, v.el, DIR(), soft);
    }
  } else {
    const s = st[S.crew],
      z = s.z ?? M.heightAt(s.x, s.y) + 2;
    /* the view moves along with the crew; on the way to another one it glides */
    T.set(s.x, s.y, z);
    if (was.crew === S.crew) {
      was.p.subVectors(T, was.p);
      ctl.target.add(was.p);
      cam.position.add(was.p);
    } else fly ??= { d: cam.position.distanceTo(ctl.target), el: 0.75 };
    was.crew = S.crew;
    was.p.copy(T);
    if (fly) {
      aim(s.x, s.y, z, fly.d, fly.el, DIR(), Math.min(1, soft * 1.6));
      if ((fly.done = (fly.done ?? 0) + soft) > 4 || soft === 1) fly = null;
    }
  }
  ctl.enablePan = S.view === "above";
  ctl.zoomToCursor = S.view === "above";
  ctl.touches.ONE = S.view === "above" ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  ctl.mouseButtons.LEFT = S.view === "above" ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
  ctl.update();
  if (S.view === "above") {
    ctl.target.x = Math.max(-W / 2, Math.min(W / 2, ctl.target.x));
    ctl.target.y = Math.max(-H / 2, Math.min(H / 2, ctl.target.y));
  }
  const low = M.heightAt(cam.position.x, cam.position.y) + 12;
  if (cam.position.z < low) cam.position.z = low;
  const dist = cam.position.distanceTo(ctl.target);
  cam.near = Math.max(0.5, dist * 0.02);
  cam.far = dist * 5 + 130000;
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld();
  M.look(cam, ctl.target, h);
  for (const o of [O.roads, O.air, foot]) o.material.uniforms.size.value.set(w, h);
  /* crews */
  const list = [],
    big = S.view === "above" ? (dist > 30000 ? 15 : 19) : 20,
    near = S.view === "follow" && dist < 1600,
    i1 = last(O.stops.length, (i) => O.stops[i].t <= S.t);
  for (let i = i1; i >= 0 && S.t - O.stops[i].t < 900; i--) {
    const q = O.stops[i],
      age = (S.t - q.t) / 900;
    list.push([q.x, q.y, M.heightAt(q.x, q.y) + 2, 3, 13 + 13 * age, 0.95 * (1 - age)]);
  }
  for (const b of O.bases) list.push([b[0], b[1], M.heightAt(b[0], b[1]) + 2, 4, 20, 1]);
  st.forEach((s, k) => {
    const mine = S.view === "follow" && k === S.crew;
    if (mine && near) return;
    const z = s.z ?? M.heightAt(s.x, s.y) + 3;
    list.push([s.x, s.y, z, s.do === "fly" ? 1 : s.do === "drive" ? 0 : 2, mine ? big + 8 : s.do === "wait" ? big - 3 : big, 1]);
  });
  D0.set(list);
  const me = S.view === "follow" ? st[S.crew] : null;
  car.visible = drone.visible = foot.visible = false;
  if (me && near) {
    const grow = Math.max(1, dist / 130),
      at = me.car ?? [me.x, me.y];
    car.visible = true;
    car.position.set(at[0], at[1], M.heightAt(...at) + 0.4);
    car.rotation.z = me.do === "drive" ? me.a : car.rotation.z;
    car.scale.setScalar(grow);
    if (me.do === "fly") {
      drone.visible = true;
      drone.position.set(me.x, me.y, me.z);
      drone.rotation.set(0, me.up, me.a);
      drone.scale.setScalar(Math.max(1, dist / 24));
      const up = me.z - M.heightAt(me.x, me.y),
        c = Math.cos(me.a),
        s = Math.sin(me.a),
        p = [
          [1, 1],
          [1, -1],
          [-1, -1],
          [-1, 1],
        ].map(([a, b]) => {
          const f = a * up * 0.405,
            g = b * up * 0.72;
          return [me.x + c * f - s * g, me.y + s * f + c * g];
        }),
        e = foot.geometry.attributes.a.data;
      p.forEach((q, i) => {
        const r = p[(i + 1) % 4];
        e.array.set([q[0], q[1], -999, r[0], r[1], -999], i * 6);
      });
      e.needsUpdate = true;
      foot.visible = up > 25;
    }
  }
  renderer.render(M.scene, cam);
  return st;
}
/** Words, numbers and names, a few times a second. */
function words(st) {
  const c = { fly: 0, drive: 0, wait: 0 };
  st.forEach((s) => c[s.do]++);
  const dark = S.t > DUSK && S.t < DAWN,
    back = last(O.stops.length, (i) => O.stops[i].t <= S.t) + 1;
  $("#facts").innerHTML =
    fact(`${Math.round(known(O, S.t) * 100)}%`, "of the flooded streets known", "known") +
    fact(clock(S.t).slice(-5), clock(S.t).slice(0, -6) + (dark ? ", night" : "")) +
    fact(c.fly, "in the air", "", "fly") +
    fact(c.drive, "on the road", "", "drive") +
    fact(back, "turned back at water", "", "water") +
    (S.t > END - 1500 ? fact("Red", "flooded, not seen", "", "blind") : "");
  if (S.view === "follow") {
    const s = st[S.crew],
      to = s.next && PLACE(s.next.spot),
      met = O.stops.filter((q) => q.c === S.crew && q.t <= S.t).length,
      n = O.crews[S.crew].flights.filter((f) => f.start <= S.t).length;
    $("#crew b").textContent = `Crew ${S.crew + 1}`;
    $("#crew small").textContent =
      (s.do === "fly"
        ? `Flight ${n} over ${PLACE(s.flight.spot)}`
        : s.do === "drive"
          ? to
            ? `Drives to ${to}`
            : "Drives on"
          : dark
            ? "Waits for the morning"
            : to
              ? `Gets ready for ${to}`
              : "Waits") + (met ? `. Met water ${met} times` : "");
  }
  if (document.activeElement !== $("#t")) $("#t").value = place(S.t) * 1000;
  $("#t").setAttribute("aria-valuetext", clock(S.t));
  now();
}
const box = [];
function labels() {
  const dist = cam.position.distanceTo(ctl.target);
  box.length = 0;
  const put = (e, x, y, z, dx, dy, on) => {
    A.set(x, y, z).project(cam);
    const X = ((A.x + 1) / 2) * w,
      Y = ((1 - A.y) / 2) * h,
      wide = (e.textContent.length * 7.4) / 2 + 6;
    let ok = on && A.z < 1 && X > -40 && X < w + 40 && Y > (tall ? 130 : 60) && Y < h - $("footer").offsetHeight + 24;
    if (ok) for (const b of box) if (Math.abs(b[0] - X) < b[2] + wide && Math.abs(b[1] - Y - dy) < 19) ok = false;
    e.style.display = ok ? "" : "none";
    if (ok) {
      box.push([X, Y + dy, wide]);
      e.style.transform = `translate(-50%,-50%) translate(${X + dx}px,${Y + dy}px)`;
    }
  };
  homes.forEach((e, i) => {
    const b = O.bases[i];
    if (b && e.textContent !== b[2]) e.textContent = b[2];
    if (b) put(e, b[0], b[1], M.heightAt(b[0], b[1]), 0, -20, true);
    else e.style.display = "none";
  });
  for (const t of towns)
    put(t.e, t.x, t.y, M.heightAt(t.x, t.y) + 40, 0, 0, dist > 2500 && !O.bases.some((b) => b[2] === t.n));
}

/* ---------- how fast is this device? ---------- */
const SLOW = 30;
function cost(ms = 220) {
  const gl = renderer.getContext(),
    dot = new Uint8Array(4),
    one = () => {
      picture(0);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, dot); // waits until it is really drawn
    };
  one();
  const a = performance.now();
  let n = 0;
  for (; !n || (performance.now() - a < ms && n < 40); n++) one();
  return (performance.now() - a) / n;
}
/** A slow device gets a coarser picture, not a slower one. */
function fit() {
  let ms = cost();
  while (ms > SLOW && ratio > 0.75) {
    ratio = Math.max(0.75, ratio * Math.max(0.6, Math.sqrt(SLOW / ms) * 0.95));
    size();
    ms = cost();
  }
  return ms;
}
let before = performance.now(),
  said = 0,
  slow = 0,
  frames = 0;
function frame(t) {
  const gap = t - before,
    dt = Math.max(0, Math.min(0.1, gap / 1000)); // the first picture can carry a time from before the start
  before = t;
  if (!document.hidden && $("#about").hidden) {
    if (S.play) {
      const night = S.t > DUSK + 900 && S.t < DAWN - 1500;
      S.t = Math.min(END, S.t + dt * (night ? Math.max(S.speed, (DAWN - DUSK) / 5) : S.speed));
      if (S.t >= END) {
        S.play = false;
        press();
      }
    }
    const st = picture(1 - Math.exp(-dt * 2.4));
    labels();
    if (t - said > 160) {
      said = t;
      words(st);
    }
    if (gap < 250 && !window.HOLD) {
      slow += gap;
      if (++frames === 120) {
        if (slow / frames > 48) fit();
        frames = slow = 0;
      }
    }
  }
  if (!window.HOLD) requestAnimationFrame(frame);
}
size();
press();
picture(1);
clearInterval(tick);
bar(100);
Object.assign(window, { METRO: { S, M, O: () => O, state, story, show, picture, words, labels, frame, size, press, view, cam, ctl, renderer, THREE, load, whole, fit, cost, known, place, time, setFly: (v) => (fly = v) } });
if (!window.HOLD) {
  fit();
  requestAnimationFrame(frame);
}
$("#load").hidden = true;
ready = performance.now();
/* the rest comes while you watch */
const later = async () => {
  M.houses(await load("houses0.json"));
  await M.trees();
  if (!phone) M.houses(await load("houses1.json"));
  curves = await (await fetch("runs.json")).json();
  curve();
};
window.LATER = later().catch((e) => console.warn("houses or trees did not load:", e.message));
