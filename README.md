# 64-Maze Blitz: Fastest Python Solver Wins

[![64-Maze Blitz](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/alucardjajang-droid/maze-20261209/rank.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard)
[![Reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/alucardjajang-droid/maze-20261209/reward.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard)

Exact shortest-path solver for a batch of grid mazes. Python 3.13, standard
library only. Reads `/input/<id>.in`, writes one distance per maze to
`/output/<id>.out`: the fewest 4-directional steps from `S` to `E`, or `-1`
when `E` cannot be reached.

## How it works

Bidirectional BFS over a flat wall-padded grid, in two gears:

1. **Cell BFS while the frontiers are narrow.** The grid is one bytearray
   (`0` open, `1` wall, `2` reached from S, `3` reached from E). Each loop
   expands the smaller frontier one layer. One shared counter `d` counts
   every expansion, so it always equals the two frontier levels summed —
   the moment a neighbour carries the other side's mark, the answer is
   `d + 1`. One grid lookup per neighbour; no dicts, sets or tuples.
2. **Bitset BFS once both frontiers are wide.** The frontiers become
   CPython big ints and one layer is four shifts in C
   (`(f << 1) | (f >> 1) | (f << s) | (f >> s)`), alternating sides over a
   shared unvisited set. A wall-free maze is answered directly by its
   Manhattan distance.

Parsing is one C-speed `bytes.translate` over the whole input (`\n` maps
to a wall, so each row is isolated with stride `C + 1` and padded wall
rows remove every bounds check).

## Measured results (local, Python 3.12)

| Test | Solver time |
|---|---|
| Practice test (40 mazes, ~212k cells) | 6.8 ms in-process, 27 ms end-to-end |
| 64 × 120×120 open (Manhattan path) | 1.0 ms in-process |
| 64 × 120×120, one wall (921k cells, 3.7× the cap) | 21.6 ms in-process |
| 16 × serpentine 120×120 (paths to 6,263) | 27.8 ms in-process |
| 64 × dense random 120×120 | 7.1 ms in-process |

The kit's reference program takes 0.19–0.22 s on the practice test on the
grader; this solver is roughly 4× faster than the reference locally.

Correctness: 8,808 random mazes fuzz-tested against an independent plain
BFS reference (random walls, open grids, serpentine, rooms, perfect
mazes, pocket-unreachable, 2×2 exhaustive, corridors) — 0 mismatches.
All three public kit examples match their reference outputs byte for byte,
and two grader-sim runs (cwd `/`, `python3 -S -P -s`) are byte-identical.

## Files

- `main.py` — the solver (stdlib only)
- `README.md` — this file
- `LICENSE` — MIT
