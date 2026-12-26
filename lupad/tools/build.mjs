/** Builds dist/lupad.html (one file, works with no signal), and dist/index.html with the maps beside it, which any static host can serve.
 * From a host a phone can install it: sw.js keeps every file on the phone. */
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("..", import.meta.url)),
  b64 = (f) => readFileSync(root + f).toString("base64"),
  one = async (entry, define) =>
    (
      await build({
        entryPoints: [root + entry],
        bundle: true,
        write: false,
        minify: true,
        format: "iife",
        target: ["chrome75", "safari13"],
        jsx: "automatic",
        define: { "process.env.NODE_ENV": '"production"', ...define },
        legalComments: "none",
      })
    ).outputFiles[0].text;
const worker = await one("src/worker.ts", {}),
  js = (
    await one("src/main.tsx", { __WASM__: JSON.stringify(b64("build/lupad.wasm")), __WORKER__: JSON.stringify(worker) })
  ).replace(/<\/script/gi, "<\\/script");
const css = readFileSync(root + "src/ui.css", "utf8").replace(
  "__FONT__",
  `data:font/woff2;base64,${b64("node_modules/@fontsource-variable/overpass/files/overpass-latin-wght-normal.woff2")}`,
);
/** The notices that the licences of the bundled parts ask for. They travel inside the page, because the page travels alone. */
const own = readFileSync(root + "node_modules/qrcode-generator/qrcode.js", "utf8")
  .split("var qrcode")[0]
  .replace(/^\/\/ ?/gm, "");
const notices = [
  ["Maps", readFileSync(root + "data/NOTICE.txt", "utf8")],
  ...["react", "react-dom", "scheduler", "fflate", "jsqr", "@fontsource-variable/overpass"].map((n) => [
    n,
    readFileSync(`${root}node_modules/${n}/LICENSE`, "utf8"),
  ]),
  ["qrcode-generator", own],
]
  .map(([n, t]) => `==== ${n} ====\n\n${t.trim()}\n`)
  .join("\n");
const page = (maps) => `<!DOCTYPE html>
<html lang="en" translate="no">
<head>
<meta charset="utf-8">
<meta name="google" content="notranslate">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lupad</title>
<meta name="claude:search" content="Lupad plans drone flights over flooded or blocked streets in Metro Cebu for the drones an office already owns. A person picks the area, job and drones, saves a flight file for each drone, marks streets from the photos, and merges maps between phones by code with no signal. It looks like a street survey map with a side panel. Also called a flood mapping drone planner or disaster drone tool.">
<style>${css}</style>
</head>
<body>
<noscript><p style="padding:24px;font:600 18px/1.4 sans-serif">This viewer does not run programs. Open the file in Chrome. In most file apps that is under the three dots, Open with. On an iPhone use the website version.</p></noscript>
<div id="root"><div class="app"><header class="top"><b>Lupad</b><span>Loading the map of Metro Cebu</span></header></div></div>
${maps}<script type="text/plain" id="notices">
${notices.replace(/<\/script/gi, "<\\/script")}</script>
<script>${js}</script>
<script>if(!window.lupadRuns)document.getElementById("root").innerHTML='<p style="padding:24px;font:600 18px/1.4 sans-serif">This browser is too old for Lupad. Update Chrome, or open the page on another phone or laptop.</p>'</script>
</body>
</html>
`;
mkdirSync(root + "dist/areas", { recursive: true });
let inline = "";
for (const f of readdirSync(root + "data/areas").filter((x) => x.endsWith(".bin"))) {
  const id = f.slice(0, -4),
    t = b64(`data/areas/${f}`);
  writeFileSync(`${root}dist/areas/${id}.txt`, t);
  inline += `<script type="text/plain" id="area-${id}">${t}</script>\n`;
}
writeFileSync(root + "dist/index.html", page(""));
writeFileSync(root + "dist/lupad.html", page(inline));
const icons = [192, 512].map((n) => ({ src: `icon-${n}.png`, sizes: `${n}x${n}`, type: "image/png" }));
for (const i of icons) copyFileSync(`${root}src/icons/${i.src}`, `${root}dist/${i.src}`);
writeFileSync(
  root + "dist/manifest.webmanifest",
  JSON.stringify(
    {
      name: "Lupad",
      short_name: "Lupad",
      description: "Plans drone flights over flooded streets in Metro Cebu. Works with no signal.",
      start_url: "./",
      scope: "./",
      display: "standalone",
      background_color: "#13242e",
      theme_color: "#13242e",
      icons,
    },
    null,
    1,
  ),
);
/* A new version waits until every page of the old one is closed, so nothing changes under a crew at work. */
const files = ["./", "manifest.webmanifest", ...icons.map((i) => i.src)].concat(
    readdirSync(root + "dist/areas").map((f) => `areas/${f}`),
  ),
  version = files
    .reduce((h, f) => h.update(readFileSync(`${root}dist/${f === "./" ? "index.html" : f}`)), createHash("sha256"))
    .digest("hex")
    .slice(0, 12);
writeFileSync(
  root + "dist/sw.js",
  `const NAME = "lupad-${version}", FILES = ${JSON.stringify(files)};
addEventListener("install", (e) => e.waitUntil(caches.open(NAME).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: "reload" }))))));
addEventListener("activate", (e) =>
  e.waitUntil(caches.keys().then((all) => Promise.all(all.filter((k) => k.startsWith("lupad-") && k !== NAME).map((k) => caches.delete(k))))));
addEventListener("fetch", (e) => {
  const [url] = e.request.url.split(/[?#]/);
  if (e.request.method !== "GET" || !url.startsWith(registration.scope)) return;
  const key = url === registration.scope || url === registration.scope + "index.html" ? "./" : e.request;
  e.respondWith(caches.open(NAME).then((c) => c.match(key, { ignoreSearch: true })).then((r) => r ?? fetch(e.request)));
});
`,
);
for (const f of ["index.html", "lupad.html"])
  console.log(f, Math.round(readFileSync(`${root}dist/${f}`).length / 1024), "KB");
