# Faithful Python port of engine/src/lib.rs
W, H = 10, 20
WINDOW_MS = 2000; TARGET_LINES = 50; MAX_WINDOWS = 15; MAX_ACT = 64; GARBAGE_EVERY = 2
PIECES = "IJLOSTZ"
M = (1 << 64) - 1

class Rng:
    def __init__(self, a, b):
        self.s = [a, b] if (a, b) != (0, 0) else [1, 2]
    def clone(self):
        r = Rng.__new__(Rng); r.s = list(self.s); return r
    def next(self):
        s1 = self.s[0]; s0 = self.s[1]
        self.s[0] = s0
        s1 ^= (s1 << 23) & M
        self.s[1] = s1 ^ s0 ^ (s1 >> 18) ^ (s0 >> 5)
        return (self.s[1] + s0) & M
    def below(self, n):
        return (((self.next() >> 11) * n) & M) >> 53

BASE = {0: ([(0,1),(1,1),(2,1),(3,1)],4), 1: ([(0,0),(0,1),(1,1),(2,1)],3),
        2: ([(2,0),(0,1),(1,1),(2,1)],3), 3: ([(1,0),(2,0),(1,1),(2,1)],4),
        4: ([(1,0),(2,0),(0,1),(1,1)],3), 5: ([(1,0),(0,1),(1,1),(2,1)],3),
        6: ([(0,0),(1,0),(1,1),(2,1)],3)}
CELLS = {}
for k in range(7):
    for r in range(4):
        c, n = BASE[k]
        c = list(c)
        if k != 3:
            for _ in range(r):
                c = [(n-1-y, x) for (x, y) in c]
        CELLS[(k, r)] = c

KJ = [[(0,0),(-1,0),(-1,1),(0,-2),(-1,-2)],[(0,0),(1,0),(1,1),(0,-2),(1,-2)],
      [(0,0),(1,0),(1,-1),(0,2),(1,2)],[(0,0),(1,0),(1,-1),(0,2),(1,2)],
      [(0,0),(1,0),(1,1),(0,-2),(1,-2)],[(0,0),(-1,0),(-1,1),(0,-2),(-1,-2)],
      [(0,0),(-1,0),(-1,-1),(0,2),(-1,2)],[(0,0),(-1,0),(-1,-1),(0,2),(-1,2)]]
KI = [[(0,0),(-2,0),(1,0),(-2,-1),(1,2)],[(0,0),(-1,0),(2,0),(-1,2),(2,-1)],
      [(0,0),(-1,0),(2,0),(-1,2),(2,-1)],[(0,0),(2,0),(-1,0),(2,1),(-1,-2)],
      [(0,0),(2,0),(-1,0),(2,1),(-1,-2)],[(0,0),(1,0),(-2,0),(1,-2),(-2,1)],
      [(0,0),(1,0),(-2,0),(1,-2),(-2,1)],[(0,0),(-2,0),(1,0),(-2,-1),(1,2)]]

def bag(rng):
    b = list(range(7))
    for i in range(6, 0, -1):
        j = rng.below(i + 1); b[i], b[j] = b[j], b[i]
    return b

class Game:
    def __init__(self, a=None, b=None):
        if a is None: return
        self.rng = Rng(a, b)
        self.scores = [self.rng.next() >> 12 for _ in range(4)]
        self.queue = []
        for _ in range(6): self.queue += bag(self.rng)
        self.deal = "".join(PIECES[k] for k in self.queue)
        self.board = [[0]*W for _ in range(H)]
        self.lines = 0; self.windows = 0; self.garbage = 0; self.locked = 0
        self.status = "playing"; self.reason = ""
        self.spawn()
    def clone(self):
        g = Game.__new__(Game)
        g.rng = self.rng.clone(); g.queue = list(self.queue)
        g.board = [r[:] for r in self.board]
        g.cur = self.cur; g.lines = self.lines; g.windows = self.windows
        g.garbage = self.garbage; g.locked = self.locked
        g.status = self.status; g.reason = self.reason
        return g
    def spawn(self):
        if not self.queue: self.queue += bag(self.rng)
        k = self.queue.pop(0)
        self.cur = (k, 0, 3, 0)
        if not self.fits(self.cur): self.lose("topout spawn")
    def lose(self, w): self.status = "lost"; self.reason = w
    def fits(self, p):
        k, r, px, py = p
        for cx, cy in CELLS[(k, r)]:
            x, y = px+cx, py+cy
            if x < 0 or x >= W or y < 0 or y >= H or self.board[y][x]: return False
        return True
    def try_move(self, dx, dy):
        k, r, x, y = self.cur
        p = (k, r, x+dx, y+dy)
        if self.fits(p): self.cur = p; return True
        return False
    def rotate(self, cw):
        k, fr, x, y = self.cur
        if k == 3: return
        to = (fr+1) % 4 if cw else (fr+3) % 4
        idx = fr*2 + (0 if cw else 1)
        t = KI if k == 0 else KJ
        for kx, ky in t[idx]:
            p = (k, to, x+kx, y-ky)
            if self.fits(p): self.cur = p; return
    def lock(self):
        self.locked += 1
        k, r, px, py = self.cur
        for cx, cy in CELLS[(k, r)]: self.board[py+cy][px+cx] = k+1
        cleared = 0; y = H-1
        while y >= 0:
            if all(self.board[y]):
                for rr in range(y, 0, -1): self.board[rr] = self.board[rr-1]
                self.board[0] = [0]*W; cleared += 1
            else: y -= 1
        self.lines += cleared
        if self.lines >= TARGET_LINES: self.status = "won"; return
        self.spawn()
    def add_garbage(self):
        hole = self.rng.below(W)
        if any(self.board[0]): self.lose("garbage topout"); return
        self.board = self.board[1:] + [[8 if i != hole else 0 for i in range(W)]]
        self.garbage += 1
        if not self.fits(self.cur):
            k, r, x, y = self.cur
            if self.fits((k, r, x, y-1)): self.cur = (k, r, x, y-1)
            else: self.lose("garbage crush")
    def act(self, ch):
        if self.status != "playing": return
        if ch == 'L': self.try_move(-1, 0)
        elif ch == 'R': self.try_move(1, 0)
        elif ch == 'X': self.rotate(True)
        elif ch == 'Z': self.rotate(False)
        elif ch == 'D': self.try_move(0, 1)
        elif ch == 'H':
            while self.try_move(0, 1): pass
            self.lock()
    def end_window(self):
        if self.status != "playing": return
        if not self.try_move(0, 1):
            self.lock()
            if self.status != "playing": return
        self.windows += 1
        if self.windows % GARBAGE_EVERY == 0:
            self.add_garbage()
            if self.status != "playing": return
        if self.windows >= MAX_WINDOWS: self.lose("timeout")
    def apply_window(self, s):
        for ch in s:
            self.act(ch)
            if self.status != "playing": return
        self.end_window()

def replay(a, b, windows):
    g = Game(a, b)
    for w in windows: g.apply_window(w)
    return g
