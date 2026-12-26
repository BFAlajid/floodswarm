/** The map: streets coloured by what crews saw, flights, take-off spots. Drawn on one canvas, moved with a finger or mouse. */
import type { Area } from "./area.ts";
import { type Around, type Pack, aroundOf } from "./around.ts";
import { type Job, UNSURE } from "./jobs.ts";
import type { Flight } from "./flight.ts";
import type { Leg, Log } from "./log.ts";
import type { Plan, Planner } from "./plan.ts";
import { levels } from "./report.ts";

export interface Look {
  planner: Planner;
  log: Log;
  job: Job;
  t: number;
  legs: {
    leg: Leg;
    plan: Plan;
    /** street pieces to drive to its take-off spot */ way: number[];
    /** seconds into the flight, by the plan's clock */ clock: number;
  }[];
  waiting: Set<number>;
  sel: number | null;
  street: number | null;
  draw: boolean;
  /** a take-off spot is being tapped */ pick: boolean;
  around: Pack | null;
  /** where this phone is, and how many metres that can be off */ here: { x: number; y: number; off: number } | null;
  /** where all cars start */ base?: [number, number];
}
interface Paint {
  out: string;
  veil: string;
  sea: string;
  land: string;
  isle: string;
  river: string;
  road: string;
  big: string;
  likely: string;
  ink: string;
  soft: string;
  route: string;
  air: string;
  wait: string;
  halo: string;
}
const DAY: Paint = {
  out: "#e4e6de",
  veil: "253,253,250",
  sea: "#bfe0ea",
  land: "#fbfaf3",
  isle: "#e6ecdf",
  river: "#8cc7dc",
  road: "#cfd0c6",
  big: "#a9aba0",
  likely: "#d9b77e",
  ink: "#13242e",
  soft: "#5d6b70",
  route: "#c4106b",
  air: "#a8551b",
  wait: "#e8a200",
  halo: "rgba(251,250,243,.85)",
};
const NIGHT: Paint = {
  out: "#0a1319",
  veil: "9,20,27",
  sea: "#0b1a22",
  land: "#182a33",
  isle: "#14242c",
  river: "#1f4a5e",
  road: "#37505b",
  big: "#5b7782",
  likely: "#86683a",
  ink: "#e9f1f3",
  soft: "#9db2ba",
  route: "#ff6fb3",
  air: "#e39a5c",
  wait: "#ffc53d",
  halo: "rgba(24,42,51,.85)",
};

/** what is shown when nothing else asks for attention: the whole planning area */
export const WHOLE: [number, number, number, number] = [200, 200, 11800, 13800];

interface Base {
  c: HTMLCanvasElement;
  key: string;
  x: number;
  y: number;
  s: number;
  w: number;
  h: number;
  at: number;
}
/** street width: 0 highways, 1 through streets, 2 alleys */
const rank = (r: number): number => (r < 2 ? 0 : r < 4 ? 1 : 2),
  wide = (n: number, seen: boolean, k: number): number =>
    Math.max(seen ? [2.4, 1.9, 1.3][n] : [1.5, 0.8, 0.5][n], [7, 4, 2.6][n] * k * (seen ? 1.5 : 1));

/** How far along the route the drone is over each of its squares: pairs of second and metres, from the climb to the last point. */
const tracks = new WeakMap<Flight, { d: number[]; at: [number, number][] }>();
function trackOf(f: Flight): { d: number[]; at: [number, number][] } {
  let r = tracks.get(f);
  if (r) return r;
  const P = f.points,
    d = [0];
  for (let i = 1; i < P.length; i++) d.push(d[i - 1] + Math.hypot(P[i].x - P[i - 1].x, P[i].y - P[i - 1].y));
  const at: [number, number][] = [[f.span[0], 0]];
  let k = 1;
  f.over.forEach(([x, y], n) => {
    /* the next stretch of the route that passes this square, no farther on than the drone can have come */
    const [t0, m0] = at[at.length - 1],
      far = m0 + Math.max(0, f.times[n] - t0) * f.speed * 1.3 + 150;
    let best = Infinity,
      m = m0,
      kk = k;
    for (let i = k; i < P.length && d[i - 1] < far; i++) {
      const a = P[i - 1],
        dx = P[i].x - a.x,
        dy = P[i].y - a.y,
        l = dx * dx + dy * dy || 1,
        u = Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy) / l)),
        e = Math.hypot(a.x + dx * u - x, a.y + dy * u - y),
        s = d[i - 1] + (d[i] - d[i - 1]) * u;
      if (e < best - 1 && s >= m0) {
        best = e;
        m = s;
        kk = i;
      }
      if (best < 5) break;
    }
    k = kk;
    at.push([Math.max(t0, f.times[n]), m]);
  });
  at.push([Math.max(at[at.length - 1][0], f.span[1]), d[d.length - 1]]);
  r = { d, at };
  tracks.set(f, r);
  return r;
}
/** Where the drone is at this second of the flight. */
export function placeAt(f: Flight, t: number): [number, number] {
  const { d, at } = trackOf(f),
    P = f.points;
  let i = 1;
  while (i < at.length - 1 && at[i][0] < t) i++;
  const [t0, m0] = at[i - 1],
    [t1, m1] = at[i],
    m = m0 + (m1 - m0) * Math.min(1, Math.max(0, (t - t0) / (t1 - t0 || 1)));
  let k = 1;
  while (k < P.length - 1 && d[k] < m) k++;
  const u = Math.min(1, Math.max(0, (m - d[k - 1]) / (d[k] - d[k - 1] || 1)));
  return [P[k - 1].x + (P[k].x - P[k - 1].x) * u, P[k - 1].y + (P[k].y - P[k - 1].y) * u];
}

export class MapView {
  private c: HTMLCanvasElement;
  private g: CanvasRenderingContext2D;
  private look: Look | null = null;
  private w = 0;
  private h = 0;
  private frame = 0;
  private area: Area | null = null;
  /** centre in metres, pixels per metre */
  x = 6000;
  y = 7000;
  s = 0.05;
  private box: [number, number, number, number] | null = null;
  private lv: Int8Array = new Int8Array(0);
  private stamp = "";
  private far: Around | null = null;
  private least = 0.02;
  private from: number[] | null = null;
  private to: number[] | null = null;
  private began = 0;
  /** when a person last moved the map */ touched = 0;
  private base: Base | null = null;
  private moved = 0;
  private late: ReturnType<typeof setTimeout> | undefined;
  onTap: (x: number, y: number) => void = () => {};
  onBox: (b: [number, number, number, number]) => void = () => {};

  /** Where the map shows a flying drone, in metres. */
  droneAt(unit: number): [number, number] | null {
    const l = this.look?.legs.find((x) => x.leg.unit === unit && x.leg.state === 5);
    return l ? placeAt(l.plan.flight, l.clock) : null;
  }
  constructor(c: HTMLCanvasElement) {
    this.c = c;
    this.g = c.getContext("2d")!;
    const pts = new Map<number, { x: number; y: number }>();
    let moved = 0,
      from: [number, number] | null = null,
      held = false;
    const at = (e: PointerEvent | WheelEvent): { x: number; y: number } => {
      const r = c.getBoundingClientRect();
      return { x: e.clientX - r.left, y: e.clientY - r.top };
    };
    c.addEventListener("pointerdown", (e) => {
      this.touched = Date.now();
      this.to = null;
      try {
        c.setPointerCapture(e.pointerId);
      } catch {
        /* a test pointer */
      }
      const p = at(e);
      pts.set(e.pointerId, p);
      if (pts.size === 1) {
        moved = 0;
        held = true;
        from = this.look?.draw ? this.toMap(p.x, p.y) : null;
      }
    });
    c.addEventListener("pointermove", (e) => {
      const p = at(e),
        was = pts.get(e.pointerId);
      if (!was) return;
      const o = [...pts].find(([k]) => k !== e.pointerId)?.[1];
      moved += Math.hypot(p.x - was.x, p.y - was.y);
      if (from && !o) {
        const b = this.toMap(p.x, p.y);
        this.box = [Math.min(from[0], b[0]), Math.min(from[1], b[1]), Math.max(from[0], b[0]), Math.max(from[1], b[1])];
      } else if (o) {
        const d0 = Math.hypot(was.x - o.x, was.y - o.y),
          d1 = Math.hypot(p.x - o.x, p.y - o.y);
        this.zoom(d1 / (d0 || 1), (p.x + o.x) / 2, (p.y + o.y) / 2);
        this.x -= (p.x - was.x) / 2 / this.s;
        this.y += (p.y - was.y) / 2 / this.s;
      } else {
        this.x -= (p.x - was.x) / this.s;
        this.y += (p.y - was.y) / this.s;
      }
      pts.set(e.pointerId, p);
      this.moved = performance.now();
      this.redraw();
    });
    const up = (e: PointerEvent): void => {
      const p = at(e);
      if (!pts.delete(e.pointerId)) return;
      if (pts.size) return;
      if (from) {
        const b = this.box;
        from = null;
        this.box = null;
        if (b && b[2] - b[0] > 150 && b[3] - b[1] > 150)
          this.onBox(b.map(Math.round) as [number, number, number, number]);
        this.redraw();
      } else if (held && moved < 8 && e.type === "pointerup") this.onTap(...this.toMap(p.x, p.y));
      held = false;
    };
    c.addEventListener("pointerup", up);
    c.addEventListener("pointercancel", up);
    c.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        this.touched = Date.now();
        this.to = null;
        const p = at(e);
        this.zoom(Math.exp(-e.deltaY * 0.0016), p.x, p.y);
        this.redraw();
      },
      { passive: false },
    );
    new ResizeObserver(() => this.redraw()).observe(c);
  }
  toMap(px: number, py: number): [number, number] {
    return [this.x + (px - this.w / 2) / this.s, this.y - (py - this.h / 2) / this.s];
  }
  zoom(k: number, px = this.w / 2, py = this.h / 2): void {
    this.touched = Date.now();
    this.moved = performance.now();
    this.to = null;
    const a = this.toMap(px, py);
    this.s = Math.min(3, Math.max(this.least, this.s * k));
    const b = this.toMap(px, py);
    this.x += a[0] - b[0];
    this.y += a[1] - b[1];
    this.x = Math.min(12500, Math.max(-500, this.x));
    this.y = Math.min(14500, Math.max(-500, this.y));
    this.redraw();
  }
  /** Is all of this box in the window? */
  sees(b: number[]): boolean {
    this.size();
    const [x0, y1] = this.toMap(0, 0),
      [x1, y0] = this.toMap(this.w - (this.w < 700 ? 40 : 0), this.h);
    return b[0] >= x0 && b[1] >= y0 && b[2] <= x1 && b[3] <= y1;
  }
  /** Show a box of the map, metres. */
  fit(b: [number, number, number, number], pad = 24, glide = false): void {
    const was = [this.x, this.y, this.s];
    this.size();
    const right = this.w < 700 && pad > 8 ? 52 : 0;
    this.s = Math.min(
      3,
      Math.max(
        this.least,
        Math.min(
          (this.w - pad * 2 - right) / Math.max(60, b[2] - b[0]),
          (this.h - pad * 2) / Math.max(60, b[3] - b[1]),
        ),
      ),
    );
    this.x = (b[0] + b[2]) / 2 + right / 2 / this.s;
    this.y = (b[1] + b[3]) / 2;
    this.to = null;
    if (glide && !matchMedia("(prefers-reduced-motion:reduce)").matches) {
      this.from = was;
      this.to = [this.x, this.y, this.s];
      this.began = performance.now();
      [this.x, this.y, this.s] = was;
    }
    this.redraw();
  }
  private size(): void {
    const r = this.c.getBoundingClientRect();
    this.w = r.width || 1;
    this.h = r.height || 1;
    this.least = Math.max(0.016, 0.6 * Math.min(this.w / 12000, this.h / 14000));
  }
  show(l: Look): void {
    this.look = l;
    if (this.area !== l.planner.area) {
      this.area = l.planner.area;
      this.stamp = "";
      this.far = null;
      this.fit(WHOLE, 4);
    }
    if (l.around && !this.far) this.far = aroundOf(l.around, l.planner.area.box);
    this.redraw();
  }
  redraw(): void {
    if (!this.frame)
      this.frame = requestAnimationFrame(() => {
        this.frame = 0;
        this.paint();
      });
  }

  /** Everything that stays the same while crews work: water, land and streets in their quiet colours. Drawn once, wider than the window, and slid along under the rest. */
  private layer(l: Look, p: Paint, key: string, dpr: number): Base {
    const m = Math.max(0, Math.min(0.3, (Math.sqrt(1e7 / (this.w * this.h * dpr * dpr)) - 1) / 2)),
      w = this.w * (1 + 2 * m),
      h = this.h * (1 + 2 * m),
      k = this.s,
      vx = this.x,
      vy = this.y,
      c = this.base?.c ?? document.createElement("canvas"),
      g = c.getContext("2d")!;
    c.width = Math.round(w * dpr);
    c.height = Math.round(h * dpr);
    const a = l.planner.area,
      X = (x: number): number => w / 2 + (x - vx) * k,
      Y = (y: number): number => h / 2 - (y - vy) * k,
      x0 = vx - w / 2 / k,
      x1 = vx + w / 2 / k,
      y0 = vy - h / 2 / k,
      y1 = vy + h / 2 / k;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.lineCap = "round";
    g.lineJoin = "round";
    g.fillStyle = this.far ? p.sea : p.out;
    g.fillRect(0, 0, w, h);
    if (!this.far) {
      g.fillStyle = p.sea;
      g.fillRect(X(0), Y(14000), 12000 * k, 14000 * k);
    }
    const poly = (r: number[][]): void => {
      r.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
    };
    if (this.far) {
      /* coast and streets far beyond the planning area. Whatever Lupad does not plan lies under a veil */
      const f = this.far;
      g.save();
      g.transform(k, 0, 0, -k, X(0), Y(0));
      const line = (d: Path2D, color: string, px: number, m: number): void => {
        g.strokeStyle = color;
        g.lineWidth = Math.max(px / k, m);
        g.stroke(d);
      };
      g.fillStyle = p.land;
      g.fill(f.land);
      line(f.rivers, p.river, 1, 14);
      for (const q of f.tiles) if (q.x1 > x0 && q.x0 < x1 && q.y1 > y0 && q.y0 < y1) line(q.d, p.road, 0.8, 4);
      line(f.road, p.road, 0.9, 4);
      line(f.big, p.big, 1.5, 7);
      g.restore();
      const soft = 2500 * k,
        most = 0.42,
        veil = (v: number): string => `rgba(${p.veil},${v})`,
        L = X(0),
        R = X(12000),
        T = Y(14000),
        B = Y(0);
      const fade = (q: CanvasGradient, x: number, y: number, X1: number, Y1: number): void => {
        if (X1 <= x || Y1 <= y) return;
        q.addColorStop(0, veil(0));
        q.addColorStop(1, veil(most));
        g.fillStyle = q;
        g.fillRect(x, y, X1 - x, Y1 - y);
      };
      const side = (x: number, y: number, dx: number, dy: number): CanvasGradient =>
          g.createLinearGradient(x, y, x + dx * soft, y + dy * soft),
        round = (x: number, y: number): CanvasGradient => g.createRadialGradient(x, y, 0, x, y, soft),
        l = Math.min(w, L),
        r = Math.max(0, R),
        t = Math.min(h, T),
        b = Math.max(0, B);
      fade(side(L, 0, -1, 0), 0, Math.max(0, T), l, Math.min(h, B));
      fade(side(R, 0, 1, 0), r, Math.max(0, T), w, Math.min(h, B));
      fade(side(0, T, 0, -1), Math.max(0, L), 0, Math.min(w, R), t);
      fade(side(0, B, 0, 1), Math.max(0, L), b, Math.min(w, R), h);
      fade(round(L, T), 0, 0, l, t);
      fade(round(R, T), r, 0, w, t);
      fade(round(L, B), 0, b, l, h);
      fade(round(R, B), r, b, w, h);
      g.save();
      g.beginPath();
      g.rect(L, T, R - L, B - T);
      g.clip();
      g.fillStyle = veil(most * 0.7);
      g.beginPath();
      a.isle.forEach(poly);
      g.fill();
      g.restore();
    } else {
      g.fillStyle = p.isle;
      g.beginPath();
      a.isle.forEach(poly);
      g.fill();
    }
    g.fillStyle = p.land;
    g.beginPath();
    a.land.forEach(poly);
    g.fill();
    g.strokeStyle = p.river;
    g.lineWidth = Math.max(1, 14 * k);
    g.beginPath();
    a.rivers.forEach(poly);
    g.stroke();
    const A = a.a,
      only = new Set(l.planner.setup.only),
      paths = new Map<string, Path2D>();
    for (let i = 0; i < a.pieces; i++) {
      const ax = A[i * 4],
        ay = A[i * 4 + 1],
        r = a.road[i];
      if (ax < x0 - 60 || ax > x1 + 60 || ay < y0 - 60 || ay > y1 + 60 || (r === 4 && k < 0.05)) continue;
      const mine = !only.size || only.has(a.bgy[i]);
      if (!mine && r > 2) continue;
      const key = mine ? `${l.job.id === "flood" && a.level[i] ? "l" : "u"}${rank(r)}` : "off";
      let q = paths.get(key);
      if (!q) paths.set(key, (q = new Path2D()));
      q.moveTo(X(ax), Y(ay));
      q.lineTo(X(A[i * 4 + 2]), Y(A[i * 4 + 3]));
    }
    const stroke = (key: string, color: string, w: number): void => {
      const q = paths.get(key);
      if (q) {
        g.strokeStyle = color;
        g.lineWidth = w;
        g.stroke(q);
      }
    };
    g.globalAlpha = 0.4;
    stroke("off", p.road, 1);
    g.globalAlpha = 1;
    for (const n of [2, 1, 0]) {
      stroke(`u${n}`, n ? p.road : p.big, wide(n, false, k));
      stroke(`l${n}`, p.likely, wide(n, false, k) * 1.2);
    }
    return { c, key, x: vx, y: vy, s: k, w, h, at: performance.now() };
  }
  paint(): void {
    const l = this.look;
    if (!l) return;
    this.size();
    if (this.to && this.from) {
      this.moved = performance.now();
      const u = Math.min(1, (performance.now() - this.began) / 450),
        e = 1 - (1 - u) ** 3,
        [a, b] = [this.from, this.to];
      this.s = a[2] * (b[2] / a[2]) ** e;
      this.x = a[0] + (b[0] - a[0]) * e;
      this.y = a[1] + (b[1] - a[1]) * e;
      if (u < 1) this.redraw();
      else this.to = null;
    }
    const dpr = Math.min(2.5, devicePixelRatio || 1),
      c = this.c,
      g = this.g,
      W = Math.round(this.w * dpr),
      H = Math.round(this.h * dpr);
    if (c.width !== W || c.height !== H) {
      c.width = W;
      c.height = H;
    }
    const night = getComputedStyle(c).getPropertyValue("--night").trim() === "1",
      p = night ? NIGHT : DAY,
      a = l.planner.area,
      k = this.s,
      X = (x: number): number => this.w / 2 + (x - this.x) * k,
      Y = (y: number): number => this.h / 2 - (y - this.y) * k;
    const [x0, y1] = this.toMap(0, 0),
      [x1, y0] = this.toMap(this.w, this.h),
      size = l.planner.setup.size,
      A = a.a,
      across = l.planner.across;
    const key = [a.id, l.job.id === "flood", l.planner.setup.only.join(), night, dpr, !!this.far, this.w, this.h].join(
        "|",
      ),
      now = performance.now(),
      had = this.base?.key === key ? this.base : null;
    const covers =
        !!had &&
        x0 >= had.x - had.w / 2 / had.s &&
        x1 <= had.x + had.w / 2 / had.s &&
        y0 >= had.y - had.h / 2 / had.s &&
        y1 <= had.y + had.h / 2 / had.s,
      sharp = covers && Math.abs(had.s / k - 1) < 1e-6,
      moving = now - this.moved < 130;
    if (!sharp && (!had || !moving || (!covers && now - had.at > 300))) this.base = this.layer(l, p, key, dpr);
    else if (!sharp) {
      clearTimeout(this.late);
      this.late = setTimeout(() => this.redraw(), 150);
    }
    const b0 = this.base!,
      z = k / b0.s;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.lineCap = "round";
    g.lineJoin = "round";
    g.fillStyle = p.sea;
    g.fillRect(0, 0, this.w, this.h);
    g.drawImage(b0.c, X(b0.x) - (b0.w * z) / 2, Y(b0.y) - (b0.h * z) / 2, b0.w * z, b0.h * z);
    const st = `${l.log.op.id}:${l.log.squares.size}:${l.log.streets.size}:${l.t | 0}:${l.planner.count}`;
    if (st !== this.stamp) {
      this.lv = levels(l.planner, l.log).v;
      this.stamp = st;
    }
    const cellBox = (c0: number): [number, number] => [(c0 % across) * size, Math.floor(c0 / across) * size];
    /* squares with a photo that nobody has judged yet */
    if (l.waiting.size) {
      g.fillStyle = p.wait;
      g.globalAlpha = night ? 0.32 : 0.38;
      for (const c0 of l.waiting) {
        const [cx, cy] = cellBox(c0);
        if (cx > x1 || cx + size < x0 || cy > y1 || cy + size < y0) continue;
        g.fillRect(X(cx), Y(cy + size), size * k + 0.5, size * k + 0.5);
      }
      g.globalAlpha = 1;
    }
    if (l.job.over === "ground" && l.planner.count) {
      const m = l.log.squares,
        wy = l.planner.why;
      for (let q = 0; q < l.planner.count; q++) {
        const c0 = l.planner.cell[q],
          [cx, cy] = cellBox(c0),
          v = m.get(c0);
        if (cx > x1 || cx + size < x0 || cy > y1 || cy + size < y0) continue;
        g.fillStyle = v ? (l.job.levels.find((x) => x.v === v.v)?.[night ? "dark" : "color"] ?? p.soft) : p.likely;
        g.globalAlpha = wy[q] ? 0.08 : v ? 0.55 : 0.3;
        g.fillRect(X(cx) + 0.5, Y(cy + size) + 0.5, Math.max(1, size * k - 1), Math.max(1, size * k - 1));
      }
      g.globalAlpha = 1;
    }
    /* streets that somebody has judged, in their colour */
    const only = new Set(l.planner.setup.only),
      paths = new Map<string, Path2D>();
    for (let i = 0; i < a.pieces; i++) {
      const v = this.lv[i];
      if (!(v >= 0) || (only.size && !only.has(a.bgy[i]))) continue;
      const ax = A[i * 4],
        ay = A[i * 4 + 1],
        r = a.road[i];
      if (ax < x0 - 60 || ax > x1 + 60 || ay < y0 - 60 || ay > y1 + 60 || (r === 4 && k < 0.05 && v < 1)) continue;
      const key = `${v}:${rank(r)}`;
      let q = paths.get(key);
      if (!q) paths.set(key, (q = new Path2D()));
      q.moveTo(X(ax), Y(ay));
      q.lineTo(X(A[i * 4 + 2]), Y(A[i * 4 + 3]));
    }
    for (const lvl of l.job.levels)
      if (lvl.v !== UNSURE)
        for (const n of [2, 1, 0]) {
          const q = paths.get(`${lvl.v}:${n}`);
          if (q) {
            g.strokeStyle = night ? lvl.dark : lvl.color;
            g.lineWidth = wide(n, true, k);
            g.stroke(q);
          }
        }
    if (l.draw || l.pick) {
      g.strokeStyle = p.soft;
      g.lineWidth = 1.5;
      g.setLineDash([3, 5]);
      g.strokeRect(X(0), Y(14000), 12000 * k, 14000 * k);
      g.setLineDash([]);
    } /* where Lupad has heights */
    /* airport circle */
    if (!l.planner.setup.clear) {
      const r = a.airport.r * k,
        cx = X(a.airport.x),
        cy = Y(a.airport.y);
      g.beginPath();
      g.arc(cx, cy, r, 0, 7);
      g.strokeStyle = p.air;
      g.setLineDash([7, 6]);
      g.lineWidth = 1.5;
      g.stroke();
      g.setLineDash([]);
      g.fillStyle = p.air;
      g.globalAlpha = 0.1;
      g.fill();
      g.globalAlpha = 1;
    }
    const text = (
      t: string,
      x: number,
      y: number,
      px: number,
      weight = 700,
      color = p.ink,
      align: CanvasTextAlign = "center",
    ): void => {
      g.font = `${weight} ${px}px Overpass, system-ui, sans-serif`;
      g.textAlign = align;
      g.lineWidth = 4;
      g.strokeStyle = p.halo;
      g.strokeText(t, x, y);
      g.fillStyle = color;
      g.fillText(t, x, y);
    };
    if (k > 0.12) {
      g.fillStyle = p.air;
      for (const o of a.obstacles)
        if (o[3] > 60 && o[0] > x0 && o[0] < x1 && o[1] > y0 && o[1] < y1) {
          const x = X(o[0]),
            y = Y(o[1]);
          g.beginPath();
          g.moveTo(x, y - 6);
          g.lineTo(x + 5, y + 4);
          g.lineTo(x - 5, y + 4);
          g.fill();
        }
    }
    /* names */
    const taken: number[][] = [[0, this.h - 36, 14 + Math.max(170, 160 + 5000 * k), this.h]],
      small = this.w < 700;
    if (small)
      taken.push(this.h > 310 ? [this.w - 60, 0, this.w, 254] : [this.w - 110, 0, this.w, 156], [
        this.w - 100,
        this.h - 52,
        this.w,
        this.h,
      ]);
    const name = (n: string, mx: number, my: number, px: number, weight: number, color: string): void => {
      if (mx < x0 || mx > x1 || my < y0 || my > y1) return;
      g.font = `${weight} ${px}px Overpass, system-ui, sans-serif`;
      const w = g.measureText(n).width / 2 + 3,
        x = Math.min(this.w - w, Math.max(w, X(mx))),
        y = Math.max(px + 2, Y(my)),
        b = [x - w, y - px, x + w, y + 4];
      if (taken.some((t) => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1])) return;
      taken.push(b);
      text(n, x, y, px, weight, color);
    };
    for (const pass of [1, 0])
      for (const [n, x, y, big] of a.labels)
        if (big === pass && (big || k > 0.045)) name(n, x, y, big ? 15 : 12, big ? 800 : 600, big ? p.ink : p.soft);
    if (this.far)
      for (const [n, x, y] of this.far.towns)
        if (
          (x < 0 || y < 0 || x > 12000 || y > 14000) &&
          !a.labels.some((q) => q[3] && q[0].replace(" City", "") === n.replace(" City", ""))
        )
          name(n, x, y, 13, 700, p.soft);
    if (k > 0.34) {
      const best = new Map<number, [number, number]>();
      for (let i = 0; i < a.pieces; i++) {
        const n = a.street[i];
        if (!n || a.road[i] > 3) continue;
        const mx = (A[i * 4] + A[i * 4 + 2]) / 2,
          my = (A[i * 4 + 1] + A[i * 4 + 3]) / 2;
        if (mx < x0 || mx > x1 || my < y0 || my > y1) continue;
        const d = Math.hypot(mx - this.x, my - this.y),
          b = best.get(n);
        if (!b || d < b[1]) best.set(n, [i, d]);
      }
      for (const [n, [i]] of [...best].slice(0, 40)) {
        let t = Math.atan2(Y(A[i * 4 + 3]) - Y(A[i * 4 + 1]), X(A[i * 4 + 2]) - X(A[i * 4]));
        if (t > 1.57) t -= Math.PI;
        if (t < -1.57) t += Math.PI;
        g.save();
        g.translate(X((A[i * 4] + A[i * 4 + 2]) / 2), Y((A[i * 4 + 1] + A[i * 4 + 3]) / 2));
        g.rotate(t);
        text(a.names[n], 0, -4, 11.5, 500, p.ink);
        g.restore();
      }
    }
    /* the way by car to the next take-off spots, round the water that is known */
    for (const { way } of l.legs)
      if (way.length) {
        g.beginPath();
        for (const i of way) {
          g.moveTo(X(A[i * 4]), Y(A[i * 4 + 1]));
          g.lineTo(X(A[i * 4 + 2]), Y(A[i * 4 + 3]));
        }
        g.strokeStyle = p.halo;
        g.lineWidth = Math.max(5, 11 * k);
        g.stroke();
        g.strokeStyle = p.ink;
        g.lineWidth = Math.max(2.4, 5 * k);
        g.stroke();
      }
    /* flights */
    l.legs.forEach(({ leg, plan, clock }) => {
      const live = leg.state === 5,
        on = live || leg.state === 1,
        f = plan.flight,
        pts = f.points;
      if (!on) return;
      g.beginPath();
      pts.forEach((q, i) => (i ? g.lineTo(X(q.x), Y(q.y)) : g.moveTo(X(q.x), Y(q.y))));
      g.strokeStyle = p.route;
      g.lineWidth = 2.4;
      if (!live) g.setLineDash([6, 5]);
      g.stroke();
      g.setLineDash([]);
      if (k > 0.1) {
        g.fillStyle = p.route;
        for (const q of pts)
          if (q.photo) {
            g.beginPath();
            g.arc(X(q.x), Y(q.y), 2.6, 0, 7);
            g.fill();
          }
      }
      const sx = X(f.spot.x),
        sy = Y(f.spot.y);
      g.beginPath();
      g.arc(sx, sy, 11, 0, 7);
      g.fillStyle = p.route;
      g.fill();
      g.font = "800 13px Overpass, system-ui, sans-serif";
      g.textAlign = "center";
      g.fillStyle = night ? "#1a0710" : "#fff";
      g.fillText(String(leg.unit + 1), sx, sy + 4.5);
      if (live) {
        const [px, py] = placeAt(f, clock);
        const x = X(px),
          y = Y(py);
        g.strokeStyle = p.ink;
        g.lineWidth = 3;
        g.beginPath();
        g.moveTo(x - 7, y - 7);
        g.lineTo(x + 7, y + 7);
        g.moveTo(x + 7, y - 7);
        g.lineTo(x - 7, y + 7);
        g.stroke();
        g.fillStyle = p.land;
        g.lineWidth = 2;
        for (const [dx, dy] of [
          [-7, -7],
          [7, 7],
          [7, -7],
          [-7, 7],
        ]) {
          g.beginPath();
          g.arc(x + dx, y + dy, 4, 0, 7);
          g.fill();
          g.stroke();
        }
      }
    });
    if (l.base) {
      const x = X(l.base[0]),
        y = Y(l.base[1]);
      g.fillStyle = p.ink;
      g.strokeStyle = p.land;
      g.lineWidth = 3;
      g.beginPath();
      g.moveTo(x - 9, y + 8);
      g.lineTo(x - 9, y - 2);
      g.lineTo(x, y - 10);
      g.lineTo(x + 9, y - 2);
      g.lineTo(x + 9, y + 8);
      g.closePath();
      g.stroke();
      g.fill();
      text("Cars start", x, y - 18, 13, 800);
    }
    if (l.here) {
      const x = X(l.here.x),
        y = Y(l.here.y);
      g.fillStyle = p.ink;
      g.globalAlpha = 0.14;
      g.beginPath();
      g.arc(x, y, Math.max(10, l.here.off * k), 0, 7);
      g.fill();
      g.globalAlpha = 1;
      g.beginPath();
      g.arc(x, y, 7, 0, 7);
      g.fill();
      g.strokeStyle = p.land;
      g.lineWidth = 3;
      g.stroke();
      text("You", x, y - 14, 13, 800);
    }
    if (l.sel !== null) {
      const [cx, cy] = cellBox(l.sel);
      g.strokeStyle = p.route;
      g.lineWidth = 3;
      g.strokeRect(X(cx), Y(cy + size), size * k, size * k);
    }
    if (l.street !== null) {
      const i = l.street;
      g.strokeStyle = p.route;
      g.lineWidth = Math.max(5, 9 * k);
      g.globalAlpha = 0.55;
      g.beginPath();
      g.moveTo(X(A[i * 4]), Y(A[i * 4 + 1]));
      g.lineTo(X(A[i * 4 + 2]), Y(A[i * 4 + 3]));
      g.stroke();
      g.globalAlpha = 1;
    }
    const b = this.box ?? (l.job.over === "ground" ? l.planner.setup.box : undefined);
    if (b) {
      g.strokeStyle = p.route;
      g.lineWidth = 2.5;
      g.strokeRect(X(b[0]), Y(b[3]), (b[2] - b[0]) * k, (b[3] - b[1]) * k);
    }
    /* scale bar */
    const m = [100, 200, 500, 1000, 2000, 5000].find((v) => v * k > 44) ?? 5000;
    g.fillStyle = p.ink;
    g.fillRect(12, this.h - 14, m * k, 3);
    text(m < 1000 ? `${m} m` : `${m / 1000} km`, 12, this.h - 20, 12, 700, p.ink, "left");
    text("© OpenStreetMap, Project NOAH", 22 + m * k, this.h - 10, 11, 500, p.soft, "left");
  }
}
