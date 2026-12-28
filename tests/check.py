"""Simulated-GPS check. Needs: pip install playwright && playwright install chromium"""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = {  # place: (lat, lon, expected nearest restroom)
    "Super Nintendo World plaza": (28.43912, -81.44808, "Restroom by the Donkey Kong entrance"),
    "Cosmos fountain": (28.4408, -81.4485, "Restroom by Pizza Moon"),
    "Dark Universe": (28.4403, -81.4501, "Restroom in Dark Universe"),
    "Ministry of Magic": (28.4428, -81.4482, "Restroom on Rue Malabete"),
    "Stardust Racers": (28.44156, -81.4472, "Restroom by Stardust Racers"),
}

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url, bad = f"http://127.0.0.1:{srv.server_port}/", 0
with sync_playwright() as p:
    exe = os.environ.get("CHROME")
    b = p.chromium.launch(**({"executable_path": exe} if exe else {}))
    for name, (lat, lon, want) in CASES.items():
        c = b.new_context(viewport={"width": 390, "height": 760}, permissions=["geolocation"], geolocation={"latitude": lat, "longitude": lon})
        g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
        g.goto(url, wait_until="domcontentloaded"); g.wait_for_timeout(700)
        live = "live GPS" in g.inner_text("#fix")
        g.click("#b2"); g.wait_for_timeout(200); got = g.inner_text("#p h2")
        g.click("#c3"); ended = g.inner_text("#p h2") == "Where to next?"
        ok = live and got == want and ended and not errs; bad += not ok
        print("PASS" if ok else "FAIL", name, "->", got, errs or "")
    # every route into these worlds goes through the portal, not round the side of it
    for w, x, y in [("Super Nintendo World", 644, 905), ("Dark Universe", 418, 706), ("Isle of Berk", 820, 760), ("Ministry of Magic", 647, 498)]:
        r = g.evaluate("""([w,x,y])=>{const t=__t,o=[];for(const a of t.P.filter(p=>p.w!==w))for(const z of t.P.filter(p=>p.w===w)){
          const q=t.path(a.c,z.c);if(!q.some(p=>Math.hypot(p[0]-x,p[1]-y)<9))o.push(a.n+' > '+z.n)}return o}""", [w, x, y])
        bad += bool(r)
        print("FAIL" if r else "PASS", "routes go in the portal:", w, r[:3] or "")
    # the other two parks: opens on the right map by itself, finds the nearest restroom, uses the gates
    for name, (lat, lon, want) in {
        "Universal Studios, New York": (28.4764, -81.4688, None),
        "Universal Studios, Springfield": (28.4790, -81.4680, "Restroom by Bumblebee Man Taco Truck"),
        "Islands, Hogsmeade": (28.4726, -81.4730, "Restroom by Hog's Head"),
        "Islands, Port of Entry": (28.4720, -81.4692, "Restroom by Backwater Bar"),
    }.items():
        c = b.new_context(viewport={"width": 390, "height": 760}, permissions=["geolocation"], geolocation={"latitude": lat, "longitude": lon})
        g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
        g.goto(url); g.wait_for_timeout(1500)
        live = "live GPS" in g.inner_text("#fix") and "Studios" in g.inner_text("#h")
        g.click("#b2"); g.wait_for_timeout(200); got = g.inner_text("#p h2")
        ok = live and (not want or got == want) and got.startswith("Restroom") and not errs; bad += not ok
        print("PASS" if ok else "FAIL", name, "->", got, errs or "")
    r = g.evaluate("""()=>{const t=__t,o=[],by=t.by,A=t.P[0];
      for(const p of t.P){const d=t.dist(A.c,p.c);if(!(d<9000))o.push('unreachable '+p.n)}
      for(const a of t.P.filter(p=>p.p==='USF'&&p.k==='Ride'))for(const z of t.P.filter(p=>p.p==='IOA'&&p.k==='Ride')){
        const s=t.steps(t.path(a.c,z.c),z).map(e=>e.t).join('|');if(!/out through the Universal Studios gates.*in through the Islands/.test(s))o.push(a.n+' > '+z.n)}
      for(const n of ['Mystic','Sugrue','Thunder Falls','Animal Actors','Supercharged','Poseidon'])if(t.P.some(p=>p.n.includes(n)))o.push('closed: '+n);
      return o}""")
    bad += bool(r); print("FAIL" if r else "PASS", "every place reachable, routes between parks use both gates, no closed places", r[:4] or "")
    g.evaluate("()=>{__t.S.stops=[];__t.go()}"); g.click("#b3"); g.wait_for_timeout(1200)
    ok = "Epic" in g.inner_text("#h"); bad += not ok
    print("PASS" if ok else "FAIL", "switching by hand to Epic Universe sticks")
raise SystemExit(bad)
