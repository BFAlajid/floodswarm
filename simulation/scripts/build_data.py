"""Pack the browser engine, the map and the results into page/data.js."""

import base64, json, os

m = json.load(open("data/page_map.json"))
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()
keep = {"Bacayan", "Talamban", "Lahug", "Guadalupe", "Mabolo", "Basak Pardo", "Busay", "Mandaue"}
place = {
    "Lahug": [4650, 6700],
    "Guadalupe": [2450, 4900],
    "Busay": [3300, 9000],
    "Talamban": [6900, 9900],
    "Bacayan": [6900, 12000],
    "Mabolo": [7000, 4950],
    "Mandaue": [10300, 7100],
    "Basak Pardo": [1500, 700],
}
d = dict(
    wasm=b64("build/swarm.wasm"),
    map=b64("data/cebu_map.bin"),
    land=m["land"],
    isle=m["isle"],
    rivers=[r for r in m["rivers"]],
    labels=[[n, *place.get(n, [x, y])] for n, x, y in m["labels"] if n in keep],
    sites=[[1750, 1550], [4950, 2850], [6950, 8450], [10350, 5650]],
)
if os.path.exists("work/page_results.json"):
    d.update(json.load(open("work/page_results.json")))
open("page/data.js", "w").write("window.SWARM=" + json.dumps(d, separators=(",", ":")) + ";\n")
print(os.path.getsize("page/data.js"))
