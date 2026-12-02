# checkers 4k engine (dev version, packed later)
import json, os, sys, urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL")
FN = "abcdefgh"
NODE_BUDGET = 9000

# square tables: index 0..31 = a1 c1 e1 g1 b2 ... (rank-major from black side)
SQ = {}
IDX = {}
for r in range(1, 9):
    files = (0, 2, 4, 6) if r % 2 else (1, 3, 5, 7)
    for k, f in enumerate(files):
        i = (r - 1) * 4 + k
        SQ[(r, f)] = i
        IDX[i] = (r, f)
N = [dict() for _ in range(32)]      # N[i][(dr,df)] = neighbor index
J = [dict() for _ in range(32)]      # J[i][j] = beyond square for jump over neighbor j of i
for i in range(32):
    r, f = IDX[i]
    for dr in (-1, 1):
        for df in (-1, 1):
            p = (r + dr, f + df)
            if p in SQ:
                N[i][(dr, df)] = SQ[p]
                j = SQ[p]
                q = (r + 2 * dr, f + 2 * df)
                J[i][j] = SQ[q] if q in SQ else -1
# directions a man may move: black +1 rank, white -1
MD = {0: ((1, -1), (1, 1)), 1: ((-1, -1), (-1, 1))}
MID = {}
for i in range(32):
    for j, q in J[i].items():
        if q >= 0:
            MID[(i, q)] = j
NAME = {}
for (r, f), i in SQ.items():
    NAME[i] = FN[f] + str(r)

def nm(seq):
    return "".join(NAME[x] for x in seq)

def gen(board, side):
    """legal moves as tuples of square indices; board: list of 32 chars."""
    fwd = MD[side]
    caps = []
    for i, p in enumerate(board):
        if p in (".", ) or (side == 0) != (p in "bB"):
            continue
        king = p in "BW"
        dirs = ((1, -1), (1, 1), (-1, -1), (-1, 1)) if king else fwd
        for d in dirs:
            j = N[i].get(d)
            if j is None:
                continue
            q = J[i][j]
            enemy = "wW" if side == 0 else "bB"
            if q >= 0 and board[j] in enemy and board[q] == ".":
                b2 = board[:]
                b2[i] = "."
                b2[j] = "."
                end = q
                crowns = False
                # man landing on far rank ends move crowned
                if p in "bw" and (side == 0 and IDX[q][0] == 8 or side == 1 and IDX[q][0] == 1):
                    crowns = True
                    b2[q] = "B" if side == 0 else "W"
                else:
                    b2[q] = p
                seq = [i, q]
                if crowns:
                    caps.append(tuple(seq))
                else:
                    more = jchain(b2, q, p, side, seq, caps)
                    if not more:
                        caps.append(tuple(seq))
    if caps:
        return caps
    mv = []
    for i, p in enumerate(board):
        if p == "." or (side == 0) != (p in "bB"):
            continue
        king = p in "BW"
        dirs = ((1, -1), (1, 1), (-1, -1), (-1, 1)) if king else fwd
        for d in dirs:
            j = N[i].get(d)
            if j is not None and board[j] == ".":
                mv.append((i, j))
    return mv

def jchain(b, p, piece, side, seq, caps):
    found = False
    king = piece in "BW"
    dirs = ((1, -1), (1, 1), (-1, -1), (-1, 1)) if king else MD[side]
    for d in dirs:
        j = N[p].get(d)
        if j is None:
            continue
        q = J[p][j]
        enemy = "bB" if side == 1 else "wW"
        if q >= 0 and b[j] in enemy and b[q] == ".":
            found = True
            b2 = b[:]
            b2[p] = "."
            b2[j] = "."
            s2 = seq + [q]
            if piece in "bw" and (side == 0 and IDX[q][0] == 8 or side == 1 and IDX[q][0] == 1):
                b2[q] = "B" if side == 0 else "W"
                caps.append(tuple(s2))
            else:
                b2[q] = piece
                if not jchain(b2, q, piece, side, s2, caps):
                    caps.append(tuple(s2))
    return found

def play(board, side, mv):
    b = board[:]
    p = b[mv[0]]
    b[mv[0]] = "."
    for a, z in zip(mv, mv[1:]):
        if (a, z) in MID:
            b[MID[(a, z)]] = "."
    end = mv[-1]
    if p in "bw" and (side == 0 and IDX[end][0] == 8 or side == 1 and IDX[end][0] == 1):
        b[end] = "B" if side == 0 else "W"
    else:
        b[end] = p
    return b

def pos_key(board, side):
    v = 0
    for i, c in enumerate(board):
        v |= ".bBwW".index(c) << (2 * i)
    return v * 2 + side

def evaluate(board, side):
    s = 0
    for i, c in enumerate(board):
        if c == ".":
            continue
        r, f = IDX[i]
        adv = r if c in "bB" else 9 - r
        if c == "b":
            s += 100 + adv * 2
        elif c == "B":
            s += 155 + (3 - abs(3.5 - f)) * 2 if False else 155 + 6 - abs(4 - f) * 2
        elif c == "w":
            s -= 100 + (9 - adv) * 2
        else:
            s -= 155 + 6 - abs(4 - f) * 2
    return s if side == 0 else -s

NODES = [0]
TT = {}

def search(board, side, depth, alpha, beta, ncap):
    NODES[0] += 1
    key = pos_key(board, side)
    e = TT.get(key)
    ttmove = None
    if e is not None:
        if e[0] >= depth:
            return e[1]
        ttmove = e[2]
    mv = gen(board, side)
    if not mv:
        return -100000 + 1
    best = -99999
    bm = mv[0]
    if ttmove is not None:
        mv.sort(key=lambda m: m != ttmove)
    else:
        mv.sort(key=lambda m: len(m))
    for m in mv:
        b2 = play(board, side, m)
        if depth <= 1 and len(m) == 2 and NODES[0] < ncap:
            v = -evaluate(b2, 1 - side)
        else:
            v = -search(b2, 1 - side, depth - 1, -beta, -alpha, ncap)
        if v > best:
            best = v
            bm = m
        if v > alpha:
            alpha = v
        if alpha >= beta:
            break
        if NODES[0] >= ncap:
            break
    TT[key] = (depth, best, bm)
    return best

def pick(board, side, legal, budget):
    """choose among env's legal move strings."""
    TT.clear()
    NODES[0] = 0
    byn = {nm(m): m for m in gen(board, side)}
    best_name = legal[0]
    best_v = -99999
    for depth in range(1, 40):
        NODES[0] = 0
        cur = None
        curv = -99999
        mv = sorted(byn.values(), key=lambda m: len(m)) if best_name is None else [byn[best_name]] + sorted(byn.values(), key=lambda m: len(m))
        alpha = -99999
        for m in mv:
            b2 = play(board, side, m)
            v = -search(b2, 1 - side, depth - 1, -99999, -alpha, budget)
            if v > curv:
                curv, cur = v, m
            alpha = max(alpha, v)
            if NODES[0] >= budget:
                break
        if cur is not None and (NODES[0] < budget or curv > best_v):
            best_name, best_v = nm(cur), curv
        if NODES[0] >= budget:
            break
    return best_name

def main():
    if not ENV:
        sys.exit("MAKEFUN_ENV_URL is not set")
    def post(path, body):
        req = urllib.request.Request(ENV + path, data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
        with urllib.request.urlopen(req) as res:
            return json.load(res)

    while True:
        g = post("/game", {})
        if g.get("status") == "done":
            break
        while g.get("status") == "your_move":
            fld = g["position"].split()
            board = list(fld[0])
            side = 0 if fld[1] == "b" else 1
            mv = pick(board, side, g["legal_moves"], NODE_BUDGET)
            g = post("/move", {"game": g["game"], "move": mv})
            if g.get("status") == "over":
                break
        if g.get("status") == "done" or g.get("next_game") is None:
            break

main()
