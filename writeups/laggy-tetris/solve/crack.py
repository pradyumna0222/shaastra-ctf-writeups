# Recover xorshift128+ initial state from the 4 leaked "high scores" (out >> 12)
import sys, json, z3
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from engine import Game
def crack(scores, deal):
    a, b = z3.BitVec('a', 64), z3.BitVec('b', 64)
    s = [a, b]; sol = z3.Solver()
    for sc in scores:
        s1, s0 = s[0], s[1]
        s1 = s1 ^ (s1 << 23)
        n1 = s1 ^ s0 ^ z3.LShR(s1, 18) ^ z3.LShR(s0, 5)
        s = [s0, n1]
        sol.add(z3.LShR(n1 + s0, 12) == sc)
    while sol.check() == z3.sat:
        m = sol.model(); A, B = m[a].as_long(), m[b].as_long()
        g = Game(A, B)
        if g.scores == scores and g.deal == deal: return A, B
        sol.add(z3.Or(a != A, b != B))
    return None
if __name__ == '__main__':
    d = json.load(open(sys.argv[1]))
    print(crack(d['scores'], d['deal']))
