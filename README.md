# tiny-checkers entry: 4 KB checkers engine

Entry for make.fun bounty `tiny-checkers-01-run-20261201` (built with an AI
coding agent; transcripts bundled with the submission).

`main.py` is the whole engine (packed with make.fun's compress): English
draughts, negamax alpha-beta with a transposition table, iterative deepening
under a fixed per-move node budget (deterministic, no wall clock in search),
incremental zobrist hashing and an incremental material + piece-square
evaluation. Built for Python 3.13, standard library only.
