"""Turnīra aģents: skatās uz laukumu, atrod līdzīgu situāciju Q tabulā un dara to, kas treniņā atmaksājās.

Stratēģija šeit nav ierakstīta. features_* funkcijas tikai apraksta situāciju dažos skaitļos,
bet to, ko tajā darīt, čūska iemācījās pati (train.py) un saglabāja failā q_table.json.
Importējot treniņš nesākas.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from snake_env import ACTIONS, DIRECTIONS, basic_features  # noqa: E402

AGENT_NAME = "Valters Jansons"
TABLE_FILE = HERE / "q_table.json"
TURNS = (0, 1, 3)            # taisni, pa labi, pa kreisi: cik ceturtdaļpagriezienu pulksteņrādītāja virzienā
MIRROR = (0, 2, 1)           # spogulī "pa labi" un "pa kreisi" mainās vietām


def sign(x):
    return (x > 0) - (x < 0)


def safety(view, cell, blocked, safe):
    """Cik droša ir šūna, kurā galva nonāktu: 0 nāve, 1 slazds, 2 šaubīgi, 3 droši.

    Saskaita brīvās šūnas, līdz kurām no turienes var tikt. Divi jautājumi:
      - vai vietas ir vismaz tik, cik gara ir čūska?
      - vai tur var tikt klāt savai astei? (aste atbrīvo vietu, tāpēc aiz tās var izkļūt)
    Abi jā = 3, viens = 2, neviens = 1. Ābolu šī funkcija neredz un ceļu līdz tam nemeklē.
    safe: šūnas, par kurām šajā gājienā jau zināms, ka tur ir droši (lai to pašu neskaita divreiz).
    """
    if cell in blocked:
        return 0
    if cell in safe:
        return 3
    need, tail = len(view.snake), view.snake[-1]
    seen, stack, sees_tail = {cell}, [cell], cell == tail
    while stack and not (sees_tail and len(seen) >= need):
        r, c = stack.pop()
        for near in ((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1)):
            if near == tail:
                sees_tail = True
            elif near not in seen and near not in blocked:
                seen.add(near)
                stack.append(near)
    level = 1 + (len(seen) >= need) + sees_tail
    if level == 3 and cell != tail:          # caur asti iet nevar, tāpēc no astes sāktu apgabalu neatceras
        safe |= seen
    return level


_fixed = {}


def obstacles(view):
    """Visas šūnas, kurās iet nedrīkst: sienas, kartes mala un ķermenis (bez astes, jo tā pavirzīsies)."""
    key = (view.height, view.width, view.walls)
    if key not in _fixed:                    # sienas un mala spēles laikā nemainās: izrēķina vienreiz
        h, w = view.height, view.width
        edge = [(r, c) for r in range(-1, h + 1) for c in (-1, w)] + [(r, c) for c in range(w) for r in (-1, h)]
        _fixed[key] = view.walls.union(edge)
    return _fixed[key].union(view.snake[:-1])


def describe(view, use_safety=True, use_blocked=True, use_mirror=True):
    """Situācija no čūskas skatpunkta. Atgriež (stāvoklis, vai spoguļots).

    Stāvoklis: 3 drošības līmeņi (taisni, pa labi, pa kreisi), ābola puse (priekšā/aizmugurē, pa labi/pa
    kreisi) un 2 jā/nē biti: vai taisnā līnijā uz priekšu un uz sāniem ābola virzienā kaut kas aizšķērso.
    """
    blocked = obstacles(view)
    (hr, hc), (fr, fc) = view.snake[0], view.food or view.snake[0]
    fwd, side = DIRECTIONS[view.direction], DIRECTIONS[(view.direction + 1) % 4]
    ahead = (fr - hr) * fwd[0] + (fc - hc) * fwd[1]         # cik šūnu līdz ābolam uz priekšu
    right = (fr - hr) * side[0] + (fc - hc) * side[1]       # ... un pa labi

    # Situācija ar ābolu pa kreisi ir tā pati, kas ar ābolu pa labi, tikai spogulī. Tāpēc visu pārvērš tā,
    # lai ābols ir pa labi: tabula ir uz pusi mazāka, un katru situāciju čūska redz divreiz biežāk.
    mirrored = use_mirror and (right < 0 or (right == 0 and _closer_on_right(hr, hc, side, blocked)))
    if mirrored:
        side, right = (-side[0], -side[1]), -right

    cells = ((hr + fwd[0], hc + fwd[1]), (hr + side[0], hc + side[1]), (hr - side[0], hc - side[1]))
    if use_safety:
        safe = set()
        state = [safety(view, cell, blocked, safe) for cell in cells]
    else:
        state = [int(cell not in blocked) for cell in cells]
    state += [sign(ahead) + 1, sign(right) + 1]
    if use_blocked:
        step = sign(right)
        state.append(int(any((hr + fwd[0] * k, hc + fwd[1] * k) in blocked for k in range(1, ahead + 1))))
        state.append(int(any((hr + side[0] * step * k, hc + side[1] * step * k) in blocked
                             for k in range(1, abs(right) + 1))))
    return tuple(state), mirrored


def _closer_on_right(r, c, side, blocked):
    """Ja ābols ir tieši priekšā vai aizmugurē, spoguļo pēc tā, kurā pusē tuvāk ir šķērslis."""
    k = 1
    while True:
        on_right = (r + side[0] * k, c + side[1] * k) in blocked
        on_left = (r - side[0] * k, c - side[1] * k) in blocked
        if on_right or on_left:
            return on_right and not on_left
        k += 1


# Pazīmju komplekti eksperimentiem (train.py): katrs nākamais pievieno vienu ideju
FEATURES = {
    "basic": lambda view: (basic_features(view), False),
    "relative": lambda view: describe(view, use_safety=False, use_blocked=False, use_mirror=False),
    "safety": lambda view: describe(view, use_blocked=False, use_mirror=False),
    "blocked": lambda view: describe(view, use_mirror=False),
    "mirror": describe,
}


def best_action(values):
    return max(ACTIONS, key=values.__getitem__)


_table = None


def load_table():
    global _table
    data = json.loads(TABLE_FILE.read_text(encoding="utf-8"))
    _table = FEATURES[data["features"]], {tuple(map(int, key)): q for key, q in data["q"].items()}


def act(view):
    if _table is None:
        load_table()
    features, q = _table
    state, mirrored = features(view)
    action = best_action(q[state]) if state in q else 0
    return MIRROR[action] if mirrored else action
