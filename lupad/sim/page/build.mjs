/** The 3D page as one file, talisay.html: three.js, the town, the pictures and the letters inside. It opens with a double click and needs no internet.
 *  npm install && node build.mjs [folder with node_modules] */
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL(".", import.meta.url)),
  from = process.argv[2] ?? here,
  need = createRequire(`${from}/x.js`),
  esbuild = need("esbuild"),
  bytes = (f) => readFileSync(here + f),
  data = (kind, b) => `data:${kind};base64,${b.toString("base64")}`;
const { outputFiles } = await esbuild.build({
  entryPoints: [here + "main.js"],
  bundle: true,
  write: false,
  minify: true,
  format: "esm",
  target: "es2022",
  legalComments: "none",
  nodePaths: [`${from}/node_modules`],
});
const files = Object.fromEntries(
  ["ground.webp", "ground-big.webp", "core.webp", "core-big.webp", "far.webp", "wall.jpg", "sheet.jpg"].map((n) => [
    n,
    data(n.endsWith("webp") ? "image/webp" : "image/jpeg", bytes(n)),
  ]),
);
for (const n of ["town.json", "minds.json"]) files[n] = data("application/json", bytes(n));
const letters = [
  ["Barlow", "barlow", 400],
  ["Barlow", "barlow", 500],
  ["Barlow", "barlow", 600],
  ["Barlow Semi Condensed", "barlow-semi-condensed", 600],
]
  .map(
    ([name, pack, weight]) =>
      `@font-face{font-family:"${name}";font-weight:${weight};font-display:swap;src:url(${data("font/woff2", readFileSync(`${from}/node_modules/@fontsource/${pack}/files/${pack}-latin-${weight}-normal.woff2`))}) format("woff2")}`,
  )
  .join("\n");
const safe = (js) => js.replace(/<\/(script)/gi, "<\\/$1");
const notice = `<!-- Lupad over Talisay. Code: MIT, © 2026 Basil Francis Alajid, github.com/BFAlajid/floodswarm. Inside: three.js (MIT, © 2010-2026 three.js authors), fflate (MIT, © 2026 Arjun Barrett), Barlow (SIL Open Font License 1.1, © 2017 The Barlow Project Authors). Maps: © OpenStreetMap contributors, ODbL 1.0. The full notices are in the element with the id notices. -->`;
/** The licences of the bundled parts, word for word. They travel inside the page, because the page travels alone. */
const notices = ["three", "fflate", "@fontsource/barlow", "@fontsource/barlow-semi-condensed"]
  .map((n) => `==== ${n} ====\n\n${readFileSync(`${from}/node_modules/${n}/LICENSE`, "utf8").trim()}\n`)
  .join("\n");
let page = bytes("index.html").toString();
const swap = (a, b) => {
  if (!a.test(page)) throw new Error(`index.html has changed: ${a}`);
  page = page.replace(a, () => b);
};
swap(/<!DOCTYPE html>/, `<!DOCTYPE html>\n${notice}`);
swap(/<link rel="stylesheet" href="https:\/\/fonts[^>]*>/, `<style>${letters}</style>`);
swap(/<script type="importmap">.*?<\/script>\n/s, "");
swap(
  /<script type="module" src="main.js"><\/script>/,
  `<script type="text/plain" id="notices">\n${safe(notices)}</script>\n<script>window.FILES=${safe(JSON.stringify(files))}</script>\n<script type="module">${safe(outputFiles[0].text)}</script>`,
);
writeFileSync(here + "talisay.html", page);
console.log(`talisay.html ${(page.length / 1e6).toFixed(1)} MB`);
