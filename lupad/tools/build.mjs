/** Builds dist/index.html (hosted, maps beside it) and dist/lupad.html (one file, works with no signal). */
import { build } from "esbuild";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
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
        target: "es2022",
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
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lupad</title>
<meta name="claude:search" content="Lupad plans drone flights over flooded or blocked streets in Metro Cebu for the drones an office already owns. A person picks the area, job and drones, saves a flight file for each drone, marks streets from the photos, and merges maps between phones by code with no signal. It looks like a street survey map with a side panel. Also called a flood mapping drone planner or disaster drone tool.">
<style>${css}</style>
</head>
<body>
<div id="root"><div class="app"><header class="top"><b>Lupad</b><span>Loading the map of Metro Cebu</span></header></div></div>
${maps}<script type="text/plain" id="notices">
${notices.replace(/<\/script/gi, "<\\/script")}</script>
<script>${js}</script>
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
for (const f of ["index.html", "lupad.html"])
  console.log(f, Math.round(readFileSync(`${root}dist/${f}`).length / 1024), "KB");
