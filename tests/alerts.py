"""Alerts, show times and park hours, with a pretend clock and pretend times. Same setup as check.py."""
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
    import datetime, json, re
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(); ids = {v: k for k, v in json.loads(re.search(r"IDS=(\{.*?\});", src)[1]).items()}
    D = "2026-12-28T"; at = lambda t: datetime.datetime.fromisoformat(D + t + ":00-05:00"); S = lambda *a: [{"startTime": D + t + ":00-05:00"} for t in a]
    ride = lambda n, w, s="OPERATING": {"id": ids[n], "status": s, "queue": {"STANDBY": {"waitTime": w}}}
    live = {"liveData": [ride("Stardust Racers", 75), ride("Mine-Cart Madness", None, "DOWN"), {"id": ids["The Untrainable Dragon"], "status": "CLOSED", "showtimes": S("11:10", "12:00")}, {"id": ids["Meet Princess Peach"], "status": "OPERATING", "showtimes": S("10:15")}]}
    sched = {"schedule": [{"date": "2026-12-28", "type": "EXTRA_HOURS", "openingTime": D + "08:00:00-05:00", "closingTime": D + "09:00:00-05:00"}, {"date": "2026-12-28", "type": "OPERATING", "openingTime": D + "09:00:00-05:00", "closingTime": D + "22:00:00-05:00"}]}
    c = b.new_context(viewport={"width": 390, "height": 760}, timezone_id="America/Los_Angeles"); down = [0]
    c.route("https://api.themeparks.wiki/**", lambda r: r.abort() if down[0] else r.fulfill(json=live if r.request.url.endswith("/live") else sched, headers={"access-control-allow-origin": "*"}))
    g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
    def now(t): g.clock.set_fixed_time(at(t)); g.evaluate("window.__t&&__t.tick()"); g.wait_for_timeout(350)
    now("07:00"); g.goto(url); g.wait_for_timeout(900); t = g.inner_text("#hrs")
    check("park hours with early entry, in park time", "opens at 9:00 AM, or 8:00 AM for hotel guests, until 10:00 PM" in t, t)
    now("10:00"); t = g.inner_text("#hrs"); check("closing time once open", "closes at 10:00 PM" in t and "in" not in t.split("PM")[1], t)
    g.click("#b1"); g.click('[data-c="Show"]'); t = g.inner_text("#l"); check("list shows the next showing", "Next 11:10 AM" in t and "Meet Princess Peach" in t)
    check("shows not on today are hidden", "Meet Captain Cacao" not in t)
    g.click('.bl[data-b="The Untrainable Dragon"]'); t = g.inner_text("#p"); check("all of today's times, and when to leave", "11:10 AM, 12:00 PM" in t and "Leave by" in t, t[:200].replace("\n", " / "))
    g.select_option("#a7", "s" + D + "11:10:00-05:00"); check("no alert too early", not g.is_visible("#al"))
    g.evaluate("__t.open1('Stardust Racers')"); g.select_option("#a7", "m30"); g.evaluate("__t.open1('Mine-Cart Madness')"); g.select_option("#a7", "o")
    g.evaluate("__t.go()"); now("10:06"); check("quiet while waits are long", not g.is_visible("#al"))
    g.click("#b1"); g.click('[data-c="Alerts"]'); check("my alerts list", len(g.query_selector_all("#l .pk")) == 3 and "at 30 min or less" in g.inner_text("#l")); g.click("#cl")
    live["liveData"][0] = ride("Stardust Racers", 25); live["liveData"][1] = ride("Mine-Cart Madness", 40); now("10:12"); t = g.inner_text("#al"); check("wait drop alert", "Stardust Racers" in t and "25 min wait" in t, t.replace("\n", " / "))
    g.click("#al2"); t = g.inner_text("#al"); check("reopened alert comes next", "Mine-Cart Madness" in t and "Open now" in t, t.replace("\n", " / ")); g.click("#al1")
    check("take me there starts the route", g.evaluate("__t.S.stops[0]") == "Mine-Cart Madness" and not g.is_visible("#al"))
    now("10:20"); check("each alert goes off once", not g.is_visible("#al"))
    down[0] = 1; g.reload(); g.wait_for_timeout(700); now("11:05"); t = g.inner_text("#al"); check("time to leave alert, even with no signal", "Time to leave for the 11:10 AM" in t, t.replace("\n", " / ")); g.click("#al2")
    g.evaluate("()=>{__t.S.stops=[];__t.go()}"); now("11:30"); g.click("#b1"); g.click('[data-c="Show"]'); t = g.inner_text("#l"); check("show times last all day without signal", "Next 12:00 PM" in t)
    g.click("#cl"); now("21:15"); t = g.inner_text("#hrs"); check("counts down near closing", "in 45 min" in t, t)
    now("23:00"); check("nothing old after closing", g.inner_text("#hrs") == "" or "closes" not in g.inner_text("#hrs"))
    check("no errors", not errs, errs)
raise SystemExit(bad)
