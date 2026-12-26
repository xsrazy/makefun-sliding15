#!/usr/bin/env python3
"""Exact fastest solver for the 15-puzzle (fewest moves per board).

Method: heap A* (tie-break toward larger g) guided by an admissible
heuristic built from precomputed additive (disjoint) pattern databases.

Four different 5+5+5 partitions of the 15 tiles are used:
  B = (1,2,5,6,9)   (3,4,7,8,12)   (10,11,13,14,15)
  C = (1,2,3,5,6)   (4,7,8,11,12)  (9,10,13,14,15)
  S = (1,2,3,6,7)   (4,8,11,12,15) (5,9,10,13,14)
  Q = (1,2,3,4,5)   (6,7,8,9,10)   (11,12,13,14,15)

For each group a pattern database was built offline by 0-1 BFS over the
abstract space (positions of the group's 5 tiles plus the blank),
charging 1 only when a tile of the group moves.  Within one partition
the three groups are disjoint, so their costs add: that sum lower-bounds
the true number of moves.  The stored value per group is the residual
(blank-minimised PDB value minus the group's Manhattan distance) / 2;
the parity of the PDB value matches the Manhattan parity, so this is an
exact integer and the partition bound is MD + 2 * sum(residuals), where
MD is the full Manhattan distance.  For partition C a small blank-aware
correction delta (blank-aware PDB minus blank-minimised PDB, divided by
2, packed 2 bits per entry) is added back, which keeps the bound
admissible because it is still one partition's exact disjoint-PDB sum.
The heuristic is h = MD + 2 * max(resB, resC + deltaC, resS, resQ):
the maximum of admissible bounds is admissible, so h never overshoots.

Exactness: A* expands by f = g + h, keeps the best g known per state
and reopens a state whenever a strictly smaller g is found, and stops
only when the goal state is popped from the heap, so the returned g is
the proven fewest number of moves.  Nodes with f > 60 are pruned only
because every test board is guaranteed solvable within 60 moves, so no
optimal path can pass through them.  Nothing else is pruned, sampled,
or guessed; every answer is proven by the completed search.

Tables ship in tables.txt next to this file: base64 of lzma-compressed
raw bytes holding the 12 residual tables (nibble-packed, low first) for
partitions B, C, S, Q in that order, then the 3 packed 2-bit delta
tables for partition C.
"""

import base64
import heapq
import lzma
import os
import sys

PARTS = (
    ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15)),   # B
    ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),  # C
    ((1, 2, 3, 6, 7), (4, 8, 11, 12, 15), (5, 9, 10, 13, 14)),  # S
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),  # Q
)
DELTA_PART = 1  # partition C carries the blank-aware correction

# MD[t][c]: Manhattan distance of tile t sitting on cell c.
MD = [None] + [
    [abs((t - 1) // 4 - c // 4) + abs((t - 1) % 4 - c % 4) for c in range(16)]
    for t in range(1, 16)
]
ADJ = [
    tuple(
        c + d
        for d in (-4, 4, -1, 1)
        if 0 <= c + d < 16 and abs((c + d) % 4 - c % 4) + abs((c + d) // 4 - c // 4) == 1
    )
    for c in range(16)
]
# MOVES[blank]: (neighbour cell, shift of blank cell, shift of neighbour).
MOVES = [tuple((nb, 4 * blank, 4 * nb) for nb in ADJ[blank]) for blank in range(16)]
GOAL = sum(t << (4 * (t - 1)) for t in range(1, 16))

# PLACE[t]: per partition, (table slot, index shift, partition index).
# A group's table index packs its 5 tile positions as 5 nibbles, first
# tile most significant; sliding tile t between cells a and b xors the
# index with (a ^ b) << shift because a and b differ in one coordinate
# step and the nibble holds the tile's cell.
PLACE = [None] * 16
for _t in range(1, 16):
    _e = []
    for _pi, _part in enumerate(PARTS):
        for _gi, _g in enumerate(_part):
            if _t in _g:
                _e.append((_pi * 3 + _gi, 4 * (4 - _g.index(_t)), _pi))
    PLACE[_t] = tuple(_e)

_LOW = bytes(b & 15 for b in range(256))
_HIGH = bytes(b >> 4 for b in range(256))


def load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
    with open(path, "rb") as fh:
        raw = lzma.decompress(base64.b64decode(fh.read()))
    tables = []
    off = 0
    for _ in range(12):
        packed = raw[off:off + 524288]
        off += 524288
        table = bytearray(1048576)
        table[0::2] = packed.translate(_LOW)
        table[1::2] = packed.translate(_HIGH)
        tables.append(bytes(table))
    delta = []
    for _ in range(3):
        delta.append(raw[off:off + 4194304])
        off += 4194304
    return tables, delta


def make_solver(tables, delta):
    T = tables
    DT = delta
    dpart = DELTA_PART
    base = dpart * 3
    moves = MOVES
    place = PLACE
    md_table = MD
    goal = GOAL

    def solve(board):
        pos = [0] * 16
        state = 0
        md = 0
        for c, t in enumerate(board):
            pos[t] = c
            state |= t << (4 * c)
            if t:
                md += md_table[t][c]
        idx = []
        res = []
        for pi, part in enumerate(PARTS):
            s = 0
            for gi, g in enumerate(part):
                v = 0
                for t in g:
                    v = (v << 4) | pos[t]
                idx.append(v)
                s += T[pi * 3 + gi][v]
            res.append(s)

        def heuristic(md, res, idx, blank):
            m = max(res)
            d = 0
            for gi in range(3):
                k = idx[base + gi] * 16 + blank
                d += (DT[gi][k >> 2] >> ((k & 3) * 2)) & 3
            x = res[dpart] + d
            if x > m:
                m = x
            return md + 2 * m

        blank = pos[0]
        h = heuristic(md, res, idx, blank)
        heap = [(h, 0, state, blank, md, idx, res)]
        best = {state: 0}
        bget = best.get
        push = heapq.heappush
        pop = heapq.heappop
        while heap:
            f, negg, state, blank, md, idx, res = pop(heap)
            g = -negg
            if bget(state, 99) != g:
                continue
            if state == goal:
                return g
            ng = g + 1
            for nb, sb, sn in moves[blank]:
                t = (state >> sn) & 15
                nst = state ^ (t << sb) ^ (t << sn)
                if bget(nst, 99) <= ng:
                    continue
                nidx = idx[:]
                nres = res[:]
                d = blank ^ nb
                for slot, sh, pi in place[t]:
                    o = idx[slot]
                    n = o ^ (d << sh)
                    nidx[slot] = n
                    nres[pi] += T[slot][n] - T[slot][o]
                nmd = md + md_table[t][blank] - md_table[t][nb]
                nf = ng + heuristic(nmd, nres, nidx, nb)
                if nf > 60:
                    continue
                best[nst] = ng
                push(heap, (nf, -ng, nst, nb, nmd, nidx, nres))
        return -1  # unreachable for solvable boards within 60 moves

    return solve


def solve_all(data):
    nums = list(map(int, data.split()))
    boards = [nums[i:i + 16] for i in range(0, len(nums) - 15, 16)]
    if not boards:
        return []
    solve = make_solver(*load_tables())
    return [str(solve(board)) for board in boards]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = []
    if os.path.isdir(in_dir):
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            answers = solve_all(fh.read())
        os.makedirs(out_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w", encoding="utf-8") as fh:
            if answers:
                fh.write("\n".join(answers) + "\n")
    else:
        answers = solve_all(sys.stdin.buffer.read())
        if answers:
            sys.stdout.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
