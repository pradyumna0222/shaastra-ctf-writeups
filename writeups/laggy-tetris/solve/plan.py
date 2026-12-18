# Beam-search planner: packs piece placements into 15 windows of <=64 actions.
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from engine import Game, W, H, MAX_ACT, MAX_WINDOWS

SEQS = []
for rp in ["", "X", "XX", "Z"]:
    for k in range(0, 6):
        SEQS.append(rp + "L"*k + "H")
        if k: SEQS.append(rp + "R"*k + "H")

def evaluate(g):
    b = g.board
    heights = []; holes = 0
    for x in range(W):
        h = 0; seen = False
        for y in range(H):
            if b[y][x]:
                if not seen: h = H - y; seen = True
            elif seen: holes += 1
        heights.append(h)
    agg = sum(heights); bump = sum(abs(heights[i]-heights[i+1]) for i in range(W-1))
    mx = max(heights)
    return -0.51*agg - 0.36*holes*2 - 0.18*bump - (5*(mx-12) if mx > 12 else 0)

class Node:
    __slots__ = ("g", "wins", "cur", "score")

def plan(a, b, beam=40):
    n = Node(); n.g = Game(a, b); n.wins = []; n.cur = ""; n.score = 0
    nodes = [n]
    step = 0
    while True:
        cand = []
        for n in nodes:
            for s in SEQS:
                g = n.g.clone(); cur = n.cur; wins = n.wins
                if len(cur) + len(s) > MAX_ACT:
                    g.end_window(); wins = wins + [cur]; cur = ""
                    if g.status != "playing": continue
                before = g.locked
                for ch in s: g.act(ch)
                if g.status == "lost": continue
                cur2 = cur + s
                if g.status == "won":
                    return wins + [cur2], g
                used = len(wins) * MAX_ACT + len(cur2)
                # progress: lines per action budget used
                sc = evaluate(g) + 3.0*g.lines - 0.08*used
                m = Node(); m.g = g; m.wins = wins; m.cur = cur2; m.score = sc
                cand.append(m)
        if not cand: return None, None
        cand.sort(key=lambda m: -m.score)
        seen = set(); nodes = []
        for m in cand:
            key = (tuple(map(tuple, m.g.board)), len(m.wins), len(m.cur)//8)
            if key in seen: continue
            seen.add(key); nodes.append(m)
            if len(nodes) >= beam: break
        step += 1
        bst = nodes[0]
        if step % 10 == 0:
            print(step, "lines", bst.g.lines, "windows", len(bst.wins), "cur", len(bst.cur), file=sys.stderr)

if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2])
    wins, g = plan(a, b, int(sys.argv[3]) if len(sys.argv) > 3 else 40)
    print(wins)
