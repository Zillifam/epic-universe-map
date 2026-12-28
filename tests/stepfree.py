"""Step-free routes and hotel walks at Universal Studios and Islands of Adventure, and running without wait times. Same setup as check.py."""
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
    # every 12th place as a destination, from every place
    COUNT = "()=>{const t=__t;let n=0;for(const z of t.P.filter((_,i)=>i%12===0))for(const a of t.P)if(t.stairs(t.path(a.c,z.c)))n++;return n}"
    c = b.new_context(viewport={"width": 390, "height": 760}); c.route("https://api.themeparks.wiki/**", lambda r: r.abort()); g = c.new_page(); g.goto(url)
    g.evaluate("localStorage.setItem('park','uor')"); g.reload(); g.wait_for_timeout(700); n = g.evaluate(COUNT)
    g.click("#b1"); g.click("#f2"); g.click("#cl"); m = g.evaluate(COUNT)
    check("step-free routes avoid stairs in the other parks", m < n or n == 0, f"{n} routes with stairs before, {m} after")
    check("works without wait times", g.query_selector(".cr") is None and g.query_selector("#f4") is None)
    # hotels
    far = g.evaluate("()=>{const t=__t,f=(a,z)=>Math.round(t.dist(t.by(a).c,t.by(z).c));return ['Hard Rock Hotel','Loews Portofino Bay Hotel','Loews Royal Pacific Resort'].map(h=>[f(h,'Universal Studios entrance and exit'),f(h,'Islands of Adventure entrance and exit')])}")
    check("all three hotels connect to both parks (feet)", all(500 < d < 9000 for h in far for d in h), far)
    r = g.evaluate("()=>{const t=__t,h=t.by('Hard Rock Hotel'),z=t.by('Revenge of the Mummy'),q=t.path(h.c,z.c);return Math.min(...q.map(p=>Math.hypot(p[0]-1149,p[1]-1067)))}")
    check("the hotel walk goes in through the park gate", r < 14, r)
    g.evaluate("()=>{__t.S.stops=[];__t.go()}"); g.click("#b1"); g.click('[data-c="Hotel"]'); g.click('#l .pk[data-n="Hard Rock Hotel"]'); g.click("#ok")
    g.evaluate("__t.open1('Hard Rock Hotel')"); check("the hotel panel says Epic is a shuttle ride", "shuttle bus" in g.inner_text("#p")); g.click("#a6"); g.evaluate("()=>{__t.S.stops=[];__t.go()}")
    check("back to my hotel", "Back to my hotel" in g.inner_text("#p"))
    g.click("#b1"); g.click('[data-c="Ride"]'); g.click("#f5"); g.click('#l .pk[data-n="Revenge of the Mummy"]'); g.click("#ok"); txt = g.inner_text("#p")
    check("route from the hotel with directions", g.evaluate("__t.S.start===__t.by('Hard Rock Hotel').c") and "Universal Studios gates" in txt, txt[:160].replace("\n", " / "))
    g.evaluate("localStorage.setItem('park','epic')"); g.reload(); g.wait_for_timeout(700)
    g.evaluate("()=>{__t.S.stops=[];__t.go()}"); check("at Epic it says the hotel is a shuttle ride", "shuttle bus" in g.inner_text("#p") and g.query_selector("#b5") is None)
    check("Helios is a walk at Epic", g.evaluate("(()=>{const p=__t.by('Helios Grand Hotel');return p.g<150&&__t.dist(p.c,__t.by('Astronomica').c)<3000})()"))
    g.evaluate("localStorage.setItem('park','uor')"); g.reload(); g.wait_for_timeout(700); g.evaluate("()=>{__t.S.stops=[];__t.go()}")
    g.click("#b1"); g.click('[data-c="CityWalk"]'); g.click("#f5"); txt = g.inner_text("#l")
    check("CityWalk places are listed", all(n in txt for n in ("Voodoo Doughnut", "The Cowfish", "Cinemark movie theater")))
    g.click('#l .pk[data-n="Voodoo Doughnut"]'); g.click("#ok"); txt = g.inner_text("#p"); check("a walk from the hotel to CityWalk", "Voodoo Doughnut" in txt and "toward Hard Rock Hotel" not in txt, txt[:120].replace("\n", " / "))
    n = g.evaluate("(()=>{const t=__t;return t.stairs(t.path(t.by('Hard Rock Hotel').c,t.by('The Incredible Hulk Coaster').c))})()"); check("step-free from the hotel to Islands", n is False)
    check("no errors", not errs, errs)
raise SystemExit(bad)
