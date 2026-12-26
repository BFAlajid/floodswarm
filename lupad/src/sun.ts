/** Sunrise and sunset, good to a few minutes. Offices here may fly by day; night flights need CAAP's leave and a heat camera. */
const RAD = Math.PI / 180;
/** Rise and set of the day around a moment, in ms since 1970. lon and lat in degrees, east and north. */
export function sun(ms: number, lon: number, lat: number): { rise: number; set: number } {
  const day = Math.floor((ms / 3600000 + lon / 15) / 24),
    y0 = Date.UTC(new Date(day * 86400000).getUTCFullYear(), 0, 0) / 86400000,
    n = day - y0,
    b = (2 * Math.PI * (n - 81)) / 364;
  const late = 9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b),
    dec = 23.45 * RAD * Math.sin((2 * Math.PI * (284 + n)) / 365); // the sundial runs ahead of the clock or behind it, in minutes
  const half =
      Math.acos(
        (Math.sin(-0.833 * RAD) - Math.sin(lat * RAD) * Math.sin(dec)) / (Math.cos(lat * RAD) * Math.cos(dec)),
      ) /
      RAD /
      15,
    noon = 12 - late / 60 - lon / 15;
  return { rise: (day * 24 + noon - half) * 3600000, set: (day * 24 + noon + half) * 3600000 };
}
/** Seconds of daylight left, 0 at night. */
export function daylight(ms: number, lon: number, lat: number): number {
  const s = sun(ms, lon, lat);
  return ms < s.rise || ms > s.set ? 0 : (s.set - ms) / 1000;
}

/** Every phone shows Philippine time, whatever zone it is set to, so that all crews say the same time on the radio. */
export const PH = "Asia/Manila";
export const hhmm = (d: Date): string => d.toLocaleTimeString([], { timeZone: PH, hour: "2-digit", minute: "2-digit" });
/** Set to a zone where the clock reads differently. */
export const elsewhere = (): boolean => new Date().getTimezoneOffset() !== -480;
