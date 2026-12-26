import "./old.ts";
import { createRoot } from "react-dom/client";
import { App, Safe } from "./app.tsx";
import { hosted } from "./save.ts";
import { begin, set, setWorker } from "./store.ts";
declare const __WASM__: string;
declare const __WORKER__: string;
declare global {
  interface Window {
    /** the page itself tells a browser that never gets here that it is too old */
    lupadRuns?: boolean;
  }
}
const bytes = (b64: string): Uint8Array => Uint8Array.from(atob(b64.trim()), (c) => c.charCodeAt(0));
/** The offline copy carries the maps inside. The hosted page fetches them. */
async function map(id: string): Promise<Uint8Array> {
  const here = document.getElementById(`area-${id}`)?.textContent;
  if (here) return bytes(here);
  const r = await fetch(`areas/${id}.txt`);
  if (!r.ok) throw new Error("Check the connection and reload.");
  return bytes(await r.text());
}
/** On an ordinary website the page keeps itself on the phone: it opens with no signal from then on, and Chrome can put it on the home screen. */
async function settle(): Promise<void> {
  if (!location.protocol.startsWith("http") || hosted()) return;
  try {
    await navigator.serviceWorker.register("sw.js");
    for (const [rel, href] of [
      ["manifest", "manifest.webmanifest"],
      ["apple-touch-icon", "icon-192.png"],
    ])
      document.head.append(Object.assign(document.createElement("link"), { rel, href }));
    if (matchMedia("(display-mode: standalone)").matches) await navigator.storage.persist();
  } catch {
    /* a host without sw.js, or a browser that does not want it: the page works all the same */
  }
}
void settle();
setWorker(__WORKER__);
async function start(): Promise<void> {
  let wasm: WebAssembly.Module;
  try {
    wasm = await WebAssembly.compile(bytes(__WASM__) as BufferSource);
  } catch {
    set({ busy: "This browser is too old to plan flights. Update Chrome, or open Lupad on another phone or laptop." });
    return;
  }
  await begin(wasm, map);
}
createRoot(document.getElementById("root")!).render(
  <Safe what="Lupad">
    <App />
  </Safe>,
);
window.lupadRuns = true;
void start();
