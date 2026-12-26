/** Hands a file to the person. On an ordinary page that is a download. Inside claude.ai the viewer asks first, and only knows some file types, so others travel in a .zip. */
import { strToU8, zipSync } from "fflate";
import { AREAS } from "./area.ts";
interface Downloads {
  save(r: { filename: string; data: string | Uint8Array }): Promise<{ status: string }>;
}
declare global {
  interface Window {
    claude?: {
      use?(n: string): Promise<unknown>;
      hot?: { snapshot?(f: () => unknown): void; ready?(f: (d: unknown) => void): void; data?: unknown };
    };
  }
}

let host: Downloads | null | undefined;
export const hosted = (): boolean => typeof window !== "undefined" && !!window.claude?.use;
/** Safari on an iPhone, on an ordinary website, not on the home screen. It throws away what a page stored once seven days of use have passed without a visit. */
export const forgets = (): boolean =>
  typeof navigator !== "undefined" &&
  (navigator as { standalone?: boolean }).standalone === false &&
  location.protocol.startsWith("http") &&
  !hosted();
/** The browser inside Messenger, Facebook and other apps. On Android such a view drops every file that a page saves, without a word. */
export const inApp = (): boolean => {
  if (typeof navigator === "undefined" || hosted()) return false;
  const u = navigator.userAgent;
  return (
    /; wv\)|FBAN|FBAV|Instagram/.test(u) ||
    (/iPhone|iPad/.test(u) && !u.includes("Safari/") && !(navigator as { standalone?: boolean }).standalone)
  );
};
if (hosted())
  void window.claude!.use!("downloads").then(
    (d) => {
      host = d as Downloads | null;
    },
    () => {
      host = null;
    },
  );
const ALLOWED = /\.(png|jpe?g|webp|txt|json|md|csv|html|svg|pdf|zip)$/i;

export async function save(filename: string, data: string | Uint8Array): Promise<string> {
  if (hosted()) {
    if (host === undefined) return "Still getting ready. Try again in a moment.";
    if (host === null) return "This view cannot save files. Open the page in a browser, or use the offline copy.";
    if (!ALLOWED.test(filename)) {
      data = zipSync({ [filename]: typeof data === "string" ? strToU8(data) : data });
      filename = filename.replace(/\.[^.]+$/, "") + ".zip";
    }
    try {
      await host.save({ filename, data });
      return `Saved ${filename}`;
    } catch (e) {
      const c = (e as { code?: string }).code;
      return c === "declined"
        ? "Not saved."
        : c === "rate_limited"
          ? "One file at a time. Try again in a moment."
          : c === "host_unavailable"
            ? "This app cannot save files. Open the page in a browser."
            : "The file could not be saved here.";
    }
  }
  const a = document.createElement("a"),
    u = URL.createObjectURL(new Blob([data as BlobPart]));
  a.href = u;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(u), 20000);
  return `Saved ${filename}`;
}
export function zip(files: Record<string, string | Uint8Array>): Uint8Array {
  return zipSync(
    Object.fromEntries(Object.entries(files).map(([k, v]) => [k, typeof v === "string" ? strToU8(v) : v])),
  );
}
/** Lupad as one file with the maps inside, for a phone that has none or an older one. An installed Lupad puts it together from the parts it keeps, so this needs no signal. */
export async function wholePage(): Promise<string> {
  const get = async (f: string): Promise<string> => {
    const r = await fetch(f);
    if (!r.ok) throw new Error(f);
    return r.text();
  };
  if (hosted()) return get("lupad.html");
  /* the maps go in front of the notices, in the same kind of tag. See tools/build.mjs */
  const page = await get("./"),
    at = page.lastIndexOf("<", page.indexOf('id="notices"')),
    tag = page.slice(at, page.indexOf(">", at) + 1);
  let maps = "";
  for (const id of ["around", ...AREAS.map(([a]) => a)].sort())
    maps += tag.replace("notices", `area-${id}`) + (await get(`areas/${id}.txt`)) + "</script>\n";
  return page.slice(0, at) + maps + page.slice(at);
}
