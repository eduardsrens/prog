"""5-rindu Tic-Tac-Toe (Gomoku 15x15, Swap2) bots.

Laukums ir plakans masīvs ar 4 rūtiņu "sienas" malu. Katrai rūtiņai un
virzienam tiek uzturēta 8 kaimiņu atslēga (bāze 4), ko pēc gājiena atjauno
inkrementāli; pēc tās tabulā uzreiz zināma forma, ko radītu figūra šajā
rūtiņā (piecinieks, atvērts četrinieks, ..., divnieks).

Gājiena izvēle: uzvara ar 1 gājienu -> bloķēt pretinieka pieciniekus ->
VCF (uzvara ar nepārtrauktiem četriniekiem) -> pretinieka VCF atspēkošana ->
iteratīvi padziļināta alpha-beta ar draudu apstrādi un forsētu gājienu
pagarināšanu. Ievades `board` netiek mainīts; laiks tiek kontrolēts katrā mezglā.
"""

import random
import time
from itertools import product

BOT_NAME = "Artur Litvinov"
TIME_LIMIT = 0.45       # turnīra limits 1.0 s; atstājam rezervi
SWAP_TIME_LIMIT = 0.35
O_MARGIN = 500          # O izvēlas tikai ar skaidru priekšrocību (kalibrēts ar pašspēli)

N, PAD = 15, 4
W = N + 2 * PAD
SIZE = W * W
WALL = 3
DIRS = (1, W, W + 1, W - 1)
OFFS = (-4, -3, -2, -1, 1, 2, 3, 4)
NONE, TWO, OPEN_TWO, THREE, OPEN_THREE, FOUR, OPEN_FOUR, FIVE = range(8)
WIN, INF = 10 ** 9, 2 * 10 ** 9
S_FIVE, S_LIVE4 = 10 ** 7, 10 ** 6
MAX_PLY, VCF_DEPTH, EVAL_Q, ROOT_WIDTH, NODE_WIDTH = 40, 12, 0.85, 14, 9

CELLS = tuple((r + PAD) * W + c + PAD for r in range(N) for c in range(N))
CENTER = CELLS[7 * N + 7]
WEIGHT = tuple(4 ** (7 - j) for j in range(8))
# Šūnai x = c - o*d jaunā figūra c atrodas nobīdē o -> atslēgas cipars ar svaru WEIGHT[j].
UPD = tuple(tuple((-o * d, WEIGHT[j]) for j, o in enumerate(OFFS)) for d in DIRS)
NEAR = tuple(dr * W + dc for dr in range(-2, 3) for dc in range(-2, 3) if dr or dc)


def _shape_tables():
    """SH[p][virziens][atslēga] = forma << 3*virziens (4 virzieni -> 12 bitu indekss)."""
    memo = {}

    def run(w):
        n, i = 1, 3
        while i >= 0 and w[i] == 1:
            n, i = n + 1, i - 1
        i = 5
        while i < 9 and w[i] == 1:
            n, i = n + 1, i + 1
        return n

    def classify(w):  # w: 9 rūtiņas (0 tukšs, 1 savs, 2 bloķēts), centrā savs
        if w in memo:
            return memo[w]
        nxt = [w[:e] + (1,) + w[e + 1:] for e in range(9) if w[e] == 0]
        wins = sum(run(v) >= 5 for v in nxt)
        if run(w) >= 5:
            res = FIVE
        elif wins:
            res = OPEN_FOUR if wins >= 2 else FOUR
        else:
            up = {OPEN_FOUR: OPEN_THREE, FOUR: THREE, OPEN_THREE: OPEN_TWO, THREE: TWO}
            res = max([up.get(classify(v), NONE) for v in nxt] + [NONE])
        memo[w] = res
        return res

    tables = [None]
    for code in ((0, 1, 2, 2), (0, 2, 1, 2)):  # rūtiņas vērtība -> kods spēlētājam X / O
        base = [classify(tuple(code[v] for v in d[:4]) + (1,) + tuple(code[v] for v in d[4:]))
                for d in product(range(4), repeat=8)]
        tables.append(tuple([s << 3 * di for s in base] for di in range(4)))
    return tables


def _combo_tables():
    """Rūtiņas vērtība pēc 4 virzienu formām: kombinācijas (4-4, 4-3, 3-3) + summa."""
    val = (0, 6, 35, 45, 420, 480, 0, 0)
    combo, ecombo, maxs = [], [], []
    for k in range(4096):
        s = [(k >> 3 * i) & 7 for i in range(4)]
        if FIVE in s:
            v = S_FIVE
        elif OPEN_FOUR in s or s.count(FOUR) >= 2:
            v = S_LIVE4
        elif FOUR in s and OPEN_THREE in s:
            v = 200_000
        elif s.count(OPEN_THREE) >= 2:
            v = 50_000
        else:
            v = sum(val[x] for x in s)
        combo.append(v)
        ecombo.append(min(v, 3000))
        maxs.append(max(s))
    return combo, ecombo, maxs


SH = _shape_tables()
COMBO, ECOMBO, MAXS = _combo_tables()
_rng = random.Random(20261206)
ZOBRIST = (None, [_rng.getrandbits(64) for _ in range(SIZE)], [_rng.getrandbits(64) for _ in range(SIZE)])


class Timeout(Exception):
    pass


class Game:
    def __init__(self, board):
        sym = {"_": 0, "X": 1, "O": 2}
        b = self.b = [WALL] * SIZE
        for r, row in enumerate(board):
            for c, v in enumerate(row):
                b[CELLS[r * N + c]] = sym.get(v, WALL)
        self.rk = [[0] * SIZE for _ in DIRS]
        for rk, d in zip(self.rk, DIRS):
            for c in CELLS:
                rk[c] = sum(b[c + o * d] * w for o, w in zip(OFFS, WEIGHT))
        self.near = [0] * SIZE
        self.h = 0
        self.stack = []
        for c in CELLS:
            if b[c] in (1, 2):
                self.h ^= ZOBRIST[b[c]][c]
                for o in NEAR:
                    self.near[c + o] += 1

    def make(self, c, p):
        self.b[c] = p
        for rk, upd in zip(self.rk, UPD):
            for step, w in upd:
                rk[c + step] += p * w
        near = self.near
        for o in NEAR:
            near[c + o] += 1
        self.h ^= ZOBRIST[p][c]
        self.stack.append((c, p))

    def undo(self):
        c, p = self.stack.pop()
        self.b[c] = 0
        for rk, upd in zip(self.rk, UPD):
            for step, w in upd:
                rk[c + step] -= p * w
        near = self.near
        for o in NEAR:
            near[c + o] -= 1
        self.h ^= ZOBRIST[p][c]

    def rollback(self, n):
        while len(self.stack) > n:
            self.undo()

    def gen(self, p):
        """Kandidāti (tukšas rūtiņas līdz 2 attālumā no figūrām): (c, kp, kq)."""
        b, near = self.b, self.near
        r0, r1, r2, r3 = self.rk
        P0, P1, P2, P3 = SH[p]
        Q0, Q1, Q2, Q3 = SH[3 - p]
        return [(c, P0[r0[c]] | P1[r1[c]] | P2[r2[c]] | P3[r3[c]],
                 Q0[r0[c]] | Q1[r1[c]] | Q2[r2[c]] | Q3[r3[c]])
                for c in CELLS if near[c] and not b[c]]

    def scan(self, p, width, ply):
        """Viena caurskate: (gala_vērtība | None, gājieni, forsēts, novērtējums).

        width=0 nozīmē lapu: gājienu saraksts netiek veidots, ja nav forsēta bloka.
        """
        b, near = self.b, self.near
        r0, r1, r2, r3 = self.rk
        P0, P1, P2, P3 = SH[p]
        Q0, Q1, Q2, Q3 = SH[3 - p]
        ep = eq = q_fives = 0
        q_five = None
        p_live = q_live = False
        rows = []
        for c in CELLS:
            if near[c] and not b[c]:
                a0, a1, a2, a3 = r0[c], r1[c], r2[c], r3[c]
                kp = P0[a0] | P1[a1] | P2[a2] | P3[a3]
                sp = COMBO[kp]
                if sp >= S_FIVE:
                    return WIN - ply, [c], True, 0
                kq = Q0[a0] | Q1[a1] | Q2[a2] | Q3[a3]
                sq = COMBO[kq]
                if sq >= S_FIVE:
                    q_fives += 1
                    q_five = c
                elif sq >= S_LIVE4:
                    q_live = True
                if sp >= S_LIVE4:
                    p_live = c
                ep += ECOMBO[kp]
                eq += ECOMBO[kq]
                if width:
                    rows.append((sp + sq, c, kp, kq))
        ev = ep - EVAL_Q * eq
        if q_fives:  # 2+ pretinieka piecinieki = zaudējums, 1 = jābloķē
            return (-(WIN - ply - 1) if q_fives > 1 else None), [q_five], True, ev
        if p_live is not False:
            return WIN - ply - 2, [p_live], True, ev
        if not width:
            return ev, None, False, ev
        rows.sort(reverse=True)
        if q_live:  # pretiniekam atvērts trijnieks: aizsardzība vai savs četrinieks
            moves = [c for _, c, kp, kq in rows if MAXS[kp] >= FOUR or MAXS[kq] >= FOUR]
            if moves:
                return None, moves[:width + 4], False, ev
        return None, [r[1] for r in rows[:width]], False, ev

    def five_cell_near(self, c, p):
        """Rūtiņa uz līnijām caur c, kurā p uzreiz iegūtu piecinieku."""
        b = self.b
        for di, d in enumerate(DIRS):
            rk, sh, five = self.rk[di], SH[p][di], FIVE << 3 * di
            for o in OFFS:
                x = c + o * d
                if not b[x] and sh[rk[x]] == five:
                    return x
        return None


class Engine:
    def __init__(self, game, start, limit):
        self.g = game
        self.deadline = self.cap = start + limit
        self.start, self.limit, self.cpu0, self.nodes = start, limit, time.thread_time(), 0
        self.tt = {}  # pozīcijas hešs -> labākais gājiens (gājienu kārtošanai)

    def tick(self):
        """Laika kontrole. Ja citi pavedieni (piem., uzkārušies pretinieku boti) aizņem
        CPU, mūsu pavediens saņem mazāku daļu, un laika budžets tiek proporcionāli samazināts."""
        now = time.perf_counter()
        if now > self.deadline or now > self.cap:
            raise Timeout
        self.nodes += 1
        if not self.nodes & 127 and now - self.start > 0.05:
            share = (time.thread_time() - self.cpu0) / (now - self.start)
            if share < 0.7:
                self.cap = min(self.cap, self.start + self.limit * max(0.35, share))

    def negamax(self, p, depth, alpha, beta, ply):
        self.tick()
        g = self.g
        width = 0 if depth <= 0 else NODE_WIDTH if ply < 3 else NODE_WIDTH - 2
        value, moves, forced, ev = g.scan(p, width, ply)
        if value is not None:
            return value
        if not moves:  # laukums pilns
            return 0
        if forced:
            if ply >= MAX_PLY:
                return ev
        else:
            depth -= 1  # forsēts bloks netērē dziļumu
        h = g.h
        tm = self.tt.get(h)
        if tm in moves and moves[0] != tm:
            moves.remove(tm)
            moves.insert(0, tm)
        q, best, best_move = 3 - p, -INF, moves[0]
        for m in moves:
            g.make(m, p)
            v = -self.negamax(q, depth, -beta, -alpha, ply + 1)
            g.undo()
            if v > best:
                best, best_move = v, m
                if v > alpha:
                    alpha = v
                    if alpha >= beta:
                        break
        self.tt[h] = best_move
        return best

    def root(self, p, moves):
        g, q, order = self.g, 3 - p, list(moves)
        best_move, best_score = order[0], 0
        if len(order) == 1:
            return best_move, best_score
        base = len(g.stack)
        for depth in range(1, 31):
            alpha, it_best, it_score, scores = -INF, None, -INF, {}
            try:
                for m in order:
                    g.make(m, p)
                    v = scores[m] = -self.negamax(q, depth - 1, -INF, -alpha, 1)
                    g.undo()
                    if v > it_score:
                        it_best, it_score = m, v
                    alpha = max(alpha, v)
            except Timeout:
                g.rollback(base)
                if it_best is not None:  # pilnībā pārbaudīts gājiens no nepabeigtās iterācijas
                    best_move, best_score = it_best, it_score
                break
            best_move, best_score = it_best, it_score
            order.sort(key=scores.get, reverse=True)
            if abs(it_score) >= WIN - 1000:
                break
        return best_move, best_score

    def vcf(self, p, depth, failed):
        """Uzvaroša četrinieku virkne spēlētājam p (pretiniekam nav piecinieka draudu)."""
        self.tick()
        g = self.g
        if g.h in failed:
            return None
        fours = []
        for c, kp, _ in g.gen(p):
            if MAXS[kp] >= FOUR:
                if COMBO[kp] >= S_LIVE4:
                    return c  # piecinieks vai neaizsedzams četrinieks
                fours.append((COMBO[kp], c))
        if depth > 0:
            q = 3 - p
            for _, c in sorted(fours, reverse=True):
                g.make(c, p)
                e = g.five_cell_near(c, p)
                if e is not None:
                    g.make(e, q)  # pretinieka vienīgais bloks
                    if g.five_cell_near(e, q) is None and self.vcf(p, depth - 1, failed) is not None:
                        g.rollback(len(g.stack) - 2)
                        return c
                    g.undo()
                g.undo()
        failed.add(g.h)
        return None

    def run_vcf(self, p, deadline):
        self.deadline = deadline
        base = len(self.g.stack)
        try:
            return self.vcf(p, VCF_DEPTH, set())
        except Timeout:
            self.g.rollback(base)
            return None

    def refutes(self, m, p):
        """Vai gājiens m atspēko pretinieka VCF? (Timeout tiek nodots tālāk.)"""
        g, q, base = self.g, 3 - p, len(self.g.stack)
        try:
            g.make(m, p)
            e = g.five_cell_near(m, p)
            if e is not None:  # mūsu četrinieks: pretiniekam vispirms jābloķē
                g.make(e, q)
                if g.five_cell_near(e, q) is not None:
                    return False
            return self.vcf(q, VCF_DEPTH, set()) is None
        finally:
            g.rollback(base)


def _best(board, p, time_limit):
    """(rūtiņa, novērtējums) spēlētājam p, kurš ir gājienā."""
    start = time.perf_counter()
    g = Game(board)
    value, moves, forced, _ = g.scan(p, ROOT_WIDTH, 0)
    if value is not None or forced:
        return moves[0], value or 0
    if not moves:  # tukšs laukums
        return (CENTER if not g.b[CENTER] else next((c for c in CELLS if not g.b[c]), None)), 0

    eng = Engine(g, start, time_limit)
    win = eng.run_vcf(p, start + time_limit * 0.25)
    if win is not None:
        return win, WIN
    if eng.run_vcf(3 - p, start + time_limit * 0.42) is not None:
        # Pretiniekam ir VCF: paliek tikai gājieni, kas to atspēko.
        pool = moves + [c for c, kp, kq in g.gen(p)
                        if c not in moves and (MAXS[kp] >= FOUR or MAXS[kq] >= THREE)]
        eng.deadline = start + time_limit * 0.7
        defenses = []
        try:
            for m in pool:
                if eng.refutes(m, p):
                    defenses.append(m)
        except Timeout:
            pass
        moves = defenses or moves
    eng.deadline = start + time_limit
    return eng.root(p, moves)


def _fallback(board):
    free = [(r, c) for r in range(N) for c in range(N) if board[r][c] == "_"]
    return min(free, key=lambda rc: abs(rc[0] - 7) + abs(rc[1] - 7), default=(0, 0))


def get_move(board, player):
    try:
        cell, _ = _best(board, 1 if player == "X" else 2, TIME_LIMIT)
        r, c = cell // W - PAD, cell % W - PAD
        if 0 <= r < N and 0 <= c < N and board[r][c] == "_":
            return (r, c)
    except Exception:
        pass
    return _fallback(board)


def swap2_propose(board):
    # Līdzsvarota sākuma pozīcija: paša bota novērtējums no O skatpunkta ~0.
    return [(7, 7, "X"), (7, 9, "X"), (8, 8, "O")]


def _o_is_better(board):
    """O ir gājienā; vai O pozīcija ir skaidri labāka?"""
    try:
        return _best(board, 2, SWAP_TIME_LIMIT)[1] > O_MARGIN
    except Exception:
        return False


def swap2_respond(board):
    return {"action": "TAKE_O" if _o_is_better(board) else "TAKE_X"}


def swap2_final_choice(board):
    return "O" if _o_is_better(board) else "X"


if __name__ == "__main__":
    empty = [["_"] * N for _ in range(N)]
    t = time.perf_counter()
    print(get_move(empty, "X"), f"{time.perf_counter() - t:.3f}s")
