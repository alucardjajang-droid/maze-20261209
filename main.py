"""64-Maze Blitz: exact shortest-path solver for a batch of grid mazes.

Reads the batch from /input/<id>.in (or $MAKEFUN_INPUT_DIR), writes one
distance per maze to /output/<id>.out (or $MAKEFUN_OUTPUT_DIR).

Design (one sentence): bidirectional BFS over a flat wall-padded grid,
cell-by-cell while the frontiers are narrow and switching to C-speed
big-int bitset BFS once both frontiers are wide, with a Manhattan
shortcut for wall-free mazes.

Why this shape wins: on an open grid a one-sided BFS explores a ball of
radius d, while two-sided explores two balls of radius d/2; on a corridor
the frontier stays one cell wide so the cheap cell loop never pays for a
big-int shift; on a pocket-unreachable maze the small pocket side exhausts
first and the search stops at once. Both phases share one level counter
d that always equals the two frontier levels summed, so the moment the
frontiers touch the answer is d + 1. No dicts, sets or coordinate tuples
anywhere in the hot path: cells are flat integer indices, walls and
visited marks live in one bytearray, and a bitset layer is four big-int
shifts in C.
"""

import os

# Translate table for the whole input: '#' and '\n' become wall (1),
# every other byte becomes open (0). One C-speed pass over the file.
_t = bytearray(256)
_t[35] = 1  # '#'
_t[10] = 1  # '\n'
TR = bytes(_t)

# Translate table for building the bitset open-mask: grid byte 0 -> '1',
# grid byte 1 -> '0' (every other byte maps to '0', a wall, for safety).
_t01 = bytearray(b'0' * 256)
_t01[0] = 49  # '1'
TR01 = bytes(_t01)

PAD = b'\x01' * 121  # one wall row, sliced to the maze stride (max 121)

SMALL = 1600   # mazes with R * (C + 1) <= SMALL go straight to bitset BFS
WIDE = 12      # hand cell BFS over to bitset BFS once both frontiers >= WIDE


def _bits(cells, n):
    """Bitset int with bit (n - 1 - i) set for each flat index i in cells."""
    b = bytearray((n + 7) >> 3)
    for i in cells:
        p = n - 1 - i
        b[p >> 3] |= 1 << (p & 7)
    return int.from_bytes(b, 'little')


def _bitset_bfs(unvis, f, b, stride, d):
    """Alternating bidirectional bitset BFS from level-sum d.

    f/b are the current frontiers (bit p of an int is the flat cell it
    stands for); unvis holds every open cell not yet visited by either
    side. Each half-step expands one side; the moment the new frontier
    touches the other side's current frontier, the two frontier levels
    sum to the shortest path, so the answer is d + 1. A side that runs
    dry means E is unreachable. No per-cell Python loop: one layer is
    four big-int shifts, all in C.
    """
    while True:
        ef = (f << 1) | (f >> 1) | (f << stride) | (f >> stride)
        if ef & b:
            return d + 1
        f = ef & unvis
        if not f:
            return -1
        unvis ^= f
        d += 1
        eb = (b << 1) | (b >> 1) | (b << stride) | (b >> stride)
        if eb & f:
            return d + 1
        b = eb & unvis
        if not b:
            return -1
        unvis ^= b
        d += 1


def _cell_bfs(g, s, e, n, stride):
    """Bidirectional cell BFS on the marked grid; hands over to bitsets.

    g holds 0 open, 1 wall, 2 reached-from-S, 3 reached-from-E. Each loop
    expands the smaller frontier one layer; d counts every expansion, so
    d always equals the two frontier levels summed, and a neighbour
    carrying the other side's mark means the shortest path is d + 1.
    Once both frontiers are wide the cell loop hands over to _bitset_bfs,
    which keeps the same d and the same frontiers.
    """
    g[s] = 2
    g[e] = 3
    qf = [s]
    qb = [e]
    mf = 2
    mb = 3
    d = 0
    while qf and qb:
        if len(qf) > len(qb):
            qf, qb = qb, qf
            mf, mb = mb, mf
        if len(qf) >= WIDE:
            sz = n - 2 * stride
            unvis = int(g[stride:n - stride].translate(TR01), 2)
            f = _bits(qf, sz + stride)
            b = _bits(qb, sz + stride)
            return _bitset_bfs(unvis, f, b, stride, d)
        nf = []
        ap = nf.append
        for u in qf:
            v = u + 1
            gv = g[v]
            if gv == 0:
                g[v] = mf
                ap(v)
            elif gv == mb:
                return d + 1
            v = u - 1
            gv = g[v]
            if gv == 0:
                g[v] = mf
                ap(v)
            elif gv == mb:
                return d + 1
            v = u + stride
            gv = g[v]
            if gv == 0:
                g[v] = mf
                ap(v)
            elif gv == mb:
                return d + 1
            v = u - stride
            gv = g[v]
            if gv == 0:
                g[v] = mf
                ap(v)
            elif gv == mb:
                return d + 1
        qf = nf
        d += 1
    return -1


def solve_maze(rows, r, c):
    """Shortest 4-directional S->E distance for one maze, or -1."""
    stride = c + 1
    raw = b'\n'.join(rows) + b'\n'
    sp = raw.find(b'S')
    ep = raw.find(b'E')
    if raw.find(b'#') < 0:
        # No walls at all: the shortest path is the Manhattan distance.
        rs, cs = divmod(sp, stride)
        re_, ce = divmod(ep, stride)
        return abs(rs - re_) + abs(cs - ce)
    g = bytearray(PAD[:stride])
    g += raw.translate(TR)
    g += PAD[:stride]
    n = len(g)
    sz = r * stride
    if sz <= SMALL:
        # Small maze: straight to alternating bitset BFS. Bit (sz - 1 - i)
        # is flat slice cell i; unvis is every open cell except S and E.
        bs = 1 << (sz - 1 - sp)
        be = 1 << (sz - 1 - ep)
        unvis = int(g[stride:n - stride].translate(TR01), 2) ^ bs ^ be
        return _bitset_bfs(unvis, bs, be, stride, 0)
    return _cell_bfs(g, sp + stride, ep + stride, n, stride)


def solve_all(data):
    lines = data.split(b'\n')
    t = int(lines[0])
    pos = 1
    out = []
    for _ in range(t):
        r, c = lines[pos].split()
        r = int(r)
        c = int(c)
        pos += 1
        out.append(str(solve_maze(lines[pos:pos + r], r, c)))
        pos += r
    return ('\n'.join(out) + '\n').encode()


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    names = sorted(f for f in os.listdir(in_dir) if f.endswith('.in'))
    in_name = names[0]
    in_path = os.path.join(in_dir, in_name)
    with open(in_path, 'rb') as f:
        data = f.read()
    result = solve_all(data)
    if not os.path.isdir(out_dir):
        out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, in_name[:-3] + '.out')
    if result and os.path.abspath(out_path) != os.path.abspath(in_path):
        with open(out_path, 'wb') as f:
            f.write(result)


if __name__ == '__main__':
    main()
