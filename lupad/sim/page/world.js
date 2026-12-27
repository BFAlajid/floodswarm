/** The town, the water and the drones as a three.js scene. x east, y north, z up, metres. */
import * as THREE from "three";
import { Line2 } from "three/addons/lines/Line2.js";
import { LineGeometry } from "three/addons/lines/LineGeometry.js";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import { gunzipSync } from "fflate";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
export const COLOURS = ["#ec781c", "#3c96e6", "#e2467f", "#5abe5a"];
/* what the water must not mirror lies on a layer of its own */
export const EXTRA = 1;
export function camera(...a) {
  const c = new THREE.PerspectiveCamera(...a);
  c.layers.enable(EXTRA);
  return c;
}
const SUN = new THREE.Vector3(-0.52, -0.58, 0.62).normalize(),
  HAZE = new THREE.Color().setRGB(0.735, 0.775, 0.795, THREE.SRGBColorSpace);
const TYPES = {
  i2: Int16Array,
  u2: Uint16Array,
  u1: Uint8Array,
  i1: Int8Array,
  f4: Float32Array,
  u4: Uint32Array,
  i4: Int32Array,
};

/* in the page that is one single file (build.mjs) the town and its pictures lie in FILES */
const file = (base, name) => globalThis.FILES?.[name] ?? base + name;
/** seen: hears how many bytes have come, as they come. */
export async function load(base = "", name = "town.json", seen = () => {}) {
  const r = await fetch(file(base, name));
  if (!r.ok) throw new Error(`the file ${name} did not load (${r.status})`);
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
    has: (k) => k in head.arrays,
  };
}

/* ---------- pictures that need no file ---------- */
/* Noise comes from a small picture of dice rolls. That keeps the shaders short, so a computer has them ready sooner. */
const GRAIN = { value: null };
function grain(n = 256) {
  const d = new Uint16Array(n * n);
  for (let i = 0, s = 4711; i < d.length; i++)
    d[i] = THREE.DataUtils.toHalfFloat((s = (s * 16807) % 2147483647) / 2147483647);
  const t = new THREE.DataTexture(d, n, n, THREE.RedFormat, THREE.HalfFloatType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}
const NOISE = `uniform sampler2D grain;
float vnoise(vec2 p){ vec2 i = floor(p), f = p - i; return textureLod(grain, (i + f*f*(3.-2.*f) + .5) / 256., 0.).r; }
float fbm(vec2 p){ float s = .5 * vnoise(p); p = p * 2.03 + 17.; s += .25 * vnoise(p); p = p * 2.03 + 17.; s += .125 * vnoise(p);
  p = p * 2.03 + 17.; s += .0625 * vnoise(p); p = p * 2.03 + 17.; s += .03125 * vnoise(p); return s + .0156 * vnoise(p * 2.03 + 17.); }`;

function skyDome() {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    toneMapped: false,
    uniforms: { sun: { value: SUN }, haze: { value: HAZE }, grain: GRAIN },
    vertexShader:
      "varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }",
    fragmentShader: `varying vec3 d; uniform vec3 sun, haze; ${NOISE}
void main(){ vec3 v = normalize(d); float z = clamp(v.z, 0., 1.);
  vec3 c = mix(haze, vec3(.115,.215,.375), pow(z, .55));
  vec2 p = v.xy / max(.05, v.z + .11);
  float n = fbm(p * .95 + vec2(35., 7.)) * .72 + fbm(p * 3.1) * .28, k = smoothstep(.41, .66, n) * clamp(z * 7., 0., 1.);
  float shade = smoothstep(.34, .72, fbm(p * .95 + vec2(35., 7.) + sun.xy * .22));
  c = mix(c, vec3(.92,.92,.9) * (1. - .55 * shade), k * .92);
  float g = max(0., dot(v, sun)); c += vec3(1.,.9,.74) * (.34 * pow(g, 14.) + .1 * pow(g, 3.));
  c = mix(c, haze, exp(-max(v.z, 0.) * 11.)); if (v.z < 0.) c = haze;
  gl_FragColor = vec4(c, 1.); }`,
  });
  return new THREE.Mesh(new THREE.SphereGeometry(20000, 48, 24), m);
}

function ripples(n = 256) {
  /* a tile of small waves, as slopes */
  const h = new Float32Array(n * n),
    r = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647,
    u = r(77);
  for (let k = 0; k < 90; k++) {
    const f = 2 + Math.floor(u() * 15),
      a = u() * 2 * Math.PI,
      kx = Math.round(f * Math.cos(a)),
      ky = Math.round(f * Math.sin(a)),
      p = u() * 6.28,
      w = 1 / (1 + Math.hypot(kx, ky));
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) h[j * n + i] += w * Math.sin(((kx * i + ky * j) / n) * 2 * Math.PI + p);
  }
  const d = new Uint8Array(n * n * 4);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const gx = h[j * n + ((i + 1) % n)] - h[j * n + ((i + n - 1) % n)],
        gy = h[((j + 1) % n) * n + i] - h[((j + n - 1) % n) * n + i];
      d.set([128 + gx * 300, 128 + gy * 300, 0, 255], (j * n + i) * 4);
    }
  const t = new THREE.DataTexture(d, n, n);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

/* The mirror's picture is made like one for the screen. This turns its colours back into light: the ACES curve of three.js, solved for its input. */
const UNTONE = `vec3 untone(vec3 c){ c = mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c));
  c = clamp(mat3(.64304, .05927, .00596, .31119, .93144, .06393, .04578, .00929, .93012) * c, 0., .985);
  vec3 a = 1. - .983729 * c, b = .432951 * c - .0245786, d = .238081 * c + .000090537;
  return mat3(1.76474, -.14703, -.03634, -.67578, 1.16025, -.16244, -.08896, -.01322, 1.19877) * ((b + sqrt(b * b + 4. * a * d)) / (2. * a)) * .6 / toneMappingExposure; }`;
/** Hard-edged things with painted corners: houses and drones. All of them use one program. */
const solid = (more) =>
  new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide, ...more });
function white() {
  const t = new THREE.DataTexture(new Uint8Array(4).fill(255), 1, 1);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}
const colour = (r, g, b) => new THREE.Color().setRGB(r / 255, g / 255, b / 255, THREE.SRGBColorSpace);

/** Everything that stands still. big: a computer with a real graphics card; small: a phone. */
export async function town(
  D,
  renderer,
  { base = "", big = true, treesFrom = [0, 100], treesTo = big ? 1700 : 750, step = () => {}, seen = () => {} } = {},
) {
  const scene = new THREE.Scene(),
    time = { value: 0 },
    texLoader = new THREE.TextureLoader(),
    most = renderer.capabilities.getMaxAnisotropy();
  const picture = async (n, repeat) => {
    const t = await texLoader.loadAsync(file(base, n));
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = Math.min(most, big ? 8 : 4);
    if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    seen(performance.getEntriesByName?.(t.image.src).at(-1)?.decodedBodySize || 0);
    return t;
  };
  const [ground, core, far, wall, sheet] = await Promise.all([
    picture("ground.webp"),
    picture("core.webp"),
    picture("far.webp"),
    picture("wall.jpg", true),
    picture("sheet.jpg", true),
  ]);

  step("pictures");

  /* light: a sun behind thin cloud, and the sky itself */
  GRAIN.value ??= grain();
  const dome = skyDome(),
    skyScene = new THREE.Scene();
  skyScene.add(dome);
  const cube = new THREE.WebGLCubeRenderTarget(big ? 1024 : 512, { type: THREE.HalfFloatType, generateMipmaps: false });
  const eye = new THREE.CubeCamera(10, 30000, cube);
  const tm = renderer.toneMapping;
  renderer.toneMapping = THREE.NoToneMapping;
  eye.update(renderer, skyScene);
  renderer.toneMapping = tm;
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromCubemap(cube.texture).texture;
  scene.environmentIntensity = 0.62;
  scene.background = cube.texture;
  scene.fog = new THREE.FogExp2(HAZE, 0.000078);
  const sun = new THREE.DirectionalLight(new THREE.Color(1, 0.92, 0.79), 3.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(big ? 4096 : 2048, big ? 4096 : 2048);
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.25;
  sun.shadow.radius = 2.2;
  scene.add(sun, sun.target);
  renderer.shadowMap.autoUpdate = false; // drawn anew when the sun is aimed, not for every picture
  const aim = (x, y, z, r) => {
    renderer.shadowMap.needsUpdate = true;
    const s = sun.shadow.camera;
    if (s.right !== r) {
      s.left = s.bottom = -r;
      s.right = s.top = r;
      s.near = 50;
      s.far = 2600;
      s.updateProjectionMatrix();
    }
    const step = (2 * r) / sun.shadow.mapSize.x; // whole pixels, or the shadows swim
    const q = new THREE.Vector3(x, y, z),
      e1 = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 0, 1), SUN).normalize(),
      e2 = new THREE.Vector3().crossVectors(SUN, e1);
    const a = Math.round(q.dot(e1) / step) * step,
      b = Math.round(q.dot(e2) / step) * step,
      c = q.dot(SUN);
    q.copy(e1).multiplyScalar(a).addScaledVector(e2, b).addScaledVector(SUN, c);
    sun.target.position.copy(q);
    sun.position.copy(q).addScaledVector(SUN, 1300);
  };

  step("sky");

  /* ground */
  const [w0, s0, e0, n0] = D.window,
    [mx, my] = D.mid,
    nx = (e0 - w0) / 20 + 1,
    ny = (n0 - s0) / 20 + 1,
    gz = D.a("ground");
  const heightAt = (x, y) => {
    const u = Math.min(nx - 1.001, Math.max(0, (x - w0) / 20)),
      v = Math.min(ny - 1.001, Math.max(0, (y - s0) / 20)),
      i = Math.floor(u),
      j = Math.floor(v),
      p = u - i,
      q = v - j,
      k = j * nx + i;
    return ((gz[k] * (1 - p) + gz[k + 1] * p) * (1 - q) + (gz[k + nx] * (1 - p) + gz[k + nx + 1] * p) * q) / 20;
  };
  const grid = (nx, ny, at, uv, keep) => {
    const p = new Float32Array(nx * ny * 3),
      t = new Float32Array(nx * ny * 2),
      f = [];
    for (let j = 0, k = 0; j < ny; j++)
      for (let i = 0; i < nx; i++, k++) {
        p.set(at(i, j, k), k * 3);
        t.set(uv(i, j), k * 2);
        if (i < nx - 1 && j < ny - 1 && (!keep || keep(i, j))) f.push(k, k + 1, k + nx + 1, k, k + nx + 1, k + nx);
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    g.setAttribute("uv", new THREE.BufferAttribute(t, 2));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(f), 1));
    g.computeVertexNormals();
    return g;
  };
  /* Materials that differ only in numbers and pictures share a program: the graphics card has to prepare every one of them on the first visit. */
  const middle = { value: core };
  const earth = (map, box) => {
    const m = new THREE.MeshStandardMaterial({ map, roughness: 1, metalness: 0 });
    m.customProgramCacheKey = () => "earth";
    m.onBeforeCompile = (s) => {
      s.uniforms.core = middle;
      s.uniforms.box = { value: new THREE.Vector4(...box) };
      s.uniforms.grain = GRAIN;
      s.vertexShader = s.vertexShader
        .replace("#include <common>", "#include <common>\nvarying vec2 vXY;")
        .replace("#include <begin_vertex>", "#include <begin_vertex>\nvXY = position.xy;");
      s.fragmentShader = s.fragmentShader
        .replace(
          "#include <common>",
          `#include <common>\nvarying vec2 vXY; uniform sampler2D core; uniform vec4 box; ${NOISE}`,
        )
        .replace(
          "#include <map_fragment>",
          `#include <map_fragment>
        { vec2 q = (vXY - box.xy) / (box.zw - box.xy), e = min(vXY - box.xy, box.zw - vXY);
          float k = smoothstep(0., 24., min(e.x, e.y));
          vec3 c = texture2D(core, q).rgb; diffuseColor.rgb = mix(diffuseColor.rgb, c, k);
          float d = length(vViewPosition), f = exp(-d / 90.);
          diffuseColor.rgb *= 1. + f * .5 * (vnoise(vXY * 3.1) * .6 + vnoise(vXY * 9.7) * .4 - .5); }`,
        );
    };
    return m;
  };
  const land = new THREE.Mesh(
    grid(
      nx,
      ny,
      (i, j, k) => [w0 + i * 20, s0 + j * 20, gz[k] / 20],
      (i, j) => [i / (nx - 1), j / (ny - 1)],
    ),
    earth(ground, D.core),
  );
  land.receiveShadow = true;
  scene.add(land);
  const R = D.far,
    fn = (2 * R) / 100 + 1,
    fz = D.a("farZ");
  const hills = new THREE.Mesh(
    grid(
      fn,
      fn,
      (i, j, k) => [i * 100 - R, j * 100 - R, fz[k] / 10],
      (i, j) => [i / (fn - 1), j / (fn - 1)],
      (i, j) => {
        const x = i * 100 - R,
          y = j * 100 - R;
        return !(x > w0 + 90 && x < e0 - 190 && y > s0 + 90 && y < n0 - 190);
      },
    ),
    earth(far, [1e6, 1e6, 1e6 + 1, 1e6 + 1]),
  );
  scene.add(hills);

  step("ground");

  /* houses */
  const shape = (name, map, table, scale, rough) => {
    const g = new THREE.BufferGeometry(),
      c = D.has(name + "C") ? D.a(name + "C") : new Uint8Array(D.a(name + "P").length / 9),
      v = new Uint8Array(c.length * 9),
      t = table.map((q) =>
        colour(...q)
          .toArray()
          .map((x) => Math.round(x * 255)),
      );
    for (let i = 0; i < c.length; i++) for (let k = 0; k < 9; k += 3) v.set(t[c[i]], i * 9 + k);
    g.setAttribute("position", new THREE.BufferAttribute(D.a(name + "P"), 3));
    g.setAttribute("uv", new THREE.BufferAttribute(D.a(name + "U"), 2));
    g.setAttribute("color", new THREE.BufferAttribute(v, 3, true));
    map.repeat.set(scale / 64, scale / 64);
    const m = new THREE.Mesh(g, solid({ map, roughness: rough, shadowSide: THREE.DoubleSide }));
    m.scale.setScalar(0.1);
    m.position.set(mx, my, 0);
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    scene.add(m);
    return m;
  };
  shape("walls", wall, D.walls, 1, 0.9);
  shape("roofs", sheet, D.roofs, 0.5, 0.62);
  shape("slabs", white(), [[168, 163, 154]], 1, 0.9);

  step("houses");

  /* water. mirror: the scene upside down, seen from below the water, for computers that can afford it */
  const waves = ripples(),
    mirror = { on: { value: 0 }, map: { value: null }, matrix: { value: new THREE.Matrix4() } };
  const water = (c1, c2, { rough = 0.07, k = 0.16, soft = false, scale = 1 } = {}) => {
    const m = new THREE.MeshStandardMaterial({ color: c1, roughness: rough, metalness: 0, transparent: soft });
    m.customProgramCacheKey = () => (soft ? "flood" : "water");
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, {
        uT: time,
        waves: { value: waves },
        grain: GRAIN,
        sea: { value: c2 },
        mOn: mirror.on,
        mMap: mirror.map,
        mMat: mirror.matrix,
        wave: { value: new THREE.Vector4(0.055 / scale, 0.021 / scale, 520 * scale, k) },
      });
      s.vertexShader = s.vertexShader
        .replace(
          "#include <common>",
          `#include <common>\nvarying vec2 vXY; varying float vZ; ${soft ? "attribute float brown, deep; varying float vB, vD;" : ""}`,
        )
        .replace(
          "#include <begin_vertex>",
          `#include <begin_vertex>\n{ vec4 wp = modelMatrix * vec4(position, 1.); vXY = wp.xy; vZ = wp.z; } ${soft ? "vB = brown; vD = deep;" : ""}`,
        );
      s.fragmentShader = s.fragmentShader
        .replace(
          "#include <common>",
          `#include <common>\nvarying vec2 vXY; varying float vZ; ${soft ? "varying float vB, vD;" : ""} uniform sampler2D waves, mMap; uniform float uT, mOn; uniform vec3 sea; uniform vec4 wave; uniform mat4 mMat; ${NOISE} ${UNTONE}`,
        )
        .replace(
          "#include <map_fragment>",
          `{ float n = fbm(vXY * .011); ${soft ? "diffuseColor.rgb = mix(sea, diffuseColor.rgb * (.88 + .24 * n), smoothstep(0., .8, vB)); diffuseColor.a = smoothstep(.0, .42, vD) * smoothstep(.08, .42, vB);" : "diffuseColor.rgb *= .8 + .4 * n;"} }`,
        )
        .replace(
          "#include <roughnessmap_fragment>",
          `#include <roughnessmap_fragment>
          float dist = length(vViewPosition), calm = exp(-dist / wave.z);
          roughnessFactor = mix(.2, roughnessFactor, calm);`,
        )
        .replace(
          "#include <normal_fragment_maps>",
          `#include <normal_fragment_maps>
          { vec2 a = texture2D(waves, vXY * wave.x + uT * vec2(.013, .009)).xy + texture2D(waves, vXY.yx * wave.y - uT * vec2(.006, .008)).xy - 1.;
            normal = normalize(normal + (viewMatrix * vec4(a * wave.w * mix(.25, 1., calm) * mix(.45, 1., smoothstep(30., 260., dist)), 0., 0.)).xyz); }`,
        )
        .replace(
          "#include <opaque_fragment>",
          `{ vec3 vN = normalize((vec4(normal, 0.) * viewMatrix).xyz);
            float cosV = clamp(dot(normal, normalize(vViewPosition)), 0., 1.), fres = .13 + .87 * pow(1. - cosV, 4.2);
            vec4 q = mMat * vec4(vXY, vZ, 1.); vec2 at = q.xy / q.w + vN.xy * ${soft ? ".10" : ".16"} * mix(.35, 1., calm);
            vec3 sky = mix(vec3(.50, .563, .595), vec3(.31, .37, .46), pow(cosV, .55));
            outgoingLight = mix(outgoingLight, mix(sky, untone(textureLod(mMap, clamp(at, .002, .998), 0.).rgb), mOn), min(.92, fres * 1.12)); }
          #include <opaque_fragment>`,
        );
    };
    return m;
  };
  const brown = colour(112, 96, 76),
    blue = colour(56, 74, 74);
  const flat = (name, mat, extra) => {
    const g = new THREE.BufferGeometry(),
      p = D.a(name + "P");
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    g.setIndex(new THREE.BufferAttribute(D.a(name + "F"), 1));
    if (extra) for (const [k, v] of Object.entries(extra)) g.setAttribute(k, new THREE.BufferAttribute(v, 1, true));
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, mat);
    m.scale.setScalar(0.1);
    m.position.set(mx, my, 0);
    m.receiveShadow = true;
    m.frustumCulled = false;
    scene.add(m);
    return m;
  };
  const riverMesh = flat("river", water(brown.clone().multiplyScalar(0.92), blue));
  const flood = flat("flood", water(brown, blue, { soft: true }), { brown: D.a("floodA"), deep: D.a("floodD") });
  flood.renderOrder = 1;
  const seaMesh = new THREE.Mesh(new THREE.PlaneGeometry(40000, 40000), water(blue, blue, { rough: 0.12 }));
  seaMesh.position.z = -0.45;
  seaMesh.receiveShadow = true;
  scene.add(seaMesh);

  step("water");

  /* trees */
  const tp = D.a("treesP"),
    ts = D.a("treesS"),
    tk = D.a("treesK"),
    lists = Array.from({ length: 8 }, () => []);
  let seed = 9;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < ts.length; i++) {
    const x = tp[i * 3] / 10 + mx,
      y = tp[i * 3 + 1] / 10 + my,
      u = rnd(),
      v = rnd(),
      w = rnd();
    if (Math.hypot(x - treesFrom[0], y - treesFrom[1]) > treesTo) continue;
    lists[tk[i] & 1 ? 5 + Math.floor(u * 3) : Math.floor(u * 5)].push([
      x,
      y,
      tp[i * 3 + 2] / 10 - 0.1,
      ts[i] / 10,
      v * 6.28,
      w,
    ]);
  }
  const O = new THREE.Object3D(),
    tint = new THREE.Color();
  lists.forEach((l, k) => {
    if (!l.length) return;
    const g = new THREE.BufferGeometry(),
      c = D.a(`tree${k}C`),
      lin = new Uint8Array(c.length);
    for (let i = 0; i < c.length; i += 3)
      lin.set(
        colour(c[i], c[i + 1], c[i + 2])
          .toArray()
          .map((x) => Math.round(x * 255)),
        i,
      );
    g.setAttribute(
      "position",
      new THREE.BufferAttribute(
        new Float32Array(D.a(`tree${k}P`)).map((v) => v / 8000),
        3,
      ),
    );
    g.setAttribute("color", new THREE.BufferAttribute(lin, 3, true));
    g.computeVertexNormals();
    const m = new THREE.InstancedMesh(
      g,
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.95,
        side: THREE.DoubleSide,
        shadowSide: k > 4 ? THREE.DoubleSide : THREE.BackSide,
      }),
      l.length,
    );
    l.forEach(([x, y, z, s, a, w], i) => {
      O.position.set(x, y, z);
      O.rotation.set(0, 0, a);
      O.scale.set(s * (0.85 + 0.3 * w), s * (1.15 - 0.3 * w), s);
      O.updateMatrix();
      m.setMatrixAt(i, O.matrix);
      m.setColorAt(i, tint.setRGB(1.0 + 0.5 * w, 1.05 + 0.35 * w, 0.95 + 0.2 * w));
    });
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    scene.add(m);
  });
  step("trees");
  const waterAt = (x, y) => Math.max(heightAt(x, y), 0);
  /** Draws the mirror picture for a camera. level: height of the water it looks at. */
  const under = new THREE.PerspectiveCamera(),
    level_ = new THREE.Plane(),
    cut = new THREE.Vector4(),
    corner = new THREE.Vector4();
  let target;
  for (const o of [flood, seaMesh, riverMesh]) o.layers.set(EXTRA); // water does not show in water
  const reflect = (cam, level = 2.2, wide = 1024, high = 576) => {
    if (!target) {
      target = new THREE.WebGLRenderTarget(wide, high, { type: THREE.HalfFloatType });
      /* three.js then prepares this picture like one for the screen, so both use the same programs */
      target.isXRRenderTarget = true;
      target.texture.colorSpace = renderer.outputColorSpace;
    }
    if (target.width !== wide || target.height !== high) target.setSize(wide, high);
    const d = new THREE.Vector3();
    cam.updateMatrixWorld();
    cam.getWorldDirection(d);
    const u = new THREE.Vector3(0, 1, 0).transformDirection(cam.matrixWorld);
    under.position.set(cam.position.x, cam.position.y, 2 * level - cam.position.z);
    under.up.set(u.x, u.y, -u.z);
    under.lookAt(under.position.x + d.x, under.position.y + d.y, under.position.z - d.z);
    under.updateMatrixWorld();
    under.matrixWorldInverse.copy(under.matrixWorld).invert();
    const P = under.projectionMatrix.copy(cam.projectionMatrix),
      e = P.elements;
    mirror.matrix.value
      .set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)
      .multiply(P)
      .multiply(under.matrixWorldInverse);
    /* the near plane laid into the water, so that nothing below it shows (Lengyel, terathon.com/code/oblique.html) */
    level_.normal.set(0, 0, 1);
    level_.constant = 0.05 - level;
    level_.applyMatrix4(under.matrixWorldInverse);
    cut.set(level_.normal.x, level_.normal.y, level_.normal.z, level_.constant);
    corner.set((Math.sign(cut.x) + e[8]) / e[0], (Math.sign(cut.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
    cut.multiplyScalar(2 / cut.dot(corner));
    e[2] = cut.x;
    e[6] = cut.y;
    e[10] = cut.z + 1;
    e[14] = cut.w;
    under.projectionMatrixInverse.copy(P).invert();
    mirror.on.value = 0;
    mirror.map.value = null;
    renderer.setRenderTarget(target);
    renderer.setScissorTest(false);
    renderer.clear(true, true, true);
    renderer.render(scene, under);
    renderer.setRenderTarget(null);
    mirror.on.value = 1;
    mirror.map.value = target.texture;
  };
  /** The same ground, twice as sharp. For computers, once the first picture stands. */
  const sharper = async () => {
    const [a, b] = await Promise.all([picture("ground-big.webp"), picture("core-big.webp")]);
    for (const t of [a, b]) renderer.initTexture(t);
    const old = [land.material.map, middle.value];
    land.material.map = a;
    middle.value = b;
    for (const t of old) t.dispose();
  };
  return { scene, time, aim, heightAt: waterAt, sun, reflect, mirror, sharper };
}

/* ---------- drones ---------- */
export function tracksOf(D) {
  return D.drones.map((d, i) => {
    const P = D.a(`t${i}P`),
      Q = D.a(`t${i}Q`),
      W = D.a(`t${i}W`),
      B = D.a(`t${i}B`),
      n = B.length,
      [mx, my] = D.mid,
      a = new THREE.Quaternion(),
      b = new THREE.Quaternion();
    const row = (t) => {
      const u = Math.min(n - 1.001, Math.max(0, t * D.hz)),
        k = Math.floor(u);
      return [k, u - k];
    };
    const pos = (t, out = new THREE.Vector3()) => {
      const [k, f] = row(t),
        g = (j, c) => P[Math.min(n - 1, Math.max(0, j)) * 3 + c] / 100,
        h = (c) => {
          const p0 = g(k - 1, c),
            p1 = g(k, c),
            p2 = g(k + 1, c),
            p3 = g(k + 2, c);
          return p1 + 0.5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)));
        };
      return out.set(h(0) + mx, h(1) + my, h(2));
    };
    const turn = (t, out = new THREE.Quaternion()) => {
      const [k, f] = row(t);
      a.set(Q[k * 4], Q[k * 4 + 1], Q[k * 4 + 2], Q[k * 4 + 3]).normalize();
      b.set(Q[k * 4 + 4], Q[k * 4 + 5], Q[k * 4 + 6], Q[k * 4 + 7]).normalize();
      return out.slerpQuaternions(a, b, f);
    };
    const v = new THREE.Vector3(),
      q = new THREE.Quaternion();
    const yaw = (t) => {
      turn(t, q);
      return Math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z));
    };
    const calmYaw = (t, r = 1.6) => {
      let c = 0,
        s = 0;
      for (let k = -6; k <= 6; k++) {
        const y = yaw(t + (k / 6) * r),
          w = 1 - Math.abs(k) / 7;
        c += Math.cos(y) * w;
        s += Math.sin(y) * w;
      }
      return Math.atan2(s, c);
    };
    const p1 = new THREE.Vector3(),
      p2 = new THREE.Vector3();
    return {
      ...d,
      n,
      end: (n - 1) / D.hz,
      pos,
      turn,
      yaw,
      calmYaw,
      state(t) {
        const [k, f] = row(t);
        pos(t - 0.2, p1);
        pos(t + 0.2, p2);
        const s = Math.hypot(p2.x - p1.x, p2.y - p1.y) / 0.4,
          up = v.set(0, 0, 1).applyQuaternion(turn(t, q)).z;
        return {
          up: pos(t, v).z - d.z,
          speed: s,
          climb: (p2.z - p1.z) / 0.4,
          lean: (Math.acos(Math.min(1, up)) * 180) / Math.PI,
          wind: Math.hypot(W[k * 2], W[k * 2 + 1]) / 5,
          battery: 100 - (B[k] * (1 - f) + B[k + 1] * f) / 10,
          seen: d.squares.filter((q) => q[2] <= t).length,
          water: d.squares.filter((q) => q[2] <= t && q[3] > 0.05).length,
        };
      },
    };
  });
}

export function fleet(D, scene, tracks) {
  const part = (name) => {
    const g = new THREE.BufferGeometry(),
      c = D.a(`d_${name}C`);
    g.setAttribute(
      "position",
      new THREE.BufferAttribute(
        new Float32Array(D.a(`d_${name}P`)).map((v) => v / 20000),
        3,
      ),
    );
    return [g, c];
  };
  const lin = (c, own) => {
    const v = new Float32Array(c.length);
    for (let i = 0; i < c.length; i += 3) {
      const q = c[i] > 230 && c[i + 1] < 40 && c[i + 2] > 230 ? own : colour(c[i], c[i + 1], c[i + 2]);
      v.set([q.r, q.g, q.b], i);
    }
    return new THREE.BufferAttribute(v, 3);
  };
  const paint = solid({ map: white(), roughness: 0.42, metalness: 0.1 }),
    lamp = new THREE.MeshBasicMaterial({ vertexColors: true, fog: false });
  const spin = document.createElement("canvas");
  spin.width = spin.height = 128;
  const x = spin.getContext("2d");
  x.translate(64, 64);
  for (let a = 0; a < 360; a += 3) {
    x.rotate((3 * Math.PI) / 180);
    x.fillStyle = `rgba(30,31,34,${0.17 + 0.2 * Math.pow(Math.abs(Math.cos((a * Math.PI) / 180)), 10)})`;
    x.beginPath();
    x.moveTo(0, 0);
    x.arc(0, 0, 63, 0, 0.056);
    x.fill();
  }
  const blur = new THREE.CanvasTexture(spin);
  const V = [new THREE.Vector3(), new THREE.Vector3()],
    q = new THREE.Quaternion(),
    e = new THREE.Quaternion();
  return tracks.map((T, i) => {
    const g = new THREE.Group(),
      own = new THREE.Color(COLOURS[i]);
    for (const [n, m] of [
      ["frame", paint],
      ["lamps", lamp],
    ]) {
      const [geo, c] = part(n);
      geo.setAttribute("color", lin(c, own));
      const o = new THREE.Mesh(geo, m);
      o.castShadow = n === "frame";
      g.add(o);
    }
    const [eg, ec] = part("eye");
    eg.setAttribute("color", lin(ec, own));
    const eye = new THREE.Mesh(eg, paint);
    eye.position.set(...D.eye);
    g.add(eye);
    const rotors = [];
    for (const [a, b] of [
      [1, 1],
      [1, -1],
      [-1, 1],
      [-1, -1],
    ]) {
      const o = new THREE.Mesh(
        new THREE.CircleGeometry(0.203, 40),
        new THREE.MeshBasicMaterial({ map: blur, transparent: true, side: THREE.DoubleSide, depthWrite: false }),
      );
      o.position.set(a * 0.2362, b * 0.2362, 0.088);
      o.renderOrder = 5;
      g.add(o);
      rotors.push(o);
    }
    scene.add(g);
    /* what the camera sees: four edges down to the ground */
    const lines = new THREE.LineSegments(
      new THREE.BufferGeometry(),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.55, depthTest: true, fog: false }),
    );
    lines.geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(16 * 3), 3));
    lines.frustumCulled = false;
    lines.layers.set(EXTRA);
    lines.visible = false;
    scene.add(lines);
    const path = new LineGeometry(),
      pts = [];
    for (let t = 0; t < T.end; t += 0.6) {
      T.pos(t, V[0]);
      pts.push(V[0].x, V[0].y, V[0].z);
    }
    path.setPositions(pts);
    const trail = new Line2(
      path,
      new LineMaterial({ color: own, linewidth: 3, transparent: true, opacity: 0.95, fog: false }),
    );
    trail.frustumCulled = false;
    trail.layers.set(EXTRA);
    trail.visible = false;
    trail.renderOrder = 4;
    scene.add(trail);
    return {
      group: g,
      eye,
      lines,
      trail,
      set(t) {
        T.pos(t, g.position);
        T.turn(t, g.quaternion);
        q.copy(g.quaternion).invert();
        e.setFromAxisAngle(V[1].set(0, 0, 1), T.yaw(t)).multiply(
          new THREE.Quaternion(0, Math.SQRT1_2, 0, Math.SQRT1_2),
        );
        eye.quaternion.copy(q.multiply(e));
        const s = T.state(t);
        rotors.forEach((o, k) => {
          o.rotation.z = (k % 3 ? -1 : 1) * t * 31;
          o.visible = s.up > 0.15 || t > 1.5;
        });
        path.instanceCount = Math.max(0, Math.min(pts.length / 3 - 1, Math.floor(t / 0.6)));
        return s;
      },
    };
  });
}

/** Half the sides of the picture for every metre of height: the wide camera of a Matrice 30T, 84 degrees corner to corner, filming in 16:9. */
export const LONG = Math.tan((42 * Math.PI) / 180) * 0.8,
  SHORT = (LONG * 9) / 16;

/** Frames on the ground for every square of every flight. They take their colour when the drone has passed: blue for water, light for dry. */
export function marks(D, scene, tracks, heightAt) {
  const all = tracks.flatMap((T, i) => T.squares.map((s) => [...s, i]));
  const g = new THREE.PlaneGeometry(1, 1),
    at = new Float32Array(all.length),
    wet = new Float32Array(all.length),
    who = new Float32Array(all.length);
  const m = new THREE.ShaderMaterial({
    transparent: true,
    depthTest: false,
    depthWrite: false,
    uniforms: {
      t: { value: 0 },
      fill: { value: 0.3 },
      only: { value: -1 },
      soon: { value: 0 },
      gain: { value: 1 },
      thick: { value: 0.35 },
    },
    vertexShader: `attribute float at, wet, who; varying vec2 u; varying float a, w, o; void main(){ u = uv; a = at; w = wet; o = who; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }`,
    fragmentShader: `varying vec2 u; varying float a, w, o; uniform float t, fill, only, soon, gain, thick;
void main(){ if (only >= 0. && abs(o - only) > .1) discard;
  float age = t - a; vec2 e = min(u, 1. - u) * 120.; float edge = min(e.x, e.y), px = fwidth(edge);
  float half_ = max(thick, px * .8), line = 1. - smoothstep(half_, half_ + max(px, .2) * 1.4, abs(edge - 2.2));
  if (age < 0.) { if (soon <= 0.) discard; gl_FragColor = vec4(1., 1., 1., line * .42 * soon); return; }
  float pop = exp(-age * 1.4);
  vec3 c = w > .05 ? vec3(.10, .44, .93) : vec3(.95, .95, .92);
  float in_ = step(2.2, edge);
  gl_FragColor = vec4(mix(c, vec3(1.), pop * .55), gain * max(line * (w > .05 ? .95 : .55), in_ * (w > .05 ? fill : fill * .3) + in_ * pop * .22));
  #include <colorspace_fragment>
}`,
  });
  const o = new THREE.InstancedMesh(g, m, all.length),
    M = new THREE.Matrix4();
  all.forEach(([x, y, t, w, i], k) => {
    M.makeScale(114, 114, 1).setPosition(x, y, heightAt(x, y) + 2);
    o.setMatrixAt(k, M);
    at[k] = t;
    wet[k] = w;
    who[k] = i;
  });
  g.setAttribute("at", new THREE.InstancedBufferAttribute(at, 1));
  g.setAttribute("wet", new THREE.InstancedBufferAttribute(wet, 1));
  g.setAttribute("who", new THREE.InstancedBufferAttribute(who, 1));
  o.frustumCulled = false;
  o.layers.set(EXTRA);
  o.renderOrder = 3;
  scene.add(o);
  return { mesh: o, u: m.uniforms };
}

/** The look of the picture that a drone's camera takes: straight down, the long side across the way. */
export function eyeCamera(T, t, cam, aspect = 16 / 9) {
  const p = T.pos(t),
    y = T.yaw(t);
  cam.aspect = aspect;
  cam.fov = (2 * Math.atan(aspect >= 1 ? LONG / aspect : LONG) * 180) / Math.PI;
  cam.near = 2;
  cam.far = 3000;
  cam.position.copy(p);
  cam.up.set(Math.cos(y), Math.sin(y), 0);
  cam.lookAt(p.x, p.y, p.z - 10);
  cam.updateProjectionMatrix();
  return cam;
}

export function footprint(T, t, lines, heightAt) {
  const p = T.pos(t),
    y = T.yaw(t),
    h = Math.max(1, p.z - heightAt(p.x, p.y)),
    a = lines.geometry.attributes.position,
    c = [
      [1, 1],
      [1, -1],
      [-1, -1],
      [-1, 1],
    ].map(([u, v]) => [
      p.x + Math.cos(y) * u * SHORT * h - Math.sin(y) * v * LONG * h,
      p.y + Math.sin(y) * u * SHORT * h + Math.cos(y) * v * LONG * h,
      p.z - h + 1.5,
    ]);
  let k = 0;
  for (let i = 0; i < 4; i++) {
    a.setXYZ(k++, p.x, p.y, p.z);
    a.setXYZ(k++, ...c[i]);
    a.setXYZ(k++, ...c[i]);
    a.setXYZ(k++, ...c[(i + 1) % 4]);
  }
  a.needsUpdate = true;
}
export { THREE };
