/** The app in the Chrome of phones that stopped getting updates: from opening the page to a street marked as flooded in the report.
 * node test/old_chrome.mjs [80 88 91 92 106 119 ...]     The browsers come from the npm registry, about 45 MB each, into build/old. Linux only. */
import { execFileSync, spawn } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { brotliDecompressSync } from "node:zlib";
const root = fileURLToPath(new URL("..", import.meta.url)),
  FROM = {
    80: "chrome-aws-lambda@2.1.1",
    88: "chrome-aws-lambda@5.5.0",
    91: "chrome-aws-lambda@9.1.0",
    92: "chrome-aws-lambda@10.1.0",
    106: "@sparticuz/chromium@106.0.2",
    119: "@sparticuz/chromium@119.0.2",
  },
  sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failed = 0;

function fetchBrowser(v) {
  const d = `${root}build/old/${v}`,
    exe = `${d}/chromium`;
  if (existsSync(exe)) return exe;
  mkdirSync(d, { recursive: true });
  const tgz = execFileSync("npm", ["pack", FROM[v], "--silent"], { cwd: d, encoding: "utf8" }).trim();
  execFileSync("tar", ["xzf", tgz], { cwd: d });
  writeFileSync(exe, brotliDecompressSync(readFileSync(`${d}/package/bin/chromium.br`)));
  chmodSync(exe, 0o755);
  execFileSync("tar", ["xf", "-", "-C", d], {
    input: brotliDecompressSync(readFileSync(`${d}/package/bin/swiftshader.tar.br`)),
  });
  return exe;
}

for (const v of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(FROM)) {
  const ok = (what, good, more = "") => {
    console.log(`${good ? "ok   " : "FAIL "}Chrome ${v}: ${what} ${String(more).slice(0, 200)}`);
    if (!good) failed++;
  };
  const p = spawn(
    fetchBrowser(v),
    [
      "--headless",
      "--no-sandbox",
      "--disable-gpu",
      "--disable-dev-shm-usage",
      "--remote-debugging-port=0",
      `--user-data-dir=${mkdtempSync(`${tmpdir()}/old-`)}`,
      "about:blank",
    ],
    { env: { ...process.env, TZ: "Asia/Manila" } },
  );
  let said = "";
  const port = await new Promise((yes, no) => {
    p.stderr.on("data", (b) => {
      said += b;
      const m = /DevTools listening on ws:\/\/[^:]+:(\d+)/.exec(said);
      if (m) yes(m[1]);
    });
    p.on("exit", () => no(new Error(said.slice(-300))));
  });
  let page;
  for (let i = 0; !page && i < 50; i++, await sleep(200))
    page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page");
  const ws = new WebSocket(page.webSocketDebuggerUrl),
    open = new Map(),
    errors = [];
  await new Promise((yes) => {
    ws.onopen = yes;
  });
  let n = 0;
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id) open.get(m.id)?.(m.result);
    if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description);
  };
  const send = (method, params = {}) =>
    new Promise((yes) => {
      open.set(++n, yes);
      ws.send(JSON.stringify({ id: n, method, params }));
    });
  const run = async (expression) =>
    (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }))?.result?.value;
  const until = async (js, ms = 60000) => {
    for (const t0 = Date.now(); Date.now() - t0 < ms; await sleep(200)) if ((await run(js)) === true) return true;
    return false;
  };
  const press = (label, where = "button") =>
    run(
      `(()=>{const b=[...document.querySelectorAll(${JSON.stringify(where)})].find(x=>x.innerText.trim().startsWith(${JSON.stringify(label)})&&!x.disabled);if(b)b.click();return !!b})()`,
    );
  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await send("Page.navigate", { url: `file://${root}dist/lupad.html` });
  ok("the map loads", await until("/squares of/.test(document.body.innerText)"), await run("navigator.appVersion"));
  await run(
    "window.got=[];HTMLAnchorElement.prototype.click=function(){fetch(this.href).then(r=>r.arrayBuffer()).then(b=>got.push([this.download,b.byteLength]))};1",
  );
  ok(
    "it plans the first flights",
    (await press("Plan the first flights")) && (await until("/It took off/.test(document.body.innerText)")),
  );
  await press("Save the flight file");
  ok(
    "it saves a flight file",
    await until("got.some(g=>/kmz$/.test(g[0])&&g[1]>2000)", 15000),
    await run("String(got)"),
  );
  await press("It took off");
  ok(
    "the crew marks water on the live picture",
    (await until("!!document.querySelector('.live .levels button')", 90000)) &&
      (await run("document.querySelector('.live .levels button').click();true")) &&
      (await until("/1 marked so far/.test(document.body.innerText)", 5000)),
  );
  await press("Share");
  await sleep(800);
  ok("it draws the code", (await run("!!document.querySelector('canvas.qr')")) === true);
  await press("Report");
  await sleep(500);
  const report = ((await run("document.querySelector('main').innerText.slice(0,200)")) ?? "").replace(/\s+/g, " ");
  ok("the report has it", !report.startsWith("Nothing judged yet") && /km/.test(report), report);
  ok("no errors", !errors.length && !(await run("!!document.querySelector('.broke')")), errors[0] ?? "");
  p.kill("SIGKILL");
}
console.log(failed ? `${failed} FAILED` : "all passed");
process.exit(failed ? 1 : 0);
