/** Hands a file to the person. On an ordinary page that is a download. Inside claude.ai the viewer asks first, and only knows some file types, so others travel in a .zip. */
import { strToU8, zipSync } from "fflate";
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
