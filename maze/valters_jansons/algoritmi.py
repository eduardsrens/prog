"""Labirints bez grafikas: karšu nolasīšana, 6 meklēšanas algoritmi un labirintu ģenerators."""
import random
import statistics
import time
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAZE_DIR = HERE.parent
MOVES = ((-1, 0), (0, 1), (1, 0), (0, -1))        # augšup, pa labi, lejup, pa kreisi
OTHER_MARKS = str.maketrans("X.SE█", "# AB#")     # citu programmu apzīmējumi -> kopīgais formāts


# ------------------------------------------------------------------ karte
class Maze:
    def __init__(self, text, name=""):
        """Nolasa kopīgo formātu: # siena, atstarpe eja, A sākums, B mērķis."""
        rows = text.lstrip("\ufeff").split("\n")
        rows = [row.rstrip("\r") for row in rows]
        while rows and not rows[0].strip():
            rows.pop(0)
        # Daži failā aiz kartes pievieno atrisinājumu: ņem tikai pirmo bloku līdz tukšai rindai
        rows = rows[:next((i for i, row in enumerate(rows) if not row.strip()), len(rows))]
        if not rows or len(rows[0]) < 3:
            raise ValueError("fails ir tukšs")
        if "A" not in "".join(rows):
            rows = [row.translate(OTHER_MARKS) for row in rows]
        if len({len(row) for row in rows}) != 1:
            raise ValueError("rindām ir dažāds garums")
        joined = "".join(rows)
        if set(joined) - set("# AB"):
            raise ValueError("kartē ir nezināmi simboli")
        if joined.count("A") != 1 or joined.count("B") != 1:
            raise ValueError("vajag tieši vienu A un vienu B")
        self.rows, self.name = tuple(rows), name
        self.height, self.width = len(rows), len(rows[0])
        self.open = frozenset((r, c) for r, row in enumerate(rows) for c, mark in enumerate(row) if mark != "#")
        self.start = next(cell for cell in self.open if rows[cell[0]][cell[1]] == "A")
        self.goal = next(cell for cell in self.open if rows[cell[0]][cell[1]] == "B")

    def neighbours(self, cell):
        r, c = cell
        return [(r + dr, c + dc) for dr, dc in MOVES if (r + dr, c + dc) in self.open]

    def text(self):
        return "\n".join(self.rows) + "\n"


def find_maps(folder=MAZE_DIR):
    """Atrod visas derīgās .txt kartes mapē maze/ un visās kursa biedru apakšmapēs.

    Kartes salīdzina pēc satura, nevis nosaukuma, tāpēc vienu un to pašu karti sarakstā rāda vienreiz.
    Atgriež (kartes, izlaistie faili ar iemeslu).
    """
    maps, skipped, seen = [], [], set()
    paths = sorted(folder.rglob("*.txt"), key=lambda p: (len(p.relative_to(folder).parts), str(p).casefold()))
    for path in paths:
        name = path.relative_to(folder).as_posix()
        if path.name == "requirements.txt":
            continue
        try:
            maze = Maze(path.read_text(encoding="utf-8"), name)
        except (OSError, ValueError) as error:
            skipped.append((name, str(error)))
            continue
        if maze.rows not in seen:
            seen.add(maze.rows)
            maps.append(maze)
    return maps, skipped


# ------------------------------------------------------------------ algoritmi
@dataclass
class Result:
    visited: list       # šūnas tādā secībā, kādā algoritms tās apskatīja
    path: list          # ceļš no A līdz B (tukšs, ja nav atrasts)

    @property
    def steps(self):
        return max(0, len(self.path) - 1)


def distance(a, b):
    """Manhetenas attālums: cik soļu būtu, ja sienu nebūtu."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def trace(parent, cell):
    """Atjauno ceļu: no mērķa iet atpakaļ pa "no kurienes atnācu", tad apgriež."""
    path = []
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    return path[::-1]


def bfs(maze):
    """Rinda: pirmais ielikts, pirmais izņemts. Izplatās pa slāņiem, tāpēc ceļš ir īsākais."""
    parent, queue, visited = {maze.start: None}, deque([maze.start]), []
    while queue:
        cell = queue.popleft()
        visited.append(cell)
        if cell == maze.goal:
            return Result(visited, trace(parent, cell))
        for near in maze.neighbours(cell):
            if near not in parent:
                parent[near] = cell
                queue.append(near)
    return Result(visited, [])


def dfs(maze):
    """Steks: pēdējais ielikts, pirmais izņemts. Iet vienā virzienā līdz galam, tad atgriežas."""
    parent, stack, visited, done = {maze.start: None}, [maze.start], [], set()
    while stack:
        cell = stack.pop()
        if cell in done:
            continue
        done.add(cell)
        visited.append(cell)
        if cell == maze.goal:
            return Result(visited, trace(parent, cell))
        for near in maze.neighbours(cell):
            if near not in done:
                parent[near] = cell
                stack.append(near)
    return Result(visited, [])


def _priority_search(maze, count_steps):
    """A* un alkatīgā meklēšana atšķiras tikai ar to, vai prioritātē ieskaita jau noietos soļus."""
    parent, cost, visited, done = {maze.start: None}, {maze.start: 0}, [], set()
    heap = [(distance(maze.start, maze.goal), 0, maze.start)]
    while heap:
        _, _, cell = heappop(heap)
        if cell in done:                       # šūna rindā palikusi no garāka ceļa
            continue
        done.add(cell)
        visited.append(cell)
        if cell == maze.goal:
            return Result(visited, trace(parent, cell))
        for near in maze.neighbours(cell):
            steps = cost[cell] + 1
            if near not in cost or (count_steps and steps < cost[near]):
                cost[near], parent[near] = steps, cell
                guess = distance(near, maze.goal)
                heappush(heap, (guess + (steps if count_steps else 0), guess, near))
    return Result(visited, [])


def a_star(maze):
    """Prioritāte = noietie soļi + attālums līdz mērķim. Ceļš ir īsākais."""
    return _priority_search(maze, count_steps=True)


def greedy(maze):
    """Prioritāte = tikai attālums līdz mērķim. Ātri, bet ceļš var nebūt īsākais."""
    return _priority_search(maze, count_steps=False)


def two_sided(maze):
    """BFS reizē no A un no B. Apstājas, kad abas puses satiekas."""
    parents = ({maze.start: None}, {maze.goal: None})
    queues = (deque([maze.start]), deque([maze.goal]))
    visited = []
    while queues[0] and queues[1]:
        side = 0 if len(queues[0]) <= len(queues[1]) else 1      # izplata mazāko pusi
        mine, theirs = parents[side], parents[1 - side]
        best = None
        for _ in range(len(queues[side])):                       # vesels slānis uzreiz
            cell = queues[side].popleft()
            visited.append(cell)
            for near in maze.neighbours(cell):
                if near in theirs:
                    path = trace(parents[side], cell) + trace(parents[1 - side], near)[::-1]
                    if best is None or len(path) < len(best):
                        best = path
                elif near not in mine:
                    mine[near] = cell
                    queues[side].append(near)
        if best:
            return Result(visited, best if side == 0 else best[::-1])
    return Result(visited, [])


def right_hand(maze):
    """Visu laiku tur labo roku pie sienas. Karti nezina, bet labirintā ar cilpām var nekad neatrast B."""
    cell, facing, walk, seen = maze.start, 1, [maze.start], set()
    while cell != maze.goal:
        if (cell, facing) in seen:             # tā pati vieta un virziens: iet pa apli
            return Result(walk, [])
        seen.add((cell, facing))
        for turn in (1, 0, 3, 2):              # pa labi, taisni, pa kreisi, atpakaļ
            dr, dc = MOVES[(facing + turn) % 4]
            near = (cell[0] + dr, cell[1] + dc)
            if near in maze.open:
                cell, facing = near, (facing + turn) % 4
                walk.append(cell)
                break
        else:
            return Result(walk, [])            # A ir iemūrēts no visām pusēm
    return Result(walk, walk)                  # ceļš ir viss noietais, arī strupceļi


ALGORITHMS = {
    "BFS": bfs,
    "DFS": dfs,
    "A*": a_star,
    "Alkatīgā": greedy,
    "Divpusējā BFS": two_sided,
    "Labā roka": right_hand,
}


# ------------------------------------------------------------------ salīdzināšana
def measure(maze, name, repeats=5):
    """(rezultāts, laiks milisekundēs). Laiks ir mediāna, lai viens nejaušs aizķēriens neko nesabojā."""
    times = []
    for _ in range(repeats):
        began = time.perf_counter()
        result = ALGORITHMS[name](maze)
        times.append((time.perf_counter() - began) * 1000)
    return result, statistics.median(times)


def compare(maps):
    """Visi algoritmi visās kartēs: [(karte, algoritms, soļi vai None, apskatītās šūnas, ms), ...]"""
    rows = []
    for maze in maps:
        for name in ALGORITHMS:
            result, ms = measure(maze, name)
            rows.append((maze.name, name, result.steps if result.path else None, len(result.visited), ms))
    return rows


def comma(number):
    return f"{number:.2f}".replace(".", ",")


def as_markdown(rows):
    lines = ["| Karte | Algoritms | Soļi | Apskatītas šūnas | Laiks, ms |", "|---|---|---:|---:|---:|"]
    previous = None
    for name, algorithm, steps, visited, ms in rows:
        shown = name if name != previous else ""
        previous = name
        found = "nav atrasts" if steps is None else steps
        lines.append(f"| {shown} | {algorithm} | {found} | {visited} | {comma(ms)} |")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ ģenerators
def generate(height, width, loops=0.0, seed=None):
    """Izrok labirintu ar nejaušu DFS. loops: kādu daļu atlikušo sienu izsist, lai rastos cilpas."""
    height, width = height // 2 * 2 + 1, width // 2 * 2 + 1
    rng = random.Random(seed)
    rooms = {(r, c) for r in range(1, height, 2) for c in range(1, width, 2)}

    def links(cell):
        for dr, dc in MOVES:
            room, wall = (cell[0] + 2 * dr, cell[1] + 2 * dc), (cell[0] + dr, cell[1] + dc)
            if room in rooms:
                yield room, wall

    dug, stack = {(1, 1)}, [(1, 1)]
    while stack:
        options = [(room, wall) for room, wall in links(stack[-1]) if room not in dug]
        if options:
            room, wall = rng.choice(options)
            dug |= {room, wall}
            stack.append(room)
        else:
            stack.pop()
    walls = sorted({wall for room in rooms for _, wall in links(room)} - dug)
    dug |= set(rng.sample(walls, int(len(walls) * loops)))
    marks = {(1, 1): "A", (height - 2, width - 2): "B"}
    return Maze("\n".join("".join(marks.get((r, c), " " if (r, c) in dug else "#") for c in range(width))
                          for r in range(height)))


if __name__ == "__main__":
    all_maps, bad = find_maps()
    table = as_markdown(compare(all_maps))
    (HERE / "salidzinajums.md").write_text("# Visi algoritmi visās kartēs\n\n" + table, encoding="utf-8")
    print(table)
    for file_name, reason in bad:
        print(f"Izlaists {file_name}: {reason}")
