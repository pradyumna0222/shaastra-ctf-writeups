import socket, sys
HOST, PORT = '34.100.195.217', 5002
D = {'w': (0, -1), 's': (0, 1), 'a': (-1, 0), 'd': (1, 0)}
OPP = {'w': 's', 's': 'w', 'a': 'd', 'd': 'a'}

class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10)
        self.buf = b''
        self.read()
    def read(self):
        while b'Move> ' not in self.buf:
            d = self.s.recv(4096)
            if not d:
                out, self.buf = self.buf, b''
                return out.decode(errors='replace'), True
            self.buf += d
        out, _, self.buf = self.buf.partition(b'Move> ')
        return out.decode(errors='replace'), False
    def move(self, c):
        self.s.send(c.encode() + b'\n')
        return self.read()

def connect(path):
    c = Conn()
    for m in path:
        c.move(m)
    return c

visited = {(0, 0)}
bad = set()   # (pos, dir) that kills or blocks
path = []
pos = (0, 0)
conn = connect(path)
log = open(sys.argv[1] if len(sys.argv) > 1 else '/dev/null', 'w')

def dfs():
    global pos, conn
    for m in 'wasd':
        nxt = (pos[0] + D[m][0], pos[1] + D[m][1])
        if nxt in visited:
            continue
        out, closed = conn.move(m)
        line = out.strip()
        if 'Blocked' in line:
            continue
        if closed or 'Moved' not in line:
            print(f'{"".join(path)}+{m}: {line}', file=log, flush=True)
            if 'Shaastra{' in line:
                print('PATH', ''.join(path) + m); print(line); return True
            visited.add(nxt)
            conn = connect(path)  # died: reconnect and replay
            continue
        visited.add(nxt); path.append(m); pos = nxt
        if dfs():
            return True
        conn.move(OPP[m]); path.pop(); pos = (pos[0] - D[m][0], pos[1] - D[m][1])
    return False

dfs()
