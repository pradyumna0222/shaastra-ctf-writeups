# Maze_puzzle

- **Category:** misc
- **Points:** 82
- **CTF:** Shaastra
- **Author:** K Teja

## Challenge

> You wake up inside a dark labyrinth with no map and no binary—only a live terminal to the server.
> Navigate step by step using w, s, a, and d, and pay close attention to every response you get back.
> Some directions are blocked by walls, others let you move forward and backtrack, and certain
> wrong turns will end your run on the spot. Find a safe route to the exit to claim the flag.
>
> `nc 34.100.195.217 5002`

**Files given:** none, only a netcat service.

## TL;DR

The server acts as an oracle for every move: it answers with a wall, a successful move, or a trap that closes the connection. A depth-first search over grid coordinates, which backtracks with the opposite move and reconnects and replays the current path after each trap, maps the maze and finds the exit route `ddssssddddddssddddssssss`.

## Solution

### 1. Read the challenge

The challenge provides no files, only a live service. The description states the controls (`w`, `a`, `s`, `d`) and warns that some wrong turns end the run immediately. Backtracking is explicitly allowed, which makes a systematic search practical.

![step](img/01-challenge.png)

```
nc 34.100.195.217 5002
```

### 2. Probe the service manually

Connecting and trying each direction shows three kinds of response:

- `Blocked by a wall.`: the move is rejected and the position is unchanged.
- `Moved. (exits: N)`: the move succeeds, and `N` is the number of open neighbours of the new cell.
- `You're trapped!`: the move leads into a trap and the server closes the connection.

From the start cell (`exits: 1`), `w`, `a` and `s` are walls and only `d` is open. Every move is therefore an oracle query that reveals whether the neighbouring cell is open.

![step](img/02-recon.png)

```
nc 34.100.195.217 5002
```

### 3. Explore the maze with DFS

The solver tracks its position as `(x, y)` coordinates and runs a depth-first search. For each direction it skips cells it has already visited, sends the move, and acts on the reply:

- **Blocked:** try the next direction.
- **Moved:** push the move onto the path, recurse, and on return send the opposite move (`w`/`s`, `a`/`d`) to step back.
- **Trapped (connection closed):** log the event, mark the cell as visited so it is never entered again, open a new connection, and replay the current path to return to the same cell.

The event log records six trap cells found during the search before the exit is reached:

```
ddssa+a: You're trapped!
ddssssssaassssddwwddw+w: You're trapped!
ddssssssaassssddssa+a: You're trapped!
ddssssssaassssddddddddssddwww+w: You're trapped!
ddssssddwwwwddssddww+a: You're trapped!
ddssssddddddssddwwwwwwddsss+s: You're trapped!
ddssssddddddssddddsssss+s: Exit reached! Flag: Shaastra{...}
```

![step](img/03-dfs-events.png)

```
python3 -I solve/solve.py writeup/out/events.txt
```

### 4. Verify the route

Sending the winning route `ddssssddddddssddddssssss` on a fresh connection reaches the exit with no detours and returns the flag, which confirms the result.

![step](img/04-flag.png)

```
python3 -c "
import socket, time
s = socket.create_connection(('34.100.195.217', 5002), timeout=5)
s.send(b''.join(c.encode() + b'\n' for c in 'ddssssddddddssddddssssss'))
time.sleep(4); s.settimeout(2); b = b''
try:
    while (d := s.recv(4096)): b += d
except Exception: pass
print(b.decode())" | tail -6
```

### 5. The solver

The complete DFS solver appears in the next section.

![step](img/05-solve.png)

```
python3 -I solve/solve.py writeup/out/events.txt
```

## Exploit / solve script

```python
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
```

## Flag

```
Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

## Takeaways

- An interactive service that reports the result of every action works as an oracle. A blind maze can be mapped completely by systematic search.
- Tracking absolute coordinates and a visited set stops the search from looping and from re-entering known traps.
- When a wrong move ends the session, reconnecting and replaying a known-safe prefix restores state cheaply, so destructive cells cost one reconnect rather than a full restart.
- Backtracking with the opposite move keeps a single connection alive through most of the search, so very few reconnects are needed.
