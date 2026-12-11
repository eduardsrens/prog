"""Game of Life — Konveja šūnu automāts ar grafisko saskarni (tkinter).

    python life/Gundars/life.py

Tikai Python standarta bibliotēka. Simulācijas loģika (parse_rule, step, figūras, saglabāšana) ir
atdalīta no grafiskās saskarnes, tāpēc to var pārbaudīt ar test_life.py.
"""
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- noteikumi

RULES = {
    "Konvejs B3/S23": "B3/S23",
    "HighLife B36/S23 (replikatori)": "B36/S23",
    "Day & Night B3678/S34678": "B3678/S34678",
    "Seeds B2/S (sprādzieni)": "B2/S",
    "Labirints B3/S12345": "B3/S12345",
    "Koraļļi B3/S45678": "B3/S45678",
    "Dzīve bez nāves B3/S012345678": "B3/S012345678",
}


def parse_rule(text):
    """'B3/S23' (vai '23/3') -> (dzimšanas kaimiņu skaiti, izdzīvošanas kaimiņu skaiti)."""
    text = text.strip().upper().replace(" ", "")
    if not text:
        raise ValueError("tukšs noteikums")
    parts = text.split("/")
    if len(parts) != 2:
        raise ValueError("formāts: B3/S23")
    if parts[0].startswith("B") or parts[1].startswith("S") or parts[0].startswith("S"):
        named = {p[0]: p[1:] for p in parts if p and p[0] in "BS"}
        if set(named) != {"B", "S"}:
            raise ValueError("formāts: B3/S23")
        birth, survive = named["B"], named["S"]
    else:                                   # vecais formāts "izdzīvošana/dzimšana", piem. 23/3
        survive, birth = parts
    for digits in (birth, survive):
        if not all(ch in "012345678" for ch in digits):
            raise ValueError("kaimiņu skaits var būt tikai 0–8")
    return frozenset(map(int, birth)), frozenset(map(int, survive))


def rule_text(birth, survive):
    return "B" + "".join(map(str, sorted(birth))) + "/S" + "".join(map(str, sorted(survive)))


# ---------------------------------------------------------------- simulācija

NEIGHBOURS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]


def step(cells, width, height, birth, survive, wrap=True):
    """Viena paaudze. Visas šūnas pāriet vienlaikus.

    cells: {(rinda, kolonna): spēlētājs}, kur spēlētājs ir 1 vai 2 (vienam spēlētājam vienmēr 1).
    Dzīva šūna paliek dzīva, ja tās dzīvo kaimiņu skaits ir survive; tukša šūna atdzimst, ja skaits ir birth.
    Jaunā šūna pieder tam spēlētājam, kuram ir vairākums no tās dzīvajiem kaimiņiem.
    """
    counts = Counter()
    second = Counter()                      # cik no kaimiņiem pieder 2. spēlētājam
    for (r, c), owner in cells.items():
        for dr, dc in NEIGHBOURS:
            nr, nc = r + dr, c + dc
            if wrap:
                nr, nc = nr % height, nc % width
            elif not (0 <= nr < height and 0 <= nc < width):
                continue
            counts[nr, nc] += 1
            if owner == 2:
                second[nr, nc] += 1
    new = {}
    for cell, n in counts.items():
        if cell in cells:
            if n in survive:
                new[cell] = cells[cell]
        elif n in birth:
            new[cell] = 2 if second[cell] * 2 > n else 1
    if 0 in survive:                        # šūna bez neviena kaimiņa nav sarakstā counts
        for cell, owner in cells.items():
            if cell not in counts:
                new[cell] = owner
    return new


# ---------------------------------------------------------------- figūras

PATTERNS = {
    "Glaiders": """
.O.
..O
OOO""",
    "Viegls kosmosa kuģis (LWSS)": """
.O..O
O....
O...O
OOOO.""",
    "Blinkers (periods 2)": "OOO",
    "Krupis (periods 2)": """
.OOO
OOO.""",
    "Bāka (periods 2)": """
OO..
OO..
..OO
..OO""",
    "Pulsārs (periods 3)": """
..OOO...OOO..
.............
O....O.O....O
O....O.O....O
O....O.O....O
..OOO...OOO..
.............
..OOO...OOO..
O....O.O....O
O....O.O....O
O....O.O....O
.............
..OOO...OOO..""",
    "Pentadekatlons (periods 15)": """
..O....O..
OO.OOOO.OO
..O....O..""",
    "Gospera glaideru lielgabals": """
........................O...........
......................O.O...........
............OO......OO............OO
...........O...O....OO............OO
OO........O.....O...OO..............
OO........O...O.OO....O.O...........
..........O.....O.......O...........
...........O...O....................
............OO......................""",
    "R-pentamino (haoss 1103 paaudzes)": """
.OO
OO.
.O.""",
    "Zīle / Acorn (5206 paaudzes)": """
.O.....
...O...
OO..OOO""",
    "Diehard (izmirst pēc 130)": """
......O.
OO......
.O...OOO""",
    "Bloks (stabils)": """
OO
OO""",
}


def parse_pattern(text):
    """Teksts ar 'O' (dzīva) un '.' (tukša) -> sakārtots (rinda, kolonna) saraksts no (0, 0)."""
    rows = [row for row in text.strip("\n").splitlines()]
    return [(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in "O*"]


def rotate(cells):
    """Pagriež figūru par 90° pulksteņrādītāja virzienā."""
    height = max(r for r, _ in cells) + 1
    return sorted((c, height - 1 - r) for r, c in cells)


def pattern_size(cells):
    return max(r for r, _ in cells) + 1, max(c for _, c in cells) + 1


# ---------------------------------------------------------------- saglabāšana

def save_cells(path, cells, width, height, rule):
    """Plaintext formāts (.cells): 'O' — 1. spēlētājs, 'X' — 2. spēlētājs, '.' — tukšs, '!' — komentārs."""
    lines = [f"!Name: {Path(path).stem}", f"!Rule: {rule}", f"!Size: {width}x{height}"]
    for r in range(height):
        lines.append("".join({1: "O", 2: "X"}.get(cells.get((r, c)), ".") for c in range(width)).rstrip("."))
    while lines and lines[-1] == "":
        lines.pop()
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_cells(path):
    """Atgriež (šūnas, platums vai None, augstums vai None, noteikums vai None)."""
    cells, width, height, rule, r = {}, None, None, None, 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("!"):
            key, _, value = line[1:].partition(":")
            if key.strip().lower() == "rule":
                rule = value.strip()
            elif key.strip().lower() == "size" and "x" in value:
                width, height = (int(v) for v in value.strip().split("x"))
            continue
        for c, ch in enumerate(line):
            if ch in "O*":
                cells[r, c] = 1
            elif ch == "X":
                cells[r, c] = 2
            elif ch not in ". ":
                raise ValueError(f"neatpazīts simbols {ch!r} rindā {r + 1}")
        r += 1
    return cells, width, height, rule


# ---------------------------------------------------------------- krāsas

def blend(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    rgb = [round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(rgb)


def gradient(stops, steps):
    """Krāsu skala no stops (jaunām šūnām) līdz pēdējai krāsai (vecām)."""
    out = []
    for i in range(steps):
        x = i / (steps - 1) * (len(stops) - 1)
        k = min(int(x), len(stops) - 2)
        out.append(blend(stops[k], stops[k + 1], x - k))
    return out


AGE_STEPS = 40
AGE_COLORS = gradient(["#fff275", "#ff9f1c", "#e63946", "#9d4edd", "#3a86ff"], AGE_STEPS)
PLAYER_COLORS = {1: gradient(["#ffb4a2", "#e5383b", "#660708"], AGE_STEPS),
                 2: gradient(["#a2d2ff", "#1d4ed8", "#0b1d51"], AGE_STEPS)}
SINGLE_COLOR = "#7cf29a"
BG, GRID, TRAIL = "#0d1117", "#161b22", "#1f6f5c"


# ---------------------------------------------------------------- grafiskā saskarne

def run_gui():
    import random
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class LifeApp:
        def __init__(self, root, width=90, height=60, cell=10):
            self.root = root
            self.width, self.height, self.cell = width, height, cell
            self.cells, self.ages, self.trail = {}, {}, {}
            self.generation, self.running, self.job = 0, False, None
            self.history, self.population = {}, []
            self.birth, self.survive = parse_rule("B3/S23")
            self.pattern_cells, self.ghost = None, []
            self.drawn = {}                        # šūna -> pašlaik uzzīmētā krāsa

            root.title("Game of Life — Gundars")
            root.configure(bg=BG)
            self.canvas = tk.Canvas(root, width=width * cell, height=height * cell, bg=BG,
                                    highlightthickness=0, cursor="crosshair")
            self.canvas.grid(row=0, column=0, padx=8, pady=8, sticky="n")
            self.rects = {}
            for r in range(height):
                for c in range(width):
                    x, y = c * cell, r * cell
                    self.rects[r, c] = self.canvas.create_rectangle(x, y, x + cell - 1, y + cell - 1,
                                                                    fill=GRID, outline="")
                    self.drawn[r, c] = GRID
            self.build_panel()
            self.bind_events()
            self.load_pattern_at("Gospera glaideru lielgabals", 5, 5)
            self.load_pattern_at("Pulsārs (periods 3)", 30, 60)
            self.redraw()

        # ---------------- panelis
        def build_panel(self):
            p = ttk.Frame(self.root, padding=(4, 8))
            p.grid(row=0, column=1, sticky="n")
            row = ttk.Frame(p)
            row.pack(fill="x")
            self.play_btn = ttk.Button(row, text="▶ Sākt", width=10, command=self.toggle)
            self.play_btn.pack(side="left")
            ttk.Button(row, text="Solis", command=self.single_step).pack(side="left", padx=2)
            ttk.Button(row, text="Notīrīt", command=self.clear).pack(side="left")

            ttk.Label(p, text="Ātrums (paaudzes sekundē)").pack(anchor="w", pady=(10, 0))
            self.speed = tk.DoubleVar(value=12)
            ttk.Scale(p, from_=1, to=60, variable=self.speed, orient="horizontal").pack(fill="x")

            ttk.Label(p, text="Nejauša aizpilde, blīvums").pack(anchor="w", pady=(10, 0))
            row = ttk.Frame(p)
            row.pack(fill="x")
            self.density = tk.DoubleVar(value=0.25)
            ttk.Scale(row, from_=0.05, to=0.6, variable=self.density, orient="horizontal").pack(side="left",
                                                                                                fill="x",
                                                                                                expand=True)
            ttk.Button(row, text="Nejauši", command=self.randomize).pack(side="left", padx=2)

            ttk.Label(p, text="Noteikumi (dzimšana / izdzīvošana)").pack(anchor="w", pady=(10, 0))
            self.rule_name = tk.StringVar(value=next(iter(RULES)))
            box = ttk.Combobox(p, textvariable=self.rule_name, values=list(RULES), state="readonly", width=34)
            box.pack(fill="x")
            box.bind("<<ComboboxSelected>>", lambda e: self.set_rule(RULES[self.rule_name.get()]))
            row = ttk.Frame(p)
            row.pack(fill="x", pady=2)
            self.rule_entry = tk.StringVar(value="B3/S23")
            ttk.Entry(row, textvariable=self.rule_entry, width=18).pack(side="left")
            ttk.Button(row, text="Lietot savu", command=lambda: self.set_rule(self.rule_entry.get())).pack(
                side="left", padx=2)

            ttk.Label(p, text="Figūra (klikšķis novieto, R — pagriezt)").pack(anchor="w", pady=(10, 0))
            self.pattern_name = tk.StringVar(value="— zīmēt ar peli —")
            box = ttk.Combobox(p, textvariable=self.pattern_name, state="readonly", width=34,
                               values=["— zīmēt ar peli —"] + list(PATTERNS))
            box.pack(fill="x")
            box.bind("<<ComboboxSelected>>", lambda e: self.select_pattern())

            self.wrap = tk.BooleanVar(value=True)
            self.age_colors = tk.BooleanVar(value=True)
            self.trails = tk.BooleanVar(value=True)
            self.two_players = tk.BooleanVar(value=False)
            for text, var in (("Apļveida malas (tors)", self.wrap), ("Krāsa pēc vecuma", self.age_colors),
                              ("Pēdas (nesen mirušās šūnas)", self.trails),
                              ("Divi spēlētāji (sarkanie pret zilajiem)", self.two_players)):
                ttk.Checkbutton(p, text=text, variable=var, command=self.redraw).pack(anchor="w")
            row = ttk.Frame(p)
            row.pack(fill="x", padx=(20, 0))
            ttk.Label(row, text="Zīmē:").pack(side="left")
            self.player = tk.IntVar(value=1)
            ttk.Radiobutton(row, text="sarkanie", value=1, variable=self.player).pack(side="left")
            ttk.Radiobutton(row, text="zilie", value=2, variable=self.player).pack(side="left")
            ttk.Button(p, text="Divu spēlētāju kauja (nejauši)", command=self.battle).pack(fill="x", pady=(4, 0))

            row = ttk.Frame(p)
            row.pack(fill="x", pady=(10, 0))
            ttk.Button(row, text="Saglabāt…", command=self.save).pack(side="left", expand=True, fill="x")
            ttk.Button(row, text="Ielādēt…", command=self.load).pack(side="left", expand=True, fill="x")

            self.stats = tk.StringVar()
            ttk.Label(p, textvariable=self.stats, font=("Consolas", 10), justify="left").pack(anchor="w",
                                                                                              pady=(10, 4))
            self.chart = tk.Canvas(p, width=300, height=90, bg=BG, highlightthickness=0)
            self.chart.pack()
            ttk.Label(p, text="Pele: kreisā — zīmēt / novietot, labā — dzēst.\n"
                              "Taustiņi: atstarpe — sākt/apturēt, N — solis,\n"
                              "C — notīrīt, R — pagriezt figūru, Esc — atcelt figūru.",
                      foreground="#555", justify="left").pack(anchor="w", pady=(6, 0))

        def bind_events(self):
            c = self.canvas
            c.bind("<Button-1>", self.on_left)
            c.bind("<B1-Motion>", self.on_left_drag)
            c.bind("<Button-3>", self.on_right)
            c.bind("<B3-Motion>", self.on_right)
            c.bind("<Motion>", self.on_move)
            c.bind("<Leave>", lambda e: self.clear_ghost())
            def shortcut(action):
                # Rakstot teksta laukā (savs noteikums), burti nav īsinājumtaustiņi
                return lambda e: None if isinstance(e.widget, (tk.Entry, ttk.Entry)) else action()

            self.root.bind("<space>", shortcut(self.toggle))
            self.root.bind("<Escape>", shortcut(self.cancel_pattern))
            for key, action in (("n", self.single_step), ("c", self.clear), ("r", self.rotate_pattern)):
                self.root.bind(f"<KeyPress-{key}>", shortcut(action))
                self.root.bind(f"<KeyPress-{key.upper()}>", shortcut(action))

        # ---------------- pele
        def cell_at(self, event):
            r, c = event.y // self.cell, event.x // self.cell
            return (r, c) if 0 <= r < self.height and 0 <= c < self.width else None

        def owner(self):
            return self.player.get() if self.two_players.get() else 1

        def on_left(self, event):
            cell = self.cell_at(event)
            if cell is None:
                return
            if self.pattern_cells:
                self.place(self.pattern_cells, *cell)
            else:
                self.set_cell(cell, True)

        def on_left_drag(self, event):
            if not self.pattern_cells:
                cell = self.cell_at(event)
                if cell:
                    self.set_cell(cell, True)

        def on_right(self, event):
            cell = self.cell_at(event)
            if cell:
                self.set_cell(cell, False)

        def on_move(self, event):
            if not self.pattern_cells:
                return
            cell = self.cell_at(event)
            self.clear_ghost()
            if cell:
                for dr, dc in self.pattern_cells:
                    r, c = (cell[0] + dr) % self.height, (cell[1] + dc) % self.width
                    x, y = c * self.cell, r * self.cell
                    self.ghost.append(self.canvas.create_rectangle(x, y, x + self.cell - 1, y + self.cell - 1,
                                                                   outline="white", width=1))

        def clear_ghost(self):
            for item in self.ghost:
                self.canvas.delete(item)
            self.ghost = []

        def set_cell(self, cell, alive):
            if alive:
                self.cells[cell] = self.owner()
                self.ages.setdefault(cell, 0)
            else:
                self.cells.pop(cell, None)
                self.ages.pop(cell, None)
            self.history.clear()
            self.paint(cell)
            self.update_stats()

        # ---------------- figūras
        def select_pattern(self):
            name = self.pattern_name.get()
            self.pattern_cells = parse_pattern(PATTERNS[name]) if name in PATTERNS else None
            self.clear_ghost()

        def rotate_pattern(self):
            if self.pattern_cells:
                self.pattern_cells = rotate(self.pattern_cells)

        def cancel_pattern(self):
            self.pattern_name.set("— zīmēt ar peli —")
            self.select_pattern()

        def place(self, cells, top, left):
            for dr, dc in cells:
                cell = ((top + dr) % self.height, (left + dc) % self.width)
                self.cells[cell] = self.owner()
                self.ages[cell] = 0
            self.history.clear()
            self.redraw()

        def load_pattern_at(self, name, top, left):
            self.place(parse_pattern(PATTERNS[name]), top, left)

        # ---------------- simulācija
        def set_rule(self, text):
            try:
                self.birth, self.survive = parse_rule(text)
            except ValueError as exc:
                messagebox.showerror("Noteikums", f"Nederīgs noteikums {text!r}: {exc}")
                return
            self.rule_entry.set(rule_text(self.birth, self.survive))
            self.history.clear()
            self.update_stats()

        def advance(self):
            new = step(self.cells, self.width, self.height, self.birth, self.survive, self.wrap.get())
            for cell in self.cells:
                if cell not in new:
                    self.trail[cell] = 8              # pēda izzūd 8 paaudzēs
            self.ages = {cell: self.ages.get(cell, -1) + 1 for cell in new}
            for cell in new:
                self.trail.pop(cell, None)
            self.cells = new
            self.generation += 1
            self.population.append(len(new))
            self.population = self.population[-300:]

        def single_step(self):
            self.advance()
            self.redraw()

        def tick(self):
            if not self.running:
                return
            self.advance()
            self.redraw()
            self.job = self.root.after(max(1, int(1000 / self.speed.get())), self.tick)

        def toggle(self):
            self.running = not self.running
            self.play_btn.config(text="⏸ Apturēt" if self.running else "▶ Sākt")
            if self.running:
                self.tick()
            elif self.job:
                self.root.after_cancel(self.job)

        def clear(self):
            self.cells, self.ages, self.trail = {}, {}, {}
            self.generation, self.population = 0, []
            self.history.clear()
            self.redraw()

        def randomize(self):
            rng = random.Random()
            self.clear()
            two = self.two_players.get()
            for r in range(self.height):
                for c in range(self.width):
                    if rng.random() < self.density.get():
                        self.cells[r, c] = (1 if c < self.width // 2 else 2) if two else 1
                        self.ages[r, c] = 0
            self.redraw()

        def battle(self):
            self.two_players.set(True)
            self.randomize()

        # ---------------- zīmēšana
        def color(self, cell):
            owner = self.cells.get(cell)
            if owner is None:
                left = self.trail.get(cell, 0) if self.trails.get() else 0
                return blend(GRID, TRAIL, left / 8) if left else GRID
            age = min(self.ages.get(cell, 0), AGE_STEPS - 1)
            if self.two_players.get():
                return PLAYER_COLORS[owner][age if self.age_colors.get() else 1]
            return AGE_COLORS[age] if self.age_colors.get() else SINGLE_COLOR

        def paint(self, cell):
            color = self.color(cell)
            if self.drawn[cell] != color:
                self.canvas.itemconfigure(self.rects[cell], fill=color)
                self.drawn[cell] = color

        def redraw(self):
            for cell in [c for c, t in self.trail.items() if t <= 1]:
                del self.trail[cell]
            for cell in self.trail:
                self.trail[cell] -= 1
            changed = set(self.cells) | set(self.trail) | {c for c, col in self.drawn.items() if col != GRID}
            for cell in changed:
                self.paint(cell)
            self.update_stats()

        def update_stats(self):
            key = frozenset(self.cells.items())
            state = ""
            if not self.cells:
                state = "izmiruši" if self.generation else "tukšs"
            elif key in self.history:
                period = self.generation - self.history[key]
                state = "stabils" if period == 1 else f"svārstās, periods {period}"
            if self.cells:
                self.history[key] = self.generation
                if len(self.history) > 500:
                    self.history.pop(next(iter(self.history)))
            text = (f"Paaudze:   {self.generation}\n"
                    f"Šūnas:     {len(self.cells)}\n"
                    f"Noteikums: {rule_text(self.birth, self.survive)}\n")
            if self.two_players.get():
                count = Counter(self.cells.values())
                text += f"Sarkanie:  {count[1]}   Zilie: {count[2]}\n"
            text += f"Stāvoklis: {state or 'mainās'}"
            self.stats.set(text)
            self.draw_chart()

        def draw_chart(self):
            ch = self.chart
            ch.delete("all")
            w, h = int(ch["width"]), int(ch["height"])
            data = self.population
            top = max(data, default=0) or 1
            ch.create_text(4, 4, anchor="nw", text=f"Šūnu skaits pa paaudzēm (max {top})", fill="#8b949e",
                           font=("Arial", 8))
            if len(data) < 2:
                return
            points = []
            for i, v in enumerate(data):
                points += [i * (w - 2) / (len(data) - 1) + 1, h - 4 - (h - 20) * v / top]
            ch.create_line(*points, fill="#7cf29a", width=2)

        # ---------------- faili
        def save(self):
            path = filedialog.asksaveasfilename(initialdir=HERE, defaultextension=".cells",
                                                filetypes=[("Life figūra", "*.cells *.txt")])
            if path:
                save_cells(path, self.cells, self.width, self.height, rule_text(self.birth, self.survive))

        def load(self):
            path = filedialog.askopenfilename(initialdir=HERE, filetypes=[("Life figūra", "*.cells *.txt")])
            if not path:
                return
            try:
                cells, _, _, rule = load_cells(path)
            except (ValueError, OSError) as exc:
                messagebox.showerror("Ielāde", str(exc))
                return
            self.clear()
            if any(owner == 2 for owner in cells.values()):
                self.two_players.set(True)
            for (r, c), owner in cells.items():
                if r < self.height and c < self.width:
                    self.cells[r, c] = owner
                    self.ages[r, c] = 0
            if rule:
                self.set_rule(rule)
            self.redraw()

    root = tk.Tk()
    LifeApp(root)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
