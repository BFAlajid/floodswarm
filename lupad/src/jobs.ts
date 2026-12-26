/** What a crew is looking for. The planner, the marking buttons and the report all read this list, so a new job is one new entry.
 *  The colours of one job stay apart for people who cannot tell red from green, or blue from violet, by day and by night. */
export interface Level {
  v: number;
  name: string;
  hint: string;
  color: string;
  /** the same on a dark map */ dark: string;
  bad: number;
}
export interface Job {
  id: string;
  name: string;
  what: string;
  /** streets: only squares with streets are flown. ground: every square of the drawn area. */
  over: "streets" | "ground";
  levels: Level[];
  /** how much one 50 m street piece matters: rows are flood likelihood 0 to 3, columns road class (highway, main, connecting, local, driveway) */
  weights: number[][];
  report: { type: string; column: string };
}
export const UNSURE = 7;
const unsure: Level = {
  v: UNSURE,
  name: "Can't tell",
  hint: "Fly it again",
  color: "#8b8f98",
  dark: "#a3a8b3",
  bad: 0,
};
export const JOBS: Job[] = [
  {
    id: "flood",
    name: "Flood check",
    what: "How deep is the water on each street?",
    over: "streets",
    levels: [
      { v: 0, name: "Dry", hint: "Road visible", color: "#2f9e62", dark: "#45c483", bad: 0 },
      { v: 1, name: "Under 0.5\u00a0m", hint: "To the knee", color: "#6cc0ea", dark: "#d6f1ff", bad: 1 },
      { v: 2, name: "0.5 to 1.5\u00a0m", hint: "Car doors under", color: "#2368b8", dark: "#2f78e0", bad: 2 },
      { v: 3, name: "Over 1.5\u00a0m", hint: "Car roofs under", color: "#4c1690", dark: "#b9a2ff", bad: 3 },
      unsure,
    ],
    weights: [
      [0.1, 0.1, 0.1, 0.1, 0.015],
      [0.6, 0.6, 0.6, 0.6, 0.09],
      [1, 1, 1, 1, 0.15],
      [1, 1, 1, 1, 0.15],
    ],
    report: { type: "Flooded Areas", column: "Flood depth" },
  },
  {
    id: "road",
    name: "Road check",
    what: "Can a truck get through?",
    over: "streets",
    levels: [
      { v: 0, name: "Open", hint: "Trucks pass", color: "#0d8f98", dark: "#3cc9d6", bad: 0 },
      { v: 1, name: "One lane", hint: "Pass with care", color: "#dba51c", dark: "#fdc23a", bad: 1 },
      { v: 2, name: "Closed", hint: "Nothing passes", color: "#a5161b", dark: "#f0475a", bad: 3 },
      unsure,
    ],
    weights: [
      [2, 1.6, 1, 0.15, 0.02],
      [2.4, 2, 1.3, 0.25, 0.04],
      [2.6, 2.2, 1.5, 0.3, 0.05],
      [2.6, 2.2, 1.5, 0.3, 0.05],
    ],
    report: { type: "Roads and Bridges", column: "Road status" },
  },
  {
    id: "damage",
    name: "Damage check",
    what: "How badly are the houses hit?",
    over: "streets",
    levels: [
      { v: 0, name: "No damage", hint: "Roofs in place", color: "#0d8f98", dark: "#3cc9d6", bad: 0 },
      { v: 1, name: "Partly", hint: "Roofs or walls gone", color: "#dba51c", dark: "#fdc23a", bad: 1 },
      { v: 2, name: "Totally", hint: "Collapsed", color: "#a5161b", dark: "#f0475a", bad: 3 },
      unsure,
    ],
    weights: [
      [0.3, 0.4, 0.6, 1, 0.3],
      [0.3, 0.5, 0.8, 1.3, 0.4],
      [0.3, 0.5, 0.9, 1.6, 0.5],
      [0.3, 0.5, 0.9, 1.6, 0.5],
    ],
    report: { type: "Damaged Houses", column: "Damage" },
  },
  {
    id: "search",
    name: "Search an area",
    what: "People, boats, livestock, oil, fire, crops. Draw the area first.",
    over: "ground",
    levels: [
      { v: 0, name: "Nothing", hint: "Checked and clear", color: "#0d8f98", dark: "#3cc9d6", bad: 0 },
      { v: 1, name: "Look closer", hint: "Send someone", color: "#dba51c", dark: "#fdc23a", bad: 1 },
      { v: 2, name: "Found", hint: "This is it", color: "#a5161b", dark: "#f0475a", bad: 3 },
      unsure,
    ],
    weights: [
      [1, 1, 1, 1, 1],
      [1, 1, 1, 1, 1],
      [1, 1, 1, 1, 1],
      [1, 1, 1, 1, 1],
    ],
    report: { type: "Search", column: "Finding" },
  },
];
export const jobOf = (id: string): Job => JOBS.find((j) => j.id === id) ?? JOBS[0];
