// Plays with every control on a phone-size page and checks that each one does what it says.
// Needs: npm i playwright. PLAYWRIGHT_DIR and CHROME point it at copies kept elsewhere.
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
const require = createRequire(process.env.PLAYWRIGHT_DIR || import.meta.url);
const { chromium } = require("playwright");
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
fs.mkdirSync("shots", { recursive: true });
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "page"),
  types = { ".html": "text/html", ".js": "text/javascript" };
const srv = http
  .createServer((q, r) => {
    const f = path.join(root, q.url === "/" ? "index.html" : q.url.split("?")[0]);
    if (!fs.existsSync(f)) {
      r.writeHead(404);
      return r.end();
    }
    r.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" });
    fs.createReadStream(f).pipe(r);
  })
  .listen(0);
const b = await chromium.launch({ executablePath: process.env.CHROME, args: ["--no-sandbox"] });
const c = await b.newContext({
  viewport: { width: 390, height: 844 },
  deviceScaleFactor: 2,
  isMobile: true,
  hasTouch: true,
});
const p = await c.newPage();
let errs = 0;
p.on("pageerror", (e) => {
  errs++;
  console.log("ERROR", e.message);
});
await p.goto(`http://127.0.0.1:${srv.address().port}/`);
await p.waitForFunction(() => document.getElementById("wait").hidden);
const T = (i) => p.locator("#" + i).textContent(),
  ok = (v, m) => console.log(v ? "  pass " : "  FAIL ", m),
  wait = (t) => p.waitForTimeout(t);
const mapBox = await p.locator("#map").boundingBox();
const a = await T("clock");
await wait(1500);
ok(a !== (await T("clock")), "the clock runs");
await p.tap("#play");
const s1 = await T("clock");
await wait(700);
ok(s1 === (await T("clock")), "pause stops it");
// find a drone on screen: orange pixel in the overlay
const spot = await p.evaluate(() => {
  const c = document.getElementById("over"),
    g = c.getContext("2d"),
    d = g.getImageData(0, 0, c.width, c.height).data;
  for (let y = 60; y < c.height - 60; y += 2)
    for (let x = 60; x < c.width - 60; x += 2) {
      const o = (y * c.width + x) * 4;
      if (d[o] === 255 && d[o + 1] === 107 && d[o + 3] === 255)
        return [(x * c.clientWidth) / c.width + 3, (y * c.clientHeight) / c.height + 3];
    }
});
await p.touchscreen.tap(mapBox.x + spot[0], mapBox.y + spot[1]);
await wait(300);
const told = await T("told");
ok(/^Drone \d+ is /.test(told), "tap a drone: " + told);
await p.screenshot({ path: "shots/drone.png" });
const crash = await T("crash");
await p.tap("#crash");
await wait(300);
ok(/Crash drone/.test(crash) && /crashed/.test(await T("told")), crash + " -> " + (await T("told")));
await p.tap("#v-ground");
await wait(200);
ok(/rescuers/.test(await T("told")), "ground crews view");
await p.tap("#v-answer");
await wait(300);
await p.screenshot({ path: "shots/answer.png" });
await p.tap("#v-swarm");
await p.locator("#loss").fill("100");
ok((await T("losso")) === "100%", "radio slider");
await p.tap("#row0");
ok((await p.getAttribute("#row0", "aria-checked")) === "true", "pick a strategy");
for (let i = 0; i < 1; i++) await p.tap("#speed");
ok((await T("speed")) === "10 min/s", "speed");
await p.tap("#again");
await wait(300);
ok(/^0:0/.test(await T("clock")), "restart from zero: " + (await T("clock")));
await p.waitForFunction(() => document.getElementById("clock").textContent === "3:00", null, { timeout: 60000 });
await wait(200);
ok(
  (await p.getAttribute("#play", "aria-label")) === "Fly again",
  "the mission ends at 3:00: " + (await Promise.all([0, 1, 2, 3].map((i) => T("ro" + i)))).join(" "),
);
await p.tap("#play");
await wait(400);
ok(/^0:0/.test(await T("clock")), "fly again");
await p.tap("#setup summary");
await p.locator("#range").fill("6");
ok((await T("rangeo")) === "20 km", "range slider");
await p.locator("#range").fill("2");
await p.locator("#every").fill("5");
await wait(300);
ok((await T("everyo")) === "30 s", "message rate slider");
await p.locator("#every").fill("2");
await p.locator("#loss").fill("30");
await p.locator("#nd").fill("24");
await p.locator("#lost").fill("6");
await p.locator("#batt").fill("35");
await wait(200);
ok((await T("ndo")) === "24" && (await T("losto")) === "6" && (await T("batto")) === "35 min", "mission set-up");
await p.tap("#luck");
await wait(500);
// pinch
const cdp = await c.newCDPSession(p),
  mid = [mapBox.x + 195, 300];
await p.evaluate(() => scrollTo(0, 0));
await wait(200);
const tp = (d) => [
  { x: mid[0] - d, y: mid[1], id: 1 },
  { x: mid[0] + d, y: mid[1], id: 2 },
];
await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: tp(40) });
for (let d = 45; d <= 120; d += 15) {
  await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: tp(d) });
  await wait(30);
}
await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
await wait(500);
ok(await p.isVisible("#zout"), "pinch zooms in");
await p.screenshot({ path: "shots/zoomed.png" });
await p.tap("#zout");
await wait(200);
await p.tap("#zout");
await wait(300);
ok(!(await p.isVisible("#zout")), "zoom back out");
await p.tap("#lab summary");
const t0 = Date.now();
await p.tap("#test");
await p.waitForFunction(() => document.getElementById("test").textContent === "Run 100 more", null, {
  timeout: 120000,
});
ok(true, `100 missions on the page took ${((Date.now() - t0) / 1000).toFixed(1)} s (this machine is busy)`);
await p.locator("#testout").scrollIntoViewIfNeeded();
await p.screenshot({ path: "shots/lab.png" });
console.log(errs ? errs + " errors" : "no errors");
await b.close();
srv.close();
