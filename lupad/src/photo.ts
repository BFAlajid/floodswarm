/** Reads where a photo was taken: GPS from the camera data, and height and direction from DJI's own notes in the file. */
export interface Shot {
  name: string;
  url: string;
  lon?: number;
  lat?: number;
  /** metres above take-off */ up?: number;
  /** compass direction of the camera's top edge */ yaw?: number;
  pitch?: number;
  time?: string;
}

function tiff(d: DataView, at: number): { lat?: number; lon?: number; time?: string } {
  const le = d.getUint16(at) === 0x4949,
    u16 = (o: number): number => d.getUint16(at + o, le),
    u32 = (o: number): number => d.getUint32(at + o, le);
  const ifd = (o: number): Map<number, [type: number, n: number, at: number]> => {
    const m = new Map<number, [number, number, number]>();
    for (let i = 0, n = u16(o); i < n; i++) {
      const e = o + 2 + i * 12;
      m.set(u16(e), [u16(e + 2), u32(e + 4), e + 8]);
    }
    return m;
  };
  const text = (e: [number, number, number]): string => {
    const o = e[1] > 4 ? u32(e[2]) : e[2];
    let s = "";
    for (let i = 0; i < e[1] - 1; i++) s += String.fromCharCode(d.getUint8(at + o + i));
    return s;
  };
  const angle = (e?: [number, number, number]): number | undefined => {
    if (!e || e[1] < 3) return undefined;
    const o = u32(e[2]),
      r = (k: number): number => u32(o + k * 8) / (u32(o + k * 8 + 4) || 1);
    return r(0) + r(1) / 60 + r(2) / 3600;
  };
  const top = ifd(u32(4)),
    out: { lat?: number; lon?: number; time?: string } = {},
    gps = top.get(0x8825),
    exif = top.get(0x8769);
  if (exif) {
    const t = ifd(u32(exif[2])).get(0x9003);
    if (t) out.time = text(t);
  }
  if (gps) {
    const g = ifd(u32(gps[2])),
      la = angle(g.get(2)),
      lo = angle(g.get(4));
    if (la !== undefined && lo !== undefined && (la || lo)) {
      out.lat = g.get(1) && text(g.get(1)!).startsWith("S") ? -la : la;
      out.lon = g.get(3) && text(g.get(3)!).startsWith("W") ? -lo : lo;
    }
  }
  return out;
}
export function readPhoto(b: ArrayBuffer): Omit<Shot, "name" | "url"> {
  const d = new DataView(b),
    out: Omit<Shot, "name" | "url"> = {};
  if (d.byteLength < 4 || d.getUint16(0) !== 0xffd8) return out;
  let o = 2;
  while (o + 4 < d.byteLength && d.getUint8(o) === 0xff) {
    const m = d.getUint8(o + 1),
      n = d.getUint16(o + 2);
    if (m === 0xda) break;
    if (m === 0xe1 && o + 2 + n <= d.byteLength) {
      if (d.getUint32(o + 4) === 0x45786966) {
        try {
          Object.assign(out, tiff(d, o + 10));
        } catch {
          /* damaged camera data: the photo still shows */
        }
      } else {
        const s = new TextDecoder("latin1").decode(new Uint8Array(b, o + 4, n - 2)),
          v = (k: string): number | undefined => {
            const r = new RegExp(`drone-dji:${k}(?:="|>)([+-]?[0-9.]+)`).exec(s);
            return r ? Number(r[1]) : undefined;
          };
        out.up ??= v("RelativeAltitude");
        out.yaw ??= v("GimbalYawDegree") ?? v("FlightYawDegree");
        out.pitch ??= v("GimbalPitchDegree");
        const la = v("GpsLatitude"),
          lo = v("GpsLongitude") ?? v("GpsLongtitude");
        if (la && lo) {
          out.lat ??= la;
          out.lon ??= lo;
        }
      }
    }
    o += 2 + n;
  }
  return out;
}
