/** Latitude and longitude to metres and back: UTM on the WGS84 globe, good to about a millimetre inside a zone. */
const A = 6378137,
  F = 1 / 298.257223563,
  K0 = 0.9996,
  N = F / (2 - F),
  E = Math.sqrt(F * (2 - F));
const R0 = (A / (1 + N)) * (1 + N ** 2 / 4 + N ** 4 / 64);
const a1 = N / 2 - (2 / 3) * N ** 2 + (5 / 16) * N ** 3,
  a2 = (13 / 48) * N ** 2 - (3 / 5) * N ** 3,
  a3 = (61 / 240) * N ** 3;
const b1 = N / 2 - (2 / 3) * N ** 2 + (37 / 96) * N ** 3,
  b2 = N ** 2 / 48 + N ** 3 / 15,
  b3 = (17 / 480) * N ** 3;
const d1 = 2 * N - (2 / 3) * N ** 2 - 2 * N ** 3,
  d2 = (7 / 3) * N ** 2 - (8 / 5) * N ** 3,
  d3 = (56 / 15) * N ** 3;
const RAD = Math.PI / 180;

export type XY = [number, number];
export type LonLat = [number, number];

export function toMetres(lon: number, lat: number, zone: number): XY {
  const p = lat * RAD,
    l = (lon - (zone * 6 - 183)) * RAD,
    s = Math.sin(p);
  const t = Math.sinh(Math.atanh(s) - E * Math.atanh(E * s)),
    x = Math.atan2(t, Math.cos(l)),
    y = Math.atanh(Math.sin(l) / Math.sqrt(1 + t * t));
  let e = y,
    n = x;
  for (const [k, a] of [
    [2, a1],
    [4, a2],
    [6, a3],
  ]) {
    e += a * Math.cos(k * x) * Math.sinh(k * y);
    n += a * Math.sin(k * x) * Math.cosh(k * y);
  }
  return [500000 + K0 * R0 * e, K0 * R0 * n];
}

export function toLonLat(east: number, north: number, zone: number): LonLat {
  const x = north / (K0 * R0),
    y = (east - 500000) / (K0 * R0);
  let u = x,
    v = y;
  for (const [k, b] of [
    [2, b1],
    [4, b2],
    [6, b3],
  ]) {
    u -= b * Math.sin(k * x) * Math.cosh(k * y);
    v -= b * Math.cos(k * x) * Math.sinh(k * y);
  }
  const c = Math.asin(Math.sin(u) / Math.cosh(v));
  const lat = c + d1 * Math.sin(2 * c) + d2 * Math.sin(4 * c) + d3 * Math.sin(6 * c);
  return [zone * 6 - 183 + Math.atan2(Math.sinh(v), Math.cos(u)) / RAD, lat / RAD];
}
