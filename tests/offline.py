"""Weak-signal check: slow, stalled and no network. Same setup as check.py. Run: python3 tests/offline.py [folder]"""
import functools, http.server, os, sys, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mode = "ok"  # ok, stall (no reply for 12 s), trickle (headers, then the body stalls), down

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if mode == "down": self.close_connection = True; return
        if mode == "stall": time.sleep(12)
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): pass
    def copyfile(self, src, out):
        if mode == "trickle": out.write(src.read(500)); out.flush(); time.sleep(12)
        super().copyfile(src, out)

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=ROOT))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
url, bad = f"http://127.0.0.1:{srv.server_port}/", 0

def check(name, ok, note=""):
    global bad
    bad += not ok
    print("PASS" if ok else "FAIL", name, note)

with sync_playwright() as p:
    exe = os.environ.get("CHROME")
    b = p.chromium.launch(**({"executable_path": exe} if exe else {}))
    c = b.new_context(viewport={"width": 390, "height": 760})
    outside = []
    c.on("request", lambda r: r.url.startswith("http") and not r.url.startswith((url, "https://api.themeparks.wiki/")) and outside.append(r.url))
    c.route(lambda u: not u.startswith(url), lambda r: r.abort())
    g = c.new_page()
    # leftovers on the phone: an old map version, and another site on the same github.io address
    g.goto(url + "manifest.json")
    g.evaluate("""async()=>{for(const n of ['epic-1','other-app'])await(await caches.open(n)).put('./',new Response('<h1>OLD MAP</h1>',{headers:{'content-type':'text/html'}}))}""")
    g.goto(url); g.evaluate("navigator.serviceWorker.ready.then(()=>1)"); g.wait_for_timeout(1000)
    check("nothing loaded from other sites but wait times", not outside, outside[:1] or "")
    keys = g.evaluate("caches.keys()")
    check("old map versions removed, other apps kept", "epic-1" not in keys and "other-app" in keys, keys)
    g.reload(); g.wait_for_timeout(500)
    for mode in ("stall", "trickle", "down"):
        t = time.time()
        try:
            g.goto(url, wait_until="commit", timeout=30000)
            g.wait_for_selector("#p h2", timeout=30000 - 1000 * (time.time() - t))
            s, note = time.time() - t, ""
        except Exception as e: s, note = 99, str(e).splitlines()[0]
        font = g.evaluate("document.fonts.load('700 20px Outfit').then(f=>f.length>0,()=>false)") if s < 6 else None
        check(f"opens within 4 s with network '{mode}'", s < 4 and font, f"{s:.1f} s, font {font} {note}")
    g.click("#b3"); g.wait_for_timeout(1500)
    check("the other parks' map opens with no network", "Studios" in g.inner_text("#h"))
    g.click("#b3"); g.wait_for_timeout(1500)
    mode = "ok"
    # the newest map must still win when the signal is good
    g.goto(url); g.evaluate("(async()=>{const k=(await caches.keys()).filter(k=>k.startsWith('epic-'));for(const n of k)await(await caches.open(n)).put('./',new Response('STALE'))})()")
    g.goto(url); check("good signal shows the newest map", "STALE" not in g.inner_text("body"))
raise SystemExit(bad)
