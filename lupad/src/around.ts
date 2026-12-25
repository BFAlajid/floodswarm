/** The faded map beyond the edge of a planning area, so that streets and coast do not stop dead. Made by tools/make_around.py. */
import { gunzipSync } from "fflate";
export interface Pack {
  u: number;
  x: number;
  y: number;
  land: number[][];
  main: number[][];
  mid: number[][];
  small: number[][];
  rivers: number[][];
  /** small streets, 4 km at a time */ tiles: number[][][];
  towns: [string, number, number][];
}
interface Tile {
  d: Path2D;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}
/** Ready to draw, in metres from the corner of one area. */
export interface Around {
  land: Path2D;
  big: Path2D;
  road: Path2D;
  rivers: Path2D;
  tiles: Tile[];
  towns: [string, number, number][];
}
export const readAround = (b: Uint8Array): Pack => JSON.parse(new TextDecoder().decode(gunzipSync(b))) as Pack;
export function aroundOf(p: Pack, box: ArrayLike<number>): Around {
  const ox = p.x - box[0],
    oy = p.y - box[1],
    draw = (l: number[][], shut = false): Tile => {
      const t: Tile = { d: new Path2D(), x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity },
        see = (x: number, y: number): void => {
          t.x0 = Math.min(t.x0, x);
          t.x1 = Math.max(t.x1, x);
          t.y0 = Math.min(t.y0, y);
          t.y1 = Math.max(t.y1, y);
        };
      for (const q of l) {
        let x = ox + q[0] * p.u,
          y = oy + q[1] * p.u;
        t.d.moveTo(x, y);
        see(x, y);
        for (let i = 2; i < q.length; i += 2) {
          x += q[i] * p.u;
          y += q[i + 1] * p.u;
          t.d.lineTo(x, y);
          see(x, y);
        }
        if (shut) t.d.closePath();
      }
      return t;
    };
  return {
    land: draw(p.land, true).d,
    big: draw([...p.main, ...p.mid]).d,
    road: draw(p.small).d,
    rivers: draw(p.rivers).d,
    tiles: p.tiles.map((t) => draw(t)),
    towns: p.towns.map(([n, x, y]) => [n, x + ox, y + oy]),
  };
}
