import {
  Component,
  type ReactElement,
  type ReactNode,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import jsQR from "jsqr";
import qrcode from "qrcode-generator";
import { AREAS, inBox, lonLat, onMap, type Spot, spotName } from "./area.ts";
import { type App as Kind, MODELS, aloft, calm, model } from "./drones.ts";
import { type Dummy, gpx, kml, kmz, litchi, qgcPlan, readDummy, waypoints } from "./files.ts";
import { type Reel, correct, moment, part, readSrt, squareAt } from "./film.ts";
import { type Flight, backAt, limit } from "./flight.ts";
import { JOBS, type Level, UNSURE } from "./jobs.ts";
import type { Leg } from "./log.ts";
import { MapView, WHOLE } from "./map.ts";
import { readPhoto } from "./photo.ts";
import { MAX_UNITS, grounded } from "./plan.ts";
import { geojson, km, kmlMap, ndrrmc, streetsCsv, summary } from "./report.ts";
import { forgets, hosted, inApp, save, wholePage, zip } from "./save.ts";
import { compass, sheet } from "./sheet.ts";
import * as S from "./store.ts";
import { PH, elsewhere, hhmm } from "./sun.ts";

const use = (): S.State => useSyncExternalStore(S.subscribe, S.get);
/** A level's colour, by day and by night. */
const tone = (x: Level, more: object = {}): { className: string; style: object } => ({
  className: "tone",
  style: { ["--d"]: x.color, ["--n"]: x.dark, ...more },
});
const ago = (sec: number): string =>
  sec < 90 ? "just now" : sec < 5400 ? `${Math.round(sec / 60)} min ago` : `${(sec / 3600).toFixed(1)} h ago`;
const at = (t: number): string => {
  if (S.get().practice) return `${Math.floor(t / 3600)} h ${String(Math.floor((t % 3600) / 60)).padStart(2, "0")}`;
  const d = new Date(S.get().log.op.t0 + t * 1000),
    day = (x: Date): string => x.toLocaleDateString("en", { timeZone: PH });
  return day(d) === day(new Date(Date.now()))
    ? hhmm(d)
    : `${d.toLocaleDateString("en", { timeZone: PH, weekday: "short" })} ${hhmm(d)}`;
};
const metres = (d: number): string => (d < 950 ? `${Math.round(d / 10) * 10} m` : `${(d / 1000).toFixed(1)} km`);
const span = (m: number): string =>
  m < 60
    ? `${Math.round(m)} min`
    : `${Math.floor(Math.round(m) / 60)} h ${String(Math.round(m) % 60).padStart(2, "0")}`;
const file = (s: string): string => s.replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
const store = async (name: string, data: string | Uint8Array): Promise<void> => S.say(await save(name, data));
/** Everything this phone knows, as one file. */
const storeLog = async (): Promise<void> => {
  const said = await save(`Lupad_${S.get().log.op.id}_${at(S.tnow()).replace(/\W+/g, "")}.txt`, S.wholeLog());
  S.say(said);
  if (said.startsWith("Saved")) S.wasFiled();
};

/** When one part of the screen breaks, the rest goes on and the work can still be taken out. Without this a single fault would blank the page. */
export class Safe extends Component<{ what: string; children: ReactNode }, { broke: string }> {
  state = { broke: "" };
  static getDerivedStateFromError(e: unknown): { broke: string } {
    return { broke: String((e as Error)?.message ?? e).slice(0, 200) || "unknown" };
  }
  render(): ReactNode {
    if (!this.state.broke) return this.props.children;
    return (
      <div className="broke" role="alert">
        <b>{this.props.what} broke.</b>
        <p>Everything marked so far is still here.</p>
        <button className="btn" onClick={() => this.setState({ broke: "" })}>
          Try again
        </button>{" "}
        <button className="btn" onClick={() => void store(`Lupad_${S.get().log.op.id}.txt`, S.wholeLog())}>
          Save the work as a file
        </button>{" "}
        <button className="btn" onClick={() => location.reload()}>
          Reload
        </button>
        <p className="small">For whoever repairs it: {this.state.broke}</p>
      </div>
    );
  }
}

function Seg<T extends string | number>({
  value,
  options,
  on,
  name,
}: {
  value: T;
  options: [T, string, string?][];
  on: (v: T) => void;
  name: string;
}): ReactElement {
  return (
    <div className="seg" role="group" aria-label={name}>
      {options.map(([v, t, sub]) => (
        <button key={v} aria-pressed={v === value} onClick={() => on(v)}>
          {t}
          {sub && <small>{sub}</small>}
        </button>
      ))}
    </div>
  );
}

/** A number box that lets you clear and retype. It takes the value once it makes sense. */
function Num({
  value,
  min,
  max,
  on,
  label,
}: {
  value: number;
  min: number;
  max: number;
  on: (v: number) => void;
  label: string;
}): ReactElement {
  const [t, setT] = useState(String(value));
  useEffect(() => {
    setT(String(value));
  }, [value]);
  const good = (x: string): boolean => x.trim() !== "" && +x >= min && +x <= max;
  return (
    <label className="f">
      {label}
      <input
        type="number"
        inputMode="numeric"
        min={min}
        max={max}
        value={t}
        onChange={(e) => {
          setT(e.target.value);
          if (good(e.target.value)) on(+e.target.value);
        }}
        onBlur={() => {
          if (!good(t)) {
            const v = Math.min(max, Math.max(min, +t || min));
            setT(String(v));
            on(v);
          }
        }}
      />
    </label>
  );
}

/* ================= Plan ================= */
function Barangays(): ReactElement {
  const { planner, log } = use(),
    a = planner!.area,
    o = log.op.setup,
    [q, setQ] = useState(""),
    only = new Set(o.only),
    first = new Set(o.first);
  const list = a.barangays
    .map((b, i) => ({ i, name: b[0], town: b[1] }))
    .filter((b) => `${b.name} ${b.town}`.toLowerCase().includes(q.toLowerCase()))
    .sort((x, y) => x.town.localeCompare(y.town) || x.name.localeCompare(y.name));
  const flip = (s: Set<number>, i: number): number[] => {
    const n = new Set(s);
    if (!n.delete(i)) n.add(i);
    return [...n].sort((x, y) => x - y);
  };
  const towns = [...new Set(a.barangays.map((b) => b[1]))]
      .map((t) => [t, a.barangays.map((b, i) => (b[1] === t ? i : -1)).filter((i) => i >= 0)] as const)
      .filter(([, x]) => x.length > 4),
    town =
      towns.find(([, x]) => x.length === only.size && x.every((i) => only.has(i)))?.[0] ?? (only.size ? "some" : "all");
  return (
    <>
      <label className="f">
        Town
        <select
          value={town}
          onChange={(e) => S.change({ only: [...(towns.find(([t]) => t === e.target.value)?.[1] ?? [])] })}
        >
          <option value="all">All of this area</option>
          {towns.map(([t]) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
          {town === "some" && <option value="some">Some barangays</option>}
        </select>
      </label>
      <details>
        <summary>
          Barangays: {only.size ? `${only.size} of ${a.barangays.length}` : `all ${a.barangays.length}`}
          {first.size ? `, ${first.size} first` : ""}
        </summary>
        <p className="small">
          Tick the ones to fly. None ticked means all. "First" sends drones there before anywhere else.
        </p>
        <input
          placeholder="Find a barangay"
          aria-label="Find a barangay"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <div className="list">
          {list.map((b) => (
            <label key={b.i}>
              <input type="checkbox" checked={only.has(b.i)} onChange={() => S.change({ only: flip(only, b.i) })} />
              <span>
                {b.name} <span className="small">{b.town}</span>
              </span>
              <button
                aria-label={`First: ${b.name}`}
                aria-pressed={first.has(b.i)}
                onClick={(e) => {
                  e.preventDefault();
                  S.change({ first: flip(first, b.i) });
                }}
              >
                First
              </button>
            </label>
          ))}
        </div>
        {(only.size > 0 || first.size > 0) && (
          <button className="link" onClick={() => S.change({ only: [], first: [] })}>
            Clear the list
          </button>
        )}
      </details>
    </>
  );
}
function Forecast(): ReactElement | null {
  const { forecast: f, log, planner } = use(),
    /* squares beside power lines and towers or on steep ground: no drone goes there, and the rehearsals leave them out */
    off = planner?.count ? planner.why.reduce((n, w) => n + (w > 1 ? 1 : 0), 0) / planner.count : 0,
    light = S.lightLeft(),
    n = log.op.units.filter((u) => !u.out && !grounded(u, log.op.setup.wind)).length,
    flood = log.op.setup.job === "flood";
  if (!n) return null;
  if (S.walled())
    return (
      <>
        <h2>What {n === 1 ? "this drone" : `these ${n} drones`} can see</h2>
        <p className="warn">
          Nothing yet. All of this lies inside 10 km of the airport, and nobody may fly there without written clearance
          from CAAP and the tower. Ask for it before the storm, then tick the box above.
        </p>
      </>
    );
  return (
    <>
      <h2>What {n === 1 ? "this drone" : `these ${n} drones`} can see</h2>
      {flood && (
        <table className="when" aria-busy={!f?.done}>
          <tbody>
            {(
              [
                ["Half of the flooded streets", f?.half],
                ["85 of every 100", f?.most],
                ["99 of every 100", f?.all],
              ] as [string, number | null | undefined][]
            ).map(([k, v]) => (
              <tr key={k}>
                <td>{k}</td>
                <td>
                  <b>{v === undefined ? "…" : v === null ? "over 8 h" : span(v)}</b>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="bars" aria-busy={!f}>
        {[1, 2, 3, 4].map((h) => {
          const v = f ? Math.round(f.hours[h - 1] * 100) : 0;
          return (
            <div key={h}>
              <span>Hour {h}</span>
              <i style={{ ["--w" as string]: `${v}%` }} />
              <b>{f ? `${v}%` : "…"}</b>
            </div>
          );
        })}
      </div>
      {f &&
        light !== null &&
        (light > 0 ? (
          <p>
            Start now, and {Math.round(100 * f.curve[Math.min(96, Math.floor(light / 300))])} of every 100 are known by
            sunset at {hhmm(S.sunset())}.
          </p>
        ) : (
          <p>It is dark now. The sun is up at {hhmm(S.sunrise())}.</p>
        ))}
      {f?.done && flood && f.curve[96] < 0.95 && (
        <p className="warn">
          {Math.round(100 - 100 * f.curve[96])} of every 100 stay unseen, because the water also cuts the roads
          {log.op.setup.range < 1000
            ? ". From where a car still gets, a drone in sight cannot look that far. Leave to fly 2 km solves it"
            : ""}
          .
        </p>
      )}
      <p className="small">
        {flood
          ? "How long after the first take-off the command post knows a flooded street. From rehearsals with made-up floods that also close roads, and ordinary bad luck."
          : `Share of the streets that the command post knows, with ordinary bad luck.${log.op.setup.job === "road" ? " Main roads count most." : ""}`}
        {off >= 0.005 &&
          ` Not counted: ${Math.round(100 * off)} of every 100 squares, beside power lines and towers or on ground too steep to fly. Somebody has to look there from the road.`}
      </p>
    </>
  );
}
function PlanTab(): ReactElement {
  const { planner, log, draw, practice } = use(),
    o = log.op,
    u = o.units,
    st = o.setup,
    locked = S.begun(),
    fixed = S.settled(),
    a = planner?.area,
    blocked = planner ? planner.why.reduce((n, w) => n + (w === 1 ? 1 : 0), 0) : 0,
    [warnUp, setWarnUp] = useState(false);
  const windy = u.filter((x) => grounded(x, st.wind)),
    wet = u.filter((x) => model(x.model).wet),
    ground = S.job().over === "ground",
    ready = !ground || !!st.box;
  return (
    <>
      {forgets() && (
        <p className="warn">
          Put this page on the home screen: tap Share, then Add to Home Screen, and open it from there. Safari throws a
          page away that nobody opened for a week, and then it does not start without a signal.
        </p>
      )}
      <h2>Where</h2>
      {locked ? (
        <p>
          {a?.towns}. The area and the job stay fixed while flights are running, and every street is flown once. For a
          second look, tomorrow for example, start a new operation. The drones and the settings stay.{" "}
          <button className="link" onClick={() => S.set({ tab: "report" })}>
            Finish this operation
          </button>
        </p>
      ) : (
        <>
          <Seg name="Area" value={st.area} on={(v) => S.change({ area: v })} options={AREAS} />
          <p className="small">
            {a ? `${a.towns}. ${planner!.count.toLocaleString("en")} squares of ${st.size}\u00a0m.` : "Loading"}
          </p>
        </>
      )}
      {planner && !ground && <Barangays />}
      {!locked && (
        <>
          <h2>What to look for</h2>
          <Seg name="Job" value={st.job} on={(v) => S.change({ job: v })} options={JOBS.map((j) => [j.id, j.name])} />
          <p className="small">{S.job().what}</p>
          {ground && (
            <button className={ready ? "btn" : "go"} onClick={() => S.set({ draw: !draw })}>
              {draw ? "Drag a box on the map" : ready ? "Draw the area again" : "Draw the area"}
            </button>
          )}
        </>
      )}
      <h2>Drones</h2>
      {u.map((x, i) => (
        <div className="unit" key={i}>
          <span className="no">{i + 1}</span>
          <select
            aria-label={`Model of drone ${i + 1}`}
            value={x.model}
            onChange={(e) => S.editUnit(i, { model: e.target.value })}
          >
            {MODELS.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
          <button
            className="x"
            aria-label={fixed ? `Drone ${i + 1} is out of action` : `Remove drone ${i + 1}`}
            disabled={!!practice || x.out || S.current(i)?.state === 5 || (!fixed && u.length < 2)}
            onClick={() => S.retire(i)}
          >
            ×
          </button>
          <details className="more">
            <summary>
              {x.mins} min a flight, {x.packs} batter{x.packs > 1 ? "ies" : "y"}, {x.hubs ?? 1} charger
              {(x.hubs ?? 1) > 1 ? "s" : ""}
              {x.base >= 0 && a ? `, from ${a.spots[x.base]?.[4] ?? "its own spot"}` : ""}
            </summary>
            <div>
              <Num label="Minutes a flight" min={5} max={60} value={x.mins} on={(v) => S.editUnit(i, { mins: v })} />
              <Num
                label="Batteries"
                min={1}
                max={8}
                value={x.packs}
                on={(v) => S.editUnit(i, { packs: Math.round(v) })}
              />
              <Num
                label="Chargers"
                min={1}
                max={4}
                value={x.hubs ?? 1}
                on={(v) => S.editUnit(i, { hubs: Math.round(v) })}
              />
              <label className="f">
                First take-off
                <select value={x.base} onChange={(e) => S.editUnit(i, { base: +e.target.value })}>
                  <option value={-1}>Lupad picks</option>
                  {a?.spots
                    .map((s, k) => (planner!.spotOk(k) ? { s, k } : null))
                    .filter((v): v is { s: Spot; k: number } => !!v)
                    .sort((p, q) => p.s[4].localeCompare(q.s[4]))
                    .map(({ s, k }) => (
                      <option key={k} value={k}>
                        {s[4]}: {s[3] || s[2]}
                      </option>
                    ))}
                </select>
              </label>
            </div>
          </details>
          {x.out && (
            <label className="chk more" style={{ display: "flex" }}>
              <input type="checkbox" checked onChange={() => S.editUnit(i, { out: false })} />
              Out of action. Untick when it is back.
            </label>
          )}
        </div>
      ))}
      {u.length < MAX_UNITS && (
        <button className="btn quiet wide" onClick={() => S.addUnit()}>
          Add a drone
        </button>
      )}
      {u.some((x) => model(x.model).app === "fly") && (
        <p className="small">
          A drone on DJI Fly gets its flights over a USB-C cable. Try that before the storm. The steps are on the Fly
          tab.
        </p>
      )}
      <p className="small">
        Minutes start at 60% of what the battery gives at this speed. The rest is for old batteries, wind and the way
        home. A charger fills one battery after the other.
      </p>
      {!locked && (
        <>
          <h2>Where the cars start</h2>
          <p className="small">
            {st.start
              ? `All of them at ${S.baseName()}. The first flights and the forecast count the drive from there, round the streets you know are closed.`
              : "Lupad takes for granted that every crew waits beside its first take-off spot. If they all leave from one place, say where. That costs time, and the forecast shows how much."}
          </p>
          <button className="btn quiet wide" onClick={() => S.set({ base: true })}>
            {st.start ? "Move the start" : "All cars start at one place"}
          </button>
          {st.start && (
            <button className="link" onClick={() => S.change({ start: undefined })}>
              Every crew waits in its own part of town
            </button>
          )}
        </>
      )}
      <h2>Limits today</h2>
      <Seg
        name="Reach"
        value={st.range}
        on={(v) => S.change({ range: v })}
        options={[
          [500, "500 m", "in sight"],
          [1000, "1 km", "permit"],
          [2000, "2 km", "permit"],
          [4000, "4 km", "permit"],
        ]}
      />
      <p className="small">
        {st.range <= 500
          ? "The pilot keeps the drone in sight. Over homes CAAP still wants a special flight permit."
          : "CAAP wants a special flight permit past what the pilot can see, and over homes at any distance. Lupad plans no route behind a hill, where the remote loses the drone."}
      </p>
      <div className="row">
        <Num label="Wind at the ground, m/s" min={0} max={15} value={st.wind} on={(v) => S.change({ wind: v })} />
        <label className="f">
          Coming from
          <select value={st.from} onChange={(e) => S.change({ from: +e.target.value })}>
            {[0, 45, 90, 135, 180, 225, 270, 315].map((d) => (
              <option key={d} value={d}>
                {compass(d)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="small">
        {st.wind} m/s is {Math.round(st.wind * 3.6)} km/h. Up where the drones fly that makes about {aloft(st.wind)}{" "}
        m/s. Gusts? Enter two thirds of the strongest if that is more.{" "}
        {wet.length === u.length
          ? "All of these may fly in light rain."
          : wet.length
            ? `Only ${wet.map((x) => x.name.toLowerCase()).join(" and ")} may fly in light rain.`
            : "None of these may fly in rain."}
      </p>
      {windy.length > 0 && (
        <p className="warn">
          {windy.map((x) => x.name).join(", ")}: too much wind today. Lupad plans a {model(windy[0].model).name} up to{" "}
          {calm(model(windy[0].model))} m/s at the ground, so that it still gets home against the wind up there.{" "}
          {windy.length === u.length
            ? "Wait."
            : `Keep ${windy.length > 1 ? "them" : "it"} on the ground. The others take over.`}
        </p>
      )}
      {!locked && (
        <>
          <h2>Camera</h2>
          <Seg
            name="Camera"
            value={st.camera ?? "film"}
            on={(v) => S.change({ camera: v })}
            options={[
              ["film", "Film all the way", "faster"],
              ["photo", "Stop for photos", "sharper"],
            ]}
          />
          <p className="small">
            {st.camera === "photo"
              ? "The drone stops for a moment over every square and takes one photo. Good for judging damage."
              : "The drone never stops, so one battery covers about half as much again. A second person watches the screen and taps wherever there is water."}
          </p>
        </>
      )}
      <label className="chk">
        <input
          type="checkbox"
          checked={st.clear}
          onChange={(e) => (e.target.checked ? setWarnUp(true) : S.change({ clear: false }))}
        />
        We have written clearance inside 10 km of the airport
      </label>
      {warnUp && !st.clear && (
        <p className="warn">
          Rescue helicopters use this airspace after a disaster. Tick only with a clearance from CAAP and the tower for
          today. A DJI drone with software from before November 2025 may still refuse to start near an airport.{" "}
          <button
            className="link"
            onClick={() => {
              S.change({ clear: true });
              setWarnUp(false);
            }}
          >
            We have it
          </button>
        </p>
      )}
      {!st.clear && blocked > 0 && (
        <p className="small">
          {blocked.toLocaleString("en")} of {planner!.count.toLocaleString("en")} squares sit inside the airport circle
          and stay off the plan.
        </p>
      )}
      {st.bad && (
        <p className="small">
          {st.bad.length} take-off spot{st.bad.length > 1 ? "s" : ""} marked as of no use.{" "}
          <button className="link" onClick={() => S.change({ bad: undefined })}>
            Use {st.bad.length > 1 ? "them" : "it"} again
          </button>
        </p>
      )}
      <label className="chk">
        <input
          type="checkbox"
          checked={st.heat}
          disabled={locked || !u.some((x) => model(x.model).heat)}
          onChange={(e) => S.change({ heat: e.target.checked })}
        />
        Night: use the heat camera{st.heat ? ` (smaller squares, ${st.size} m)` : ""}
      </label>
      <Forecast />
      <button
        className="go wide"
        disabled={!planner || !ready || windy.length === u.length}
        onClick={() => S.planAll()}
      >
        {locked ? "Plan the next flights" : "Plan the first flights"}
      </button>
      {!locked && (
        <button className="link" disabled={!planner || !ready} onClick={() => S.practice(120)}>
          Watch a practice run instead
        </button>
      )}
    </>
  );
}

/* ================= Fly ================= */
const HOW: Record<Kind, (f: Flight) => ReactNode[]> = {
  pilot2: (f) => [
    "Copy the file to a microSD card, with a card reader on this phone or a laptop, and put the card in the controller.",
    "In DJI Pilot 2 open Flight Route, tap Import Route (KMZ/KML), pick the file from the card and open it.",
    `Set the return height to ${Math.ceil(Math.max(20, f.home))} m in the app, and the height limit to ${limit(f)} m or more. Do not trust the file for that.`,
    f.film
      ? "Set the camera to video, 1080p, H.264, no zoom, straight down. The route starts the recording. Check that the red light is on."
      : "Set the camera to photo, 4:3, no zoom.",
    `Compare the route on the controller with the map here: first height, ${f.film ? "shape" : "photo count"}, length. Then start.`,
  ],
  fly: (f) => [
    "DJI Fly cannot import a file. So make a practice waypoint mission with two points there and save it. Lupad's file takes its place.",
    "Get the .kmz of that mission. If the controller has its own screen, join it to this phone or a laptop with a USB-C cable and open its storage: Android, data, dji.go.v5, files, waypoint, the newest folder. If an iPhone is the screen, look in its Files app under DJI Fly, wayline_mission. If an Android phone is the screen, join it to a laptop, because newer ones hide that folder.",
    "Give that .kmz to Lupad below and save the flight file. It gets the same name, and DJI Fly looks for exactly that name. A phone that has both files adds (1) to the second one: take that off again. Put the file in the same folder in place of the old one. If the phone does not overwrite it, delete the old one first.",
    `Set the return height to ${Math.ceil(Math.max(20, f.home))} m, the height limit to ${limit(f)} m or more, and the camera to ${f.film ? "video, 1080p, H.264" : "photo, 4:3, 12 MP"}, 1x zoom.`,
    `Open the mission in DJI Fly again and check it. Do not save it there, because DJI Fly bends the straight legs. ${f.film ? "Press record, then start." : "Then start."} Leave the zoom and tilt wheels alone in the air.`,
  ],
  litchi: (f) => [
    "Import the .csv in Litchi while the phone still has internet.",
    f.film
      ? "In the mission settings set Path Mode to Curved Turns, so that it does not stop."
      : "In the mission settings check that Path Mode is Straight Lines. With Curved Turns it takes no photos.",
    `Set the return height to ${Math.ceil(Math.max(20, f.home))} m and the height limit to ${limit(f)} m or more.`,
    f.film ? "Check the route on the map. Press record, then start." : "Check the route on the map, then start.",
  ],
  ardupilot: () => [
    "Open the .waypoints file in Mission Planner, or the .plan file in QGroundControl.",
    "Upload it to the drone and read it back once.",
    "Check the first height and the return height, then start.",
  ],
  sheet: (f) => [
    "Print the flight sheet or keep it open on a second phone.",
    `Set the return height to ${Math.ceil(Math.max(20, f.home))} m.`,
    f.film
      ? "Press record with the camera straight down. Fly the turns in order."
      : "Fly the turns in order. Take one photo straight down at every number.",
  ],
};
function Files({ g, f }: { g: Leg; f: Flight }): ReactElement {
  const { planner } = use(),
    kind = f.model.app,
    name = file(f.title),
    [dummy, setDummy] = useState<Dummy | null>(null),
    a = planner!.area,
    page = (): string => sheet(f, a, f.model.note ?? "");
  const main = (): void => {
    if (kind === "pilot2") void store(`${name}.kmz`, kmz(f));
    else if (kind === "fly") void store(dummy?.name ?? `${name}.kmz`, kmz(f, dummy ?? undefined));
    else if (kind === "litchi") void store(`${name}.csv`, litchi(f));
    else if (kind === "ardupilot")
      void store(
        `${name}.zip`,
        zip({
          [`${name}.waypoints`]: waypoints(f),
          [`${name}.plan`]: qgcPlan(f),
          [`${name}_px4.plan`]: qgcPlan(f, true),
        }),
      );
    else void store(`${name}_sheet.html`, page());
  };
  return (
    <>
      <div className="row">
        <button className="go" onClick={main}>
          {kind === "sheet" ? "Save the flight sheet" : "Save the flight file"}
        </button>
        {kind !== "sheet" && (
          <button className="btn quiet" onClick={() => void store(`${name}_sheet.html`, page())}>
            Pilot's sheet
          </button>
        )}
      </div>
      <details>
        <summary>How to load it</summary>
        <ol>
          {HOW[kind](f).map((t, i) => (
            <li key={i}>{t}</li>
          ))}
        </ol>
        {kind === "fly" && (
          <label className="btn quiet file wide">
            {dummy ? `Using ${dummy.name}` : "Choose the practice .kmz"}
            <input
              type="file"
              accept=".kmz,.zip"
              onChange={async (e) => {
                const x = e.target.files?.[0];
                if (!x) return;
                try {
                  setDummy(readDummy(x.name, new Uint8Array(await x.arrayBuffer())));
                  S.say("Codes read. Save the flight file now.");
                } catch (err) {
                  S.say((err as Error).message);
                }
              }}
            />
          </label>
        )}
        {hosted() && kind !== "sheet" && kind !== "litchi" && kind !== "ardupilot" && (
          <p className="small">Here the file comes inside a .zip. Take the .kmz out first.</p>
        )}
        {(kind === "pilot2" || kind === "fly") && (
          <p className="warn">
            This file is written the way free tools write the ones they already fly on DJI drones. Lupad's own has not
            been on a real controller yet. Try it with the propellers off first, then once over an open field.
          </p>
        )}
        <div className="row">
          <button
            className="btn quiet"
            onClick={() => void store(`${name}_maps.zip`, zip({ [`${name}.kml`]: kml(f), [`${name}.gpx`]: gpx(f) }))}
          >
            Map files (KML, GPX)
          </button>
        </div>
      </details>
      {g.state === 1 && <span hidden />}
    </>
  );
}
function Landed({ g, n, done }: { g: Leg; n: number; done: () => void }): ReactElement {
  const film = S.get().log.op.setup.camera !== "photo",
    { log } = use(),
    [got, setGot] = useState(n),
    [mute, setMute] = useState(false),
    open = g.cells.slice(0, got).filter((c) => (log.squares.get(c)?.t ?? -1) < g.start).length,
    wet = g.cells.slice(0, got).length - open,
    end = (dry: boolean): void => {
      S.landed(g, got, dry, mute && got < n);
      done();
    },
    why = got < n && (
      <label className="chk">
        <input type="checkbox" checked={mute} onChange={(e) => setMute(e.target.checked)} />
        It came home because the signal was gone. Lupad will not send it there from this spot again.
      </label>
    );
  if (!film)
    return (
      <div>
        <p>How many photos did it bring back?</p>
        <input
          type="range"
          aria-label="Photos taken"
          min={0}
          max={n}
          value={got}
          onChange={(e) => setGot(+e.target.value)}
        />
        <p>
          <b>{got}</b> of {n}. The rest goes back on the list.
        </p>
        {why}
        <div className="row">
          <button className="go" onClick={() => end(false)}>
            Save
          </button>
          <button className="btn quiet" onClick={done}>
            Back
          </button>
        </div>
      </div>
    );
  return (
    <div>
      <p>How far along the route did it film?</p>
      <input
        type="range"
        aria-label="Squares filmed"
        min={0}
        max={n}
        value={got}
        onChange={(e) => setGot(+e.target.value)}
      />
      <p>
        <b>{got}</b> of {n} squares{got < n ? ". The rest goes back on the list" : ""}. You marked {wet} on the way.
      </p>
      {why}
      <div className="row">
        <button className="go" onClick={() => end(true)}>
          {open ? `The other ${open} looked dry` : "Save"}
        </button>
        {open > 0 && (
          <button className="btn quiet" onClick={() => end(false)}>
            Not sure, check the film
          </button>
        )}
        <button className="btn quiet" onClick={done}>
          Back
        </button>
      </div>
    </div>
  );
}
/** For the second person of the crew: one tap when there is water under the drone. */
/** Keeps the screen on while somebody watches a drone. False when the phone does not allow it. */
function useAwake(): boolean {
  const [on, setOn] = useState(true);
  useEffect(() => {
    let lock: WakeLockSentinel | undefined,
      over = false;
    const ask = async (): Promise<void> => {
      if (document.visibilityState !== "visible") return; // the phone lets go by itself when the page is hidden
      try {
        lock = await navigator.wakeLock.request("screen");
        if (over) void lock.release();
      } catch {
        if (!over) setOn(false);
      }
    };
    void ask();
    document.addEventListener("visibilitychange", ask);
    return () => {
      over = true;
      document.removeEventListener("visibilitychange", ask);
      void lock?.release();
    };
  }, []);
  return on;
}
function Live({ g }: { g: Leg }): ReactElement | null {
  const { log } = use(),
    job = S.job(),
    awake = useAwake();
  useTick(500);
  const u = S.under(g),
    dark = !awake && (
      <p className="small">Lupad cannot keep this screen on. Set the phone itself to stay on for the whole flight.</p>
    );
  if (!u) return null;
  const n = S.nameOf(u.cell),
    v = log.squares.get(u.cell),
    now = v && v.t >= g.start ? v.v : undefined,
    hits = g.cells.filter((c) => {
      const m = log.squares.get(c);
      return m && m.t >= g.start && m.v > 0 && m.v !== UNSURE;
    }).length;
  if (u.wait > 0)
    return (
      <div className="live">
        <p className="small">On its way. The first street comes up in {Math.ceil(u.wait)} s.</p>
        {dark}
      </div>
    );
  return (
    <div className="live">
      <p className="small">
        Under the drone now, square {u.i + 1} of {u.n}
      </p>
      <p className="lead">{n.barangay || "Unnamed place"}</p>
      <p>{n.streets.slice(0, 2).join(", ") || "Street without a name"}</p>
      <div className="levels">
        {job.levels
          .filter((x) => x.v > 0 && x.v !== UNSURE)
          .map((x) => (
            <button key={x.v} aria-pressed={now === x.v} onClick={() => S.spotWater(g, x.v)}>
              <i {...tone(x)} />
              {x.name}
              <small>{x.hint}</small>
            </button>
          ))}
      </div>
      <p className="small">
        Tap only when you see {job.id === "flood" ? "water" : job.id === "road" ? "a blocked road" : "damage"}. {hits}{" "}
        marked so far. Another place on the controller? Tap the square on the map where the drone is, or say:
      </p>
      <div className="row">
        <button className="btn quiet" onClick={() => S.nudge(g, -5)}>
          Not there yet
        </button>
        <button className="btn quiet" onClick={() => S.nudge(g, 5)}>
          Farther on
        </button>
      </div>
      {dark}
    </div>
  );
}
/** What the command post does not know yet. */
function CallIn(): ReactElement | null {
  const { log, sent, me } = use(),
    copied = useRef(0);
  useTick(5000);
  const w = S.unheard();
  if (!w.length) return null;
  const t = S.tnow(),
    quiet = t - Math.max(sent.get(-1) ?? 0, log.heard, S.HEAD),
    old = t - Math.min(...w.map((x) => x.t)),
    job = S.job();
  return (
    <section className="card call">
      <h3>
        <div>
          {w.length} square{w.length > 1 ? "s" : ""} with {job.id === "flood" ? "water" : "news"} the command post has
          not heard of
        </div>
      </h3>
      <ul>
        {w.slice(0, 5).map((x) => {
          const n = S.nameOf(x.cell);
          return (
            <li key={x.cell}>
              <b>{n.barangay}</b>: {n.streets.slice(0, 2).join(", ") || "street without a name"},{" "}
              {job.levels.find((l) => l.v === x.v)?.name.toLowerCase()}
            </li>
          );
        })}
        {w.length > 5 && <li>and {w.length - 5} more</li>}
      </ul>
      {quiet > 900 && old > 600 && (
        <p className="warn">
          No word to the command post for {Math.round(quiet / 60)} minutes. Drive to where the phone last had a signal,
          or send somebody.
        </p>
      )}
      <div className="row">
        <button
          className="go"
          onClick={async () => {
            try {
              copied.current = S.tnow();
              await navigator.clipboard.writeText(S.callIn());
              S.say("Copied. Paste it into a text or a chat.");
            } catch {
              S.set({ tab: "share" });
            }
          }}
        >
          Copy the message
        </button>
        <button
          className="btn quiet"
          onClick={() => {
            /* what was marked after the message was copied is not in it */
            S.markSent(-1, copied.current || S.tnow() + 1);
            copied.current = 0;
          }}
        >
          They have it
        </button>
      </div>
      <p className="small">Or read the list out over the radio. Drone {me + 1}.</p>
    </section>
  );
}
function Card({ k }: { k: number }): ReactElement {
  const { log, planner, practice, me } = use(),
    u = log.op.units[k],
    g = S.current(k),
    plan = g ? S.planOf(g) : null,
    f = plan?.flight,
    legs = S.legsOf(k),
    last = legs.filter((x) => x.state === 2).at(-1),
    [asking, setAsking] = useState(false),
    t = S.tnow(),
    near = useMemo(() => (g ? S.crossing(g) : []), [g, log.legs.size]),
    warn = g ? S.warnings(g) : [],
    way = g ? S.driveTime(g) : 0,
    mine = S.runs(k);
  const filming = log.op.setup.camera !== "photo",
    shots = legs.reduce((n, x) => n + (x.state === 2 ? x.got : 0), 0),
    wait = last ? Math.max(0, 240 - (t - last.t)) : 0,
    full = !practice && !u.out && g?.state !== 5 ? S.batteryWait(k) : 0;
  return (
    <section className={`card${g?.state === 5 ? " on" : ""}`}>
      <h3>
        <span className="no" style={{ color: "var(--on)", fontWeight: 800 }}>
          {k + 1}
        </span>
        <div>
          {model(u.model).name}
          <br />
          <span>
            {u.out
              ? "Out of action"
              : !g
                ? shots
                  ? `${shots} ${filming ? "squares" : "photos"} so far`
                  : "No flight yet"
                : g.state === 1
                  ? `Flight ${g.n}, ready to go`
                  : t > g.eta + 180
                    ? `Flight ${g.n}, should be back`
                    : `Flight ${g.n}, back at ${at(g.eta)}`}
          </span>
        </div>
      </h3>
      {!g && !u.out && practice && <p className="small">Swapping the battery, then the next flight.</p>}
      {!mine && (
        <p className="small">
          {me < 0 ? "Its crew plans and flies it from its own phone. " : "Another crew flies this one. "}
          {me < 0 && (
            <button className="link" onClick={() => S.takeOver(k)}>
              That phone is gone, run it from here
            </button>
          )}
        </p>
      )}
      {mine && !g && !u.out && !practice && !S.tooWindy(k) && shots > 0 && (full > 240 || wait > 0) && (
        <p className="small">
          {full > 240
            ? `The next full battery is ready at about ${at(t + full)}. Plan now, drive there and wait at the new spot.`
            : "Plan now and change the battery in the car. That saves four minutes."}
        </p>
      )}
      {!g && !u.out && !practice && S.tooWindy(k) && (
        <p className="warn">
          Too much wind up there for this drone. It stays down until the wind at the ground is {calm(model(u.model))}{" "}
          m/s or less.
        </p>
      )}
      {mine && !g && !u.out && !practice && !S.tooWindy(k) && (
        <button
          className="go wide"
          onClick={() => {
            if (!S.planNext(k)) S.say(S.whyNot(k), 12000);
          }}
        >
          Plan its next flight
        </button>
      )}
      {g && f && (
        <>
          <div className="facts">
            <div>
              <b>{f.photos}</b>
              {f.film ? "squares" : "photos"}
            </div>
            <div>
              <b>{Math.ceil(f.secs / 60)} min</b>in the air
            </div>
            <div>
              <b>{Math.ceil(Math.max(20, f.home))} m</b>return height
            </div>
          </div>
          {g.state === 5 && !practice ? (
            <p>Turn back at {backAt(f)}% battery, wherever it is.</p>
          ) : (
            <p>
              From{" "}
              <a
                href={`https://www.google.com/maps/search/?api=1&query=${f.spot.lat.toFixed(6)},${f.spot.lon.toFixed(6)}`}
                target="_blank"
                rel="noreferrer"
                className="pin"
              >
                {f.spot.name}
              </a>
              . Stay within 30 m of that pin, because every height counts from it. Climb to {Math.round(f.points[0].up)}
              {"\u00a0"}m before leaving. Stay down while gusts pass {f.model.wind} m/s. Turn back at {backAt(f)}%
              battery, wherever it is.
            </p>
          )}
          {mine && !practice && g.state === 1 && <Pin g={g} f={f} />}
          {mine && !practice && S.firstDrive(g) && log.op.setup.job === "flood" && (
            <div className="row" style={{ alignItems: "center" }}>
              <p style={{ flex: "1 1 200px", margin: 0 }}>
                Is it dry there? The map does not know. Ask somebody who lives near before you drive.
              </p>
              <button
                className="btn quiet"
                onClick={() => {
                  const n = S.wetSpot(g);
                  if (!n || !planner) return;
                  const a = planner.spots[g.spot],
                    z = planner.spots[n.spot],
                    dir = (Math.atan2(z[0] - a[0], z[1] - a[1]) * 180) / Math.PI;
                  S.say(
                    `Marked as water for every crew. New spot: ${spotName(z)}, ${metres(Math.hypot(z[0] - a[0], z[1] - a[1]))} ${compass((dir + 360) % 360)} of the first. Ask there too.`,
                    9000,
                  );
                }}
              >
                No, there is water
              </button>
            </div>
          )}
          {mine && !practice && g.state === 1 && way > 0 && (
            <div className="row" style={{ alignItems: "center" }}>
              <p style={{ flex: "1 1 200px", margin: 0 }}>
                About {way} min to pack up, drive and unpack. The dark line on the map is the way round the water that
                is known.
              </p>
              <button className="btn quiet" onClick={() => S.set({ block: k })}>
                Water on the road
              </button>
            </div>
          )}
          {g.state === 1 && full > 120 && (
            <p>
              The next full battery is ready at about {at(t + full)}.
              {way > 0 ? " Drive there first and wait at the new spot." : ""}
            </p>
          )}
          {mine &&
            !practice &&
            g.state === 1 &&
            warn.map((w) => (
              <p className="warn" key={w}>
                {w}
                {w.endsWith("Plan it again.") || w.includes("Plan it again before") ? (
                  <button className="link" style={{ display: "block" }} onClick={() => S.renew(g)}>
                    Plan it again
                  </button>
                ) : null}
              </p>
            ))}
          {near.length > 0 && (
            <p className="warn">
              Crosses the route of {near.join(" and ")} at nearly the same height. Agree who goes first.
            </p>
          )}
          {asking ? (
            <Landed g={g} n={g.cells.length} done={() => setAsking(false)} />
          ) : practice || !mine ? null : g.state === 1 ? (
            <>
              <Files g={g} f={f} />
              <div className="row">
                <button className="btn" onClick={() => S.tookOff(g)}>
                  It took off
                </button>
                <button className="btn quiet" onClick={() => S.cancel(g)}>
                  Cancel this flight
                </button>
              </div>
              <details>
                <summary>Take off somewhere else</summary>
                {planner!
                  .nearSpots(f.spot.x, f.spot.y, 7)
                  .filter((e) => e.s !== g.spot)
                  .slice(0, 5)
                  .map((e) => (
                    <button
                      key={e.s}
                      className="link"
                      style={{ display: "block", textAlign: "left" }}
                      onClick={() => S.again(g, e.s)}
                    >
                      {spotName(planner!.spots[e.s])} ({metres(e.d)}{" "}
                      {compass(
                        ((Math.atan2(planner!.spots[e.s][0] - f.spot.x, planner!.spots[e.s][1] - f.spot.y) * 180) /
                          Math.PI +
                          360) %
                          360,
                      )}
                      )
                    </button>
                  ))}
                <button className="btn quiet wide" onClick={() => S.set({ pick: k })}>
                  Tap my own spot on the map
                </button>
                <button className="link" style={{ display: "block", textAlign: "left" }} onClick={() => S.badSpot(g)}>
                  Nobody can take off here. Tell every crew
                </button>
              </details>
            </>
          ) : (
            <>
              <Live g={g} />
              <div className="row">
                <button className="go" onClick={() => setAsking(true)}>
                  It landed
                </button>
                <button className="btn quiet" onClick={() => S.lostDrone(g)}>
                  Drone lost
                </button>
              </div>
            </>
          )}
        </>
      )}
      {!planner && <p>Loading the map</p>}
      {!practice && u.out && (
        <button className="link" onClick={() => S.editUnit(k, { out: false })}>
          It is back, use it again
        </button>
      )}
      {!practice && mine && !u.out && !asking && g?.state !== 5 && (
        <button className="link" onClick={() => S.retire(k)}>
          This drone is out for today
        </button>
      )}
    </section>
  );
}
/** How far the crew stands from the place that every height of its flight counts from. */
function Pin({ g, f }: { g: Leg; f: Flight }): ReactElement {
  const { seek } = use(),
    h = S.hereAt();
  if (!h)
    return (
      <button className="link" disabled={seek} onClick={() => S.locate(true)}>
        {seek ? "Looking for this phone. That takes up to half a minute" : "How far am I from the pin?"}
      </button>
    );
  const d = Math.hypot(h.x - f.spot.x, h.y - f.spot.y),
    far = d - h.off > 30;
  if (!far)
    return (
      <p>
        This phone is {d < 10 ? "on" : `${metres(d)} from`} the pin, give or take {Math.ceil(h.off)} m.
      </p>
    );
  return (
    <p className={d < 500 ? "warn" : undefined}>
      This phone is {metres(d)} from the pin. A drone that leaves from other ground flies too high or too low on the
      whole route.{" "}
      <button className="link" onClick={() => S.ownSpot(h.x, h.y, g.unit)}>
        Plan it from where I stand
      </button>
    </p>
  );
}
function FlyTab(): ReactElement {
  const { log, planner, practice, me } = use();
  useTick(5000);
  if (!planner) return <p>Loading the map</p>;
  const own = log.op.units.filter((_, k) => S.runs(k)).length,
    idle = log.op.units.some((u, k) => !u.out && S.runs(k) && !S.tooWindy(k) && !S.current(k));
  const up = S.active().filter((g) => g.state === 5).length,
    n = [...log.legs.values()].reduce((x, g) => x + (g.state === 2 ? g.got : 0), 0);
  return (
    <>
      <p className="small" style={{ marginTop: 0 }}>
        {up} in the air, {log.op.units.filter((u) => !u.out).length - up} on the ground. {n.toLocaleString("en")}{" "}
        {log.op.setup.camera === "photo" ? "photos" : "squares"} so far.
      </p>
      {elsewhere() && !practice && (
        <p className="warn">
          This phone is set to another time zone. Every time in Lupad is Philippine time: it is {hhmm(new Date())} now.
        </p>
      )}
      <CallIn />
      {me >= 0 && log.op.units.length > 1 && S.quietFor() > 15 && (
        <p className="small">
          No news from the others for {ago(S.quietFor() * 60).replace(" ago", "")}. Until some comes, this drone keeps
          to its own part.
        </p>
      )}
      {idle && !practice && own > 1 && (
        <button className="go wide" style={{ marginBottom: 12 }} onClick={() => S.planAll()}>
          Plan flights for everyone on the ground
        </button>
      )}
      {log.op.units.map((_, k) => (
        <Card key={k} k={k} />
      ))}
    </>
  );
}

/* ================= Mark ================= */
async function addPhotos(files: File[]): Promise<void> {
  const st = S.get(),
    p = st.planner;
  if (!files.length || !p) return;
  let placed = 0,
    lost = 0;
  const shots = new Map(st.shots);
  for (const x of files) {
    const r = readPhoto(await x.slice(0, 262144).arrayBuffer()),
      url = URL.createObjectURL(x);
    if (r.lat === undefined || r.lon === undefined) {
      lost++;
      continue;
    }
    const c = S.cellAt(r.lon, r.lat);
    if (c === undefined) {
      lost++;
      continue;
    }
    shots.set(c, [...(shots.get(c) ?? []), { name: x.name, url, ...r }]);
    placed++;
  }
  S.set({ shots, lost: st.lost + lost, sel: null });
  S.say(
    placed
      ? `${placed} photo${placed > 1 ? "s" : ""} placed on the map${lost ? `, ${lost} had no position here` : ""}.`
      : "None of these photos has a position inside this area.",
  );
}
/** Open the files of one film. Their lengths tell how fast the drone really flew, and a subtitle file tells where it was. */
async function openFilm(key: number, list: File[]): Promise<void> {
  const by = (a: File, b: File): number => a.name.localeCompare(b.name, undefined, { numeric: true }),
    subs = list.filter((x) => /\.srt$/i.test(x.name)),
    base = (n: string): string => n.replace(/\.[^.]*$/, "").toLowerCase(),
    files: Reel["files"] = [],
    track: Reel["track"] = [];
  let from = 0;
  for (const x of list.filter((x) => !subs.includes(x)).sort(by)) {
    const url = URL.createObjectURL(x),
      secs = await new Promise<number>((done) => {
        const v = document.createElement("video"),
          end = (s: number): void => {
            clearTimeout(late);
            done(s);
          },
          late = setTimeout(end, 8000, 0);
        v.preload = "metadata";
        v.muted = true;
        /* a film that this browser cannot show has no picture size, or no metadata at all */
        v.onloadedmetadata = () => end(!v.videoWidth ? -1 : Number.isFinite(v.duration) ? v.duration : 0);
        v.onerror = () => end(-1);
        v.src = url;
      });
    if (secs < 0) {
      [url, ...files.map((f) => f.url)].forEach((u) => URL.revokeObjectURL(u));
      S.say(
        `This phone cannot play ${x.name}. DJI cameras can record H.265, which not every phone and laptop knows. Watch it on the controller or another device, and set the camera to H.264 for the next flight.`,
        20000,
      );
      return;
    }
    const t = subs.find((q) => base(q.name) === base(x.name));
    if (t) track.push(...readSrt(await t.text(), from));
    files.push({ name: x.name, url, secs });
    from += secs;
  }
  if (!files.length) {
    S.say("Pick the film itself as well, not only the .SRT file.");
    return;
  }
  S.set({ films: new Map(S.get().films).set(key, { files, track, fix: [] }) });
}
function OpenFilm({ k }: { k: number }): ReactElement {
  return (
    <>
      <label className="btn quiet file wide">
        Open the film of this flight
        <input
          type="file"
          multiple
          accept="video/*,.mp4,.mov,.srt"
          onChange={(e) => {
            const x = [...(e.target.files ?? [])];
            e.target.value = "";
            if (x.length) void openFilm(k, x);
          }}
        />
      </label>
      <p className="small">
        It is on the drone's memory card. Put that card into a card reader on this phone, and a second one into the
        drone. Long films come in several files. Pick them all, with the .SRT files of the same name if the drone made
        them.
      </p>
    </>
  );
}
/** The film of the flight that passed over this square, at the right second. */
function Film({ c }: { c: number }): ReactElement {
  const { log, films, planner } = use(),
    ref = useRef<HTMLVideoElement>(null),
    legs = [...log.legs.values()]
      .filter((g) => g.state === 2 && g.cells.slice(0, g.got).includes(c))
      .sort((a, b) => b.t - a.t),
    g = legs.find((x) => films.has(S.legKey(x.unit, x.n))) ?? legs[0],
    key = g ? S.legKey(g.unit, g.n) : -1,
    r = films.get(key),
    f = g ? S.flightOf(g) : undefined,
    i = g ? g.cells.indexOf(c) : 0,
    T = f?.times[i] ?? 0;
  const q = planner?.index.get(c),
    spot = planner && q !== undefined ? lonLat(planner.area, planner.x(q), planner.y(q)) : [0, 0],
    now = f && r ? moment(f, r, i, spot[0], spot[1]) : 0,
    at = r ? part(r, Math.max(0, now - 4)) : { file: 0, at: 0 },
    url = r?.files[at.file]?.url;
  useEffect(() => {
    const v = ref.current;
    if (!v || !url) return;
    const go = (): void => {
      v.currentTime = at.at;
      void v.play().catch(() => {
        /* the person can press play */
      });
    };
    if (v.readyState > 0 && v.currentSrc === url) go();
    else v.addEventListener("loadedmetadata", go, { once: true });
    return () => v.removeEventListener("loadedmetadata", go);
  }, [url, at.at]);
  if (!g || log.op.setup.camera === "photo")
    return (
      <p className="small">
        No photo loaded for this square. Add the photos from the drone's card, or judge it from the controller's screen.
      </p>
    );
  const move = (s: number): void => {
    S.set({ films: new Map(films).set(key, correct(r!, T, now + s)) });
  };
  if (!r)
    return (
      <>
        <p className="small">
          Drone {g.unit + 1} filmed this square on flight {g.n}, about {Math.floor(T / 60)} min {Math.round(T % 60)} s
          after take-off.
        </p>
        <OpenFilm k={key} />
      </>
    );
  return (
    <>
      <video
        ref={ref}
        className="photo"
        src={url}
        muted
        playsInline
        controls
        aria-label={`Film ${r.files[at.file]?.name}`}
      />
      {r.track.length > 9 ? (
        <p className="small">The film jumps to this square by the drone's own position.</p>
      ) : (
        <p className="small">
          The film jumps to this square by the plan and the length of the film. Wrong place?{" "}
          <button className="link" onClick={() => move(-5)}>
            5 s earlier
          </button>{" "}
          <button className="link" onClick={() => move(5)}>
            5 s later
          </button>{" "}
          <button className="link" onClick={() => move(-30)}>
            30 s earlier
          </button>{" "}
          <button className="link" onClick={() => move(30)}>
            30 s later
          </button>{" "}
          The other squares move along.
        </p>
      )}
      <button
        className="link"
        onClick={() => {
          const m = new Map(films);
          m.delete(key);
          S.set({ films: m });
          r.files.forEach((x) => URL.revokeObjectURL(x.url));
        }}
      >
        Open another film
      </button>
    </>
  );
}
/** Play back the film of one flight from start to end, four times as fast as it was flown, and tap when there is water. The map shows where the film is. */
function PlayBack({ g, done }: { g: Leg; done: () => void }): ReactElement {
  const { films, log, planner } = use(),
    key = S.legKey(g.unit, g.n),
    r = films.get(key),
    f = S.flightOf(g),
    ref = useRef<HTMLVideoElement>(null),
    [file, setFile] = useState(0),
    [i, setI] = useState(0),
    [rate, setRate] = useState(4),
    [end, setEnd] = useState(false),
    job = S.job(),
    cells = g.cells.slice(0, g.got);
  const m = useMemo(
    () =>
      r && f && planner
        ? cells.map((c, j) => {
            const q = planner.index.get(c),
              [lon, lat] = q === undefined ? [0, 0] : lonLat(planner.area, planner.x(q), planner.y(q));
            return moment(f, r, j, lon, lat);
          })
        : [],
    [r, f, planner],
  );
  useEffect(() => {
    if (r) S.set({ sel: cells[i], street: null });
  }, [i, !r]);
  useEffect(() => {
    if (ref.current) ref.current.playbackRate = rate;
  }, [rate]);
  const name = `Drone ${g.unit + 1}, flight ${g.n}`,
    close = (): void => {
      S.set({ sel: null });
      done();
    };
  if (!r || !f)
    return (
      <>
        <p className="lead">{name}</p>
        <OpenFilm k={key} />
        <div className="row">
          <button className="btn quiet" onClick={close}>
            Back
          </button>
        </div>
      </>
    );
  const at = (): number => r.files.slice(0, file).reduce((n, x) => n + x.secs, 0) + (ref.current?.currentTime ?? 0),
    n = S.nameOf(cells[i]),
    v = log.squares.get(cells[i]),
    now = v && v.v > 0 ? v.v : undefined,
    wet = cells.filter((c) => {
      const x = log.squares.get(c);
      return x && x.v > 0 && x.v !== UNSURE;
    }).length;
  const move = (s: number): void => {
    S.set({ films: new Map(films).set(key, correct(r, f.times[i], m[i] + s)) });
  };
  return (
    <>
      <p className="lead">{name}</p>
      <video
        ref={ref}
        className="photo"
        src={r.files[file]?.url}
        muted
        playsInline
        controls
        autoPlay
        aria-label={`Film ${r.files[file]?.name}`}
        onLoadedMetadata={(e) => {
          e.currentTarget.playbackRate = rate;
        }}
        onTimeUpdate={() => setI(squareAt(m, at() - 0.7 * rate))}
        onEnded={() => {
          if (file < r.files.length - 1) setFile(file + 1);
          else setEnd(true);
        }}
      />
      <Seg
        name="Speed"
        value={rate}
        on={setRate}
        options={[
          [1, "1×"],
          [2, "2×"],
          [4, "4×"],
          [8, "8×"],
        ]}
      />
      <div className="live">
        <p className="small">
          In the film now, square {i + 1} of {cells.length}
        </p>
        <p className="lead">{n.barangay || "Unnamed place"}</p>
        <p>{n.streets.slice(0, 2).join(", ") || "Street without a name"}</p>
        <div className="levels">
          {job.levels
            .filter((x) => x.v > 0 && x.v !== UNSURE)
            .map((x) => (
              <button key={x.v} aria-pressed={now === x.v} onClick={() => S.setSquare(cells[i], x.v)}>
                <i {...tone(x)} />
                {x.name}
                <small>{x.hint}</small>
              </button>
            ))}
          {now !== undefined && (
            <button onClick={() => S.setSquare(cells[i], 0)}>
              <i {...tone(job.levels[0])} />
              {job.levels[0].name}
              <small>Marked by mistake</small>
            </button>
          )}
        </div>
        <p className="small">
          Tap only when you see {job.id === "flood" ? "water" : job.id === "road" ? "a blocked road" : "damage"}. {wet}{" "}
          marked on this flight.{r.track.length > 9 ? "" : " Another place on the map than in the film?"}
        </p>
        {r.track.length > 9 ? null : (
          <div className="row">
            <button className="btn quiet" onClick={() => move(5)}>
              Not there yet
            </button>
            <button className="btn quiet" onClick={() => move(-5)}>
              Farther on
            </button>
          </div>
        )}
      </div>
      <div className="row">
        <button
          className={end ? "go" : "btn quiet"}
          onClick={() => {
            S.watched(g);
            close();
          }}
        >
          Seen to the end, the rest is dry
        </button>
        <button className="btn quiet" onClick={close}>
          Back
        </button>
      </div>
    </>
  );
}
function MarkTab(): ReactElement {
  const { planner } = use(),
    [key, setKey] = useState<number | null>(null),
    open = S.unwatched(),
    g = open.find((x) => S.legKey(x.unit, x.n) === key),
    f = open[0] ? S.flightOf(open[0]) : undefined;
  if (!planner) return <p>Loading the map</p>;
  if (g) return <PlayBack key={key} g={g} done={() => setKey(null)} />;
  return (
    <>
      {open.length > 0 && (
        <section className="card">
          <h3>
            <div>
              {open.length} film{open.length > 1 ? "s" : ""} to play back
              <br />
              <span>
                Marks made in the air miss some of the water. At 4× this one takes{" "}
                {Math.max(1, Math.round((f?.secs ?? 0) / 240))} min.
              </span>
            </div>
          </h3>
          <div className="row">
            <button className="go" onClick={() => setKey(S.legKey(open[0].unit, open[0].n))}>
              Play back drone {open[0].unit + 1}, flight {open[0].n}
            </button>
          </div>
        </section>
      )}
      <Judge />
    </>
  );
}
function Judge(): ReactElement {
  const { planner: ready, log, sel, street, shots, undo } = use(),
    planner = ready!,
    [byStreet, setByStreet] = useState(false),
    [skip, setSkip] = useState<Set<number>>(new Set()),
    [k, setK] = useState(0);
  const q = S.queue(),
    next = q.find((c) => !skip.has(c)) ?? q[0],
    c = sel ?? next,
    job = S.job(),
    a = planner.area,
    idx = c === undefined ? undefined : planner.index.get(c),
    pics = c === undefined ? [] : (shots.get(c) ?? []),
    pic = pics[k % Math.max(1, pics.length)],
    ps = idx === undefined ? [] : [...planner.pieces(idx)];
  useEffect(() => {
    setK(0);
    if (c !== undefined && sel === null) S.set({ sel: c, street: null });
  }, [c]);
  const names = [...new Set(ps.map((i) => a.names[a.street[i]]).filter(Boolean))],
    b = ps.length ? a.barangays[a.bgy[ps[0]]] : null,
    now =
      byStreet && street !== null ? log.streets.get(street)?.v : c === undefined ? undefined : log.squares.get(c)?.v;
  const put = (v: number): void => {
    if (byStreet && street !== null) {
      S.setStreet(street, v);
      return;
    }
    if (c === undefined) return;
    const later = q.find((x) => x !== c && !skip.has(x));
    S.setSquare(c, v);
    if (q.includes(c)) S.set({ sel: later ?? null, street: null });
  };
  return (
    <>
      <div className="row" style={{ marginTop: 0 }}>
        <label className="btn quiet file">
          Add photos
          <input
            type="file"
            accept="image/jpeg"
            multiple
            onChange={(e) => {
              void addPhotos([...(e.target.files ?? [])]);
              e.target.value = "";
            }}
          />
        </label>
        <button className="btn quiet" disabled={!undo.length} onClick={() => S.undo()}>
          Undo
        </button>
        <button
          className="btn quiet"
          disabled={c === undefined}
          onClick={() => {
            setSkip(new Set([...skip, c!]));
            S.set({ sel: q.find((x) => x !== c && !skip.has(x)) ?? null, street: null });
          }}
        >
          Skip
        </button>
      </div>
      {c === undefined || idx === undefined ? (
        <p>
          {log.legs.size
            ? "Everything flown so far has been judged. Tap a square on the map to look at it again."
            : "Nothing to judge yet. Squares show up here once a drone has landed. You can also tap any square on the map and mark it from what people on the ground tell you."}
        </p>
      ) : (
        <>
          <p className="lead">{b ? b[0] : "Selected square"}</p>
          <p className="small">
            {b?.[1]}
            {names.length ? `. ${names.slice(0, 3).join(", ")}` : ""}. {q.length ? `${q.length} left to judge.` : ""}
          </p>
          {pic ? (
            <>
              <img className="photo" src={pic.url} alt={`Drone photo ${pic.name}`} />
              {pics.length > 1 && (
                <button className="link" onClick={() => setK(k + 1)}>
                  Next photo of this square ({(k % pics.length) + 1} of {pics.length})
                </button>
              )}
            </>
          ) : (
            <Film c={c} />
          )}
          <div className="judge">
            <p>
              {byStreet
                ? street === null
                  ? "Tap a street on the map"
                  : `${a.names[a.street[street]] || "This street"}: ${job.what}`
                : job.what}
            </p>
            <div className="levels">
              {job.levels.map((x) => (
                <button
                  key={x.v}
                  aria-pressed={now === x.v}
                  disabled={byStreet && street === null}
                  onClick={() => put(x.v)}
                >
                  <i {...tone(x)} />
                  {x.name}
                  <small>{x.hint}</small>
                </button>
              ))}
              {job.over === "streets" && (
                <button
                  aria-pressed={byStreet}
                  onClick={() => {
                    setByStreet(!byStreet);
                    S.set({ street: null });
                  }}
                >
                  <i style={{ border: "2.5px solid var(--go)" }} />
                  {byStreet ? "Whole square" : "By street"}
                  <small>{byStreet ? "One tap for all" : "One at a time"}</small>
                </button>
              )}
            </div>
          </div>
        </>
      )}
    </>
  );
}

/* ================= Share ================= */
function QR({ parts }: { parts: string[] }): ReactElement {
  const ref = useRef<HTMLCanvasElement>(null),
    [i, setI] = useState(0);
  useEffect(() => {
    setI(0);
    if (parts.length < 2) return;
    const t = setInterval(() => setI((x) => (x + 1) % parts.length), 1400);
    return () => clearInterval(t);
  }, [parts.join()]);
  useEffect(() => {
    const c = ref.current,
      q = qrcode(0, "L");
    if (!c) return;
    q.addData(parts[i % parts.length], "Byte");
    q.make();
    const n = q.getModuleCount(),
      k = 6,
      m = 4 * k;
    c.width = c.height = n * k + m * 2;
    const g = c.getContext("2d")!;
    g.fillStyle = "#fff";
    g.fillRect(0, 0, c.width, c.height);
    g.fillStyle = "#000";
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.isDark(y, x)) g.fillRect(m + x * k, m + y * k, k, k);
  }, [i, parts.join()]);
  return (
    <>
      <canvas className="qr" ref={ref} role="img" aria-label="Code for another phone to photograph" />
      {parts.length > 1 && (
        <p className="small" style={{ textAlign: "center" }}>
          Part {(i % parts.length) + 1} of {parts.length}. They change by themselves; photograph each one.
        </p>
      )}
    </>
  );
}
/** live: photographed this moment, from the other phone's screen. */
async function readQR(f: File, live = false): Promise<void> {
  try {
    const b = await createImageBitmap(f);
    for (const size of [1400, 900, 2200]) {
      const k = Math.min(1, size / Math.max(b.width, b.height)),
        c = document.createElement("canvas");
      c.width = Math.round(b.width * k);
      c.height = Math.round(b.height * k);
      const g = c.getContext("2d", { willReadFrequently: true })!;
      g.drawImage(b, 0, 0, c.width, c.height);
      const r = jsQR(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
      if (r?.data) {
        await S.take(r.data, live);
        return;
      }
    }
    S.say("No code found in that photo. Fill the picture with the code and try again.");
  } catch {
    S.say("That picture could not be read.");
  }
}
function ShareTab(): ReactElement {
  const { log, me, sent, parts, v, practice } = use(),
    [mode, setMode] = useState<"qr" | "text">("qr"),
    [pick, setPick] = useState<number | null | undefined>(undefined),
    [again, setAgain] = useState(false),
    [text, setText] = useState(""),
    t = S.tnow(),
    /* a crew talks to the command post, the command post to anybody, until somebody picks another one */
    to = pick === undefined || pick === me ? (me < 0 ? null : -1) : pick,
    since = to === null || again ? 0 : (sent.get(to) ?? 0),
    whose = to === null ? "" : to < 0 ? "The command post" : `The crew of drone ${to + 1}`;
  const list = useMemo(
      () => (practice ? [] : S.codes(again ? null : to, mode === "qr" ? 640 : 200)),
      [v, to, again, mode, !practice],
    ),
    news = new Map<number, number>();
  for (const g of log.legs.values()) if (g.by === g.unit) news.set(g.unit, Math.max(news.get(g.unit) ?? 0, g.t));
  for (const m of [...log.squares.values(), ...log.streets.values()])
    if (m.by !== 255) news.set(m.by, Math.max(news.get(m.by) ?? 0, m.t));
  if (practice)
    return (
      <p>
        This is a practice run. Its water is made up, so its news stays on this phone. End the run under Report before
        you share a real operation.
      </p>
    );
  const has = to !== null && (
    <button
      className={mode === "qr" ? "go" : "btn quiet"}
      onClick={() => {
        S.markSent(to);
        setAgain(false);
        S.say(`${whose} has it. The next code holds only what is new.`);
      }}
    >
      {whose} has it
    </button>
  );
  return (
    <>
      <label className="f">
        This phone is with
        <select value={me} onChange={(e) => S.set({ me: +e.target.value })}>
          <option value={-1}>The command post, or one person for all drones</option>
          {log.op.units.map((u, i) => (
            <option key={i} value={i}>
              The crew of drone {i + 1}, {model(u.model).name}
            </option>
          ))}
        </select>
      </label>
      <h2>Give my news</h2>
      <p className="small">
        No signal needed. Two phones that swap codes end up with the same map, in any order, as often as you like.
      </p>
      <label className="f" style={{ marginBottom: 12 }}>
        To
        <select
          aria-label="Who gets my news"
          value={to ?? ""}
          onChange={(e) => (setPick(e.target.value === "" ? null : +e.target.value), setAgain(false))}
        >
          {me >= 0 && <option value={-1}>The command post</option>}
          {log.op.units.map((_, i) =>
            i === me ? null : (
              <option key={i} value={i}>
                The crew of drone {i + 1}
              </option>
            ),
          )}
          <option value="">Anybody: everything so far</option>
        </select>
      </label>
      <Seg
        name="How"
        value={mode}
        on={setMode}
        options={[
          ["qr", "Show a code", "phone to phone"],
          ["text", "Send as text", "radio, SMS, chat"],
        ]}
      />
      {to !== null && (
        <p className="small">
          {since ? (
            <>
              Only what is new since {at(since)}.{" "}
              <button className="link" onClick={() => setAgain(true)}>
                Give everything again
              </button>
            </>
          ) : (
            "Everything so far, set-up included."
          )}
        </p>
      )}
      {mode === "qr" ? (
        <QR parts={list} />
      ) : (
        <>
          <textarea
            className="code"
            readOnly
            aria-label="Text code"
            value={list.join("\n")}
            onFocus={(e) => e.target.select()}
          />
          <p className="small">
            {list.length} message{list.length > 1 ? "s" : ""} of at most 200 characters.
          </p>
        </>
      )}
      <div className="row">
        {mode === "text" && (
          <button
            className="go"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(list.join("\n"));
                S.say("Copied.");
              } catch {
                S.say("Select the text and copy it by hand.");
              }
            }}
          >
            Copy the text
          </button>
        )}
        {has}
        <button className="btn quiet" onClick={() => void storeLog()}>
          Save as a file
        </button>
      </div>
      <h2>Take in news</h2>
      <div className="row">
        <label className="btn file">
          Photograph a code
          <input
            type="file"
            accept="image/*"
            capture="environment"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void readQR(f, true);
              e.target.value = "";
            }}
          />
        </label>
        <label className="btn quiet file">
          Open a file
          <input
            type="file"
            accept=".txt,text/plain,image/*"
            multiple
            onChange={async (e) => {
              const all = [...(e.target.files ?? [])];
              e.target.value = "";
              for (const f of all)
                if (f.type.startsWith("image/")) await readQR(f);
                else await S.take(await f.text());
            }}
          />
        </label>
      </div>
      <textarea
        className="code"
        aria-label="Paste a text code"
        placeholder="Or paste the text code here"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <button
        className="btn wide"
        disabled={!text.trim()}
        onClick={async () => {
          if (await S.take(text)) setText("");
        }}
      >
        Take it in
      </button>
      {parts && (
        <p className="warn">
          {parts.have} of {parts.of} parts in. Add the others in any order.
        </p>
      )}
      {news.size > 0 && (
        <>
          <h2>Last news from each crew</h2>
          <table>
            <tbody>
              {log.op.units.map((u, i) => (
                <tr key={i}>
                  <td>{u.name}</td>
                  <td>{news.has(i) ? ago(t - news.get(i)!) : "nothing yet"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  );
}

/* ================= Report ================= */
function ReportTab(): ReactElement {
  const { planner, log, practice } = use(),
    job = S.job(),
    [sure, setSure] = useState(false);
  if (!planner) return <p>Loading the map</p>;
  const open = new Set(S.queue()),
    s = summary(planner, log, job, (c) => open.has(c)),
    lv = job.levels.filter((x) => x.v !== UNSURE),
    bad = s.by.reduce((n, m, k) => n + (k ? m : 0), 0),
    pct = s.all ? Math.round((s.seen / s.all) * 100) : 0,
    name = `${practice ? "PRACTICE_" : ""}Lupad_${job.id}_${log.op.id}`,
    streets = job.over === "streets",
    mk = [...log.squares.values()],
    found = lv.map((x) => mk.filter((m) => m.v === x.v).length);
  return (
    <>
      {streets ? (
        <>
          <p className="lead">
            {s.seen
              ? `${km(bad)} km of street ${job.id === "flood" ? "under water" : job.id === "road" ? "blocked or narrow" : "with damaged houses"}, out of ${km(s.seen)} km seen`
              : "Nothing judged yet"}
          </p>
          <div className="split" role="img" aria-label="Share of street length by level">
            {lv.map((x, k) => (
              <i key={k} {...tone(x, { width: `${s.all ? (s.by[k] / s.all) * 100 : 0}%` })} />
            ))}
          </div>
          <p className="small">
            {pct}% of {km(s.all)} km of street judged. {lv.map((x, k) => `${x.name} ${km(s.by[k])} km`).join(", ")}.
            {s.circle > 50 ? ` ${km(s.circle)} km lie inside the airport circle, where Lupad plans nothing.` : ""}
            {s.shut > 50
              ? ` ${km(s.shut)} km lie beside power lines and towers or on ground too steep to fly. Somebody has to look there from the road.`
              : ""}
            {s.seen > 0 && pct < 100 ? " The .csv below names every street that nobody has seen yet." : ""}
          </p>
        </>
      ) : (
        <>
          <p className="lead">
            {found[2] ? `${found[2]} find${found[2] > 1 ? "s" : ""}` : "Nothing found yet"}, {found[1]} place
            {found[1] === 1 ? "" : "s"} to look closer
          </p>
          <p className="small">
            {s.marked} of {s.squares} squares judged.
          </p>
        </>
      )}
      <p className="small">
        {s.photographed.toLocaleString("en")} squares flown, {open.size} still to judge, {s.unsure} to fly again.
      </p>
      {practice && <p className="warn">Practice run. The water is made up, and every file from here says so.</p>}
      {streets && s.rows.some((r) => r.seen > 0) && (
        <table>
          <thead>
            <tr>
              <th>Barangay</th>
              <th>Seen</th>
              <th>{job.id === "flood" ? "Wet" : "Affected"}</th>
              <th>Worst</th>
            </tr>
          </thead>
          <tbody>
            {s.rows
              .filter((r) => r.seen > 0)
              .slice(0, 60)
              .map((r) => (
                <tr key={r.bgy}>
                  <td>
                    {r.name}
                    <small>
                      {r.town}
                      {r.streets.length
                        ? `. ${r.streets
                            .slice(0, 2)
                            .map((x) => x.name)
                            .join(", ")}`
                        : ""}
                    </small>
                  </td>
                  <td>{Math.round((r.seen / r.all) * 100)}%</td>
                  <td>{km(r.seen - r.by[0])} km</td>
                  <td style={{ whiteSpace: "nowrap" }}>
                    <i
                      {...tone(lv[r.worst], {
                        display: "inline-block",
                        width: 10,
                        height: 10,
                        borderRadius: 5,
                        marginRight: 6,
                      })}
                    />
                    {lv[r.worst].name}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      )}
      <h2>Take it with you</h2>
      <div className="row">
        {streets && (
          <button
            className="go"
            disabled={!s.rows.some((r) => r.worst > 0)}
            onClick={() => void store(`${name}_incidents.csv`, ndrrmc(s, job, log))}
          >
            Incident table for the situation report
          </button>
        )}
        <button
          className="btn quiet"
          disabled={!s.seen}
          onClick={() => void store(`${name}_streets.csv`, streetsCsv(planner, log, job))}
        >
          Street list (.csv)
        </button>
        <button
          className="btn quiet"
          disabled={!s.seen}
          onClick={() => void store(`${name}.kml`, kmlMap(planner, log, job))}
        >
          Google Earth map
        </button>
        <button
          className="btn quiet"
          disabled={!s.seen}
          onClick={() => void store(`${name}_map.json`, geojson(planner, log, job))}
        >
          GIS map (GeoJSON)
        </button>
      </div>
      <p className="small">
        The incident table uses the columns of NDRRMC situation reports. A person checks it before it goes out.
      </p>
      <h2>This tool and this operation</h2>
      {location.protocol.startsWith("http") && (
        <button
          className="btn quiet wide"
          onClick={async () => {
            try {
              await store("lupad.html", await wholePage());
            } catch {
              S.say("Lupad could not be put into one file. Try again with a signal.");
            }
          }}
        >
          Save Lupad as a file for another phone
        </button>
      )}
      {practice ? (
        <button className="btn wide" style={{ marginTop: 8 }} onClick={() => S.stopPractice()}>
          End the practice run
        </button>
      ) : (
        <button
          className="btn quiet wide"
          style={{ marginTop: 8 }}
          onClick={() => (sure ? (S.fresh(), setSure(false)) : setSure(true))}
        >
          {sure ? "Tap again to clear this operation" : "Start a new operation"}
        </button>
      )}
      {sure && (
        <p className="warn">This clears the flights and marks on this phone. Save them as a file under Share first.</p>
      )}
      <p className="small" style={{ marginTop: 18 }}>
        Lupad 0.5. {planner.area.credit} Flood areas are likely floods from a computer model, not today's water. Street
        and building data can be old. The pilot decides.
      </p>
    </>
  );
}

/* ================= frame ================= */
function useTick(ms: number): void {
  const [, f] = useState(0);
  useEffect(() => {
    const t = setInterval(() => f((x) => x + 1), ms);
    return () => clearInterval(t);
  }, [ms]);
}
function MapBox(): ReactElement {
  const st = use(),
    c = useRef<HTMLCanvasElement>(null),
    m = useRef<MapView | null>(null),
    [big, setBig] = useState(false),
    job = S.job(),
    live = !!st.practice || S.active().some((g) => g.state === 5),
    /* the drone in the air whose square was tapped on the Fly tab */
    here =
      st.tab === "fly" && st.sel !== null && !st.practice
        ? S.active().find((g) => g.state === 5 && S.runs(g.unit) && g.cells.includes(st.sel!))
        : undefined;
  const draw = (): void => {
    const s = S.get();
    if (!s.planner || !m.current) return;
    const legs = S.active()
      .map((leg) => ({ leg, plan: S.planOf(leg)!, way: s.practice ? [] : S.wayOf(leg), clock: S.clockOf(leg) }))
      .filter((x) => x.plan);
    m.current.show({
      planner: s.planner,
      log: s.log,
      job: S.job(),
      t: S.tnow(),
      legs,
      waiting: new Set(S.queue()),
      sel: s.tab === "mark" || s.tab === "fly" ? s.sel : null,
      street: s.tab === "mark" ? s.street : null,
      draw: s.draw,
      pick: s.pick !== null || s.block !== null || s.base,
      around: s.around,
      here: S.hereAt(),
      base: s.log.op.setup.start,
    });
  };
  useEffect(() => {
    const v = new MapView(c.current!);
    m.current = v;
    (window as unknown as { lupadMap: MapView }).lupadMap = v;
    const fonts = document.fonts?.ready;
    if (fonts) void fonts.then(() => v.redraw());
    const o = new MutationObserver(() => v.redraw());
    o.observe(document.documentElement, { attributes: true });
    matchMedia("(prefers-color-scheme:dark)").addEventListener("change", () => v.redraw());
    v.onTap = (x, y) => {
      const s = S.get(),
        p = s.planner,
        near = 40 / Math.max(0.3, v.s);
      if (!p || s.draw) return;
      if (s.pick !== null) {
        S.ownSpot(x, y);
        return;
      }
      if (!inBox(x, y)) return;
      if (s.base) {
        S.setBase(x, y);
        return;
      }
      if (s.block !== null) {
        const i = p.roadAt(x, y, Math.max(40, near));
        if (i < 0) S.say("No street there. Zoom in and tap the street itself.");
        else S.roadShut(i);
        return;
      }
      /* on the Fly tab, with a drone in the air: the tap says where it is */
      const over = s.tab === "fly" && !s.practice ? S.onRoute(x, y) : undefined;
      if (over !== undefined) {
        S.set({ sel: over, street: null, note: "" });
        return;
      }
      const street = S.job().over === "ground" ? -1 : p.streetAt(x, y, Math.max(90, near)),
        q =
          street < 0
            ? p.index.get(Math.floor(y / p.setup.size) * p.across + Math.floor(x / p.setup.size))
            : p.of[street];
      if (q === undefined || q < 0) return;
      S.set({ sel: p.cell[q], street: street >= 0 && p.streetAt(x, y, near) === street ? street : null, tab: "mark" });
    };
    v.onBox = (b) => {
      const q: typeof b = [Math.max(0, b[0]), Math.max(0, b[1]), Math.min(12000, b[2]), Math.min(14000, b[3])];
      if (q[2] - q[0] > 150 && q[3] - q[1] > 150) S.change({ box: q });
      else S.say("Draw inside the line. Lupad has streets and heights only there.");
    };
  }, []);
  useEffect(draw);
  useEffect(() => {
    if (st.log.op.setup.box && st.draw) S.set({ draw: false });
  }, [st.log.op.setup.box]);
  useEffect(() => {
    if (!live) return;
    const t = setInterval(
      () => {
        S.tick();
        draw();
      },
      st.practice ? 120 : 1000,
    );
    return () => clearInterval(t);
  }, [live, st.practice?.speed]);
  useEffect(() => {
    const p = st.planner,
      v = m.current;
    if (!p || !v || st.tab !== "mark" || st.sel === null) return;
    const z = p.setup.size,
      x = (st.sel % p.across) * z,
      y = Math.floor(st.sel / p.across) * z;
    v.fit([x - z, y - z, x + 2 * z, y + 2 * z], 8);
  }, [st.sel, st.tab]);
  const routes = (): number[][] => S.active().flatMap((g) => S.flightOf(g)?.points.map((q) => [q.x, q.y]) ?? []),
    seen = (): number[][] => {
      const p = st.planner,
        z = p?.setup.size ?? 100;
      return p
        ? [...st.log.squares.keys()].map((k) => [((k % p.across) + 0.5) * z, (Math.floor(k / p.across) + 0.5) * z])
        : [];
    };
  const hull = (q: number[][], pad: number): [number, number, number, number] => {
    const b: [number, number, number, number] = [Infinity, Infinity, -Infinity, -Infinity];
    for (const [x, y] of q) {
      b[0] = Math.min(b[0], x - pad);
      b[1] = Math.min(b[1], y - pad);
      b[2] = Math.max(b[2], x + pad);
      b[3] = Math.max(b[3], y + pad);
    }
    return b;
  };
  const whole = (glide = false): void => {
    const b = st.log.op.setup.box,
      act = routes();
    const p = st.planner,
      town = p && !b && st.log.op.setup.only.length ? Array.from({ length: p.count }, (_, q) => [p.x(q), p.y(q)]) : [];
    if (act.length) m.current?.fit(hull(act, 100), 24, glide);
    else if (town.length) m.current?.fit(hull(town, 200), 16, glide);
    else m.current?.fit(b ?? WHOLE, b ? 24 : 4, glide);
  };
  /* a new flight outside the window: bring it in, unless somebody is looking around */
  const flying = S.active()
    .map((g) => `${g.unit}:${g.n}:${g.cells.length}`)
    .join();
  useEffect(() => {
    const v = m.current,
      act = routes();
    if (!v || !act.length || st.tab === "mark" || Date.now() - v.touched < 20000 || v.sees(hull(act, 60))) return;
    v.fit(hull(st.practice ? [...act, ...seen()] : act, 100), 24, true);
  }, [flying]);
  /* leaving the close-up: show what the new tab is about */
  useEffect(() => {
    const p = st.planner;
    if (!p || st.tab === "mark") return;
    if (st.tab === "report" && st.log.squares.size) {
      m.current?.fit(hull(seen(), 250));
    } else whole();
  }, [st.tab, st.planner]);
  /* another town: show it, once its squares are there */
  const only = st.log.op.setup.only,
    town = only.length && st.planner ? `${only.join()}:${st.planner.count}` : "",
    shown = useRef(town);
  useEffect(() => {
    if (shown.current === town) return;
    shown.current = town;
    if (st.tab === "plan") whole(true);
  }, [town]);
  /* the first word of where this phone is: show that place */
  const me = S.hereAt(),
    found = useRef(false);
  useEffect(() => {
    if (!me) found.current = false;
    else if (!found.current) {
      found.current = true;
      if (onMap(me.x, me.y)) m.current?.fit([me.x - 350, me.y - 350, me.x + 350, me.y + 350], 16, true);
      else S.say("This phone is outside the map of this area.");
    }
  }, [!me]);
  const wide = typeof matchMedia !== "undefined" && matchMedia("(min-width:900px)").matches,
    has = useMemo(() => new Set([...st.log.squares.values(), ...st.log.streets.values()].map((x) => x.v)), [st.v]);
  useEffect(() => {
    const a = document.querySelector(".app");
    a?.classList.toggle("big", big);
    a?.classList.toggle("mark", st.tab === "mark");
    m.current?.redraw();
  }, [big, st.tab]);
  return (
    <div className="map">
      {st.busy ? (
        <div className="banner">{st.busy}</div>
      ) : st.practice ? (
        <Practice />
      ) : st.draw ? (
        <div className="banner">Drag a box over the area to search.</div>
      ) : st.pick !== null ? (
        <div className="banner">
          Tap the place where drone {st.pick + 1} takes off. Zoom in first.
          <br />
          <button onClick={() => S.set({ pick: null })}>Never mind</button>
        </div>
      ) : here && st.sel !== null ? (
        <div className="banner">
          Is drone {here.unit + 1} over this square now?
          <br />
          <button onClick={() => S.hereNow(here, st.sel!)}>Yes, put the phone right</button>{" "}
          <button onClick={() => S.set({ sel: null })}>No</button>
        </div>
      ) : st.base ? (
        <div className="banner">
          Tap the street where all cars start. Zoom in first.
          <br />
          <button onClick={() => S.set({ base: false })}>Never mind</button>
        </div>
      ) : st.block !== null ? (
        <div className="banner">
          Tap the street that is under water. Zoom in first.
          <br />
          <button onClick={() => S.set({ block: null })}>Never mind</button>
        </div>
      ) : null}
      <div className="view">
        <canvas ref={c} aria-label="Map of streets and flights" role="img" />
        <div className="tools">
          <button aria-label="Zoom in" onClick={() => m.current?.zoom(1.6)}>
            +
          </button>
          <button aria-label="Zoom out" onClick={() => m.current?.zoom(1 / 1.6)}>
            −
          </button>
          <button
            aria-label="Show all flights"
            onClick={() => {
              whole(true);
            }}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M2 7V2h5M13 2h5v5M18 13v5h-5M7 18H2v-5" />
            </svg>
          </button>
          <button
            aria-label={st.here || st.seek ? "Hide where I am" : "Where am I"}
            aria-pressed={!!st.here || st.seek}
            onClick={() => S.locate(!st.here && !st.seek)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.2">
              <circle cx="10" cy="10" r="5.6" />
              <path d="M10 1v4M10 15v4M1 10h4M15 10h4" />
            </svg>
          </button>
          <button className="grow" aria-label={big ? "Smaller map" : "Bigger map"} onClick={() => setBig(!big)}>
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d={big ? "M4 13l6-6 6 6" : "M4 7l6 6 6-6"} />
            </svg>
          </button>
        </div>
        <div className="key">
          <details open={wide || undefined}>
            <summary>Colours</summary>
            {job.levels
              .filter((x) => x.v !== UNSURE && has.has(x.v))
              .map((x) => (
                <div key={x.v}>
                  <i {...tone(x)} />
                  {x.name}
                </div>
              ))}
            {st.planner && S.queue().length > 0 && (
              <div>
                <i style={{ background: "#e8a200" }} />
                Flown, not judged
              </div>
            )}
            {job.id === "flood" && (
              <div>
                <i style={{ background: "var(--likely)" }} />
                Likely to flood, not seen
              </div>
            )}
            {st.around && (
              <div>
                <i className="edge" />
                Faded: not planned here
              </div>
            )}
          </details>
        </div>
      </div>
    </div>
  );
}
function Practice(): ReactElement {
  const { practice: p } = use();
  useTick(500);
  const t = S.tnow();
  return (
    <div className="banner run">
      <span>
        Practice{" "}
        <b>
          {Math.floor(t / 3600)} h {String(Math.floor((t % 3600) / 60)).padStart(2, "0")} min
        </b>
      </span>
      {[30, 120, 480].map((x) => (
        <button
          key={x}
          aria-pressed={p!.speed === x}
          style={{ opacity: p!.speed === x ? 1 : 0.65 }}
          onClick={() => S.practice(x)}
        >
          {x}×
        </button>
      ))}
      <button onClick={() => S.stopPractice()}>Stop</button>
    </div>
  );
}
/** The work is gone when this page closes. Not there while everything is in a file. */
function Loose(): ReactElement | null {
  const { loose, practice } = use();
  if (!loose || practice) return null;
  return (
    <p className="loose" role="alert">
      {loose === "tab"
        ? "Another tab of this phone has another operation open. This one is lost when its page closes."
        : "This browser forgets your work when the page closes."}{" "}
      {S.begun() ? (
        <button onClick={() => void storeLog()}>Save it as a file</button>
      ) : (
        "Save a file after every flight. The Share tab opens it again."
      )}
    </p>
  );
}
export function App(): ReactElement {
  const st = use(),
    n = st.planner ? S.queue().length : 0,
    tabs: [S.Tab, string, number?][] = [
      ["plan", "Plan"],
      ["fly", "Fly"],
      ["mark", "Mark", n],
      ["share", "Share"],
      ["report", "Report"],
    ],
    panel = useRef<HTMLElement>(null);
  useEffect(() => {
    panel.current?.scrollTo(0, 0);
  }, [st.tab]);
  return (
    <div className="app">
      <header>
        <div className="top">
          <b>Lupad</b>
          <span>
            {st.practice
              ? "Practice run. The water is made up."
              : `${S.job().name}, ${st.planner?.area.name ?? ""}${S.begun() ? `. Operation ${st.log.op.id.toUpperCase()}` : ""}`}
          </span>
        </div>
        <Loose />
        {inApp() && (
          <p className="loose" role="alert">
            This is the browser inside another app. It saves no flight files, and the work can be gone when it closes.{" "}
            {/Android/.test(navigator.userAgent) ? (
              <a
                href={`intent://${location.host}${location.pathname}#Intent;scheme=https;package=com.android.chrome;end`}
              >
                Open Lupad in Chrome
              </a>
            ) : (
              "Open the page in Safari."
            )}
          </p>
        )}
        {st.clock && (
          <p className="loose" role="alert">
            {st.clock} <button onClick={() => S.set({ clock: "" })}>Both are right now</button>
          </p>
        )}
      </header>
      <Safe what="The map">
        <MapBox />
      </Safe>
      <main className="panel" ref={panel}>
        <Safe key={st.tab} what="This tab">
          {st.tab === "plan" ? (
            <PlanTab />
          ) : st.tab === "fly" ? (
            <FlyTab />
          ) : st.tab === "mark" ? (
            <MarkTab />
          ) : st.tab === "share" ? (
            <ShareTab />
          ) : (
            <ReportTab />
          )}
        </Safe>
      </main>
      <nav className="tabs" role="tablist">
        {tabs.map(([id, t, c]) => (
          <button
            key={id}
            role="tab"
            aria-selected={st.tab === id}
            onClick={() => S.set({ tab: id, sel: id === "mark" ? st.sel : null })}
          >
            {t}
            {c ? <sup>{c > 999 ? "999+" : c}</sup> : null}
          </button>
        ))}
      </nav>
      {st.note && (
        <div className="note" role="status">
          {st.note}
        </div>
      )}
    </div>
  );
}
