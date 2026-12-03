# tiny-checkers entry: 4 KB checkers engine

Entry for make.fun bounty `tiny-checkers-01-run-20261201` (built with an AI
coding agent; transcripts bundled with the submission).

This is a 4KB packed Python checkers engine (English draughts, OpenSpiel dialect)
built for the make.fun tiny-checkers bounty. It features negamax alpha-beta search
with a transposition table, killer moves, and history ordering. The search is
deterministic with a fixed node budget per move, no wall clock. It includes
compulsory multi-jump captures and crowning ends the move. The engine is built
for Python 3.13, using only the standard library.
