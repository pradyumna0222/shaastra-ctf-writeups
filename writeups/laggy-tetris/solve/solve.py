# Laggy Tetris: crack xorshift128+ from leaked scores, plan a 50-line game offline, submit once.
import sys, json, time, urllib.request
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from engine import replay, WINDOW_MS
from crack import crack
from plan import plan
URL = sys.argv[1] if len(sys.argv) > 1 else "http://34.100.195.217:8081"
def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try: return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e: return json.load(e)
st = post("/api/start", {})
tok = st["token"]; issued = int(tok.split(".")[1])
print("[*] token", tok[:40], "... scores", st["scores"])
a, b = crack(st["scores"], st["deal"])
print("[+] RNG state recovered:", hex(a), hex(b), "(deal verified)")
wins, _ = plan(a, b)
g = replay(a, b, wins)
print("[+] plan:", len(wins), "windows, local replay ->", g.status, g.lines, "lines,", g.locked, "pieces")
wait = (len(wins) * WINDOW_MS - 500 + 300 - (time.time()*1000 - issued)) / 1000
print(f"[*] waiting {wait:.1f}s for the lag windows to flush"); time.sleep(max(0, wait))
r = post("/api/play", {"token": tok, "windows": wins})
r.pop("board", None)
print("[+] server:", json.dumps(r))
