"""Labirinta meklēšana ar 6 algoritmiem: viens ar PacMan vai visi reizē sacensībā.

Palaist: python labirints.py      (vajadzīgs tikai Python ar tkinter)
"""
import random
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import algoritmi as a

BG, PANEL, TEXT, DIM, ACCENT = "#0e1420", "#172033", "#e8edf7", "#8d9ab3", "#ffd23f"
WALL, FLOOR, SEEN, PATH = "#3a4f86", "#0e1420", "#1d7d6b", "#ffd23f"
START, GOAL = "#4ade80", "#ff5d73"
RACE = "Visi reizē (sacensība)"
FRAME_MS = 25


class Board:
    """Viens labirints ekrānā: zīmē apskatītās šūnas un pēc tam PacMan, kas noiet atrasto ceļu."""

    def __init__(self, parent, maze, algorithm):
        self.maze, self.name = maze, algorithm
        self.result, self.ms = a.measure(maze, algorithm, repeats=3)   # laiku mēra bez animācijas
        self.frame = tk.Frame(parent, bg=BG)
        self.title = tk.Label(self.frame, bg=BG, fg=TEXT, font=("Segoe UI", 11, "bold"), anchor="w")
        self.title.pack(fill="x")
        self.canvas = tk.Canvas(self.frame, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.shown = 0                 # cik apskatīto šūnu jau parādīts
        self.walked = 0                # cik soļu PacMan nogājis
        self.redraw()

    @property
    def total(self):
        return len(self.result.visited) + len(self.result.path)

    @property
    def finished(self):
        return self.shown >= len(self.result.visited) and self.walked >= len(self.result.path)

    def redraw(self):
        """Uzzīmē visu no jauna, piemēram, kad mainās loga izmērs."""
        self.canvas.update_idletasks()
        w, h = max(60, self.canvas.winfo_width()), max(60, self.canvas.winfo_height())
        self.size = max(1, min(w // self.maze.width, h // self.maze.height))
        self.left = (w - self.size * self.maze.width) // 2
        self.top = (h - self.size * self.maze.height) // 2
        self.canvas.delete("all")
        # Labirints ir viens attēls, nevis tūkstošiem taisnstūru: tā arī 201 x 301 karte zīmējas ātri
        s = self.size
        self.image = tk.PhotoImage(width=s * self.maze.width, height=s * self.maze.height)
        for r, row in enumerate(self.maze.rows):
            line = "{" + " ".join(" ".join([WALL if mark == "#" else FLOOR] * s) for mark in row) + "}"
            self.image.put(" ".join([line] * s), to=(0, r * s))
        self.canvas.create_image(self.left, self.top, image=self.image, anchor="nw")
        for cell in self.result.visited[:self.shown]:
            self.fill(cell, SEEN)
        for cell in self.result.path[:self.walked]:
            self.dot(cell)
        self.fill(self.maze.start, START)
        self.fill(self.maze.goal, GOAL)
        self.pacman = self.canvas.create_arc(0, 0, 0, 0, fill=ACCENT, outline="", state="hidden")
        self.place_pacman()
        self.show_title()

    def fill(self, cell, colour):
        s = self.size
        r, c = cell
        self.image.put(colour, to=(c * s, r * s, c * s + s, r * s + s))

    def dot(self, cell):
        """Ceļa zīme: mazs kvadrāts šūnas vidū (ļoti mazā mērogā visa šūna)."""
        s, (r, c) = self.size, cell
        edge = s // 3
        self.image.put(PATH, to=(c * s + edge, r * s + edge, c * s + s - edge, r * s + s - edge))

    def advance(self, count):
        """Parāda nākamos `count` soļus: vispirms meklēšanu, tad ceļu."""
        visited, path = self.result.visited, self.result.path
        for cell in visited[self.shown:self.shown + count]:
            if cell not in (self.maze.start, self.maze.goal):
                self.fill(cell, SEEN)
        if self.shown < len(visited):
            self.shown = min(len(visited), self.shown + count)
        else:
            steps = max(1, count // 3)
            for cell in path[self.walked:self.walked + steps]:
                self.dot(cell)
            self.walked = min(len(path), self.walked + steps)
            self.place_pacman()
        self.show_title()

    def place_pacman(self):
        if not self.walked:
            return
        path, i = self.result.path, self.walked - 1
        r, c = path[i]
        before = path[i - 1] if i else path[min(1, len(path) - 1)]
        dr, dc = (r - before[0], c - before[1]) if i else (before[0] - r, before[1] - c)
        angle = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): 270}.get((dr, dc), 0)
        mouth = 35 if self.walked % 2 else 8
        s = max(self.size, 9)          # arī lielā kartē PacMan jābūt redzamam
        x, y = self.left + (c + .5) * self.size, self.top + (r + .5) * self.size
        self.canvas.coords(self.pacman, x - s / 2, y - s / 2, x + s / 2, y + s / 2)
        self.canvas.itemconfigure(self.pacman, start=angle + mouth, extent=360 - 2 * mouth, state="normal")

    def show_title(self):
        text = f"{self.name}: apskatītas {self.shown}"
        if self.shown >= len(self.result.visited):
            found = f"ceļš {self.result.steps} soļi" if self.result.path else "ceļu neatrada"
            text += f", {found}, {a.comma(self.ms)} ms"
        self.title.configure(text=text, fg=ACCENT if self.finished else TEXT)


class App:
    def __init__(self, root):
        self.root = root
        root.title("Labirints - Valters Jansons")
        root.configure(bg=BG)
        root.geometry("1240x780")
        root.minsize(960, 620)
        self.running, self.boards, self.resize_job = False, [], None
        self._build()
        self.refresh_maps()
        root.after(80, self.restart)
        root.after(100, self.tick)

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=TEXT, fieldbackground=BG, bordercolor=PANEL,
                        lightcolor=PANEL, darkcolor=PANEL, troughcolor=BG, font=("Segoe UI", 10))
        style.configure("TButton", background="#26345a", padding=(8, 6), borderwidth=0)
        style.map("TButton", background=[("active", "#354a7d")])
        style.configure("Go.TButton", background=ACCENT, foreground="#241c00", font=("Segoe UI", 10, "bold"))
        style.map("Go.TButton", background=[("active", "#ffe27a")])
        style.map("TCombobox", fieldbackground=[("readonly", BG)], foreground=[("readonly", TEXT)])
        style.configure("TCombobox", arrowcolor=TEXT)
        style.configure("Horizontal.TScale", background="#52648c")
        style.configure("Treeview", background=BG, foreground=TEXT, rowheight=24)
        style.configure("Treeview.Heading", background="#26345a", foreground=TEXT)
        for key, value in (("background", BG), ("foreground", TEXT), ("selectBackground", "#354a7d")):
            self.root.option_add(f"*TCombobox*Listbox.{key}", value)

        bar = ttk.Frame(self.root, padding=(12, 10))
        bar.pack(fill="x")
        ttk.Label(bar, text="Karte").pack(side="left")
        self.map_name = tk.StringVar()
        self.map_box = ttk.Combobox(bar, textvariable=self.map_name, state="readonly", width=38)
        self.map_box.pack(side="left", padx=(6, 14))
        ttk.Label(bar, text="Algoritms").pack(side="left")
        self.algorithm = tk.StringVar(value=RACE)
        box = ttk.Combobox(bar, textvariable=self.algorithm, state="readonly", width=22,
                           values=[RACE, *a.ALGORITHMS])
        box.pack(side="left", padx=6)
        for widget in (self.map_box, box):
            widget.bind("<<ComboboxSelected>>", lambda _e: self.restart())
        self.play_button = ttk.Button(bar, text="Sākt", style="Go.TButton", command=self.toggle)
        self.play_button.pack(side="left", padx=(10, 4))
        ttk.Button(bar, text="No sākuma", command=self.restart).pack(side="left")
        ttk.Label(bar, text="Ātrums").pack(side="left", padx=(14, 6))
        self.speed = tk.DoubleVar(value=4)
        ttk.Scale(bar, from_=0, to=10, variable=self.speed, length=130).pack(side="left")

        bar = ttk.Frame(self.root, padding=(12, 0, 12, 10))
        bar.pack(fill="x")
        for text, action in (("Salīdzināt visas kartes", self.show_table), ("Izveidot labirintu", self.new_maze),
                             ("Saglabāt karti", self.save), ("Atvērt karti", self.open),
                             ("Atjaunot sarakstu", self.refresh_maps)):
            ttk.Button(bar, text=text, command=action).pack(side="left", padx=(0, 6))
        self.status = ttk.Label(bar, foreground=DIM)
        self.status.pack(side="left", padx=8)

        self.area = tk.Frame(self.root, bg=BG)
        self.area.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.area.bind("<Configure>", self.resized)
        self.root.bind("<space>", lambda _e: self.toggle())
        self.root.unbind_class("TButton", "<Key-space>")

    # --- kartes ---
    def refresh_maps(self):
        maps, skipped = a.find_maps()
        self.maps = {maze.name: maze for maze in maps}
        self.map_box.configure(values=list(self.maps))
        if self.map_name.get() not in self.maps:
            mine = f"{a.HERE.name}/karte_valters.txt"
            self.map_name.set(mine if mine in self.maps else next(iter(self.maps)))
        self.status.configure(text=f"Atrastas {len(maps)} dažādas kartes, izlaisti {len(skipped)} nederīgi faili")

    def add_map(self, maze):
        self.maps[maze.name] = maze
        self.map_box.configure(values=list(self.maps))
        self.map_name.set(maze.name)
        self.restart()

    def new_maze(self):
        maze = a.generate(random.choice((21, 31, 41)), random.choice((41, 61, 81)), loops=random.choice((0, .05, .15)))
        maze.name = f"jauna {maze.height} x {maze.width}, nr. {len(self.maps) + 1}"
        self.add_map(maze)

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Karte", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as file:
                file.write(self.maps[self.map_name.get()].text())

    def open(self):
        path = filedialog.askopenfilename(filetypes=[("Karte", "*.txt")])
        if path:
            try:
                with open(path, encoding="utf-8") as file:
                    self.add_map(a.Maze(file.read(), path))
            except (OSError, ValueError) as error:
                messagebox.showerror("Karti neizdevās atvērt", str(error))

    # --- animācija ---
    def restart(self):
        self.pause()
        for board in self.boards:
            board.frame.destroy()
        maze, chosen = self.maps[self.map_name.get()], self.algorithm.get()
        names = list(a.ALGORITHMS) if chosen == RACE else [chosen]
        # Platām kartēm labāk 2 kolonnas, augstām 3
        columns = 1 if len(names) == 1 else 2 if maze.width > 1.7 * maze.height else 3
        rows = -(-len(names) // columns)
        for i in range(3):
            self.area.columnconfigure(i, weight=int(i < columns), uniform="c" if i < columns else "")
            self.area.rowconfigure(i, weight=int(i < rows), uniform="r" if i < rows else "")
        self.boards = []
        for number, name in enumerate(names):
            board = Board(self.area, maze, name)
            board.frame.grid(row=number // columns, column=number % columns, sticky="nsew", padx=6, pady=4)
            self.boards.append(board)
        self.area.update_idletasks()
        for board in self.boards:
            board.redraw()

    def resized(self, _event):
        if self.resize_job:
            self.root.after_cancel(self.resize_job)
        self.resize_job = self.root.after(200, lambda: [board.redraw() for board in self.boards])

    def toggle(self):
        if not self.running and all(board.finished for board in self.boards):
            self.restart()
        self.running = not self.running
        self.play_button.configure(text="Pauze" if self.running else "Sākt")

    def pause(self):
        self.running = False
        self.play_button.configure(text="Sākt")

    def tick(self):
        if self.running:
            # Sacensībā visi vienā kadrā apskata vienādu šūnu skaitu, tāpēc redzams, kurš meklē gudrāk
            longest = max(board.total for board in self.boards)
            count = max(1, round(longest / 2000 * 1.8 ** self.speed.get()))
            for board in self.boards:
                if not board.finished:
                    board.advance(count)
            if all(board.finished for board in self.boards):
                self.pause()
        self.root.after(FRAME_MS, self.tick)

    # --- salīdzinājuma tabula ---
    def show_table(self):
        window = tk.Toplevel(self.root, bg=BG)
        window.title("Soļi, apskatītās šūnas un laiks")
        window.geometry("820x640")
        note = tk.Label(window, bg=BG, fg=DIM, text="Rēķina...", anchor="w")
        note.pack(fill="x", padx=10, pady=6)
        columns = ("Karte", "Algoritms", "Soļi", "Apskatītas šūnas", "Laiks, ms")
        table = ttk.Treeview(window, columns=columns, show="headings")
        for name, width in zip(columns, (290, 130, 100, 130, 100)):
            table.heading(name, text=name)
            table.column(name, width=width, anchor="w" if width != 100 and width != 130 or name == "Algoritms" else "e")
        scroll = ttk.Scrollbar(window, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(fill="both", expand=True, padx=(10, 0), pady=(0, 10))
        waiting = list(self.maps.values())

        def next_map():
            """Viena karte reizē, lai logs starplaikos paliek dzīvs."""
            if not window.winfo_exists():
                return
            if not waiting:
                note.configure(text="Gatavs. Laiks ir 5 mērījumu mediāna, animācija tajā neietilpst.")
                return
            for name, algorithm, steps, visited, ms in a.compare([waiting.pop(0)]):
                table.insert("", "end", values=(name, algorithm, "nav atrasts" if steps is None else steps,
                                                visited, a.comma(ms)))
            window.after(10, next_map)

        next_map()


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
