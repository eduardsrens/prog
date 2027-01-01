"""5 rindā (15 x 15, Swap2) bots. Autors: Valters Jansons.

Kā bots domā
------------
1. FIGŪRAS. Katrai brīvai rūtiņai un katram no 4 virzieniem (-, |, \\, /) bots zina, kāda figūra
   rastos, ja tur noliktu akmeni: piecinieks, atvērts četrinieks, četrinieks, atvērts trijnieks...
   To nosaka 8 kaimiņi (4 uz katru pusi). Visas 4^8 kaimiņu kombinācijas ir sarēķinātas tabulā
   LEVEL jau iepriekš, tāpēc spēles laikā figūra ir viena tabulas nolasīšana.
2. PIESPIEDU GĀJIENI. Vispirms: uzvarēt, nobloķēt piecinieku, uztaisīt atvērtu četrinieku.
3. VCF (victory by continuous fours). Virkne, kurā katrs mans gājiens ir četrinieks: pretiniekam
   katru reizi ir tikai viena atbilde, līdz man rodas divi draudi reizē.
4. ALFA-BETA. Ja piespiedu uzvaras nav, bots pārlasa gājienus uz priekšu (negamax ar alfa-beta
   nogriešanu) un padziļina meklēšanu pa vienam solim, līdz beidzas laiks.
5. DROŠĪBA. Gājienus, pēc kuriem pretiniekam ir VCF uzvara, bots izmet.

Laukums iekšēji ir viens garš saraksts ar "sienu" apmali 4 rūtiņu platumā, tāpēc nekad nav jāpārbauda,
vai kaimiņš ir ārpus laukuma. Ieejas `board` netiek mainīts.
"""
import time
from random import Random

BOT_NAME = "Valters Jansons"

N = 15
PAD = 4                      # sienas platums ap laukumu
W = N + 2 * PAD              # iekšējās rindas garums (23)
SIZE = W * W
EMPTY, ME_X, ME_O, WALL = 0, 1, 2, 3
CODE = {"_": EMPTY, "X": ME_X, "O": ME_O}
DIRS = (1, W, W + 1, W - 1)  # pa labi, uz leju, abas diagonāles

THINK_TIME = 0.36            # sekundes gājienam (limits ir 1 s, kritērijs prasa zem 0,5 s)

# Figūru līmeņi: ko iegūst, noliekot akmeni šajā rūtiņā šajā virzienā
NOTHING, ONE, TWO, OPEN2, THREE, OPEN3, FOUR, OPEN4, FIVE = range(9)

# Pozīcijas vērtējums: cik punktu dod brīva rūtiņa, kurā varētu izveidot attiecīgo figūru.
# Skaitļi nav minēti, bet iegūti no datiem: svari.py izspēlē partijas pats pret sevi un ar loģistisko
# regresiju noskaidro, kuras figūras patiešām noved pie uzvaras.
VALUE = (0, 0, 8, 23, 82, 132, 328, 590, 0)
TEMPO = 870                  # priekšrocība tam, kuram ir gājiens
FOUR_THREE, DOUBLE_THREE, ENEMY_FOUR_THREE = 3600, 200, 350   # rūtiņas ar diviem draudiem reizē

# Gājienu kārtošana: jo labāks gājiens pirmais, jo vairāk alfa-beta nogriež
ATTACK = (0, 2, 12, 60, 65, 900, 1000, 40_000, 1_000_000)
DEFEND = (0, 1, 9, 45, 45, 700, 700, 25_000, 500_000)

WIN = 1_000_000
INF = 10 * WIN


# ------------------------------------------------------------------ figūru tabula
def _build_levels():
    """Tabula LEVEL[spēlētājs][kods]. Kods ir 8 kaimiņi 4-ciparu sistēmā (4 pirms un 4 pēc rūtiņas).

    Vispirms izrēķina 3^8 gadījumus (savs / tukšs / bloķēts), tad pārkodē uz X, O un sienu.
    """
    # 5 logi pa 5 rūtiņām, kas iet caur vidējo rūtiņu (vidus = 4. vieta no 9)
    windows = [tuple(i for i in range(s, s + 5) if i != 4) for s in range(5)]
    pow3 = [3 ** i for i in range(8)]
    slot = {i: (3 - i if i < 4 else i - 1) for i in range(9) if i != 4}   # vieta joslā -> kura cipara vieta kodā
    memo = [-1] * 3 ** 8     # 0 = tukšs, 1 = savs, 2 = bloķēts

    def level(state):
        if memo[state] >= 0:
            return memo[state]
        cell = [state // p % 3 for p in pow3]
        wins, open_window = set(), False
        for window in windows:
            marks = [cell[slot[i]] for i in window]
            if 2 in marks:
                continue
            open_window = True
            if marks.count(1) == 4:
                memo[state] = FIVE
                return FIVE
            if marks.count(1) == 3:
                wins.add(window[marks.index(0)])
        if len(wins) >= 2:
            best = OPEN4      # divas vietas, kur pabeigt: nobloķēt abas nevar
        elif wins:
            best = FOUR
        elif not open_window:
            best = NOTHING    # piecinieks šeit vairs nav iespējams
        else:
            # Ja vēl viens akmens dotu līmeni L, tad tagad ir par pakāpi mazāk
            step_down = {OPEN4: OPEN3, FOUR: THREE, OPEN3: OPEN2, THREE: TWO}
            best = ONE
            for i in range(8):
                if cell[i] == 0:
                    best = max(best, step_down.get(level(state + pow3[i]), ONE))
        memo[state] = best
        return best

    tables = [None, [], []]
    for me in (ME_X, ME_O):
        digit = [2, 2, 2, 2]
        digit[EMPTY], digit[me] = 0, 1
        # 4 kaimiņi uz vienu pusi = 256 varianti; abas puses kopā = 65536
        half = [sum(digit[code >> 2 * i & 3] * pow3[i] for i in range(4)) for code in range(256)]
        tables[me] = bytes(level(half[code & 255] + 81 * half[code >> 8]) for code in range(65536))
    return tables


LEVEL = _build_levels()

# Kaimiņa vieta kodā: attālums k "pirms" rūtiņas -> cipars k-1, "pēc" rūtiņas -> cipars k+3
SHIFT_BEFORE = (0, 1, 4, 16, 64)
SHIFT_AFTER = (0, 256, 1024, 4096, 16384)
PLAYERS = ((ME_X, LEVEL[ME_X]), (ME_O, LEVEL[ME_O]))

INSIDE = tuple((r + PAD) * W + c + PAD for r in range(N) for c in range(N))
# NEAR[i]: kuriem kaimiņiem mainās kods, ja rūtiņā i noliek akmeni: (vieta sarakstā codes, kaimiņš, reizinātājs)
NEAR = [()] * SIZE
for _i in INSIDE:
    NEAR[_i] = tuple((d * SIZE + _i + sign * k * step, _i + sign * k * step,
                      (SHIFT_BEFORE if sign > 0 else SHIFT_AFTER)[k])
                     for d, step in enumerate(DIRS) for sign in (1, -1) for k in range(1, 5)
                     if _i + sign * k * step in INSIDE)
CENTER = [0] * SIZE
for _i in INSIDE:
    CENTER[_i] = 14 - abs(_i // W - PAD - 7) - abs(_i % W - PAD - 7)
_random = Random(2026)
HASH = [None] + [[_random.getrandbits(62) for _ in range(SIZE)] for _ in range(2)]   # Zobrista skaitļi


class OutOfTime(Exception):
    """Beidzies laiks: meklēšanu pārtrauc jebkurā dziļumā."""


# ------------------------------------------------------------------ laukums
class Position:
    """Laukums, kas pēc katra gājiena atjauno tikai 32 skartos kaimiņus, nevis visu no jauna."""

    def __init__(self, board):
        self.cells = [WALL] * SIZE
        self.codes = [0] * (4 * SIZE)          # 4 virzieni pēc kārtas vienā sarakstā
        self.value = [0, 0, 0]                                   # pozīcijas punkti X un O
        self.attack = [None, [0] * SIZE, [0] * SIZE]             # katras rūtiņas vērtība uzbrukumam
        self.defend = [None, [0] * SIZE, [0] * SIZE]             # ... un aizsardzībai
        # hot[p][līmenis] = {rūtiņa: cik virzienos}, tikai līmeņiem OPEN3 un augstākiem
        self.hot = [None] + [[{} for _ in range(9)] for _ in range(2)]
        self.hash = 0
        self.stones = 0
        for i in INSIDE:
            self.cells[i] = EMPTY
        for i in INSIDE:
            for d, step in enumerate(DIRS):
                code = 0
                for k in range(1, 5):
                    code += self.cells[i - k * step] * SHIFT_BEFORE[k]
                    code += self.cells[i + k * step] * SHIFT_AFTER[k]
                self.codes[d * SIZE + i] = code
                self._count(i, code, 1)
        for r in range(N):
            for c in range(N):
                if board[r][c] != "_":
                    self.place((r + PAD) * W + c + PAD, CODE[board[r][c]])

    def _count(self, i, code, sign):
        """Pieskaita (sign=1) vai atņem (sign=-1) rūtiņas figūras vienā virzienā."""
        for p in (ME_X, ME_O):
            level = LEVEL[p][code]
            if level:
                self.value[p] += sign * VALUE[level]
                self.attack[p][i] += sign * ATTACK[level]
                self.defend[p][i] += sign * DEFEND[level]
                if level >= OPEN3:
                    group = self.hot[p][level]
                    left = group.get(i, 0) + sign
                    if left:
                        group[i] = left
                    else:
                        del group[i]

    def _update(self, i, change):
        """Rūtiņā i parādījies (change > 0) vai pazudis (change < 0) akmens: pārrēķina kaimiņus."""
        cells, codes, value = self.cells, self.codes, self.value
        for place, j, weight in NEAR[i]:
            old = codes[place]
            codes[place] = new = old + change * weight
            if cells[j]:
                continue
            for p, table in PLAYERS:
                a, b = table[old], table[new]
                if a != b:
                    value[p] += VALUE[b] - VALUE[a]
                    self.attack[p][j] += ATTACK[b] - ATTACK[a]
                    self.defend[p][j] += DEFEND[b] - DEFEND[a]
                    if a >= OPEN3:
                        group = self.hot[p][a]
                        if group[j] == 1:
                            del group[j]
                        else:
                            group[j] -= 1
                    if b >= OPEN3:
                        group = self.hot[p][b]
                        group[j] = group.get(j, 0) + 1

    def place(self, i, p):
        for place in range(i, 4 * SIZE, SIZE):
            self._count(i, self.codes[place], -1)       # rūtiņa vairs nav brīva
        self.cells[i] = p
        self.hash ^= HASH[p][i]
        self.stones += 1
        self._update(i, p)

    def undo(self, i):
        p = self.cells[i]
        self._update(i, -p)
        self.cells[i] = EMPTY
        self.hash ^= HASH[p][i]
        self.stones -= 1
        for place in range(i, 4 * SIZE, SIZE):
            self._count(i, self.codes[place], 1)

    # --- draudi ---
    def winning_cell(self, p):
        """Rūtiņa, kas uzreiz dod atvērtu vai dubultu četrinieku (to vairs nevar nobloķēt)."""
        hot = self.hot[p]
        for i in hot[OPEN4]:
            return i
        for i, count in hot[FOUR].items():
            if count >= 2:
                return i
        return None

    def candidates(self, p, limit):
        """Labākie brīvie gājieni: cik tie noder man un cik traucē pretiniekam."""
        attack, defend, cells = self.attack[p], self.defend[3 - p], self.cells
        scored = [(attack[i] + defend[i] + CENTER[i], i) for i in INSIDE
                  if not cells[i] and attack[i] + defend[i] > BLANK[i]]
        scored.sort(reverse=True)
        return [i for _, i in scored[:limit]]


# Tukša laukuma vērtība katrai rūtiņai: ja nav lielāka, tuvumā nav neviena akmens
BLANK = [0] * SIZE
_blank = Position([["_"] * N for _ in range(N)])
for _i in INSIDE:
    BLANK[_i] = _blank.attack[ME_X][_i] + _blank.defend[ME_O][_i]


# ------------------------------------------------------------------ meklēšana
class Search:
    def __init__(self, position, seconds):
        self.pos = position
        self.start = time.perf_counter()
        self.deadline = self.start + seconds
        self.table = {}              # pozīcijas hešs -> (dziļums, vērtība, veids, labākais gājiens)
        self.nodes = 0

    def tick(self):
        self.nodes += 1
        if not self.nodes & 15 and time.perf_counter() > self.deadline:
            raise OutOfTime

    # --- VCF: uzvara tikai ar četriniekiem ---
    def vcf(self, p, depth, seen=None):
        """Pirmais gājiens uzvarošā četrinieku virknē vai None."""
        self.tick()
        if seen is None:
            seen = set()
        pos, enemy = self.pos, 3 - p
        mine, theirs = pos.hot[p], pos.hot[enemy]
        for i in mine[FIVE]:
            return i
        must = list(theirs[FIVE])
        if len(must) > 1:
            return None
        if must:                      # pretinieks draud ar piecinieku: drīkst tikai bloķēt ar četrinieku
            if must[0] not in mine[FOUR] and must[0] not in mine[OPEN4]:
                return None
            fours = must
        else:
            sure = pos.winning_cell(p)
            if sure is not None:
                return sure
            fours = sorted(mine[FOUR], key=pos.attack[p].__getitem__, reverse=True)
        if depth <= 0 or pos.hash in seen:
            return None
        seen.add(pos.hash)
        for i in fours:
            pos.place(i, p)
            found = False
            try:
                blocks = list(mine[FIVE])
                if len(blocks) >= 2 and not theirs[FIVE]:
                    found = True
                elif blocks and not theirs[FIVE]:
                    pos.place(blocks[0], enemy)
                    try:
                        found = self.vcf(p, depth - 1, seen) is not None
                    finally:
                        pos.undo(blocks[0])
            finally:
                pos.undo(i)
            if found:
                return i
        return None

    # --- kurus gājienus vispār vērts skatīties ---
    def moves(self, p, limit):
        """Atgriež (rezultāts, gājieni). Rezultāts nav None, ja uzvarētājs jau ir skaidrs."""
        pos, enemy = self.pos, 3 - p
        mine, theirs = pos.hot[p], pos.hot[enemy]
        for i in mine[FIVE]:
            return WIN, [i]
        if theirs[FIVE]:
            return (None if len(theirs[FIVE]) == 1 else -WIN + 2), list(theirs[FIVE])
        sure = pos.winning_cell(p)
        if sure is not None:
            return WIN - 2, [sure]
        if theirs[OPEN4] or pos.winning_cell(enemy) is not None:
            # Pretiniekam draud atvērts četrinieks: aizsedz kādu no tā rūtiņām vai uzbrūk ar četrinieku
            cells = set(theirs[OPEN4]) | set(theirs[FOUR]) | set(mine[FOUR])
            attack, defend = pos.attack[p], pos.defend[enemy]
            return None, sorted(cells, key=lambda i: attack[i] + defend[i], reverse=True)
        return None, pos.candidates(p, limit)

    def evaluate(self, p):
        """Pozīcijas vērtība spēlētājam p, kuram ir gājiens."""
        pos, enemy = self.pos, 3 - p
        score = TEMPO + pos.value[p] - pos.value[enemy]
        mine, theirs = pos.hot[p], pos.hot[enemy]
        # Rūtiņa, kas reizē dod četrinieku un atvērtu trijnieku (vai divus trijniekus), parasti uzvar
        for i, count in mine[OPEN3].items():
            if i in mine[FOUR]:
                score += FOUR_THREE
            elif count >= 2:
                score += DOUBLE_THREE
        for i in theirs[OPEN3]:
            if i in theirs[FOUR]:
                score -= ENEMY_FOUR_THREE
        return score

    def negamax(self, p, depth, alpha, beta, ply):
        self.tick()
        pos = self.pos
        saved = self.table.get((pos.hash, p))
        if saved and saved[0] >= depth:
            _, score, kind, _ = saved
            if kind == 0 or (kind > 0 and score >= beta) or (kind < 0 and score <= alpha):
                return score
        result, moves = self.moves(p, 8 if depth > 2 else 6)
        if result is not None:
            return result - ply if result > 0 else result + ply
        forced = len(moves) == 1
        if depth <= 0 and not forced:
            return self.evaluate(p)
        if not moves:
            return 0                                     # laukums pilns
        if saved and saved[3] in moves:                  # iepriekš labākais gājiens pirmais
            moves.remove(saved[3])
            moves.insert(0, saved[3])
        next_depth = depth if forced else depth - 1      # piespiedu gājiens dziļumu netērē
        best, best_move, low = -INF, moves[0], alpha
        for number, i in enumerate(moves):
            pos.place(i, p)
            try:
                if number == 0:
                    score = -self.negamax(3 - p, next_depth, -beta, -alpha, ply + 1)
                else:                                    # ātra pārbaude: vai vispār labāks par alpha?
                    score = -self.negamax(3 - p, next_depth, -alpha - 1, -alpha, ply + 1)
                    if alpha < score < beta:
                        score = -self.negamax(3 - p, next_depth, -beta, -score, ply + 1)
            finally:
                pos.undo(i)
            if score > best:
                best, best_move = score, i
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        kind = 1 if best >= beta else -1 if best <= low else 0
        self.table[(pos.hash, p)] = (depth, best, kind, best_move)
        return best

    # --- viss kopā ---
    def think(self, p):
        """Atgriež (gājiens, vērtība spēlētājam p)."""
        pos = self.pos
        result, moves = self.moves(p, 16)
        if result is not None or len(moves) == 1:
            return moves[0], result if result is not None else self.evaluate(p)
        total = self.deadline - self.start
        final = self.deadline

        # 1. Vai man ir piespiedu uzvara?
        self.deadline = self.start + total * 0.25
        try:
            move = self.vcf(p, 14)
            if move is not None:
                return move, WIN - 20
        except OutOfTime:
            pass

        # 2. Izmet gājienus, pēc kuriem piespiedu uzvara ir pretiniekam
        self.deadline = self.start + total * 0.45
        safe = []
        try:
            if self.vcf(3 - p, 10) is not None:
                pool = moves + [i for i in pos.candidates(p, 40) if i not in moves]
            else:
                pool = moves
            for i in pool:
                if len(safe) >= 16:
                    break
                pos.place(i, p)
                try:
                    if self.vcf(3 - p, 8) is None:
                        safe.append(i)
                finally:
                    pos.undo(i)
        except OutOfTime:
            safe += [i for i in moves if i not in safe and i not in pool[:len(safe)]]
        moves = safe or moves

        # 3. Alfa-beta ar iteratīvu padziļināšanu
        self.deadline = final
        best, value = moves[0], self.evaluate(p)
        try:
            for depth in range(1, 30):
                alpha, scores = -INF, {}
                for number, i in enumerate(moves):
                    pos.place(i, p)
                    try:
                        if number == 0:
                            score = -self.negamax(3 - p, depth - 1, -INF, INF, 1)
                        else:
                            score = -self.negamax(3 - p, depth - 1, -alpha - 1, -alpha, 1)
                            if score > alpha:
                                score = -self.negamax(3 - p, depth - 1, -INF, -alpha, 1)
                    finally:
                        pos.undo(i)
                    scores[i] = score
                    if score > alpha:
                        alpha, best, value = score, i, score
                moves.sort(key=lambda i: (i == best, scores[i]), reverse=True)
                if abs(value) > WIN - 200:
                    break
        except OutOfTime:
            pass                     # nepabeigtā dziļuma labākais gājiens jau ir pārbaudīts
        return best, value


# ------------------------------------------------------------------ turnīra funkcijas
def _to_rc(i):
    return i // W - PAD, i % W - PAD


def _first_free(board):
    """Rezerves gājiens: centram tuvākā brīvā rūtiņa."""
    free = [(r, c) for r in range(N) for c in range(N) if board[r][c] == "_"]
    return min(free, key=lambda rc: abs(rc[0] - 7) + abs(rc[1] - 7)) if free else (7, 7)


def get_move(board, player):
    try:
        position = Position(board)
        if position.stones == 0:
            return 7, 7
        move, _ = Search(position, THINK_TIME).think(CODE[player])
        r, c = _to_rc(move)
        if board[r][c] == "_":
            return r, c
    except Exception:
        pass
    return _first_free(board)


# Atklātnes (X, O, X), kurās bota spēlēs pašam pret sevi abas krāsas uzvarēja apmēram vienlīdz bieži.
# Tas ir svarīgi, jo krāsu pēc tam izvēlas pretinieks.
OPENINGS = (
    ((7, 7), (7, 8), (10, 7)),
    ((7, 7), (7, 8), (9, 10)),
    ((7, 7), (6, 8), (7, 10)),
)


def swap2_propose(board):
    """Nejauša atklātne nejaušā pagriezienā, lai pretinieks nevar sagatavoties iepriekš."""
    rng = Random()
    cells = rng.choice(OPENINGS)
    for _ in range(rng.randrange(4)):
        cells = [(c, 14 - r) for r, c in cells]
    if rng.random() < 0.5:
        cells = [(r, 14 - c) for r, c in cells]
    return [(r, c, mark) for (r, c), mark in zip(cells, "XOX")]


def _better_side(board):
    """Pēc atklātnes gājiens ir O. Ja O pozīcija ir laba, ņem O, citādi X."""
    try:
        _, value = Search(Position(board), THINK_TIME).think(ME_O)
        return "O" if value >= 0 else "X"
    except Exception:
        return "O"


def swap2_respond(board):
    return {"action": "TAKE_" + _better_side(board)}


def swap2_final_choice(board):
    return _better_side(board)


if __name__ == "__main__":
    demo = [["_"] * N for _ in range(N)]
    for r, c, mark in swap2_propose(demo):
        demo[r][c] = mark
    began = time.perf_counter()
    print(BOT_NAME, "atbild ar", get_move(demo, "O"), f"({time.perf_counter() - began:.2f} s)")
