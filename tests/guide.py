"""Guidance, door fixes, GPS, filters and wait times. Same setup as check.py."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url, bad = f"http://127.0.0.1:{srv.server_port}/", 0
with sync_playwright() as p:
    exe = os.environ.get("CHROME")
    b = p.chromium.launch(**({"executable_path": exe} if exe else {}))
    errs = []
    def check(name, ok, note=""):
        global bad
        ok = ok and not errs; bad += not ok; print("PASS" if ok else "FAIL", name, errs or note)
    # guidance, door fixes, steadier GPS, filters and wait times
    import json, re
    M = lambda x, y: {"latitude": 28.440202 - (y - 806) / 168608, "longitude": (x - 759.5) / 148257 - 81.446999, "accuracy": 5}
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(); ids = {v: k for k, v in json.loads(re.search(r"IDS=(\{.*?\});", src)[1]).items()}
    live = {"liveData": [{"id": ids["Stardust Racers"], "status": "OPERATING", "queue": {"STANDBY": {"waitTime": 75}}}, {"id": ids["Yoshi's Adventure"], "status": "OPERATING", "queue": {"STANDBY": {"waitTime": 10}}}, {"id": ids["Mine-Cart Madness"], "status": "DOWN"}]}
    calls = []
    c = b.new_context(viewport={"width": 390, "height": 760}, permissions=["geolocation"], geolocation=M(616, 960))
    c.route("https://api.themeparks.wiki/**", lambda r: (calls.append(r.request.url), r.fulfill(json=live, headers={"access-control-allow-origin": "*"})) if r.request.url.endswith("/live") else r.abort())
    g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e))); g.goto(url); g.wait_for_timeout(1300)
    check("wait times load once, with the credit", len(calls) == 1 and "Powered by ThemeParks.wiki" in g.inner_text("#p"), calls)
    g.evaluate("__t.waits()"); g.reload(); g.wait_for_timeout(800); check("no refresh within 5 minutes, even after reopening", len(calls) == 1)
    g.click("#b1"); txt = g.inner_text("#l"); check("list shows waits and stopped rides", "75 min wait" in txt and "Stopped for now" in txt)
    g.select_option("#f4", "30"); names = g.eval_on_selector_all("#l .pk", "e=>e.map(x=>x.dataset.n)"); check("30 minute filter", names == ["Yoshi's Adventure"], names)
    g.select_option("#f4", "0"); g.select_option("#f3", "42"); names = g.eval_on_selector_all("#l .pk", "e=>e.map(x=>x.dataset.n)")
    check("height filter", "Mine-Cart Madness" in names and "Stardust Racers" not in names, len(names)); g.select_option("#f3", "-1")
    g.click('#l .fv[data-f="Fyre Drill"]'); g.click("#f1"); names = g.eval_on_selector_all("#l .pk", "e=>e.map(x=>x.dataset.n)"); check("favorites", names == ["Fyre Drill"], names); g.click("#f1")
    g.click("#cl")
    # walk to the cafe
    g.evaluate("()=>{__t.S.stops=['Toadstool Cafe'];__t.go()}"); g.wait_for_timeout(200)
    far = g.inner_text("#p .nx"); g.click("#fs"); check("the next step shows in full screen", g.is_visible("#nav .nx"))
    for y in (970, 980, 990, 1000, 1006): c.set_geolocation(M(617, y)); g.wait_for_timeout(250)
    for i in range(8): c.set_geolocation(M(617, 1006 + i % 2)); g.wait_for_timeout(200)
    check("says when you've arrived", "You're here" in g.inner_text("#nav") and "You're here" not in far, g.inner_text("#nav").replace("\n", " / "))
    g.click("#fs"); g.click("#c4"); g.click("#a1"); g.reload(); g.wait_for_timeout(800)
    p = g.evaluate("()=>{const p=__t.by('Toadstool Cafe');return[p.x,p.y,__t.FIX['Toadstool Cafe']]}"); check("a door fix is saved and stays", p[2] and abs(p[0] - p[2][0]) < .01 and abs(p[1] - 1006) < 8, p)
    # inside the Nintendo portal, a drift toward the plaza behind the wall must not move you there
    r = g.evaluate("()=>{const t=__t,i=t.snap(644,915),a=t.snap(632,915),b=t.stick(632,915,i);const W=635;return[a%W*2+1,b%W*2+1,t.stick(600,860,i)===t.snap(600,860)]}")
    check("GPS drift can't hop through a portal wall, a real move still counts", r[0] < 634 and r[1] > 636 and r[2], r)
    b4 = g.evaluate("__t.S.raw"); c.set_geolocation({**M(700, 900), "accuracy": 200}); g.wait_for_timeout(300)
    check("a very weak fix is ignored", g.evaluate("__t.S.raw") == b4 and "GPS is weak" in g.inner_text("#fix"))
    g.evaluate("()=>{__t.S.stops=['Toadstool Cafe'];__t.S.start=__t.snap(560,700);__t.go()}"); g.click("#c2"); g.click("#f2"); g.click("#cl")
    check("step-free points to the elevator at the Nintendo plaza stairs", "Use the elevator" in g.inner_text("#p .sub"), g.inner_text("#p .sub"))
raise SystemExit(bad)
