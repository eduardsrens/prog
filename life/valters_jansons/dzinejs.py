"""Šūnu automāta dzinējs bez grafikas: noteikumi, figūras, objektu atpazīšana.

Laukums ir bezgalīgs. Glabā tikai dzīvās šūnas: {(rinda, kolonna): vecums}. Tāpēc tukša vieta neko nemaksā
un figūras nekur neatsitas pret malu.
"""
import random
from collections import Counter

NEIGHBOURS = tuple((dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)

RULES = {
    "Konvejs (B3/S23)": "B3/S23",
    "HighLife (B36/S23)": "B36/S23",
    "Diena un nakts (B3678/S34678)": "B3678/S34678",
    "Labirints (B3/S12345)": "B3/S12345",
    "Koraļļi (B3/S45678)": "B3/S45678",
    "Sēklas (B2/S)": "B2/S",
    "2x2 (B36/S125)": "B36/S125",
}

# Figūras RLE pierakstā: b = tukša, o = dzīva, $ = jauna rinda, skaitlis = cik reižu
FIGURES = {
    "Glaiders": "bob$2bo$3o!",
    "Vieglais kosmosa kuģis": "bo2bo$o4b$o3bo$4o!",
    "Mirgotājs": "3o!",
    "Pulsārs": "2b3o3b3o2b2$o4bobo4bo$o4bobo4bo$o4bobo4bo$2b3o3b3o2b2$2b3o3b3o2b$o4bobo4bo$o4bobo4bo$"
               "o4bobo4bo2$2b3o3b3o!",
    "Pentadekatlons": "2bo4bo$2ob4ob2o$2bo4bo!",
    "Gospera lielgabals": "24bo$22bobo$12b2o6b2o12b2o$11bo3bo4b2o12b2o$2o8bo5bo3b2o$2o8bo3bob2o4bobo$"
                          "10bo5bo7bo$11bo3bo$12b2o!",
    "R-pentomino": "b2o$2o$bo!",
    "Zīle (dzīvo 5206 paaudzes)": "bo$3bo$2o2b3o!",
    "Diehard (izmirst 130. paaudzē)": "6bo$2o$bo3b3o!",
}


# ------------------------------------------------------------------ noteikumi
def parse_rule(text):
    """'B36/S23' -> ({3, 6}, {2, 3}). B0 bezgalīgā laukumā nav iespējams: uzreiz atdzīvotos viss."""
    try:
        born, survive = text.upper().replace(" ", "").split("/")
        if born[:1] != "B" or survive[:1] != "S":
            raise ValueError
        born, survive = {int(x) for x in born[1:]}, {int(x) for x in survive[1:]}
    except ValueError:
        raise ValueError("Noteikums jāraksta formā B3/S23") from None
    if 0 in born or 9 in born | survive:
        raise ValueError("Atļauti cipari: B1-B8 un S0-S8")
    return frozenset(born), frozenset(survive)


def rule_text(born, survive):
    return "B" + "".join(map(str, sorted(born))) + "/S" + "".join(map(str, sorted(survive)))


def step(cells, born=frozenset({3}), survive=frozenset({2, 3})):
    """Nākamā paaudze. Katra dzīvā šūna "piezvana" 8 kaimiņiem, tad saskaita, cik zvanu katrs saņēma."""
    calls = Counter((r + dr, c + dc) for r, c in cells for dr, dc in NEIGHBOURS)
    new = {cell: cells.get(cell, 0) + 1 for cell, n in calls.items()
           if n in (survive if cell in cells else born)}
    if 0 in survive:                       # vientuļa šūna nesaņem nevienu zvanu
        new.update((cell, age + 1) for cell, age in cells.items() if cell not in calls)
    return new


# ------------------------------------------------------------------ figūras un RLE
def from_rle(text):
    """RLE teksts -> šūnu kopa. Saprot arī LifeWiki failus ar # komentāriem un x = ... galveni."""
    body = "".join(line for line in text.splitlines()
                   if not line.startswith("#") and not line.lstrip().startswith("x"))
    cells, r, c, number = set(), 0, 0, ""
    for mark in body:
        if mark.isdigit():
            number += mark
            continue
        count, number = int(number or 1), "" if not mark.isspace() else number
        if mark == "o":
            cells.update((r, c + k) for k in range(count))
            c += count
        elif mark == "b":
            c += count
        elif mark == "$":
            r, c = r + count, 0
        elif mark == "!":
            break
        elif not mark.isspace():
            raise ValueError(f"Nesaprotams simbols RLE tekstā: {mark!r}")
    return cells


def to_rle(cells, rule="B3/S23"):
    if not cells:
        return f"x = 0, y = 0, rule = {rule}\n!\n"
    cells = normalise(cells)
    height, width = max(r for r, _ in cells) + 1, max(c for _, c in cells) + 1
    rows = []
    for r in range(height):
        row, c = "", 0
        last = max((k for q, k in cells if q == r), default=-1)
        while c <= last:
            alive, start = (r, c) in cells, c
            while c <= last and ((r, c) in cells) == alive:
                c += 1
            row += (str(c - start) if c - start > 1 else "") + ("o" if alive else "b")
        rows.append(row)
    text = "$".join(rows) + "!"
    lines = [text[i:i + 70] for i in range(0, len(text), 70)]
    return f"x = {width}, y = {height}, rule = {rule}\n" + "\n".join(lines) + "\n"


def normalise(cells):
    """Pārbīda figūru tā, lai tās augšējais kreisais stūris ir (0, 0)."""
    top, left = min(r for r, _ in cells), min(c for _, c in cells)
    return frozenset((r - top, c - left) for r, c in cells)


def rotate(cells):
    """Pagriež par 90 grādiem pulksteņrādītāja virzienā."""
    return set(normalise({(c, -r) for r, c in cells}))


def mirror(cells):
    return set(normalise({(r, -c) for r, c in cells}))


# ------------------------------------------------------------------ objektu atpazīšana
_KNOWN = {
    "bloks": ("2o$2o!", 1), "bišu strops": ("b2o$o2bo$b2o!", 1), "klaips": ("b2o$o2bo$bobo$2bo!", 1),
    "laiva": ("2o$obo$bo!", 1), "kubls": ("bo$obo$bo!", 1), "kuģis": ("2o$obo$b2o!", 1),
    "dīķis": ("b2o$o2bo$o2bo$b2o!", 1), "mirgotājs": ("3o!", 2), "krupis": ("b3o$3o!", 2),
    "bāka": ("2o$2o$2b2o$2b2o!", 2), "glaiders": ("bob$2bo$3o!", 4),
    "kosmosa kuģis": ("bo2bo$o4b$o3bo$4o!", 4),
}


def _catalogue():
    """Visas pazīstamo figūru fāzes, pagriezienos un spoguļattēlos -> nosaukums."""
    shapes = {}
    for name, (rle, period) in _KNOWN.items():
        phase = dict.fromkeys(from_rle(rle), 1)
        for _ in range(period):
            view = set(phase)
            for _ in range(4):
                shapes[normalise(view)] = name
                shapes[normalise(mirror(view))] = name
                view = rotate(view)
            phase = step(phase)
    return shapes


_CATALOGUE = _catalogue()
_REACH = tuple((dr, dc) for dr in range(-2, 3) for dc in range(-2, 3) if dr or dc)


def objects(cells):
    """Sadala laukumu atsevišķos objektos (šūnas līdz 2 soļu attālumā ir viens objekts) un nosauc pazīstamos."""
    left, found = set(cells), Counter()
    while left:
        stack = [left.pop()]
        group = set(stack)
        while stack:
            r, c = stack.pop()
            for dr, dc in _REACH:
                near = (r + dr, c + dc)
                if near in left:
                    left.remove(near)
                    group.add(near)
                    stack.append(near)
        found[_CATALOGUE.get(normalise(group), "cits")] += 1
    return found


# ------------------------------------------------------------------ nejaušas "zupas"
def soup(size, density=0.4, rng=random):
    return {(r, c) for r in range(size) for c in range(size) if rng.random() < density}


def is_settled(populations, window=48, max_period=12):
    """Vai šūnu skaits pēdējās `window` paaudzēs atkārtojas? Tad laukums ir nomierinājies."""
    if len(populations) < window + max_period:
        return False
    tail = populations[-window - max_period:]
    return any(all(tail[i] == tail[i + p] for i in range(len(tail) - p)) for p in range(1, max_period + 1))


LIMIT = 1500                 # tik paaudžu ilgi seko līdzi vienai zupai


def lifetime(cells, born, survive, limit=LIMIT):
    """Pēc cik paaudzēm figūra nomierinās vai izmirst (ne vairāk par limit)."""
    cells, populations = dict.fromkeys(cells, 1), []
    for generation in range(limit):
        if not cells:
            return generation
        populations.append(len(cells))
        if is_settled(populations):
            return generation - 59        # 60 paaudzes vajadzēja, lai par to pārliecinātos
        cells = step(cells, born, survive)
    return limit
