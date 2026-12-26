/** What comes from another phone has to make sense before it gets in. One impossible number could stop the planner or the report,
 *  and because the phone stores the work, it would be back at every start. The limits are wider than anything the app itself lets a person set. */
import { AREAS } from "./area.ts";
import { MODELS } from "./drones.ts";
import { JOBS, UNSURE } from "./jobs.ts";
import { type News, type Op, OWN } from "./log.ts";

export const DAMAGED = "The code is damaged. Scan or paste it again.";
const SECONDS = 1e9, // 31 years, for a phone that shows the wrong year
  SPOTS = 480,
  num = (v: unknown, lo: number, hi: number): boolean => typeof v === "number" && v >= lo && v <= hi,
  whole = (v: unknown, lo: number, hi: number): boolean => Number.isInteger(v) && num(v, lo, hi),
  every = (v: unknown, most: number, ok: (x: unknown) => boolean): boolean =>
    Array.isArray(v) && v.length <= most && v.every(ok),
  flag = (v: unknown): boolean => typeof v === "boolean",
  metres = (v: unknown): boolean => num(v, -1e5, 1e5);

const known = ({ setup: s, units }: Op): boolean =>
  AREAS.some(([id]) => id === s.area) &&
  JOBS.some((j) => j.id === s.job) &&
  units.every((u) => MODELS.some((m) => m.id === u.model));

const sound = ({ t0, rev, at, setup: s, units }: Op): boolean =>
  num(t0, 0, 1e13) &&
  num(rev, 0, SECONDS) &&
  Object.values(at ?? {}).every((t) => num(t, 0, SECONDS)) &&
  num(s.size, 40, 250) &&
  num(s.wind, 0, 100) &&
  num(s.from, 0, 360) &&
  num(s.range, 100, 20000) &&
  flag(s.clear) &&
  flag(s.heat) &&
  (s.camera === undefined || s.camera === "film" || s.camera === "photo") &&
  every(s.only, 2000, (x) => whole(x, 0, 9999)) &&
  every(s.first, 2000, (x) => whole(x, 0, 9999)) &&
  (s.box === undefined || (s.box.length === 4 && every(s.box, 4, metres))) &&
  (s.start === undefined || (s.start.length === 2 && every(s.start, 2, metres))) &&
  every(s.own ?? [], OWN, (p) => p === null || ((p as unknown[]).length === 2 && every(p, 2, metres))) &&
  every(s.bad ?? [], SPOTS, (x) => whole(x, 0, SPOTS)) &&
  every(units, 12, (x) =>
    ((u) =>
      typeof u.name === "string" &&
      u.name.length < 200 &&
      num(u.mins, 1, 300) &&
      whole(u.packs, 1, 99) &&
      whole(u.hubs ?? 1, 1, 99) &&
      whole(u.base, -1, SPOTS))(x as Op["units"][number]),
  );

/** The same news, or an error with a sentence for the crew. */
export function checked(n: News): News {
  if (n.op && !known(n.op))
    throw new Error("That code names a map, a job or a drone that this Lupad does not know. Update this phone first.");
  const mark = (m: { v: number; t: number }): boolean => (m.v < 4 || m.v === UNSURE) && m.t <= SECONDS;
  if (
    (n.op && !sound(n.op)) ||
    ![...n.squares.values()].every(mark) ||
    ![...n.streets.values()].every(mark) ||
    ![...n.legs.values()].every(
      (g) =>
        g.unit < 12 &&
        g.n > 0 &&
        g.n < 65536 &&
        g.state > 0 &&
        g.state < 6 &&
        g.spot < SPOTS &&
        g.cells.length < 3000 &&
        g.got <= g.cells.length &&
        Math.max(g.t, g.start, g.eta) <= SECONDS,
    )
  )
    throw new Error(DAMAGED);
  return n;
}
