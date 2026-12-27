/** Metro Cebu as a three.js scene. x east, y north, z up, metres from the middle of the map. */
import * as THREE from "three";
import { gunzipSync } from "fflate";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
export { THREE };
const TYPES = {
  i2: Int16Array,
  u2: Uint16Array,
  u1: Uint8Array,
  i1: Int8Array,
  f4: Float32Array,
  u4: Uint32Array,
  i4: Int32Array,
};
/** A file of pack.py: a small head and its arrays. seen: hears how many bytes have come, as they come. */
export async function load(name, seen = () => {}) {
  const r = await fetch(name);
  if (!r.ok) throw new Error(`${name} did not load (${r.status})`);
  const words = new TextDecoder(),
    from = r.body.getReader();
  let text = "";
  for (let c; !(c = await from.read()).done;) {
    seen(c.value.length);
    text += words.decode(c.value, { stream: true });
  }
  const b = gunzipSync(Uint8Array.from(atob(JSON.parse(text).gz), (c) => c.charCodeAt(0))),
    n = new DataView(b.buffer, b.byteOffset).getUint32(0, true),
    head = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + n))),
    body = b.slice(4 + n).buffer;
  return {
    ...head,
    a: (k) => {
      const [type, at, n, step] = head.arrays[k],
        v = new TYPES[type](body, at, n);
      /* packed as steps from the number some places before: add them up, once */
      if (step) for (let i = step; i < n; i++) v[i] += v[i - step];
      head.arrays[k][3] = 0;
      return v;
    },
  };
}

export const W = 69000,
  H = 64000,
  SUN = new THREE.Vector3(-0.621, -0.485, 0.616).normalize();
const SEA = [40 / 255, 66 / 255, 78 / 255],
  num = (v) => v.toFixed(4);

/** The height of the ground in a shader, with the same triangles as the mesh. */
const GROUND = `uniform highp sampler2D zMap; uniform vec4 zBox;
float groundAt(vec2 p){ vec2 u = (p - zBox.xy) * zBox.z; vec2 c = clamp(floor(u), vec2(0.), vec2(textureSize(zMap, 0) - 2)), f = clamp(u - c, 0., 1.); ivec2 i = ivec2(c);
  float a = texelFetch(zMap, i, 0).r, b = texelFetch(zMap, i + ivec2(1, 0), 0).r, d = texelFetch(zMap, i + ivec2(0, 1), 0).r, e = texelFetch(zMap, i + ivec2(1, 1), 0).r;
  return f.x > f.y ? a + f.x * (b - a) + f.y * (e - b) : a + f.y * (d - a) + f.x * (e - d); }
`;
const HASH = `float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float soft(vec2 p){ vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
`;

export async function metro(L, renderer, { small, step = () => {}, seen = () => {} }) {
  const scene = new THREE.Scene(),
    U = {
      zMap: { value: null },
      zBox: { value: new THREE.Vector4() },
      now: { value: 0 },
      px: { value: 0.001 },
      ref: { value: 0 },
      dark: { value: 0 },
      zoom: { value: 0 },
      over: { value: 0 },
      wave: { value: 0 },
    },
    black = new THREE.DataTexture(new Uint8Array(4), 1, 1),
    treeU = { tMap: { value: black }, tAt: { value: new THREE.Vector2() } };
  black.needsUpdate = true;
  /* ---- ground ---- */
  const raw = L.a("ground"),
    nx = L.nx,
    ny = L.ny,
    z1 = new Float32Array(nx * ny);
  for (let j = 0, k = 0; j < ny; j++) for (let i = 0, v = 0; i < nx; i++, k++) z1[k] = (v += raw[k]) / 10 - 1;
  const every = small ? 2 : 1,
    gx = Math.floor((nx - 1) / every) + 1,
    gy = Math.floor((ny - 1) / every) + 1,
    cell = L.step * every,
    Z = new Float32Array(gx * gy);
  for (let j = 0; j < gy; j++) for (let i = 0; i < gx; i++) Z[j * gx + i] = z1[j * every * nx + i * every];
  const zt = new THREE.DataTexture(Z, gx, gy, THREE.RedFormat, THREE.FloatType);
  zt.needsUpdate = true;
  U.zMap.value = zt;
  U.zBox.value.set(-W / 2, -H / 2, 1 / cell, 0);
  const heightAt = (x, y) => {
    const u = (x + W / 2) / cell,
      v = (y + H / 2) / cell,
      i = Math.max(0, Math.min(gx - 2, Math.floor(u))),
      j = Math.max(0, Math.min(gy - 2, Math.floor(v))),
      f = Math.max(0, Math.min(1, u - i)),
      g = Math.max(0, Math.min(1, v - j)),
      k = j * gx + i,
      a = Z[k],
      b = Z[k + 1],
      d = Z[k + gx],
      e = Z[k + gx + 1];
    return f > g ? a + f * (b - a) + g * (e - b) : a + g * (d - a) + f * (e - d);
  };
  const loader = new THREE.TextureLoader(),
    picture = async (n) => {
      const t = await loader.loadAsync(n);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = Math.min(renderer.capabilities.getMaxAnisotropy(), 8);
      seen(performance.getEntriesByName(t.image.src).at(-1)?.decodedBodySize || 0);
      return t;
    },
    map = await picture("ground-small.webp");
  step("pictures");
  const sun = new THREE.DirectionalLight(0xffffff, 2.2),
    sky = new THREE.HemisphereLight(0xffffff, 0xffffff, 1.5);
  scene.add(sun, sun.target, sky);
  sun.castShadow = true;
  sun.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  sun.shadow.bias = -0.0008;
  sun.shadow.normalBias = 0.4;
  scene.fog = new THREE.FogExp2(0xb9c4c6, 0.00001);
  const earth = new THREE.MeshLambertMaterial({ map });
  earth.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, treeU, { wave: U.wave, dark: U.dark });
    s.vertexShader = s.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec2 vXY;")
      .replace("#include <uv_vertex>", `vXY = position.xy; vMapUv = position.xy / vec2(${W}., ${H}.) + .5;`)
      .replace("#include <beginnormal_vertex>", "vec3 objectNormal = vec3(0., 0., 1.);");
    s.fragmentShader = s.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>\nvarying vec2 vXY; uniform sampler2D tMap; uniform float wave, dark; ${HASH}`,
      )
      .replace(
        "#include <map_fragment>",
        `#include <map_fragment>
        { float d = length(vViewPosition), k = exp(-d / 900.); /* close by, the picture alone would be a blur */
          float n = soft(vXY * .06) * .5 + soft(vXY * .31) * .3 + soft(vXY * 1.7) * .2 - .5; diffuseColor.rgb *= 1. + n * k * .75;
          float wa = smoothstep(.34, .6, texture2D(tMap, vMapUv).r) * exp(-d / 2600.); /* the flood: brown water that moves */
          if (wa > .01) { vec2 q = vXY * .11; float a = soft(q + wave * .35) - soft(q * 1.7 - wave * .27 + 9.), b = soft(q * 3.1 + wave * .6) - .5; float g = pow(clamp(.5 + .5 * a + .35 * b, 0., 1.), 5.) * exp(-d / 1500.);
            vec3 mud = mix(vec3(.185, .145, .098), vec3(.27, .235, .185), soft(vXY * .013)); diffuseColor.rgb = mix(diffuseColor.rgb, mud * (1. + .3 * a) + vec3(.30, .33, .35) * g * (1. - .7 * dark), wa); }
          vec2 e = vec2(${W / 2}., ${H / 2}.) - abs(vXY); diffuseColor.rgb = mix(vec3(${SEA.map((v) => num(v ** 2.2))}), diffuseColor.rgb, smoothstep(0., 2600., min(e.x, e.y))); }`,
      );
  };
  const pos = new Float32Array(gx * gy * 3);
  for (let j = 0, k = 0; j < gy; j++)
    for (let i = 0; i < gx; i++, k++) pos.set([i * cell - W / 2, j * cell - H / 2, Z[k]], k * 3);
  const pa = new THREE.BufferAttribute(pos, 3),
    TILE = small ? 40 : 80;
  for (let b = 0; b < gy - 1; b += TILE)
    for (let a = 0; a < gx - 1; a += TILE) {
      const f = [];
      for (let j = b; j < Math.min(b + TILE, gy - 1); j++)
        for (let i = a; i < Math.min(a + TILE, gx - 1); i++) {
          const k = j * gx + i;
          f.push(k, k + 1, k + gx + 1, k, k + gx + 1, k + gx);
        }
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", pa);
      g.setIndex(new THREE.BufferAttribute(new Uint32Array(f), 1));
      const m = (TILE * cell) / 2;
      g.boundingSphere = new THREE.Sphere(
        new THREE.Vector3(a * cell - W / 2 + m, b * cell - H / 2 + m, 300),
        m * 1.42 + 700,
      );
      const o = new THREE.Mesh(g, earth);
      o.receiveShadow = true;
      scene.add(o);
    }
  const sea = new THREE.Mesh(
    new THREE.CircleGeometry(400000, 64),
    new THREE.MeshLambertMaterial({ color: new THREE.Color().setRGB(...SEA, THREE.SRGBColorSpace) }),
  );
  sea.position.z = -1.5;
  scene.add(sea);
  step("ground");

  /* ---- streets ---- */
  const n = L.pieces,
    d = L.a("delta"),
    jump = L.a("jump"),
    to = L.a("to"),
    cls = L.a("cls"),
    A = new Float32Array(n * 2),
    B = new Float32Array(n * 2);
  {
    let x = 0,
      y = 0,
      q = 0,
      at = jump[0];
    for (let i = 0; i < n; i++) {
      if (i === at) {
        x += to[q * 2];
        y += to[q * 2 + 1];
        at += jump[++q] ?? 1e9;
      }
      A[i * 2] = x;
      A[i * 2 + 1] = y;
      B[i * 2] = x += d[i * 2];
      B[i * 2 + 1] = y += d[i * 2 + 1];
    }
  }
  const wet = Uint8Array.from(cls, (c) => (c >> 4) & 1),
    kind = Uint8Array.from(cls, (c) => c & 7),
    town = L.a("town");
  /* what is under water comes last, so that it is drawn on top */
  const order = Array.from({ length: n }, (_, i) => i)
    .filter((i) => !small || kind[i] < 4 || wet[i])
    .sort((i, j) => wet[i] - wet[j] || kind[j] - kind[i]);
  const sg = new THREE.InstancedBufferGeometry(),
    pick = (src, w, T = Float32Array) => {
      const o = new T(order.length * w);
      order.forEach((i, k) => {
        for (let c = 0; c < w; c++) o[k * w + c] = src[i * w + c];
      });
      return new THREE.InstancedBufferAttribute(o, w);
    };
  sg.setAttribute("position", new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3));
  sg.setIndex([0, 1, 2, 0, 2, 3]);
  sg.setAttribute("a", pick(A, 2));
  sg.setAttribute("b", pick(B, 2));
  const info = new Uint8Array(n * 4);
  for (let i = 0; i < n; i++) info.set([kind[i], wet[i], town[i] < 0 ? 0 : 1, 0], i * 4);
  sg.setAttribute("info", pick(info, 4, Uint8Array));
  const heardA = new THREE.InstancedBufferAttribute(new Uint16Array(order.length).fill(65535), 1);
  sg.setAttribute("heard", heardA);
  sg.instanceCount = order.length;
  const streets = new THREE.Mesh(
    sg,
    new THREE.ShaderMaterial({
      uniforms: U,
      transparent: true,
      depthWrite: false,
      vertexShader: `attribute vec2 a, b; attribute vec4 info; attribute float heard; uniform float now, px, ref, dark, zoom, over; varying vec4 vC; varying float vS; ${GROUND}
void main(){ vec2 d = b - a; float l = length(d); d /= max(l, .1); vec2 n = vec2(-d.y, d.x), p = mix(a, b, position.x);
  float dist = length(cameraPosition - vec3(p, ref)), age = now - heard; bool known = heard < 65000. && age > 0., out_ = abs(heard - 65534.) < .5 || info.z < .5; /* 65534: no drone may look there */ float w = info.x < .5 ? 7. : info.x < 1.5 ? 4.6 : info.x < 2.5 ? 3.6 : info.x < 3.5 ? 2.8 : 1.8;
  bool blue = known && info.y > .5; float thin = info.x < 1.5 ? .62 : .42; /* half the width in pixels, at least */
  float m = blue ? mix(1.5, 1., zoom) + 2.6 * exp(-age / 40.) : known ? thin : thin * .9; float r = max(blue ? w + 1.2 : w, m * px * dist);
  float day = known ? 1. : 0.; vec3 c = known ? mix(vec3(1., .965, .88), vec3(.80, .77, .70), zoom) : mix(vec3(.36, .37, .38), vec3(.44, .44, .43), zoom); float al = known ? .8 : .52; al *= mix(clamp(w * 2. / (px * dist) * 1.6 + .34, .0, 1.), 1., known ? .35 : 0.);
  if (out_ && !blue) { c = vec3(.42, .43, .43); al *= .55; }
  al = mix(al, 1., zoom); if (!known && info.y > .5) al *= mix(1., .5, zoom);
  if (!known && info.y > .5 && !out_ && over > 0.) { c = mix(c, vec3(1., .36, .20), over); al = mix(al, .95, over); r = max(r, 1.5 * px * dist * over); }
  if (blue) { c = mix(vec3(.10, .52, 1.), vec3(.85, .97, 1.), exp(-age / 25.)); al = .98; }
  if (known && !blue) c = mix(c, vec3(1.), exp(-age / 25.));
  c = mix(c, c * (blue ? 1. : known ? .62 : .45), dark);
  p += n * position.y * r + d * (position.x * 2. - 1.) * r * .55; vC = vec4(c, al); vS = position.y;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, groundAt(p) + .35 + dist * .0022, 1.); }`,
      fragmentShader: `varying vec4 vC; varying float vS; void main(){ gl_FragColor = vec4(vC.rgb, vC.a * smoothstep(1., .62, abs(vS))); }`,
    }),
  );
  streets.frustumCulled = false;
  streets.renderOrder = 2;
  scene.add(streets);
  const know = (heard) => {
    order.forEach((i, k) => (heardA.array[k] = heard[i]));
    heardA.needsUpdate = true;
  };
  step("streets");

  /* ---- houses ---- */
  const V = [],
    F = [];
  const quad = (...p) => {
    const k = V.length / 4;
    p.forEach((q) => V.push(...q));
    F.push(k, k + 1, k + 2);
    if (p.length > 3) F.push(k, k + 2, k + 3);
  };
  /* sign along the long side, sign along the short side, 0 foot 1 eave 2 ridge, face */
  quad([-1, -1, 0, 0], [1, -1, 0, 0], [1, -1, 1, 0], [-1, -1, 1, 0]);
  quad([1, 1, 0, 1], [-1, 1, 0, 1], [-1, 1, 1, 1], [1, 1, 1, 1]);
  quad([1, -1, 0, 2], [1, 1, 0, 2], [1, 1, 1, 2], [1, -1, 1, 2]);
  quad([-1, 1, 0, 3], [-1, -1, 0, 3], [-1, -1, 1, 3], [-1, 1, 1, 3]);
  quad([-1, -1, 1, 4], [1, -1, 1, 4], [1, 0, 2, 4], [-1, 0, 2, 4]);
  quad([1, 1, 1, 5], [-1, 1, 1, 5], [-1, 0, 2, 5], [1, 0, 2, 5]);
  quad([1, -1, 1, 6], [1, 1, 1, 6], [1, 0, 2, 6]);
  quad([-1, 1, 1, 7], [-1, -1, 1, 7], [-1, 0, 2, 7]);
  const cornerA = new THREE.BufferAttribute(new Float32Array(V), 4),
    dummy = new THREE.BufferAttribute(new Float32Array((V.length / 4) * 3), 3),
    faceI = new THREE.BufferAttribute(new Uint16Array(F), 1);
  const HOUSE = `attribute vec4 q, iB; attribute vec2 iP; ${GROUND} ${HASH}
varying vec4 vH; varying vec3 vTint;
void house(out vec3 p, out vec3 nn, mat4 mm){ float L = iB.x * .5, S = iB.y * .5, an = iB.z * ${num(Math.PI / 255)}, h = iB.w * .5; if (S > L) { float t = L; L = S; S = t; an += ${num(Math.PI / 2)}; }
  vec2 c = iP / 2.048, g = (mm * vec4(c, 0., 1.)).xy; float id = hash(g + iB.xy); bool flat_ = S > 15. || h > 9. || (S > 8. && id < .35); float rise = flat_ ? 0. : S * .24, over = q.w > 3.5 && !flat_ ? .45 : 0., hip = flat_ ? 0. : S * mix(.05, .5, step(.4, id));
  p = q.z < .5 ? vec3(q.x * L * .5, q.y * S * .5, -4.) : q.z < 1.5 ? vec3(q.x * (L * .5 + over), q.y * (S * .5 + over), h) : vec3(q.x * (L * .5 - hip), 0., h + rise);
  nn = q.w < .5 ? vec3(0., -1., 0.) : q.w < 1.5 ? vec3(0., 1., 0.) : q.w < 2.5 ? vec3(1., 0., 0.) : q.w < 3.5 ? vec3(-1., 0., 0.) : q.w < 4.5 ? normalize(vec3(0., -rise, S * .5)) : q.w < 5.5 ? normalize(vec3(0., rise, S * .5)) : q.w < 6.5 ? normalize(vec3(rise, 0., max(hip, .01))) : normalize(vec3(-rise, 0., max(hip, .01)));
  float wall = q.w < 3.5 ? 1. : 0.; vH = vec4(q.w < 1.5 ? p.x : p.y, p.z, wall, h);
  float k = fract(id * 7.31), v = .82 + .36 * fract(id * 31.7);
  vec3 roof = flat_ ? mix(vec3(.62, .60, .57), vec3(.75, .74, .71), k) : k < .34 ? vec3(.50, .53, .55) : k < .58 ? vec3(.46, .26, .19) : k < .72 ? vec3(.56, .23, .18) : k < .82 ? vec3(.27, .37, .30) : k < .9 ? vec3(.28, .38, .52) : vec3(.60, .56, .50);
  vec3 side = mix(vec3(.74, .70, .63), vec3(.60, .60, .58), fract(id * 13.7)); vTint = (wall > .5 ? side : roof) * v;
  float ca = cos(an), sa = sin(an); p.xy = mat2(ca, sa, -sa, ca) * p.xy + c; nn.xy = mat2(ca, sa, -sa, ca) * nn.xy; p.z += groundAt(g); }`;
  const stone = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }),
    stoneShade = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
  const build = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader
      .replace("#include <common>", `#include <common>\n${HOUSE}`)
      .replace("#include <beginnormal_vertex>", "vec3 at, objectNormal; house(at, objectNormal, modelMatrix);")
      .replace("#include <begin_vertex>", "vec3 transformed = at;");
  };
  stone.onBeforeCompile = (s) => {
    build(s);
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec4 vH; varying vec3 vTint; uniform float dark;")
      .replace(
        "#include <color_fragment>",
        `diffuseColor.rgb = pow(vTint, vec3(2.2));
        if (vH.z > .5) { float f = 1. - smoothstep(.35, 1.1, fwidth(vH.y)); vec2 w = vec2(fract(vH.x / 2.7), fract(vH.y / 3.1)); float hole = step(.26, w.x) * step(w.x, .74) * step(.34, w.y) * step(w.y, .78) * step(vH.y, vH.w - .35) * step(.4, vH.y);
          diffuseColor.rgb *= mix(vH.w > 9. ? .8 : 1., mix(1., .34, hole), f); }`,
      );
  };
  stoneShade.onBeforeCompile = (s) => {
    build(s);
    s.vertexShader = s.vertexShader.replace(
      "#include <skinbase_vertex>",
      "vec3 at, objectNormal; house(at, objectNormal, modelMatrix);\n#include <skinbase_vertex>",
    );
  };
  const blocks = [];
  /** Houses of one file. They lie in cells of 2 km, the biggest first. */
  const houses = (D) => {
    const xy = D.a("xy"),
      m = xy.length / 3,
      w = D.a("w"),
      l = D.a("l"),
      a = D.a("a"),
      h = D.a("h");
    let at = 0;
    D.cells.forEach((c, i) => {
      const k = D.count[i];
      if (!k) return;
      const P = new Uint16Array(k * 2),
        Q = new Uint8Array(k * 4);
      for (let j = 0; j < k; j++) {
        const o = at + j,
          b = xy[m + o];
        P[j * 2] = xy[o] | ((b & 15) << 8);
        P[j * 2 + 1] = (b >> 4) | (xy[2 * m + o] << 4);
        Q.set([w[o], l[o], a[o], h[o]], j * 4);
      }
      at += k;
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute("position", dummy);
      g.setAttribute("q", cornerA);
      g.setIndex(faceI);
      g.setAttribute("iP", new THREE.InstancedBufferAttribute(P, 2));
      g.setAttribute("iB", new THREE.InstancedBufferAttribute(Q, 4));
      const o = new THREE.Mesh(g, stone),
        x = (c % 35) * 2000 - W / 2,
        y = Math.floor(c / 35) * 2000 - H / 2;
      o.position.set(x, y, 0);
      o.updateMatrixWorld();
      o.matrixAutoUpdate = false;
      o.customDepthMaterial = stoneShade;
      o.castShadow = o.receiveShadow = true;
      const z = heightAt(x + 1000, y + 1000);
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(1000, 1000, z), 1700);
      o.userData = { x: x + 1000, y: y + 1000, z, k };
      blocks.push(o);
      scene.add(o);
    });
  };

  /* ---- trees: a carpet of them moves with the view, the canopy map says which of them stand ---- */
  const crown = new THREE.IcosahedronGeometry(1, small ? 0 : 1),
    cp = crown.attributes.position;
  for (let i = 0; i < cp.count; i++) {
    const v = new THREE.Vector3().fromBufferAttribute(cp, i),
      r = 1 + 0.16 * Math.sin(v.x * 5 + v.y * 3) * Math.cos(v.z * 4 + v.y * 5);
    cp.setXYZ(i, v.x * r, v.y * r, v.z * r * (v.z < 0 ? 0.6 : 0.85));
  }
  crown.computeVertexNormals();
  const SIDE = small ? 110 : 230,
    GAP = 8,
    tg = new THREE.InstancedBufferGeometry(),
    slots = new Int16Array(SIDE * SIDE * 2);
  for (let j = 0; j < SIDE; j++)
    for (let i = 0; i < SIDE; i++) slots.set([i - SIDE / 2, j - SIDE / 2], (j * SIDE + i) * 2);
  tg.setAttribute("position", cp);
  tg.setAttribute("normal", crown.attributes.normal);
  tg.setAttribute("slot", new THREE.InstancedBufferAttribute(slots, 2));
  const leaf = new THREE.MeshLambertMaterial(),
    leafShade = new THREE.MeshDepthMaterial();
  const plant = (s) => {
    Object.assign(s.uniforms, U, treeU);
    s.vertexShader = s.vertexShader
      .replace(
        "#include <common>",
        `#include <common>\nattribute vec2 slot; uniform sampler2D tMap; uniform vec2 tAt; varying vec3 vLeaf; ${GROUND} ${HASH}`,
      )
      .replace(
        "#include <begin_vertex>",
        `vec2 c = tAt + slot, g = (c + .15 + .7 * vec2(hash(c), hash(c + 71.3))) * ${num(GAP)}; vec4 t = textureLod(tMap, g / vec2(${W}., ${H}.) + .5, 0.); float id = hash(c + 9.7), h = clamp(t.g * 255. / 8. * (.75 + .5 * id), 3., 30.), rad = clamp(h * .42, 2., 5.2);
        float is = step(.05 + .9 * hash(c + 33.1), t.b * 1.05) * step(length(slot), ${SIDE / 2 - 1}.); vec3 transformed = is < .5 ? vec3(0., 0., -9000.) : vec3(g + position.xy * rad, groundAt(g) + h * .62 + position.z * min(rad * 1.25, h * .5));
        vLeaf = mix(vec3(.21, .29, .13), vec3(.33, .40, .19), id) * (.72 + .4 * smoothstep(-.6, .8, position.z));`,
      );
  };
  leaf.onBeforeCompile = (s) => {
    plant(s);
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vLeaf;")
      .replace("#include <color_fragment>", "diffuseColor.rgb = pow(vLeaf, vec3(2.2));");
  };
  leafShade.onBeforeCompile = plant;
  const wood = new THREE.Mesh(tg, leaf);
  wood.customDepthMaterial = leafShade;
  wood.castShadow = wood.receiveShadow = true;
  wood.frustumCulled = false;
  wood.visible = false;
  scene.add(wood);
  let planted = false;
  const trees = async () => {
    const t = await loader.loadAsync("trees.webp");
    t.generateMipmaps = false;
    t.minFilter = THREE.LinearFilter;
    treeU.tMap.value = t;
    planted = true;
  };

  /* ---- sky ---- */
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(1, 32, 16),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      depthTest: false,
      uniforms: { ...U, haze: { value: new THREE.Color() }, top: { value: new THREE.Color() } },
      vertexShader:
        "varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; }",
      fragmentShader: `varying vec3 d; uniform vec3 haze, top; uniform float dark; ${HASH}
void main(){ vec3 v = normalize(d); float z = max(v.z, 0.); vec3 c = mix(haze, top, pow(z, .5)); vec2 p = v.xy / (z + .12) * 1.4;
  float n = soft(p) * .5 + soft(p * 2.1 + 7.) * .27 + soft(p * 4.3 + 3.) * .15 + soft(p * 9.1) * .08; c = mix(c, mix(haze, vec3(1.), .55) * (1. - .8 * dark), smoothstep(.42, .72, n) * smoothstep(.02, .2, z) * .8); gl_FragColor = vec4(c, 1.); }`,
    }),
  );
  dome.frustumCulled = false;
  dome.renderOrder = -9;
  scene.add(dome);

  /** Light for a time of day. h: hours of the clock. */
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t),
    s01 = (a, b, x) => {
      const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
      return t * t * (3 - 2 * t);
    },
    C3 = new THREE.Color();
  const light = (h) => {
    const night = Math.max(s01(17.35, 18.2, h), 1 - s01(5.3, 6.1, h)),
      low = Math.max(s01(15.6, 17.4, h), 1 - s01(6, 7.4, h)) * (1 - night);
    U.dark.value = night;
    sun.color.setRGB(...mix(mix([1, 0.965, 0.9], [1, 0.72, 0.46], low), [0.45, 0.58, 0.9], night));
    sun.intensity = 2.5 * (1 - 0.35 * low) * (1 - 0.86 * night);
    sky.color.setRGB(...mix(mix([0.93, 0.97, 1], [0.95, 0.84, 0.8], low), [0.3, 0.42, 0.72], night));
    sky.groundColor.setRGB(...mix(mix([0.62, 0.62, 0.58], [0.6, 0.5, 0.45], low), [0.14, 0.18, 0.3], night));
    sky.intensity = 1.75 * (1 - 0.72 * night);
    const haze = mix(mix([0.725, 0.77, 0.78], [0.8, 0.66, 0.55], low), [0.055, 0.075, 0.12], night),
      top = mix(mix([0.33, 0.43, 0.52], [0.3, 0.36, 0.47], low), [0.015, 0.025, 0.055], night);
    dome.material.uniforms.haze.value.setRGB(...haze);
    dome.material.uniforms.top.value.setRGB(...top);
    scene.fog.color.setRGB(...haze, THREE.SRGBColorSpace);
    return C3;
  };
  const e1 = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 0, 1), SUN).normalize(),
    e2 = new THREE.Vector3().crossVectors(SUN, e1),
    q = new THREE.Vector3();
  /** Everything that depends on where the camera is. target: the point it looks at. */
  const look = (cam, target, tall) => {
    const dist = cam.position.distanceTo(target);
    U.px.value = (2 * Math.tan((cam.fov * Math.PI) / 360)) / tall;
    U.ref.value = target.z;
    U.zoom.value = 1 - s01(900, 6000, dist);
    scene.fog.density = 0.42 / Math.max(9000, dist * 2.6);
    const near = small ? 5200 : 16000;
    for (const o of blocks) {
      const d_ = Math.hypot(
          cam.position.x - o.userData.x,
          cam.position.y - o.userData.y,
          cam.position.z - o.userData.z,
        ),
        share = d_ < near ? 1 : (near / d_) ** 3.2,
        k = Math.floor(o.userData.k * share);
      o.visible = k > 0 && d_ < (small ? 30000 : 90000);
      o.geometry.instanceCount = k;
      o.castShadow = Math.hypot(target.x - o.userData.x, target.y - o.userData.y) < 3000;
    }
    const lowEnough = dist < (small ? 1500 : 3200);
    wood.visible = planted && lowEnough;
    /* the carpet lies a little ahead of the target */
    treeU.tAt.value.set(
      Math.floor((target.x + (target.x - cam.position.x) * 0.25) / GAP),
      Math.floor((target.y + (target.y - cam.position.y) * 0.25) / GAP),
    );
    const shade = dist < 4200;
    sun.castShadow = shade;
    if (shade) {
      const r = Math.max(160, Math.min(2200, dist * 0.85)),
        s = sun.shadow.camera;
      if (Math.abs(s.right - r) > r * 0.12) {
        s.left = s.bottom = -r;
        s.right = s.top = r;
        s.near = 100;
        s.far = 9000;
        s.updateProjectionMatrix();
      }
      const st = (2 * s.right) / sun.shadow.mapSize.x,
        a = Math.round(target.dot(e1) / st) * st,
        b = Math.round(target.dot(e2) / st) * st,
        c = target.dot(SUN);
      q.copy(e1).multiplyScalar(a).addScaledVector(e2, b).addScaledVector(SUN, c);
      sun.target.position.copy(q);
      sun.position.copy(q).addScaledVector(SUN, 4500);
    } else {
      sun.target.position.copy(target);
      sun.position.copy(target).addScaledVector(SUN, 4500);
    }
  };
  /** The same ground, twice as sharp. For computers, once the first picture stands. */
  const sharper = async () => {
    const t = await picture("ground.webp"),
      old = earth.map;
    renderer.initTexture(t);
    earth.map = t;
    old.dispose();
  };
  return { scene, U, heightAt, know, houses, trees, light, look, sharper, A, B, kind, wet, town, n, blocks, wood };
}

/* ---------- lines that keep their width on the screen ---------- */
/** list: number of segments. Every segment has two ends (x, y, z; z below -500 means on the ground) and two times. */
export function lines(U, { ends, times, who, colour, trail, ahead = 0, width = 1.6, order = 4 }) {
  const n = times.length / 2,
    g = new THREE.InstancedBufferGeometry(),
    one = new THREE.InstancedInterleavedBuffer(ends, 6),
    two = new THREE.InstancedInterleavedBuffer(times, 2);
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute("a", new THREE.InterleavedBufferAttribute(one, 3, 0));
  g.setAttribute("b", new THREE.InterleavedBufferAttribute(one, 3, 3));
  g.setAttribute("t", new THREE.InterleavedBufferAttribute(two, 2, 0));
  g.setAttribute("who", new THREE.InstancedBufferAttribute(who, 2));
  g.instanceCount = n;
  const u = {
    ...U,
    calm: { value: 1 },
    size: { value: new THREE.Vector2(1, 1) },
    sel: { value: -1 },
    trail: { value: trail },
    ahead: { value: ahead },
    wide: { value: width },
    tint: { value: new THREE.Vector3(...colour) },
  };
  const m = new THREE.Mesh(
    g,
    new THREE.ShaderMaterial({
      uniforms: u,
      transparent: true,
      depthWrite: false,
      vertexShader: `attribute vec3 a, b; attribute vec2 t, who; uniform float now, sel, trail, ahead, wide, px, dark, calm; uniform vec2 size; uniform vec3 tint; varying vec4 vC; varying float vS; ${GROUND}
void main(){ float mine = step(abs(who.x - sel), .5), end = t.y * 4., start = t.x * 4., n4 = now * 4.; gl_Position = vec4(2., 2., 2., 1.); vC = vec4(0.); vS = position.y;
  float go = clamp((n4 - start) / max(end - start, .5), 0., 1.); bool past = n4 >= start; bool on = past ? n4 - end < (mine > .5 && trail > 900. ? 4e5 : trail) : ahead > 0. && who.y * 4. <= n4 && start - n4 < ahead; if (!on) return;
  vec3 A = a, B = b; if (past && go < 1.) B = mix(a, b, go); float D = length(cameraPosition - A); if (A.z < -500.) { A.z = groundAt(A.xy) + 1. + D * .003; B.z = groundAt(B.xy) + 1. + D * .003; }
  vec4 p = projectionMatrix * viewMatrix * vec4(A, 1.), q = projectionMatrix * viewMatrix * vec4(B, 1.); float lim = .5; if (p.w < lim && q.w < lim) return; if (p.w < lim) p = mix(p, q, (lim - p.w) / (q.w - p.w)); else if (q.w < lim) q = mix(q, p, (lim - q.w) / (p.w - q.w));
  vec2 s = (q.xy / q.w - p.xy / p.w) * size; float l = length(s); s = l > .001 ? s / l : vec2(1., 0.); vec4 c = position.x < .5 ? p : q; float w = wide * (1. + .5 * mine);
  c.xy += (vec2(-s.y, s.x) * position.y + s * (position.x * 2. - 1.) * .5) * w * 2. / size * c.w; gl_Position = c;
  float age = max(0., n4 - end) / trail; vC = vec4(mix(tint, vec3(1.), mine * .35), past ? mix(.95 * (1. - age) + .03, .85, mine) : .34); vC.a *= mix(calm, 1., mine); }`,
      fragmentShader: `varying vec4 vC; varying float vS; void main(){ gl_FragColor = vec4(vC.rgb, vC.a * smoothstep(1., .55, abs(vS))); }`,
    }),
  );
  m.frustumCulled = false;
  m.renderOrder = order;
  return m;
}

/** Dots of a fixed size on the screen, over everything. kinds: 0 car, 1 drone, 2 waits, 3 water on the road, 4 the start. */
export function dots(max) {
  const g = new THREE.BufferGeometry(),
    p = new THREE.BufferAttribute(new Float32Array(max * 3), 3),
    k = new THREE.BufferAttribute(new Float32Array(max * 3), 3);
  g.setAttribute("position", p);
  g.setAttribute("k", k);
  const m = new THREE.Points(
    g,
    new THREE.ShaderMaterial({
      transparent: true,
      depthTest: false,
      depthWrite: false,
      uniforms: { ratio: { value: 1 } },
      vertexShader: `attribute vec3 k; uniform float ratio; varying vec3 vK; void main(){ vK = k; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); gl_PointSize = k.y * ratio; }`,
      fragmentShader: `varying vec3 vK; void main(){ vec2 p = gl_PointCoord * 2. - 1.; float r = length(p), e = fwidth(r) * 1.2, a; vec3 c; int k = int(vK.x + .5);
  if (k == 0) { float b = max(abs(p.x), abs(p.y)) ; a = 1. - smoothstep(.86 - e, .86, b); c = mix(vec3(1.), vec3(.925, .47, .11), 1. - smoothstep(.58 - e, .58, b)); }
  else if (k == 1) { a = 1. - smoothstep(1. - e, 1., r); float arms = min(abs(abs(p.x) - abs(p.y)), 1.); c = mix(vec3(.925, .47, .11), vec3(1.), max(1. - smoothstep(.10, .10 + e, arms) , 1. - smoothstep(.3 - e, .3, r)) * step(r, .74)); c = mix(vec3(1.), c, 1. - smoothstep(.84 - e, .84, r)); }
  else if (k == 2) { a = (1. - smoothstep(.8 - e, .8, r)) * .9; c = mix(vec3(1.), vec3(.42, .36, .31), 1. - smoothstep(.55 - e, .55, r)); }
  else if (k == 3) { a = (1. - smoothstep(1. - e, 1., r)) * smoothstep(.62 - e, .62, r); c = vec3(.75, .93, 1.); }
  else { a = 1. - smoothstep(1. - e, 1., r); c = mix(vec3(1.), vec3(.13, .1, .08), 1. - smoothstep(.74 - e, .74, r)); c = mix(c, vec3(1.), 1. - smoothstep(.34 - e, .34, r)); }
  gl_FragColor = vec4(c, a * vK.z); }`,
    }),
  );
  m.frustumCulled = false;
  m.renderOrder = 9;
  return {
    mesh: m,
    set(list) {
      list.length = Math.min(list.length, max);
      list.forEach(([x, y, z, kind, size, alpha], i) => {
        p.setXYZ(i, x, y, z);
        k.setXYZ(i, kind, size, alpha);
      });
      g.setDrawRange(0, list.length);
      p.needsUpdate = k.needsUpdate = true;
    },
  };
}

const solid = () => new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
function boxes(list) {
  const P = [],
    C = [];
  for (const [w, l, h, x, y, z, c] of list) {
    const b = new THREE.BoxGeometry(l, w, h).toNonIndexed();
    b.translate(x, y, z);
    const k = new THREE.Color(c);
    for (let i = 0; i < b.attributes.position.count; i++) C.push(k.r, k.g, k.b);
    P.push(...b.attributes.position.array);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(C, 3));
  g.computeVertexNormals();
  return g;
}
/** A pick-up truck, 5 m long, and a drone, 1 m wide. They drive and fly towards +x. */
export function models() {
  const car = new THREE.Mesh(
    boxes([
      [1.8, 5.1, 0.65, 0, 0, 0.78, "#ec781c"],
      [1.66, 1.9, 0.72, 0.25, 0, 1.42, "#2b2f33"],
      [1.7, 1.7, 0.08, 0.2, 0, 1.8, "#ec781c"],
      [1.5, 1.5, 0.1, -1.6, 0, 1.13, "#3a3027"],
      [0.9, 0.7, 0.5, -1.6, 0, 1.4, "#d8d2c4"],
      [1.95, 0.7, 0.7, 1.6, 0, 0.36, "#15161a"],
      [1.95, 0.7, 0.7, -1.6, 0, 0.36, "#15161a"],
      [1.5, 0.06, 0.16, 2.56, 0, 0.86, "#fff6d8"],
    ]),
    solid(),
  );
  car.castShadow = true;
  const drone = new THREE.Group(),
    arm = [];
  for (const [a, b] of [
    [1, 1],
    [1, -1],
    [-1, 1],
    [-1, -1],
  ])
    arm.push(
      [0.07, 0.07, 0.13, a * 0.24, b * 0.24, 0.04, "#2a2c30"],
      [0.045, 0.045, 0.05, a * 0.12, b * 0.12, 0.02, "#e9e5dc"],
      [0.045, 0.045, 0.05, a * 0.18, b * 0.18, 0.03, "#e9e5dc"],
    );
  const body = new THREE.Mesh(
    boxes([
      [0.17, 0.4, 0.13, 0, 0, 0, "#f3efe6"],
      [0.12, 0.26, 0.05, -0.02, 0, 0.08, "#ec781c"],
      [0.09, 0.1, 0.1, 0.17, 0, -0.1, "#191a1d"],
      ...arm,
    ]),
    solid(),
  );
  body.castShadow = true;
  drone.add(body);
  const disc = new THREE.MeshBasicMaterial({
      color: 0x22252a,
      transparent: true,
      opacity: 0.34,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
    round = new THREE.CircleGeometry(0.2, 28);
  for (const [a, b] of [
    [1, 1],
    [1, -1],
    [-1, 1],
    [-1, -1],
  ]) {
    const r = new THREE.Mesh(round, disc);
    r.position.set(a * 0.24, b * 0.24, 0.12);
    drone.add(r);
  }
  return { car, drone };
}
