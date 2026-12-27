/** What goes on in drones that think for themselves: the route each has in mind, who hears whom, who knows what. The data comes from sim/town/minds.py. */
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import { LineSegments2 } from "three/addons/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/addons/lines/LineSegmentsGeometry.js";
import { COLOURS, EXTRA, THREE } from "./world.js";

const NEVER = 65535,
  secs = (a) => Float32Array.from(a, (v) => (v === NEVER ? 1e9 : v / 10));
/** How many of a sorted list are not later than t. */
const upTo = (a, t) => {
  let i = 0,
    j = a.length;
  while (i < j) {
    const m = (i + j) >> 1;
    if (a[m] <= t) i = m + 1;
    else j = m;
  }
  return i;
};
const COLOUR_WATER = "vec3(.10, .44, .93)",
  COLOUR_DRY = "vec3(.95, .95, .92)",
  COLOUR_WRONG = "vec3(.93, .10, .12)";

/** A line of up to n pieces that changes while you look. Dashes are 30 m long and stay where they are. */
function rope(n, colour, width, dash) {
  const g = new LineSegmentsGeometry(),
    far = new THREE.InstancedInterleavedBuffer(new Float32Array(n * 2), 2);
  g.setPositions(new Float32Array(n * 6));
  g.setAttribute("instanceDistanceStart", new THREE.InterleavedBufferAttribute(far, 1, 0));
  g.setAttribute("instanceDistanceEnd", new THREE.InterleavedBufferAttribute(far, 1, 1));
  const m = new LineMaterial({
      color: colour,
      linewidth: width,
      transparent: true,
      fog: false,
      dashed: dash,
      dashSize: 34,
      gapSize: 18,
      depthWrite: false,
    }),
    o = new LineSegments2(g, m),
    at = g.attributes.instanceStart.data;
  o.frustumCulled = false;
  o.layers.set(EXTRA);
  o.renderOrder = 4;
  /** p: x, y, z, x, y, z ... of the corners, k of them */
  o.lay = (p, k) => {
    const c = Math.min(n, Math.max(0, k - 1));
    let d = 0;
    for (let i = c - 1; i >= 0; i--) {
      for (let j = 0; j < 6; j++) at.array[i * 6 + j] = p[i * 3 + j];
      const l = Math.hypot(p[i * 3 + 3] - p[i * 3], p[i * 3 + 4] - p[i * 3 + 1], p[i * 3 + 5] - p[i * 3 + 2]);
      far.array[i * 2 + 1] = 1e5 - d;
      far.array[i * 2] = 1e5 - (d += l);
    }
    at.needsUpdate = far.needsUpdate = true;
    g.instanceCount = c;
    o.visible = c > 0;
  };
  return o;
}

export function minds(B, scene, tracks, heightAt) {
  const [mx, my] = B.mid,
    sp = B.a("sqP"),
    sw = B.a("sqW"),
    n = sw.length,
    nd = B.drones.length,
    first = new Float32Array(n).fill(1e9),
    knew = new Float32Array(n * 4).fill(1e9),
    says = new Float32Array(n),
    mine = new Float32Array(n),
    looks = [], // [second, square, says water], of all drones, in the order of time
    heads = [];
  for (let k = 0; k < nd; k++) {
    const l = B.a(`l${k}S`),
      own = secs(B.a(`k${k}${k}`));
    l.forEach((s, i) => {
      looks.push([own[i], s, B.drones[k].squares[i][3]]);
      first[s] = own[i];
      says[s] = B.drones[k].squares[i][3];
      for (let j = 0; j < nd; j++) knew[s * 4 + j] = secs([B.a(`k${j}${k}`)[i]])[0];
    });
  }
  looks.sort((a, b) => a[0] - b[0]);
  for (let k = 0; k < nd; k++) {
    const N = B.a(`w${k}N`),
      T = secs(B.a(`w${k}T`)),
      S = B.a(`w${k}S`),
      A = secs(B.a(`w${k}A`)),
      P = B.a(`w${k}P`),
      routes = [];
    let i = 0;
    N.forEach((m, r) => {
      const p = new Float32Array(m * 3);
      for (let j = 0; j < m; j++) {
        p[j * 3] = P[(i + j) * 3] / 10 + mx;
        p[j * 3 + 1] = P[(i + j) * 3 + 1] / 10 + my;
        p[j * 3 + 2] = P[(i + j) * 3 + 2] / 10;
      }
      const s = S.subarray(i, i + m),
        a = A.subarray(i, i + m),
        old = routes[r - 1],
        now = Array.from(s).filter((v) => v !== NEVER);
      /* a brain thinks its route over some 40 times a flight and mostly keeps it: is this one really another one? */
      let news = null;
      if (old) {
        const left = Array.from(old.s).filter((v, j) => v !== NEVER && old.a[j] > 1e8);
        if (left.join() !== now.join()) {
          const in_ = now.filter((v) => !left.includes(v)).length,
            out = left.filter((v) => !now.includes(v)).length;
          news = { in: in_, out };
        }
      }
      routes.push({ t: T[r], p, s, a, news });
      i += m;
    });
    const knows = Array.from({ length: nd }, (_, j) => secs(B.a(`k${k}${j}`)));
    heads.push({
      routes,
      start: routes.map((r) => r.t),
      turns: routes.filter((r) => r.news).map((r) => r.t),
      own: knows[k],
      heard: Float32Array.from(knows.flatMap((v, j) => (j === k ? [] : Array.from(v)))).sort(),
      mail: Array.from({ length: nd }, (_, j) => {
        const t = secs(B.a(`m${k}T`)),
          f = B.a(`m${k}F`);
        return t.filter((_, q) => f[q] === j).sort();
      }),
    });
  }
  const allMail = Float32Array.from(heads.flatMap((h) => h.mail.flatMap((m) => Array.from(m)))).sort(),
    allTurns = Float32Array.from(heads.flatMap((h) => h.turns)).sort(),
    lookT = Float32Array.from(looks, (l) => l[0]),
    waterT = Float32Array.from(
      looks.filter((l) => l[2]),
      (l) => l[0],
    ),
    wrongT = Float32Array.from(
      looks.filter((l) => l[2] !== sw[l[1]]),
      (l) => l[0],
    );

  /* a frame on the ground for every square: white as long as a route goes there, then what the eye said */
  const g = new THREE.PlaneGeometry(1, 1),
    m = new THREE.ShaderMaterial({
      transparent: true,
      depthTest: false,
      depthWrite: false,
      uniforms: {
        t: { value: 0 },
        fill: { value: 0.3 },
        who: { value: -1 },
        soon: { value: 0 },
        gain: { value: 1 },
        thick: { value: 0.35 },
      },
      vertexShader: `attribute float first, says, wet, mine; attribute vec4 knew; uniform float who; varying vec2 u; varying float a, w, bad, will;
void main(){ u = uv; a = who < -.5 ? first : who < .5 ? knew.x : who < 1.5 ? knew.y : who < 2.5 ? knew.z : knew.w; w = says; bad = abs(says - wet); will = mine; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }`,
      fragmentShader: `varying vec2 u; varying float a, w, bad, will; uniform float t, fill, soon, gain, thick;
void main(){ float age = t - a; vec2 e = min(u, 1. - u) * 120.; float edge = min(e.x, e.y), px = fwidth(edge);
  bool wrong = bad > .5; float half_ = max(thick * (wrong ? 2.2 : 1.), px * (wrong ? 1.3 : .8)), line = 1. - smoothstep(half_, half_ + max(px, .2) * 1.4, abs(edge - 2.6));
  if (age < 0.) { if (soon <= 0. || will < .5) discard; gl_FragColor = vec4(1., 1., 1., line * .42 * soon); return; }
  float pop = exp(-age * 1.4); vec3 c = w > .5 ? ${COLOUR_WATER} : ${COLOUR_DRY}; float in_ = step(2.6, edge);
  float la = line * (wrong ? 1. : w > .5 ? .95 : .55), fa = in_ * (w > .5 ? fill : fill * .3) + in_ * pop * .22;
  gl_FragColor = la > fa ? vec4(mix(wrong ? ${COLOUR_WRONG} : c, vec3(1.), pop * .4), gain * la) : vec4(mix(c, vec3(1.), pop * .55), gain * fa);
  #include <colorspace_fragment>
}`,
    }),
    mesh = new THREE.InstancedMesh(g, m, n),
    M = new THREE.Matrix4();
  for (let i = 0; i < n; i++) {
    const x = sp[i * 3] / 10 + mx,
      y = sp[i * 3 + 1] / 10 + my;
    mesh.setMatrixAt(i, M.makeScale(114, 114, 1).setPosition(x, y, heightAt(x, y) + 2));
  }
  for (const [k, v, size] of [
    ["first", first, 1],
    ["says", says, 1],
    ["wet", Float32Array.from(sw), 1],
    ["mine", mine, 1],
    ["knew", knew, 4],
  ])
    g.setAttribute(k, new THREE.InstancedBufferAttribute(v, size));
  mesh.frustumCulled = false;
  mesh.layers.set(EXTRA);
  mesh.renderOrder = 3;
  scene.add(mesh);

  const plans = tracks.map((_, i) => rope(90, COLOURS[i], 2.2, true)),
    links = [];
  for (let a = 0; a < nd; a++)
    for (let b = a + 1; b < nd; b++) links.push(Object.assign(rope(1, "#ffffff", 1.6, false), { a, b }));
  scene.add(...plans, ...links);
  const V = new THREE.Vector3(),
    P = new Float32Array(91 * 3),
    X = tracks.map(() => new THREE.Vector3());
  let was = "";
  const all = (on) => {
    mesh.visible = on;
    for (const o of [...plans, ...links]) o.visible = on && o.visible;
  };
  return {
    u: m.uniforms,
    heads,
    end: Math.max(...tracks.map((T) => T.end)),
    hide: () => all(false),
    size: (w, h) => {
      for (const o of [...plans, ...links]) o.material.resolution.set(w, h);
    },
    /** Second t, seen by drone who, or by somebody who sees all (-1). hold: how many seconds a message stays on the screen. */
    set(t, who, { hold = 0.6, near = false } = {}) {
      mesh.visible = true;
      m.uniforms.t.value = t;
      m.uniforms.who.value = who;
      const now = heads.map((h) => h.routes[Math.max(0, upTo(h.start, t) - 1)]),
        key = `${who}:${now.map((r) => r.t)}`;
      if (key !== was) {
        was = key;
        mine.fill(0);
        now.forEach((r, k) => {
          if (who < 0 || who === k) for (const s of r.s) if (s !== NEVER) mine[s] = 1;
        });
        g.attributes.mine.needsUpdate = true;
      }
      tracks.forEach((T, k) => {
        T.pos(t, X[k]);
        const r = now[k],
          o = plans[k];
        if ((who >= 0 && who !== k) || t >= T.end - 1 || X[k].z < T.z + 1) return void (o.visible = false);
        let c = 1;
        P.set([X[k].x, X[k].y, near ? X[k].z - 0.6 : X[k].z]);
        for (let i = 1; i < r.a.length && c < 90; i++)
          if (r.a[i] > t) {
            P.set(r.p.subarray(i * 3, i * 3 + 3), c * 3);
            c++;
          }
        o.lay(P, c);
        const age = t - r.t;
        o.material.linewidth = (near ? 3 : 2.2) + (r.news && age < 1.5 * hold ? 2.2 * (1 - age / (1.5 * hold)) : 0);
        o.material.opacity = near ? 0.9 : 0.95;
      });
      for (const o of links) {
        const heard = (a, b) => {
            const l = heads[a].mail[b],
              i = upTo(l, t);
            return i ? t - l[i - 1] : 1e9;
          },
          age = Math.min(heard(o.a, o.b), heard(o.b, o.a)),
          show = age < hold && (who < 0 || o.a === who || o.b === who);
        o.visible = show;
        if (!show) continue;
        P.set([X[o.a].x, X[o.a].y, X[o.a].z, X[o.b].x, X[o.b].y, X[o.b].z]);
        o.lay(P, 2);
        o.material.opacity = 0.75 * (1 - age / hold);
      }
    },
    /** The last change of the route of drone k, when it is younger than some seconds. */
    news(k, t, young) {
      const r = heads[k].routes[Math.max(0, upTo(heads[k].start, t) - 1)];
      return r.news && t - r.t < young && t >= r.t ? r.news : null;
    },
    count(t, k = -1) {
      const h = heads[k];
      return {
        all: upTo(lookT, t),
        water: upTo(waterT, t),
        wrong: upTo(wrongT, t),
        turns: upTo(h ? h.turns : allTurns, t),
        mail: h ? h.mail.reduce((a, m) => a + upTo(m, t), 0) : upTo(allMail, t),
        own: h ? upTo(h.own, t) : 0,
        heard: h ? upTo(h.heard, t) : 0,
      };
    },
    V,
  };
}
