/** Writes one flight in the formats that drone apps read. Checked against DJI's own samples, against two open tools whose files already fly, and flown in a simulator; see docs/TESTS.md. */
import { strToU8, unzipSync, strFromU8, zipSync } from "fflate";
import { type Flight, type Point, bearing, clock } from "./flight.ts";

const esc = (s: string): string => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const f1 = (v: number): string => (Math.round(v * 10) / 10).toString();
const deg = (v: number): string => v.toFixed(8);
const dist = (a: Point, b: Point): number => Math.hypot(a.x - b.x, a.y - b.y);

/* ---------- DJI: Pilot 2 and DJI Fly read the same kind of file ----------
 * Format version 1.0.2 is the one in DJI's written examples and in the files that other open tools have flown on a Mini 4 Pro, a Mavic 3 Enterprise and a Matrice 4T.
 * DJI Fly knows less than Pilot 2. For it Lupad writes only what HOT's DroneTM and YMapper write, field for field: a short template, camera tilt from the aircraft, bare photos. */
const HEAD = `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:wpml="http://www.dji.com/wpmz/1.0.2">\n  <Document>\n`;
const isFly = (f: Flight): boolean => f.model.app === "fly";
const tags = (o: Record<string, string | number>, pad: string): string =>
  Object.entries(o)
    .map(([k, v]) => `${pad}<wpml:${k}>${v}</wpml:${k}>\n`)
    .join("");

export interface Dummy {
  name: string;
  info: string;
}
/** Read the aircraft codes out of a practice mission saved by DJI Fly, so that the new file fits that very drone. */
export function readDummy(name: string, kmz: Uint8Array): Dummy {
  const z = unzipSync(kmz),
    f = z["wpmz/waylines.wpml"] ?? z["wpmz/template.kml"];
  if (!f) throw new Error("That is not a DJI waypoint file. It should end in .kmz and come from the waypoint folder.");
  const x = strFromU8(f),
    info = [...x.matchAll(/<wpml:(droneInfo|payloadInfo)>[\s\S]*?<\/wpml:\1>/g)]
      .filter((m, i, a) => a.findIndex((n) => n[1] === m[1]) === i)
      .map((m) => "      " + m[0].trim())
      .join("\n");
  if (!info.includes("droneEnumValue"))
    throw new Error("The aircraft codes are missing in that file. Save the practice mission in DJI Fly again.");
  return { name, info: info + "\n" };
}

function config(f: Flight, dummy?: Dummy): string {
  const d = f.model.dji!,
    info =
      dummy?.info ??
      `      <wpml:droneInfo>\n${tags({ droneEnumValue: d.drone[0], droneSubEnumValue: d.drone[1] }, "        ")}      </wpml:droneInfo>\n` +
        (d.cam[0]
          ? `      <wpml:payloadInfo>\n${tags({ payloadEnumValue: d.cam[0], payloadSubEnumValue: d.cam[1], payloadPositionIndex: 0 }, "        ")}      </wpml:payloadInfo>\n`
          : "");
  return (
    `    <wpml:missionConfig>\n` +
    tags(
      {
        flyToWaylineMode: "safely",
        finishAction: "goHome",
        exitOnRCLost: "executeLostAction",
        executeRCLostAction: "goBack",
        ...(isFly(f) ? {} : { takeOffSecurityHeight: f1(Math.max(20, f.points[0].up)) }),
        globalTransitionalSpeed: f1(Math.min(15, f.speed)),
        globalRTHHeight: Math.ceil(Math.max(20, f.home)),
      },
      "      ",
    ) +
    info +
    `    </wpml:missionConfig>\n`
  );
}
/** Straight legs with a stop at every photo, or straight legs flown through without stopping. DJI refuses a file when the two turns of a leg are longer than the leg. A climb on the spot has no turn: the drone stops there. */
function turnAt(f: Flight, i: number): { mode: string; damp: number } {
  const p = f.points,
    l = i > 0 && i < p.length - 1 ? Math.min(dist(p[i - 1], p[i]), dist(p[i], p[i + 1])) : 0;
  if (f.halts || l < 1) return { mode: "toPointAndStopWithDiscontinuityCurvature", damp: 0 };
  return { mode: "toPointAndPassWithContinuityCurvature", damp: Math.floor(Math.min(10, l * 0.45) * 10) / 10 };
}
const heading = {
  waypointHeadingMode: "followWayline",
  waypointHeadingAngle: 0,
  waypointPoiPoint: "0.000000,0.000000,0.000000",
  waypointHeadingAngleEnable: 0,
  waypointHeadingPathMode: "followBadArc",
};

function actions(f: Flight, i: number, group: { n: number }): string {
  const p = f.points[i],
    fly = isFly(f),
    g = (body: string, end = i): string =>
      `        <wpml:actionGroup>\n${tags({ actionGroupId: group.n++, actionGroupStartIndex: i, actionGroupEndIndex: end, actionGroupMode: fly ? "parallel" : "sequence" }, "          ")}          <wpml:actionTrigger>\n            <wpml:actionTriggerType>reachPoint</wpml:actionTriggerType>\n          </wpml:actionTrigger>\n${body}        </wpml:actionGroup>\n`;
  const act = (id: number, func: string, param: Record<string, string | number>): string =>
    `          <wpml:action>\n${tags({ actionId: id, actionActuatorFunc: func }, "            ")}            <wpml:actionActuatorFuncParam>\n${tags(param, "              ")}            </wpml:actionActuatorFuncParam>\n          </wpml:action>\n`;
  let s = "";
  const down = {
    gimbalPitchRotateAngle: -90,
    gimbalRollRotateEnable: 0,
    gimbalRollRotateAngle: 0,
    gimbalYawRotateEnable: 0,
    gimbalYawRotateAngle: 0,
    gimbalRotateTimeEnable: 0,
    gimbalRotateTime: 0,
    payloadPositionIndex: 0,
  };
  const lens: Record<string, string> = f.model.dji?.lens
    ? { payloadLensIndex: f.heat ? f.model.dji.lens : "wide" }
    : {};
  /* DJI Fly crews press record themselves before they start: nothing shows yet that its files may do it */
  const roll =
    f.film && !fly
      ? act(1, "startRecord", { payloadPositionIndex: 0, fileSuffix: "lupad", ...lens, useGlobalPayloadLensIndex: 0 })
      : "";
  if (i === 0)
    s +=
      g(
        act(0, "gimbalRotate", {
          gimbalHeadingYawBase: fly ? "aircraft" : "north",
          gimbalRotateMode: "absoluteAngle",
          gimbalPitchRotateEnable: 1,
          ...down,
        }) + roll,
      ) + (fly ? g(act(0, "gimbalEvenlyRotate", down), 1) : "");
  if (f.film && !fly && i === f.points.length - 1) s += g(act(0, "stopRecord", { payloadPositionIndex: 0 }));
  if (p.photo && fly) s += g(act(0, "takePhoto", { payloadPositionIndex: 0 }));
  else if (p.photo)
    s += g(
      act(0, "takePhoto", {
        fileSuffix: `L${String(p.photo).padStart(3, "0")}`,
        payloadPositionIndex: 0,
        ...lens,
        useGlobalPayloadLensIndex: 0,
      }),
    );
  return s;
}
export function wpml(f: Flight, dummy?: Dummy, now = Date.now()): { template: string; waylines: string } {
  const c = config(f, dummy),
    p = f.points,
    group = { n: 0 },
    group2 = { n: 0 };
  const point = (q: Point): string =>
    `        <Point>\n          <coordinates>${deg(q.lon)},${deg(q.lat)}</coordinates>\n        </Point>\n`;
  const waylines =
    HEAD +
    c +
    `    <Folder>\n` +
    tags(
      {
        templateId: 0,
        executeHeightMode: "relativeToStartPoint",
        waylineId: 0,
        distance: f1(f.metres),
        duration: f1(f.secs),
        autoFlightSpeed: f1(f.speed),
      },
      "      ",
    ) +
    p
      .map((q, i) => {
        const t = turnAt(f, i);
        return `      <Placemark>\n${point(q)}${tags({ index: i, executeHeight: f1(q.up), waypointSpeed: f1(f.speed) }, "        ")}        <wpml:waypointHeadingParam>\n${tags(heading, "          ")}        </wpml:waypointHeadingParam>\n        <wpml:waypointTurnParam>\n${tags({ waypointTurnMode: t.mode, waypointTurnDampingDist: t.damp }, "          ")}        </wpml:waypointTurnParam>\n${tags({ useStraightLine: 1 }, "        ")}${actions(f, i, group)}      </Placemark>\n`;
      })
      .join("") +
    `    </Folder>\n  </Document>\n</kml>\n`;
  if (isFly(f))
    return {
      template:
        HEAD + tags({ author: "fly", createTime: now, updateTime: now }, "    ") + c + `  </Document>\n</kml>\n`,
      waylines,
    };
  const template =
    HEAD +
    tags({ author: "Lupad", createTime: now, updateTime: now }, "    ") +
    c +
    `    <Folder>\n` +
    tags({ templateType: "waypoint", templateId: 0 }, "      ") +
    `      <wpml:waylineCoordinateSysParam>\n${tags({ coordinateMode: "WGS84", heightMode: "relativeToStartPoint", positioningType: "GPS" }, "        ")}      </wpml:waylineCoordinateSysParam>\n` +
    tags(
      { autoFlightSpeed: f1(f.speed), globalHeight: f1(p[0].up), caliFlightEnable: 0, gimbalPitchMode: "manual" },
      "      ",
    ) +
    `      <wpml:globalWaypointHeadingParam>\n${tags(heading, "        ")}      </wpml:globalWaypointHeadingParam>\n` +
    tags(
      {
        globalWaypointTurnMode: f.halts
          ? "toPointAndStopWithDiscontinuityCurvature"
          : "toPointAndPassWithContinuityCurvature",
        globalUseStraightLine: 1,
      },
      "      ",
    ) +
    (f.model.dji?.lens
      ? `      <wpml:payloadParam>\n${tags({ payloadPositionIndex: 0, imageFormat: f.heat ? f.model.dji.lens : "wide" }, "        ")}      </wpml:payloadParam>\n`
      : "") +
    p
      .map((q, i) => {
        const t = turnAt(f, i);
        return `      <Placemark>\n${point(q)}${tags({ index: i, ellipsoidHeight: f1(q.up), height: f1(q.up), useGlobalHeight: 0, useGlobalSpeed: 1, useGlobalHeadingParam: 1, useGlobalTurnParam: 0 }, "        ")}        <wpml:waypointTurnParam>\n${tags({ waypointTurnMode: t.mode, waypointTurnDampingDist: t.damp }, "          ")}        </wpml:waypointTurnParam>\n${tags({ useStraightLine: 1 }, "        ")}${actions(f, i, group2)}      </Placemark>\n`;
      })
      .join("") +
    `    </Folder>\n  </Document>\n</kml>\n`;
  return { template, waylines };
}
export function kmz(f: Flight, dummy?: Dummy): Uint8Array {
  const { template, waylines } = wpml(f, dummy);
  return zipSync({ "wpmz/template.kml": strToU8(template), "wpmz/waylines.wpml": strToU8(waylines) }, { level: 6 });
}

/* ---------- Litchi, for older DJI drones ----------
 * Photos: a curve size of 0 matters, because with curved turns Litchi skips the actions. One second to settle before each photo.
 * Film: curved turns are what we want, and the pilot presses record. The camera tilt travels with every point, so it needs no action. */
export function litchi(f: Flight): string {
  const act = Array.from({ length: 15 }, (_, i) => `actiontype${i + 1},actionparam${i + 1}`).join(",");
  const rows = f.points.map((q, i) => {
    const a = Array(30)
      .fill(-1)
      .map((v, k) => (k % 2 ? 0 : v));
    let k = 0;
    if (i === 0 && !f.film) {
      a[k++] = 5;
      a[k++] = -90;
    } // tilt the camera straight down
    if (q.photo) {
      a[k++] = 0;
      a[k++] = 1000;
      a[k++] = 1;
      a[k++] = 0;
    } // wait a second, take a photo
    const next = f.points[i + 1] ?? q;
    return [
      deg(q.lat),
      deg(q.lon),
      f1(q.up),
      bearing(q, next),
      f.film ? f1(turnAt(f, i).damp) : 0,
      0,
      2,
      -90,
      ...a,
      0,
      f1(f.speed),
      0,
      0,
      0,
      0,
      -1,
      -1,
    ].join(",");
  });
  return (
    [
      `latitude,longitude,altitude(m),heading(deg),curvesize(m),rotationdir,gimbalmode,gimbalpitchangle,${act},altitudemode,speed(m/s),poi_latitude,poi_longitude,poi_altitude(m),poi_altitudemode,photo_timeinterval,photo_distinterval`,
      ...rows,
    ].join("\n") + "\n"
  );
}

/* ---------- ArduPilot and PX4 ---------- */
type Cmd = { cmd: number; frame: number; p: (number | null)[] };
function commands(f: Flight, photo: number): Cmd[] {
  const c: Cmd[] = [
    { cmd: 22, frame: 3, p: [0, 0, 0, null, f.spot.lat, f.spot.lon, f.points[0].up] },
    { cmd: 178, frame: 2, p: [1, f.speed, -1, 0, 0, 0, 0] },
    { cmd: 205, frame: 2, p: [-90, 0, 0, 0, 0, 0, 2] },
    ...(f.film ? [{ cmd: 206, frame: 2, p: [25, 0, 1, 0, 0, 0, 0] }] : []),
  ]; // no video command that every camera knows: a photo every 25 m does the same. At 50 m the simulator showed 4% of the streets in no photo, all at the outside of turns
  for (const q of f.points) {
    c.push({ cmd: 16, frame: 3, p: [f.halts && q.photo ? 1 : 0, 0, 0, null, q.lat, q.lon, q.up] });
    if (q.photo)
      c.push(
        photo === 203
          ? { cmd: 203, frame: 2, p: [0, 0, 0, 0, 1, 0, 0] }
          : { cmd: 2000, frame: 2, p: [0, 0, 1, 0, null, null, null] },
      );
  }
  if (f.film) c.push({ cmd: 206, frame: 2, p: [0, 0, 0, 0, 0, 0, 0] });
  c.push({ cmd: 20, frame: 2, p: [0, 0, 0, 0, 0, 0, 0] });
  return c;
}
export function waypoints(f: Flight): string {
  const row = (i: number, cur: number, c: Cmd): string =>
    [
      i,
      cur,
      c.frame,
      c.cmd,
      ...c.p.map((v, k) => (k === 4 || k === 5 ? (v ?? 0).toFixed(8) : (v ?? 0).toFixed(6))),
      1,
    ].join("\t");
  return (
    "QGC WPL 110\n" +
    [
      row(0, 1, { cmd: 16, frame: 0, p: [0, 0, 0, 0, f.spot.lat, f.spot.lon, f.spot.ground] }),
      ...commands(f, 203).map((c, i) => row(i + 1, 0, c)),
    ].join("\n") +
    "\n"
  );
}
export function qgcPlan(f: Flight, px4 = false): string {
  const a = f.airport,
    fence = a && !a.clear ? [{ circle: { center: [a.lat, a.lon], radius: a.r }, inclusion: false, version: 1 }] : [];
  return JSON.stringify(
    {
      fileType: "Plan",
      version: 1,
      groundStation: "QGroundControl",
      geoFence: {
        version: 2,
        polygons: [],
        circles: [
          ...fence,
          {
            circle: { center: [f.spot.lat, f.spot.lon], radius: Math.round(f.range + 150) },
            inclusion: true,
            version: 1,
          },
        ],
      },
      rallyPoints: { version: 2, points: [] },
      mission: {
        version: 2,
        vehicleType: 2,
        firmwareType: px4 ? 12 : 3,
        cruiseSpeed: 15,
        hoverSpeed: f.speed,
        globalPlanAltitudeMode: 1,
        plannedHomePosition: [f.spot.lat, f.spot.lon, f.spot.ground],
        items: commands(f, px4 ? 2000 : 203).map((c, i) => ({
          type: "SimpleItem",
          doJumpId: i + 1,
          command: c.cmd,
          frame: c.frame,
          params: c.p,
          autoContinue: true,
          ...(c.cmd === 16 || c.cmd === 22 ? { AMSLAltAboveTerrain: null, Altitude: c.p[6], AltitudeMode: 1 } : {}),
        })),
      },
    },
    null,
    1,
  );
}

/* ---------- maps ----------
 * Heights above the sea here, because these formats know no height above the take-off spot. */
export function kml(f: Flight): string {
  const at = (q: Point): string => `${deg(q.lon)},${deg(q.lat)},${f1(q.up + f.spot.ground)}`;
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n<name>${esc(f.title)}</name>\n<Style id="r"><LineStyle><color>ff7e12d6</color><width>3</width></LineStyle></Style>\n` +
    `<Placemark><name>Take-off: ${esc(f.spot.name)}</name><Point><coordinates>${deg(f.spot.lon)},${deg(f.spot.lat)},0</coordinates></Point></Placemark>\n` +
    `<Placemark><name>${esc(f.title)}</name><description>${esc(`${f.film ? "Filmed all the way" : `${f.photos} photos`}, ${clock(f.secs)}. Heights above the sea. For a map, not for a controller.`)}</description><styleUrl>#r</styleUrl><LineString><altitudeMode>absolute</altitudeMode><coordinates>${f.points.map(at).join(" ")}</coordinates></LineString></Placemark>\n` +
    f.points
      .filter((q) => q.photo)
      .map(
        (q) =>
          `<Placemark><name>${q.photo}</name><Point><altitudeMode>absolute</altitudeMode><coordinates>${at(q)}</coordinates></Point></Placemark>`,
      )
      .join("\n") +
    `\n</Document>\n</kml>\n`
  );
}
export function gpx(f: Flight): string {
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Lupad" xmlns="http://www.topografix.com/GPX/1/1">\n<rte><name>${esc(f.title)}</name>\n` +
    f.points
      .map(
        (q, i) =>
          `<rtept lat="${deg(q.lat)}" lon="${deg(q.lon)}"><ele>${f1(q.up + f.spot.ground)}</ele><name>${q.photo ?? `T${i}`}</name></rtept>`,
      )
      .join("\n") +
    `\n</rte>\n</gpx>\n`
  );
}

/** Turns for a pilot with no waypoint app: straight photo runs become one line each. */
export interface Run {
  from: Point;
  to: Point;
  photos: number;
  first?: number;
  metres: number;
  dir: number;
  agl: number;
}
export function runs(f: Flight): Run[] {
  const out: Run[] = [],
    p = f.points;
  for (let i = 1; i < p.length; i++) {
    const a = p[i - 1],
      b = p[i],
      d = bearing(a, b),
      last = out[out.length - 1],
      l = dist(a, b);
    if (last && Math.abs(((d - last.dir + 540) % 360) - 180) < 12) {
      last.to = b;
      last.metres += l;
      last.photos += b.photo ? 1 : 0;
      last.first ??= b.photo;
      last.agl = Math.max(last.agl, b.agl);
    } else out.push({ from: a, to: b, photos: b.photo ? 1 : 0, first: b.photo, metres: l, dir: d, agl: b.agl });
  }
  return out;
}
