import { createRoot } from "react-dom/client";
import { App } from "./app.tsx";
import { begin, setWorker } from "./store.ts";
declare const __WASM__: string;
declare const __WORKER__: string;
const bytes = (b64: string): Uint8Array => Uint8Array.from(atob(b64.trim()), (c) => c.charCodeAt(0));
/** The offline copy carries the maps inside. The hosted page fetches them. */
async function map(id: string): Promise<Uint8Array> {
  const here = document.getElementById(`area-${id}`)?.textContent;
  if (here) return bytes(here);
  const r = await fetch(`areas/${id}.txt`);
  if (!r.ok) throw new Error("Check the connection and reload.");
  return bytes(await r.text());
}
setWorker(__WORKER__);
createRoot(document.getElementById("root")!).render(<App />);
void WebAssembly.compile(bytes(__WASM__) as BufferSource).then((m) => begin(m, map));
