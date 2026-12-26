/** Turns marks into what a disaster office files: counts, a table by barangay, and maps. */
import { type Area, lonLat } from "./area.ts";
import { type Job, UNSURE } from "./jobs.ts";
import { type Log, PRACTICE } from "./log.ts";
import type { Planner } from "./plan.ts";

export interface Row {
  bgy: number;
  name: string;
  town: string;
  /** metres of street: all in the plan, checked, and by level */ all: number;
  seen: number;
  by: number[];
  worst: number;
  streets: { name: string; v: number; m: number }[];
  /** when water, a closed road or damage was seen there: the first and the last time, seconds since the operation began */ from: number;
  last: number;
}
export interface Summary {
  rows: Row[];
  /** metres of street that no drone may look at: inside the airport circle */ circle: number;
  /** and beside a power line or a tower, or on ground too steep to keep the height */ shut: number;
  all: number;
  seen: number;
  by: number[];
  squares: number;
  photographed: number;
  marked: number;
  unsure: number;
}

/** Level of every street piece: its own mark if it is newer than its square's, else the square's. -1 for not seen. */
export function levels(p: Planner, l: Log): { v: Int8Array; t: Int32Array } {
  const v = new Int8Array(p.area.pieces).fill(-1),
    t = new Int32Array(p.area.pieces);
  for (const [c, m] of l.squares) {
    const q = p.index.get(c);
    if (q !== undefined && m.v !== UNSURE)
      for (const i of p.pieces(q)) {
        v[i] = m.v;
        t[i] = m.t;
      }
  }
  for (const [i, m] of l.streets)
    if (i < v.length && m.v !== UNSURE && m.t >= t[i]) {
      v[i] = m.v;
      t[i] = m.t;
    }
  return { v, t };
}
export function summary(p: Planner, l: Log, job: Job, unsureNow: (c: number) => boolean): Summary {
  const a = p.area,
    { v, t } = levels(p, l),
    n = job.levels.filter((x) => x.v !== UNSURE).length,
    rows = new Map<number, Row>(),
    names = new Map<string, { name: string; v: number; m: number; b: number }>();
  const s: Summary = {
    rows: [],
    circle: 0,
    shut: 0,
    all: 0,
    seen: 0,
    by: Array(n).fill(0),
    squares: p.count,
    photographed: 0,
    marked: 0,
    unsure: 0,
  };
  const why = p.why.slice();
  for (let q = 0; q < p.count; q++)
    for (const i of p.pieces(q)) {
      if (a.road[i] > 3) continue; // driveways and alleys do not count towards street length
      const b = a.bgy[i],
        m = a.len[i];
      let r = rows.get(b);
      if (!r) {
        r = {
          bgy: b,
          name: a.barangays[b][0],
          town: a.barangays[b][1],
          all: 0,
          seen: 0,
          by: Array(n).fill(0),
          worst: 0,
          streets: [],
          from: Infinity,
          last: 0,
        };
        rows.set(b, r);
      }
      r.all += m;
      s.all += m;
      if (v[i] < 0) {
        if (why[q] === 1) s.circle += m;
        else if (why[q]) s.shut += m;
        continue;
      }
      r.seen += m;
      s.seen += m;
      r.by[v[i]] += m;
      s.by[v[i]] += m;
      if (v[i] > 0) {
        r.from = Math.min(r.from, t[i]);
        r.last = Math.max(r.last, t[i]);
        r.worst = Math.max(r.worst, v[i]);
        const nm = a.names[a.street[i]];
        if (nm) {
          const k = `${b}|${nm}`,
            e = names.get(k) ?? { name: nm, v: 0, m: 0, b };
          e.v = Math.max(e.v, v[i]);
          e.m += m;
          names.set(k, e);
        }
      }
    }
  for (const e of names.values()) rows.get(e.b)!.streets.push(e);
  for (const r of rows.values()) r.streets.sort((x, y) => y.v - x.v || y.m - x.m);
  const shot = new Set<number>();
  for (const g of l.legs.values()) if (g.state === 2) for (const c of g.cells.slice(0, g.got)) shot.add(c);
  s.photographed = shot.size;
  for (const [c, m] of l.squares)
    if (p.index.has(c)) {
      if (m.v === UNSURE) {
        if (unsureNow(c)) s.unsure++;
      } else s.marked++;
    }
  const bad = (r: Row): number => r.by.reduce((x, m, k) => x + m * (job.levels[k]?.bad ?? 0), 0);
  s.rows = [...rows.values()].sort(
    (x, y) => y.worst - x.worst || bad(y) - bad(x) || y.seen / y.all - x.seen / x.all || x.name.localeCompare(y.name),
  );
  return s;
}
export const km = (m: number): string =>
  m >= 9950 ? Math.round(m / 1000).toString() : m >= 50 ? (m / 1000).toFixed(1) : m > 0 ? "under 0.1" : "0";
/** A text that starts like a formula gets an apostrophe, so that a spreadsheet shows it and does not run it. */
const cell = (s: string | number): string => {
  const t = typeof s === "string" && /^[=+\-@\t]/.test(s) ? `'${s}` : String(s);
  return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};
const csv = (rows: (string | number)[][]): string =>
  "\ufeff" + rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
const FEET = ["", "up to 1.6 ft (0.5 m)", "1.6 to 5 ft (0.5 to 1.5 m)", "over 5 ft (1.5 m)"];

/** Made-up water must never pass for real water, so everything that leaves a practice run says so in every line. */
const MADE_UP = "PRACTICE RUN, MADE UP. ",
  mark = (l: Log): string => (l.op.id === PRACTICE ? MADE_UP : "");

/** Same columns as the "Related Incidents" table of NDRRMC situation reports. */
export function ndrrmc(s: Summary, job: Job, l: Log): string {
  const t0 = l.op.t0,
    day = (t: number): string =>
      new Date(t0 + t * 1000).toLocaleDateString("en-PH", {
        timeZone: "Asia/Manila",
        day: "2-digit",
        month: "long",
        year: "numeric",
      }),
    hour = (t: number): string =>
      new Date(t0 + t * 1000).toLocaleTimeString("en-PH", {
        timeZone: "Asia/Manila",
        hour: "2-digit",
        minute: "2-digit",
      });
  const what = (r: Row): string => {
    const parts = r.by
      .map((m, k) => [m, k] as const)
      .filter(([m, k]) => k > 0 && m > 0)
      .reverse()
      .map(([m, k]) =>
        job.id === "flood"
          ? `Flood depth ${FEET[k]} on ${km(m)} km of street`
          : job.id === "road"
            ? `${job.levels[k].name}: ${km(m)} km of street`
            : `${job.levels[k].name} damaged along ${km(m)} km of street`,
      );
    const st = r.streets.slice(0, 6).map((x) => x.name);
    return (
      parts.join("; ") +
      (st.length ? `. Streets: ${st.join(", ")}${r.streets.length > 6 ? ` and ${r.streets.length - 6} more` : ""}` : "")
    );
  };
  const status = (r: Row): string =>
    job.id === "flood"
      ? "Flooded"
      : job.id === "road"
        ? r.worst >= 2
          ? "Not passable"
          : "Passable with care"
        : "Damaged";
  return csv([
    [
      "REGION",
      "PROVINCE",
      "CITY / MUNICIPALITY",
      "BARANGAY",
      "TYPE OF INCIDENT",
      "DATE OF OCCURRENCE",
      "TIME OF OCCURRENCE",
      "DESCRIPTION",
      "ACTIONS TAKEN",
      "REMARKS",
      "STATUS",
    ],
    ...s.rows
      .filter((r) => r.worst > 0)
      .map((r) => [
        "REGION 7",
        "Cebu",
        r.town,
        r.name,
        job.report.type,
        day(r.from),
        hour(r.from),
        mark(l) + what(r),
        "",
        `${mark(l)}Seen from a drone${r.last - r.from > 60 ? `, last at ${hour(r.last)}` : ""}. ${Math.round((r.seen / r.all) * 100)}% of its streets checked so far.`,
        status(r),
      ]),
  ]);
}
/** Why nobody has seen a street yet, by what the planner says about its square. */
const UNSEEN = [
  "Not seen yet",
  "Not seen, inside the airport circle",
  "Not seen, beside a power line or a tower. Look from the ground",
  "Not seen, ground too steep to fly. Look from the ground",
];
/** Every street of the plan with what is known about it: water first, then what nobody has seen, then the dry ones. */
export function streetsCsv(p: Planner, l: Log, job: Job): string {
  const a = p.area,
    { v: seen, t } = levels(p, l),
    why = p.why.slice(),
    /* what nobody has seen counts from -1 down, by the reason */
    v = seen.map((x, i) => (x >= 0 ? x : p.of[i] >= 0 && a.road[i] < 4 ? -1 - why[p.of[i]] : -9)),
    order = (x: number): number => (x > 0 ? 10 + x : x < 0 ? 5 + x : 0),
    g = new Map<string, { b: number; name: string; v: number; m: number; t: number; x: number; y: number }>();
  for (let i = 0; i < a.pieces; i++)
    if (v[i] > -9) {
      const k = `${a.bgy[i]}|${a.street[i]}|${v[i]}`,
        e = g.get(k);
      if (e) {
        e.m += a.len[i];
        e.t = Math.max(e.t, t[i]);
      } else
        g.set(k, {
          b: a.bgy[i],
          name: a.names[a.street[i]] || "(no name on the map)",
          v: v[i],
          m: a.len[i],
          t: t[i],
          x: a.a[i * 4],
          y: a.a[i * 4 + 1],
        });
    }
  return csv([
    ["City or municipality", "Barangay", "Street", job.report.column, "Metres", "Last seen", "Latitude", "Longitude"],
    ...[...g.values()]
      .sort((x, y) => order(y.v) - order(x.v) || x.b - y.b || y.m - x.m)
      .map((e) => {
        const [lon, lat] = lonLat(a, e.x, e.y);
        return [
          a.barangays[e.b][1],
          a.barangays[e.b][0],
          e.name,
          mark(l) + (e.v < 0 ? (UNSEEN[-1 - e.v] ?? UNSEEN[0]) : job.levels[e.v].name),
          Math.round(e.m),
          e.v < 0 ? "" : new Date(l.op.t0 + e.t * 1000).toLocaleString("en-PH", { timeZone: "Asia/Manila" }),
          lat.toFixed(6),
          lon.toFixed(6),
        ];
      }),
  ]);
}
export function geojson(p: Planner, l: Log, job: Job): string {
  const a: Area = p.area,
    { v, t } = levels(p, l),
    f: unknown[] = [];
  for (let i = 0; i < a.pieces; i++)
    if (v[i] >= 0)
      f.push({
        type: "Feature",
        properties: {
          street: a.names[a.street[i]] || null,
          barangay: a.barangays[a.bgy[i]][0],
          town: a.barangays[a.bgy[i]][1],
          level: v[i],
          status: mark(l) + job.levels[v[i]].name,
          seen: new Date(l.op.t0 + t[i] * 1000).toISOString(),
        },
        geometry: {
          type: "LineString",
          coordinates: [lonLat(a, a.a[i * 4], a.a[i * 4 + 1]), lonLat(a, a.a[i * 4 + 2], a.a[i * 4 + 3])].map((c) =>
            c.map((x) => Math.round(x * 1e6) / 1e6),
          ),
        },
      });
  return JSON.stringify({ type: "FeatureCollection", name: `${mark(l)}${job.name} ${l.op.id}`, features: f });
}
export function kmlMap(p: Planner, l: Log, job: Job): string {
  const a = p.area,
    { v } = levels(p, l),
    esc = (s: string): string => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`),
    abgr = (h: string): string => `ff${h.slice(5, 7)}${h.slice(3, 5)}${h.slice(1, 3)}`;
  const at = (i: number, k: number): string =>
    lonLat(a, a.a[i * 4 + k], a.a[i * 4 + k + 1])
      .map((x) => x.toFixed(6))
      .join(",");
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n<name>${esc(`${mark(l)}${job.name}, ${a.towns}`)}</name>\n` +
    job.levels
      .filter((x) => x.v !== UNSURE)
      .map((x) => {
        const parts: string[] = [];
        for (let i = 0; i < a.pieces; i++)
          if (v[i] === x.v) parts.push(`<LineString><coordinates>${at(i, 0)} ${at(i, 2)}</coordinates></LineString>`);
        return `<Style id="l${x.v}"><LineStyle><color>${abgr(x.color)}</color><width>${x.v ? 5 : 2}</width></LineStyle></Style>\n<Placemark><name>${esc(mark(l) + x.name)}</name><styleUrl>#l${x.v}</styleUrl><MultiGeometry>${parts.join("")}</MultiGeometry></Placemark>\n`;
      })
      .join("") +
    `</Document>\n</kml>\n`
  );
}
