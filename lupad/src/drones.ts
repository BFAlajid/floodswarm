/** The drones offices here own, with the maker's published numbers. Lupad plans with far less than the published flight time. */

/** How a plan gets into the drone. */
export type App = "pilot2" | "fly" | "litchi" | "ardupilot" | "sheet";

export interface Model {
  id: string;
  name: string;
  app: App;
  /** maker's longest flight time in minutes: no wind, its own best speed, to an empty battery */
  mins: number;
  /** the same at the speed Lupad flies, read off the maker's numbers for hovering, for the longest flight and for the longest way. A Mini 4 Pro holds 34 minutes at 6 m/s and 29 at 10 */
  cruise: number;
  /** speed while taking photos, climb and descent, in m/s */
  speed: number;
  up: number;
  down: number;
  /** fastest through the air that Lupad counts on, about three quarters of the maker's top speed */
  air: number;
  /** most wind the maker allows, m/s */
  wind: number;
  /** may fly in rain */
  wet: boolean;
  /** wide camera and heat camera: degrees corner to corner */
  fov: number;
  heat?: number;
  /** usual number of batteries in the bag, and minutes that the usual charger needs for one that came back with a fifth left. It fills one after the other */
  packs: number;
  charge: number;
  /** seconds lost at a photo point, because the drone stops there */
  halt: number;
  /** most points in one flight, 0 for no practical limit. DJI Fly itself takes 200, but its RC 2 controller is reported to stall above 120 and to crash at 195 */
  cap: number;
  /** DJI's codes for the aircraft and its camera, and the lenses to save */
  dji?: { drone: [number, number]; cam: [number, number]; lens?: string; sure: boolean };
  note?: string;
}

const M = (
  id: string,
  name: string,
  app: App,
  mins: number,
  cruise: number,
  speed: number,
  up: number,
  down: number,
  wind: number,
  fov: number,
  heat: number | undefined,
  packs: number,
  charge: number,
  cap: number,
  dji?: Model["dji"],
  note?: string,
): Model => ({
  id,
  name,
  app,
  mins,
  cruise,
  speed,
  up,
  down,
  air: speed >= 12 ? 16 : app === "fly" ? 12 : 11,
  wind,
  wet: /^m(30t?|300|350)$/.test(id),
  fov,
  heat,
  packs,
  charge,
  halt: Math.round((speed / 2.5 + 1) * 10) / 10,
  cap,
  dji,
  note,
});

export const MODELS: Model[] = [
  M(
    "m30t",
    "DJI Matrice 30T",
    "pilot2",
    41,
    38,
    12,
    5,
    4,
    12,
    84,
    61,
    3,
    42,
    0,
    { drone: [67, 1], cam: [53, 0], lens: "wide,ir", sure: true },
    "One battery here means the pair that flies together.",
  ),
  M(
    "m30",
    "DJI Matrice 30",
    "pilot2",
    41,
    38,
    12,
    5,
    4,
    12,
    84,
    undefined,
    3,
    42,
    0,
    { drone: [67, 0], cam: [52, 0], lens: "wide", sure: true },
    "One battery here means the pair that flies together.",
  ),
  M("m4t", "DJI Matrice 4T", "pilot2", 49, 46, 12, 5, 4, 12, 82, 45, 3, 60, 0, {
    drone: [99, 1],
    cam: [89, 0],
    lens: "wide,ir",
    sure: false,
  }),
  M("m4e", "DJI Matrice 4E", "pilot2", 49, 46, 12, 5, 4, 12, 84, undefined, 3, 60, 0, {
    drone: [99, 0],
    cam: [88, 0],
    sure: false,
  }),
  M("m3t", "DJI Mavic 3 Thermal", "pilot2", 45, 42, 12, 5, 4, 12, 84, 61, 3, 70, 0, {
    drone: [77, 1],
    cam: [67, 0],
    lens: "wide,ir",
    sure: true,
  }),
  M("m3e", "DJI Mavic 3 Enterprise", "pilot2", 45, 42, 12, 5, 4, 12, 84, undefined, 3, 70, 0, {
    drone: [77, 0],
    cam: [66, 0],
    sure: true,
  }),
  M(
    "m350",
    "DJI Matrice 350 with H30T",
    "pilot2",
    43,
    41,
    12,
    5,
    4,
    12,
    82,
    45,
    3,
    60,
    0,
    { drone: [89, 0], cam: [83, 0], lens: "wide,ir", sure: true },
    "55 minutes bare. Lupad counts on 43 with the camera on. One battery here means the pair.",
  ),
  M(
    "m300",
    "DJI Matrice 300 with H20T",
    "pilot2",
    43,
    41,
    12,
    5,
    4,
    12,
    83,
    41,
    3,
    60,
    0,
    { drone: [60, 0], cam: [43, 0], lens: "wide,ir", sure: true },
    "55 minutes bare. Lupad counts on 43 with the camera on. One battery here means the pair.",
  ),
  M("mini4", "DJI Mini 4 Pro", "fly", 34, 29, 10, 4, 3, 10, 82, undefined, 3, 58, 110, {
    drone: [68, 0],
    cam: [0, 0],
    sure: false,
  }),
  M("mini5", "DJI Mini 5 Pro", "fly", 36, 31, 10, 4, 3, 12, 84, undefined, 3, 60, 110, {
    drone: [68, 0],
    cam: [0, 0],
    sure: false,
  }),
  M("air3", "DJI Air 3 or Air 3S", "fly", 45, 43, 11, 5, 4, 12, 82, undefined, 3, 80, 110, {
    drone: [68, 0],
    cam: [0, 0],
    sure: false,
  }),
  M("mavic3", "DJI Mavic 3, 3 Classic or 3 Pro", "fly", 43, 41, 11, 5, 4, 12, 84, undefined, 3, 90, 110, {
    drone: [68, 0],
    cam: [0, 0],
    sure: false,
  }),
  M("mavic4", "DJI Mavic 4 Pro", "fly", 51, 48, 11, 5, 4, 12, 72, undefined, 3, 60, 110, {
    drone: [68, 0],
    cam: [0, 0],
    sure: false,
  }),
  M(
    "litchi",
    "Older DJI with the Litchi app",
    "litchi",
    30,
    26,
    9,
    4,
    3,
    8,
    78,
    undefined,
    3,
    80,
    95,
    undefined,
    "Mavic 2, Air 2S, Mini 2, Phantom 4 and others. Litchi is a paid app.",
  ),
  M("ardu", "Own build on ArduPilot or PX4", "ardupilot", 25, 23, 9, 3, 2, 8, 78, undefined, 2, 60, 0),
  M(
    "hand",
    "Any other drone, flown by hand",
    "sheet",
    25,
    23,
    7,
    3,
    2,
    8,
    78,
    undefined,
    2,
    70,
    40,
    undefined,
    "You get a map and a list of turns to follow.",
  ),
];
/** film: the camera films the whole flight and the drone never stops. photo: one photo over every square, and the drone stops for each. */
export type Camera = "film" | "photo";
/** Does this drone stop on the way? Only for photos: the tools that fly such files on real drones stop at each one, and no flight log found so far shows a DJI drone taking a photo
 *  while it flies past. ArduPilot does take them in passing, as it did in the simulator. */
export const halts = (m: Model, camera?: Camera): boolean => camera === "photo" && m.app !== "ardupilot";
export const model = (id: string): Model => MODELS.find((m) => m.id === id) ?? MODELS[0];

/** Share of the battery (at the speed Lupad flies) that one flight may use. The rest is for old batteries, wind and the way home. */
export const PLAN = 0.6;
/** What a used battery gives in the field, as a share of the published time. Used in forecasts. */
export const FIELD = 0.92;
/** Wind at 100 m against wind near the ground, where people and weather bulletins measure it: the usual power law, exponent 1/7. */
export const SHEAR = 1.4;
export const aloft = (ground: number): number => Math.round(ground * SHEAR * 10) / 10;
/** The most wind near the ground in which Lupad plans with this drone. Gusts are half as strong again as the wind and must stay under the maker's limit, and against the wind up there the drone still has to make 4 m/s to come home. */
export const calm = (m: Model): number => Math.floor(Math.min((m.air - 4) / SHEAR, m.wind / 1.5) * 10) / 10;

/** Ground covered by one 4:3 photo looking straight down from h metres: long side, short side. */
export function footprint(fov: number, h: number): [number, number] {
  const d = 2 * h * Math.tan(((fov / 2) * Math.PI) / 180);
  return [d * 0.8, d * 0.6];
}
