import json, os, sys, urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL")
FN = "abcdefgh"
RANKS = []
FILES = []
SQ = {}
IDX = []
for r in range(1, 9):
    fl = (0, 2, 4, 6) if r % 2 else (1, 3, 5, 7)
    for k, f in enumerate(fl):
        SQ[(r, f)] = (r-1)*4+k
        IDX.append((r, f))
NB = [dict() for _ in range(32)]
JP = [dict() for _ in range(32)]
MID = {}
for i in range(32):
    r, f = IDX[i]
    for dr in (-1, 1):
        for df in (-1, 1):
            p = (r+dr, f+df)
            if p in SQ:
                j = SQ[p]
                NB[i][j] = (dr, df)
                q = SQ.get((r+2*dr, f+2*df), -1)
                JP[i][j] = q
                if q >= 0:
                    MID[(i, q)] = j
NAMES = [FN[f]+str(r) for r, f in IDX]
MD = (0, 1)
FWD = ((1, -1), (1, 1)), ((-1, -1), (-1, 1))
ALLDIR = ((1, -1), (1, 1), (-1, -1), (-1, 1))
PVAL = [0]*32
for i in range(32):
    r, f = IDX[i]
    PVAL[i] = 100 + (r-1)*2 + (4 if r == 4 else 0)
KW = [0]*32
for i in range(32):
    r, f = IDX[i]
    KW[i] = 150 + 8 - abs(4-f)*2 - abs(4-r)*2
# zobrist (fixed constants via xorshift)
def zs(a):
    a ^= a << 13; a ^= a >> 7; a ^= a << 17
    return a & 0xFFFFFFFFFFFFFFFF
ZT = [[0]*4 for _ in range(32)]
z = 12345
for i in range(32):
    for pi in range(4):
        z = zs(z); ZT[i][pi] = z
ZSIDE = zs(z)

def h0(board):
    h = 0
    for i, c in enumerate(board):
        if c != ".":
            h ^= ZT[i][".bBwW".index(c)-1]
    return h

def s0(board):
    s = 0
    for i, c in enumerate(board):
        if c == "b":
            s += PVAL[i]
        elif c == "B":
            s += KW[i]
        elif c == "w":
            s -= PVAL[31-i]
        elif c == "W":
            s -= KW[31-i]
    return s

B = []
H = 0
SC = 0

def gen(side):
    caps = []
    enemy = "wW" if side == 0 else "bB"
    own = "bB" if side == 0 else "wW"
    for i in range(32):
        p = B[i]
        if p not in own:
            continue
        dirs = ALLDIR if p in "BW" else FWD[side]
        for j, d in NB[i].items():
            if p not in "BW" and d not in dirs:
                continue
            q = JP[i][j]
            if q >= 0 and B[j] in enemy and B[q] == ".":
                jp = B[j]
                seq = [i, q]
                B[i] = "."
                B[j] = "."
                if p in "bw" and (side == 0 and IDX[q][0] == 8 or side == 1 and IDX[q][0] == 1):
                    B[q] = "B" if side == 0 else "W"
                    caps.append(tuple(seq))
                else:
                    B[q] = p
                    if not jch(q, p, side, seq, caps):
                        caps.append(tuple(seq))
                B[q] = "."
                B[j] = jp
                B[i] = p
    if caps:
        return caps
    mv = []
    for i in range(32):
        p = B[i]
        if p not in own:
            continue
        dirs = ALLDIR if p in "BW" else FWD[side]
        for j, d in NB[i].items():
            if B[j] == "." and (p in "BW" or d in dirs):
                mv.append((i, j))
    return mv

def jch(p, pc, side, seq, caps):
    found = False
    dirs = ALLDIR if pc in "BW" else FWD[side]
    enemy = "wW" if side == 0 else "bB"
    for j, d in NB[p].items():
        if pc not in "BW" and d not in dirs:
            continue
        q = JP[p][j]
        if q >= 0 and B[j] in enemy and B[q] == ".":
            found = True
            jp = B[j]
            B[p] = "."
            B[j] = "."
            s2 = seq+[q]
            if pc in "bw" and (side == 0 and IDX[q][0] == 8 or side == 1 and IDX[q][0] == 1):
                B[q] = "B" if side == 0 else "W"
                caps.append(tuple(s2))
            else:
                B[q] = pc
                if not jch(q, pc, side, s2, caps):
                    caps.append(tuple(s2))
            B[q] = "."
            B[j] = jp
            B[p] = pc
    return found

def V(p, sq):
    if p == "b":
        return PVAL[sq]
    if p == "B":
        return KW[sq]
    if p == "w":
        return -PVAL[31-sq]
    return -KW[31-sq]

def play(side, mv):
    global H, SC
    H0, SC0 = H, SC
    p = B[mv[0]]
    H ^= ZT[mv[0]]["bBwW".index(p)-1]
    SC -= V(p, mv[0])
    B[mv[0]] = "."
    rm = []
    for a, z in zip(mv, mv[1:]):
        if (a, z) not in MID:
            continue
        m2 = MID[(a, z)]
        jp = B[m2]
        rm.append((m2, jp))
        H ^= ZT[m2]["bBwW".index(jp)-1]
        SC -= V(jp, m2)
        B[m2] = "."
    end = mv[-1]
    if p in "bw" and (side == 0 and IDX[end][0] == 8 or side == 1 and IDX[end][0] == 1):
        np_ = "B" if side == 0 else "W"
        crow = True
    else:
        np_ = p
        crow = False
    B[end] = np_
    H ^= ZT[end]["bBwW".index(np_)-1]
    SC += V(np_, end)
    H ^= ZSIDE
    return (mv, p, rm, crow, H0, SC0)

def undo(u, side):
    global H, SC
    mv, p, rm, crow, H0, SC0 = u
    B[mv[-1]] = "."
    for s2, jp in rm:
        B[s2] = jp
    B[mv[0]] = p
    H, SC = H0, SC0

NODES = 0
CAP = 0
TT = {}

def search(side, depth, alpha, beta):
    global NODES
    NODES += 1
    key = (H, side)
    e = TT.get(key)
    ttm = None
    if e is not None:
        if e[0] >= depth:
            return e[1]
        ttm = e[2]
    mv = gen(side)
    if not mv:
        return -100000
    if len(mv) > 1:
        if ttm is not None:
            mv.sort(key=lambda m2: m2 != ttm)
        else:
            mv.sort(key=lambda m2: len(m2))
    best = -99999
    bm = mv[0]
    for m2 in mv:
        u = play(side, m2)
        if depth <= 1 and len(m2) == 2 and NODES < CAP:
            v = -(SC if side == 0 else -SC)
        else:
            v = -search(1-side, depth-1, -beta, -alpha)
        undo(u, side)
        if v > best:
            best = v
            bm = m2
        if v > alpha:
            alpha = v
            if alpha >= beta:
                break
        if NODES >= CAP:
            break
    TT[key] = (depth, best, bm)
    return best

def pick(side, legal, cap):
    global NODES, CAP
    byn = {}
    for m2 in gen(side):
        byn["".join(NAMES[x] for x in m2)] = m2
    best = legal[0]
    bv = -99999
    for depth in range(1, 30):
        NODES = 0
        CAP = cap
        cur = None
        curv = -99999
        alpha = -99999
        order = []
        if best in byn:
            order.append(byn[best])
        rest = [x for k, x in byn.items() if x != byn.get(best)]
        order += sorted(rest, key=lambda m2: len(m2))
        for m2 in order:
            u = play(side, m2)
            v = -search(1-side, depth-1, -99999, -alpha)
            undo(u, side)
            if v > curv:
                curv, cur = v, m2
            alpha = max(alpha, v)
            if NODES >= cap:
                break
        if cur is not None and NODES < cap:
            best, bv = "".join(NAMES[x] for x in cur), curv
        if NODES >= cap:
            break
    return best

def main():
    global B, H, SC
    if not ENV:
        sys.exit("MAKEFUN_ENV_URL is not set")
    def post(path, body):
        req = urllib.request.Request(ENV+path, data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
        with urllib.request.urlopen(req) as res:
            return json.load(res)
    ngame = 0
    while True:
        g = post("/game", {})
        if g.get("status") == "done":
            break
        TT.clear()
        while g.get("status") == "your_move":
            fld = g["position"].split()
            B = list(fld[0])
            H = h0(B)
            SC = s0(B)
            side = 0 if fld[1] == "b" else 1
            cap = 1400 if ngame < 16 else 900
            mv = pick(side, g["legal_moves"], cap)
            g = post("/move", {"game": g["game"], "move": mv})
            if g.get("status") == "over":
                break
        if g.get("status") == "done" or g.get("next_game") is None:
            break
        ngame += 1

main()
