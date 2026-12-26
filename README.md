# makefun-sliding15

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/xsrazy/makefun-sliding15/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/xsrazy/makefun-sliding15/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

An exact solver for the 15-puzzle: for every board in the input file it prints the fewest possible number of moves, proven by its own search. The search is heap A* (ties broken toward larger depth) guided by an admissible heuristic built from precomputed additive pattern databases. Four different 5+5+5 partitions of the tiles each give a disjoint-PDB lower bound, stored compactly as residuals over the Manhattan distance; one partition also carries a small blank-aware correction. The heuristic is the maximum of the four bounds, which stays admissible, so when the goal is popped from the heap its depth is the proven optimum. Tables ship in `tables.txt` (base64 of lzma-compressed nibble-packed residuals plus packed 2-bit corrections) and are decoded at startup with the standard library only.

The entry reads the single `/input/<id>.in` file (boards of 16 numbers, one after another) and writes one answer per line to `/output/<id>.out`; run locally without `/input`, it reads boards from standard input and writes answers to standard output.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=vt8phga2&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
