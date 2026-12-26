/** One printable page for the pilot: map, settings, checks and the list of turns. Works with no waypoint app at all. */
import type { Area } from "./area.ts";
import { SHEAR, calm } from "./drones.ts";
import { runs } from "./files.ts";
import { type Flight, backAt, clock, limit } from "./flight.ts";

const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
export const compass = (d: number): string => COMPASS[Math.round(d / 22.5) % 16];

export function sheet(f: Flight, a: Area, note: string): string {
  const p = f.points,
    xs = p.map((q) => q.x),
    ys = p.map((q) => q.y),
    pad = 150,
    x0 = Math.min(...xs) - pad,
    x1 = Math.max(...xs) + pad,
    y0 = Math.min(...ys) - pad,
    y1 = Math.max(...ys) + pad,
    W = 720,
    k = W / (x1 - x0),
    H = Math.min(760, (y1 - y0) * k),
    X = (x: number): string => ((x - x0) * k).toFixed(1),
    Y = (y: number): string => (H - (y - y0) * k).toFixed(1);
  let roads = "",
    main = "";
  for (let i = 0; i < a.pieces; i++) {
    const [ax, ay, bx, by] = a.a.subarray(i * 4, i * 4 + 4);
    if (ax < x0 || ax > x1 || ay < y0 || ay > y1) continue;
    const s = `M${X(ax)} ${Y(ay)}L${X(bx)} ${Y(by)}`;
    if (a.road[i] < 3) main += s;
    else if (a.road[i] === 3) roads += s;
  }
  const names = new Map<string, [string, string]>();
  for (let i = 0; i < a.pieces; i += 1) {
    const n = a.names[a.street[i]],
      ax = a.a[i * 4],
      ay = a.a[i * 4 + 1];
    if (
      n &&
      a.road[i] < 4 &&
      ax > x0 + pad &&
      ax < x1 - pad &&
      ay > y0 + pad &&
      ay < y1 - pad &&
      !names.has(n) &&
      [...names.values()].every(([u, v]) => Math.abs(+u - +X(ax)) > 70 || Math.abs(+v - +Y(ay)) > 16)
    )
      names.set(n, [X(ax), Y(ay)]);
    if (names.size > 26) break;
  }
  const r = runs(f),
    turns = r
      .map((t, i) => `<text x="${X(t.from.x)}" y="${Y(t.from.y)}" class="n">${i + 1}</text>`)
      .filter((_, i) => i % Math.ceil(r.length / 30) === 0)
      .join("");
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(f.title)}</title><style>
body{font:14px/1.45 Overpass,system-ui,sans-serif;color:#13242e;max-width:760px;margin:0 auto;padding:20px}h1{font-size:24px;margin:0 0 4px}h2{font-size:16px;margin:20px 0 6px}svg{width:100%;height:auto;border:1px solid #9aa5a8;background:#fbfaf3}
table{border-collapse:collapse;width:100%;font-size:13px}tr{break-inside:avoid}.who{display:none}td,th{border-bottom:1px solid #cfd5d6;padding:4px 6px;text-align:left}@media print{body{padding:0}.who{display:table-row}td,th{padding:1px 6px}}.big{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:12px 0}.big b{display:block;font-size:22px;line-height:1.1}ul{margin:0;padding-left:20px}.n{font:700 11px system-ui;fill:#c4106b;paint-order:stroke;stroke:#fbfaf3;stroke-width:3}.s{font:10px system-ui;fill:#5d6b70;paint-order:stroke;stroke:#fbfaf3;stroke-width:3}@media print{body{padding:0}h2{break-after:avoid}tr{break-inside:avoid}}</style></head><body>
<h1>${esc(f.title)}</h1><div>${esc(f.model.name)}. Take off from ${esc(f.spot.name)}, ${f.spot.lat.toFixed(6)}, ${f.spot.lon.toFixed(6)}. Stay within 30 m of that point, because every height counts from it.</div>
<div class="big"><div><b>${Math.ceil(Math.max(20, f.home))} m</b>return height to set</div><div><b>${backAt(f)}%</b>battery: turn back</div><div><b>${Math.ceil(f.secs / 60)} min</b>in the air</div><div><b>${f.photos}</b>${f.film ? "squares" : "photos"}</div></div>
<svg viewBox="0 0 ${W} ${H.toFixed(0)}"><path d="${roads}" stroke="#d3d4ca" stroke-width="1.4" fill="none"/><path d="${main}" stroke="#a9aba0" stroke-width="2.6" fill="none"/>${[...names].map(([n, [x, y]]) => `<text x="${x}" y="${y}" class="s">${esc(n)}</text>`).join("")}<polyline points="${p.map((q) => `${X(q.x)},${Y(q.y)}`).join(" ")}" stroke="#c4106b" stroke-width="2" fill="none"/>${p
    .filter((q) => q.photo)
    .map((q) => `<circle cx="${X(q.x)}" cy="${Y(q.y)}" r="2.2" fill="#c4106b"/>`)
    .join("")}${turns}<circle cx="${X(f.spot.x)}" cy="${Y(f.spot.y)}" r="8" fill="#13242e"/></svg>
<h2>Before take-off</h2><ul><li>CAAP registration and permits with you. Barangay and police told.</li><li>Nobody under the first and last 30 m of the flight.</li><li>Return height set to ${Math.ceil(Math.max(20, f.home))} m, height limit in the app to ${limit(f)} m or more. Home point is here.</li><li>Low battery return set to ${backAt(f)}%. Climb to ${Math.round(p[0].up)} m before leaving.</li>${f.top > 119 ? `<li><b>Up to ${Math.ceil(f.top)} m above the ground</b> on this route, to clear a cliff or a power line. More than 120 m needs CAAP's permit.</li>` : ""}<li>Wind near the ground ${calm(f.model)} m/s at most, because it blows about ${SHEAR} times as hard up there. Gusts under ${f.model.wind} m/s, the maker's limit. ${f.model.wet ? "Light rain at most" : "No rain"}. No other aircraft in the air. Land at once if a helicopter comes.</li><li>Battery full, card empty. Camera: ${f.film ? "video, 1080p, H.264 where there is a choice" : "photo, 4:3"}, no zoom, straight down. Leave the zoom and tilt wheels alone in the air.</li><li>${f.film ? `${f.model.app === "pilot2" ? "The route starts the recording. Check the red light" : f.model.app === "ardupilot" ? "The camera takes a photo every 25 m" : "Press record before the route starts"}. The drone does not stop on the way. The second person watches the screen and taps water on the phone.` : `${f.halts ? "The drone stops for a moment at every photo point. The planned time counts that." : "The drone flies through the photo points without stopping."} Watch the photo counter at the first three points. If it does not go up, bring the drone home.`}</li>${note ? `<li>${esc(note)}</li>` : ""}</ul>
<h2>The route, turn by turn</h2><table><thead><tr class="who"><th colspan="5">${esc(f.title)}, ${esc(f.model.name)}</th></tr><tr><th>Leg</th><th>Fly</th><th>For</th><th>Height above take-off</th>${f.film ? "" : "<th>Photos</th>"}</tr></thead>${r.map((t, i) => `<tr><td>${i + 1}</td><td>${compass(t.dir)} (${t.dir}°)</td><td>${Math.round(t.metres)} m</td><td>${Math.round(t.to.up)} m</td>${f.film ? "" : `<td>${t.photos ? `${t.first}${t.photos > 1 ? ` to ${t.first! + t.photos - 1}` : ""}` : ""}</td>`}</tr>`).join("")}</table>
<p>Total ${(f.metres / 1000).toFixed(1)} km at ${f.speed} m/s, planned time ${clock(f.secs)}. Heights follow the ground from a 30 m satellite height map. It does not know trees, wires or new buildings. The pilot decides.</p></body></html>`;
}
