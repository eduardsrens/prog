"""Game of Life ar bezgalīgu laukumu, laika joslu, simetrisku zīmēšanu un objektu atpazīšanu.

Palaist: python life.py      (vajadzīgs tikai Python ar tkinter)

Šis fails ir tikai logs. Visi spēles noteikumi ir failā dzinejs.py.
"""
import math
import random
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import dzinejs as d

BG, PANEL, LINE, TEXT, DIM, ACCENT = "#10151f", "#182030", "#1d2636", "#e6ebf5", "#8b97ad", "#ffb347"
# Krāsa pēc vecuma: tikko dzimusi šūna ir gaiša, veca ir zila
AGE_COLOURS = ("#fff3c4", "#ffd97a", "#ffb347", "#ff8a5c", "#ec6a83", "#b45fb8", "#7a63d2", "#4f74d9", "#3f8fd0")
AGE_LIMITS = (1, 2, 3, 5, 8, 13, 25, 60)
HISTORY = 600                    # tik paaudžu var atgriezties atpakaļ
SYMMETRIES = ("Nav", "Spogulis", "Krusts", "Kaleidoskops")
DRAW = "Zīmulis"


def colour(age):
    for limit, tint in zip(AGE_LIMITS, AGE_COLOURS):
        if age <= limit:
            return tint
    return AGE_COLOURS[-1]


class App:
    def __init__(self, root):
        self.root = root
        root.title("Game of Life - Valters Jansons")
        root.configure(bg=BG)
        root.geometry("1180x760")
        root.minsize(900, 700)

        self.cells = {}
        self.history = [{}]              # visas pēdējās paaudzes, lai varētu griezt laiku atpakaļ
        self.position = 0                # kura vēstures paaudze redzama
        self.generation = 0
        self.running = False
        self.born, self.survive = d.parse_rule("B3/S23")
        self.scale = 14.0                # vienas šūnas izmērs pikseļos
        self.origin = (0.0, 0.0)         # kura šūna ir ekrāna vidū (rinda, kolonna)
        self.figure = None               # figūra, ko grib novietot
        self.mouse = None
        self.erase = False
        self.last_painted = None
        self.items = []                  # izmantojam tos pašus taisnstūrus atkārtoti: tā ir ātrāk
        self.search = None

        self._style()
        self._build_panel()
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(side="left", fill="both", expand=True)
        self._bind()
        self.load_cells(d.from_rle(d.FIGURES["Gospera lielgabals"]))
        self.root.after(50, self.fit)
        self.root.after(60, self.tick)

    # ---------------------------------------------------------------- izskats
    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=TEXT, fieldbackground=BG, bordercolor=LINE,
                        lightcolor=PANEL, darkcolor=PANEL, troughcolor=BG, font=("Segoe UI", 10))
        style.configure("TButton", background="#243049", padding=(8, 5), borderwidth=0)
        style.map("TButton", background=[("active", "#31405f")])
        style.configure("Go.TButton", background=ACCENT, foreground="#1b1300", font=("Segoe UI", 10, "bold"))
        style.map("Go.TButton", background=[("active", "#ffc673")])
        style.configure("Horizontal.TScale", background="#52648c", bordercolor="#52648c")
        style.map("Horizontal.TScale", background=[("active", ACCENT)])
        style.configure("Dim.TLabel", foreground=DIM)
        style.configure("Head.TLabel", foreground=ACCENT, font=("Segoe UI", 10, "bold"))
        style.configure("Big.TLabel", font=("Segoe UI", 18, "bold"))
        style.map("TCombobox", fieldbackground=[("readonly", BG)], foreground=[("readonly", TEXT)])
        style.configure("TCombobox", arrowcolor=TEXT)
        for key, value in (("background", BG), ("foreground", TEXT), ("selectBackground", "#31405f")):
            self.root.option_add(f"*TCombobox*Listbox.{key}", value)

    def _build_panel(self):
        panel = ttk.Frame(self.root, padding=14, width=300)
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)

        def head(text):
            ttk.Label(panel, text=text, style="Head.TLabel").pack(anchor="w", pady=(11, 3))

        def row():
            frame = ttk.Frame(panel)
            frame.pack(fill="x", pady=2)
            return frame

        self.info = ttk.Label(panel, style="Big.TLabel")
        self.info.pack(anchor="w")
        self.graph = tk.Canvas(panel, height=54, bg=BG, highlightthickness=0)
        self.graph.pack(fill="x", pady=(6, 4))

        line = row()
        self.play_button = ttk.Button(line, text="Sākt", style="Go.TButton", command=self.toggle)
        self.play_button.pack(side="left", fill="x", expand=True)
        ttk.Button(line, text="Solis", width=6, command=self.single_step).pack(side="left", padx=4)
        ttk.Button(line, text="Notīrīt", width=8, command=self.clear).pack(side="left")

        line = row()
        ttk.Label(line, text="Ātrums", width=7).pack(side="left")
        self.speed = tk.IntVar(value=12)
        ttk.Scale(line, from_=1, to=60, variable=self.speed).pack(side="left", fill="x", expand=True)
        line = row()
        ttk.Label(line, text="Laiks", width=7).pack(side="left")
        self.time_bar = ttk.Scale(line, from_=0, to=1, command=self.travel)
        self.time_bar.pack(side="left", fill="x", expand=True)

        head("Zīmēšana")
        self.tool = tk.StringVar(value=DRAW)
        box = ttk.Combobox(panel, textvariable=self.tool, state="readonly", values=[DRAW, *d.FIGURES])
        box.pack(fill="x", pady=2)
        box.bind("<<ComboboxSelected>>", self.choose_tool)
        line = row()
        ttk.Label(line, text="Simetrija", width=9).pack(side="left")
        self.symmetry = tk.StringVar(value=SYMMETRIES[0])
        ttk.Combobox(line, textvariable=self.symmetry, state="readonly", values=SYMMETRIES
                     ).pack(side="left", fill="x", expand=True)

        head("Noteikumi: cik kaimiņu vajag")
        self.rule_name = tk.StringVar(value=next(iter(d.RULES)))
        box = ttk.Combobox(panel, textvariable=self.rule_name, state="readonly", values=list(d.RULES))
        box.pack(fill="x", pady=(2, 4))
        box.bind("<<ComboboxSelected>>", lambda _e: self.set_rule(d.RULES[self.rule_name.get()]))
        self.rule_marks = {}
        for kind, text in (("B", "Dzimst"), ("S", "Izdzīvo")):
            line = row()
            ttk.Label(line, text=text, width=7).pack(side="left")
            for n in range(9):
                mark = tk.Label(line, text=n, width=2, bg=BG, fg=DIM, font=("Segoe UI", 9))
                mark.pack(side="left", padx=1)
                if kind == "S" or n:     # B0 bezgalīgā laukumā nav iespējams
                    mark.bind("<Button-1>", lambda _e, k=kind, m=n: self.flip_rule(k, m))
                    mark.configure(cursor="hand2")
                self.rule_marks[kind, n] = mark

        head("Kas ir laukumā")
        self.census = ttk.Label(panel, style="Dim.TLabel", wraplength=265, justify="left")
        self.census.pack(anchor="w")

        head("Zupas")
        line = row()
        ttk.Button(line, text="Nejauši", command=self.random_soup).pack(side="left", fill="x", expand=True)
        self.search_button = ttk.Button(line, text="Meklēt ilgdzīvotāju", command=self.toggle_search)
        self.search_button.pack(side="left", padx=(4, 0))
        self.search_label = ttk.Label(panel, style="Dim.TLabel", wraplength=265, justify="left",
                                      text="Izmēģina 200 nejaušus laukumus un atrod to, kas dzīvo visilgāk.")
        self.search_label.pack(anchor="w", pady=2)

        line = ttk.Frame(panel)
        line.pack(side="bottom", fill="x")
        for number, (text, action) in enumerate((("Atvērt", self.open_file), ("Saglabāt", self.save_file),
                                                 ("Centrēt", self.fit))):
            line.columnconfigure(number, weight=1, uniform="files")
            ttk.Button(line, text=text, width=1, command=action).grid(row=0, column=number, sticky="ew", padx=2)
        self._show_rule()

    def _bind(self):
        c = self.canvas
        c.bind("<Button-1>", self.press)
        c.bind("<B1-Motion>", self.paint)
        c.bind("<ButtonRelease-1>", self.release)
        for button in (2, 3):            # vidējā vai labā poga pārvieto skatu
            c.bind(f"<Button-{button}>", self.start_pan)
            c.bind(f"<B{button}-Motion>", self.pan)
        c.bind("<Motion>", self.hover)
        c.bind("<Leave>", lambda _e: self.hover(None))
        c.bind("<MouseWheel>", lambda e: self.zoom(e, 1.15 if e.delta > 0 else 1 / 1.15))
        c.bind("<Button-4>", lambda e: self.zoom(e, 1.15))
        c.bind("<Button-5>", lambda e: self.zoom(e, 1 / 1.15))
        c.bind("<Configure>", lambda _e: self.draw())
        for key, action in (("<space>", self.toggle), ("n", self.single_step), ("c", self.clear),
                            ("r", self.random_soup), ("f", self.fit), ("q", self.rotate), ("e", self.mirror),
                            ("<Left>", lambda: self.jump(-1)), ("<Right>", lambda: self.jump(1)),
                            ("<Escape>", self.drop_figure)):
            self.root.bind(key, lambda _e, run=action: run())
        # Atstarpe uz pogas nospiestu gan pogu, gan toggle(), tāpēc pogām to atņemam
        self.root.unbind_class("TButton", "<Key-space>")

    # ---------------------------------------------------------------- simulācija
    def tick(self):
        if self.running:
            self.advance()
        self.root.after(max(15, 1000 // max(1, self.speed.get())), self.tick)

    def advance(self):
        if self.position < len(self.history) - 1:      # esam pagātnē: turpina no redzamās paaudzes
            del self.history[self.position + 1:]
        self.cells = d.step(self.cells, self.born, self.survive)
        self.generation += 1
        self.history.append(self.cells)
        if len(self.history) > HISTORY:
            del self.history[0]
        self.position = len(self.history) - 1
        if not self.cells:
            self.pause()
        self.draw()

    def toggle(self):
        self.running = not self.running and bool(self.cells)
        self.play_button.configure(text="Pauze" if self.running else "Sākt")

    def pause(self):
        self.running = False
        self.play_button.configure(text="Sākt")

    def single_step(self):
        self.pause()
        self.advance()

    def travel(self, value):
        """Laika josla: parāda jebkuru no pēdējām paaudzēm."""
        target = min(len(self.history) - 1, round(float(value)))
        if target != self.position:
            self.pause()
            self.generation += target - self.position
            self.position, self.cells = target, self.history[target]
            self.draw()

    def jump(self, delta):
        self.travel(max(0, self.position + delta))

    def load_cells(self, cells):
        """Jauns sākuma stāvoklis: vēsture sākas no nulles."""
        self.pause()
        self.cells = dict.fromkeys(cells, 1)
        self.history, self.position, self.generation = [self.cells], 0, 0

    def clear(self):
        self.load_cells(())
        self.draw()

    def random_soup(self):
        self.load_cells({(r - 20, c - 30) for r in range(40) for c in range(60) if random.random() < 0.3})
        self.fit()

    # ---------------------------------------------------------------- noteikumi
    def set_rule(self, text):
        self.born, self.survive = d.parse_rule(text)
        self._show_rule()

    def flip_rule(self, kind, n):
        if kind == "B":
            self.born = self.born ^ {n}
        else:
            self.survive = self.survive ^ {n}
        self._show_rule()

    def _show_rule(self):
        for (kind, n), mark in self.rule_marks.items():
            on = n in (self.born if kind == "B" else self.survive)
            mark.configure(bg=ACCENT if on else BG, fg="#1b1300" if on else DIM)
        text = d.rule_text(self.born, self.survive)
        self.rule_name.set(next((name for name, rule in d.RULES.items() if rule == text), f"Savs: {text}"))

    # ---------------------------------------------------------------- zīmēšana ar peli
    def cell_at(self, x, y):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        return (math.floor((y - h / 2) / self.scale + self.origin[0]),
                math.floor((x - w / 2) / self.scale + self.origin[1]))

    def twins(self, cells):
        """Pievieno simetriskās šūnas. Simetrijas ass iet caur laukuma punktu (0, 0)."""
        kind, result = self.symmetry.get(), set(cells)
        if kind != "Nav":
            result |= {(r, -c) for r, c in result}
        if kind in ("Krusts", "Kaleidoskops"):
            result |= {(-r, c) for r, c in result}
        if kind == "Kaleidoskops":
            result |= {(c, r) for r, c in result}
        return result

    def edit(self, cells, alive):
        """Maina šūnas. Vēsturi pēc redzamās paaudzes izmet, jo nākotne tagad būs cita."""
        self.cells = dict(self.cells)
        for cell in self.twins(cells):
            if alive:
                self.cells.setdefault(cell, 1)
            else:
                self.cells.pop(cell, None)
        del self.history[self.position:]
        self.history.append(self.cells)
        self.draw()

    def press(self, event):
        self.canvas.focus_set()
        cell = self.cell_at(event.x, event.y)
        if self.figure:
            self.edit(self.placed_figure(cell), True)
            return
        self.erase = cell in self.cells
        self.last_painted = cell
        self.edit([cell], not self.erase)

    def paint(self, event):
        if self.figure or self.last_painted is None:
            return
        r1, c1 = self.cell_at(event.x, event.y)
        r0, c0 = self.last_painted
        steps = max(abs(r1 - r0), abs(c1 - c0))
        if steps:                         # aizpilda arī šūnas, kurām pele pārlēca pāri
            self.edit([(r0 + round((r1 - r0) * k / steps), c0 + round((c1 - c0) * k / steps))
                       for k in range(1, steps + 1)], not self.erase)
            self.last_painted = (r1, c1)

    def release(self, _event):
        self.last_painted = None

    def choose_tool(self, _event=None):
        name = self.tool.get()
        self.figure = None if name == DRAW else d.from_rle(d.FIGURES[name])
        self.canvas.focus_set()
        self.draw()

    def drop_figure(self):
        self.tool.set(DRAW)
        self.choose_tool()

    def rotate(self):
        if self.figure:
            self.figure = d.rotate(self.figure)
            self.draw()

    def mirror(self):
        if self.figure:
            self.figure = d.mirror(self.figure)
            self.draw()

    def placed_figure(self, cell):
        height = max(r for r, _ in self.figure) + 1
        width = max(c for _, c in self.figure) + 1
        return {(r + cell[0] - height // 2, c + cell[1] - width // 2) for r, c in self.figure}

    def hover(self, event):
        self.mouse = self.cell_at(event.x, event.y) if event else None
        if self.figure and not self.running:
            self.draw()

    # ---------------------------------------------------------------- skats
    def start_pan(self, event):
        self.pan_from = (event.x, event.y, self.origin)

    def pan(self, event):
        x, y, (r, c) = self.pan_from
        self.origin = (r - (event.y - y) / self.scale, c - (event.x - x) / self.scale)
        self.draw()

    def zoom(self, event, factor):
        """Tuvina tā, lai punkts zem peles paliek uz vietas."""
        new = min(48.0, max(2.0, self.scale * factor))
        dx = event.x - self.canvas.winfo_width() / 2
        dy = event.y - self.canvas.winfo_height() / 2
        r, c = self.origin
        self.origin = (r + dy / self.scale - dy / new, c + dx / self.scale - dx / new)
        self.scale = new
        self.draw()

    def fit(self):
        if self.cells:
            rows, cols = [r for r, _ in self.cells], [c for _, c in self.cells]
            height, width = max(rows) - min(rows) + 9, max(cols) - min(cols) + 9
            self.origin = ((max(rows) + min(rows) + 1) / 2, (max(cols) + min(cols) + 1) / 2)
            self.scale = min(24.0, max(2.0, min(self.canvas.winfo_width() / width,
                                                self.canvas.winfo_height() / height)))
        self.draw()

    def draw(self):
        canvas, s = self.canvas, self.scale
        w, h = canvas.winfo_width(), canvas.winfo_height()
        left, top = w / 2 - self.origin[1] * s, h / 2 - self.origin[0] * s
        canvas.delete("extra")
        if s >= 8:                        # režģa līnijas tikai tad, ja šūnas ir pietiekami lielas
            x = left % s
            while x < w:
                canvas.create_line(x, 0, x, h, fill=LINE, tags="extra")
                x += s
            y = top % s
            while y < h:
                canvas.create_line(0, y, w, y, fill=LINE, tags="extra")
                y += s
        kind = self.symmetry.get()
        if kind != "Nav":
            axis_x, axis_y = left + s / 2, top + s / 2
            canvas.create_line(axis_x, 0, axis_x, h, fill="#45557a", dash=(4, 4), tags="extra")
            if kind != "Spogulis":
                canvas.create_line(0, axis_y, w, axis_y, fill="#45557a", dash=(4, 4), tags="extra")
        canvas.tag_lower("extra")

        gap = 1 if s >= 5 else 0
        used = 0
        for (r, c), age in self.cells.items():
            x, y = left + c * s, top + r * s
            if x > w or y > h or x + s < 0 or y + s < 0:
                continue
            if used == len(self.items):
                self.items.append(canvas.create_rectangle(0, 0, 0, 0, width=0))
            item = self.items[used]
            canvas.coords(item, x + gap, y + gap, x + s, y + s)
            canvas.itemconfigure(item, fill=colour(age), state="normal")
            used += 1
        for item in self.items[used:]:
            canvas.itemconfigure(item, state="hidden")

        if self.figure and self.mouse:    # figūras priekšskatījums zem peles
            for r, c in self.twins(self.placed_figure(self.mouse)):
                x, y = left + c * s, top + r * s
                canvas.create_rectangle(x + 1, y + 1, x + s, y + s, outline=ACCENT, tags="extra")
        self._show_numbers()

    def _show_numbers(self):
        self.info.configure(text=f"{self.generation}. paaudze")
        self.time_bar.configure(to=max(1, len(self.history) - 1))
        self.time_bar.set(self.position)
        if len(self.cells) <= 2500 and (not self.running or self.generation % 5 == 0):
            found = d.objects(self.cells)
            unknown = found.pop("cits", 0)
            names = ", ".join(f"{name}: {n}" for name, n in found.most_common())
            if unknown:
                names += (", " if names else "") + f"nepazīstami: {unknown}"
            self.census.configure(text=f"Dzīvas šūnas: {len(self.cells)}\n{names or 'Laukums ir tukšs.'}")
        elif len(self.cells) > 2500:
            self.census.configure(text=f"Dzīvas šūnas: {len(self.cells)}")

        graph = self.graph
        graph.delete("all")
        counts = [len(cells) for cells in self.history]
        w, h, high = graph.winfo_width(), 54, max(counts) or 1
        if len(counts) > 1:
            points = [(i * w / (len(counts) - 1), h - 4 - n / high * (h - 10)) for i, n in enumerate(counts)]
            graph.create_line(points, fill=ACCENT, width=2)
            x = points[self.position][0]
            graph.create_line(x, 0, x, h, fill=DIM)
        graph.create_text(5, 8, anchor="w", text=f"max {high}", fill=DIM, font=("Segoe UI", 8))

    # ---------------------------------------------------------------- ilgdzīvotāju meklēšana
    def toggle_search(self):
        if self.search:
            self.finish_search()
            return
        self.search = {"number": 0, "best": -1, "cells": None}
        self.search_button.configure(text="Apturēt")
        self.search_next()

    def search_next(self):
        """Pārbauda vienu zupu un atdod vadību logam, lai tas nesastingst."""
        if not self.search:
            return
        cells = d.soup(12)
        age = d.lifetime(cells, self.born, self.survive)
        self.search["number"] += 1
        if age > self.search["best"]:
            self.search.update(best=age, cells=cells)
        self.search_label.configure(
            text=f"Zupa {self.search['number']}/200. Ilgākais mūžs: {self.search['best']} paaudzes.")
        if self.search["number"] >= 200:
            self.finish_search()
        else:
            self.root.after(1, self.search_next)

    def finish_search(self):
        best, self.search = self.search, None
        self.search_button.configure(text="Meklēt ilgdzīvotāju")
        if best["cells"]:
            self.load_cells(best["cells"])
            age = (f"dzīvo vismaz {d.LIMIT} paaudzes" if best["best"] >= d.LIMIT
                   else f"nomierinās pēc {best['best']} paaudzēm")
            self.search_label.configure(text=f"Laukumā ir labākā zupa: tā {age}. Nospied Sākt.")
            self.fit()

    # ---------------------------------------------------------------- faili
    def save_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".rle", filetypes=[("RLE figūra", "*.rle")])
        if path:
            with open(path, "w", encoding="utf-8") as file:
                file.write(d.to_rle(self.cells, d.rule_text(self.born, self.survive)))

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("RLE figūra", "*.rle"), ("Visi faili", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as file:
                text = file.read()
            cells = d.from_rle(text)
            if "rule" in text:
                rule = text.split("rule", 1)[1].split("=", 1)[1].split()[0]
                self.set_rule(rule)
        except (OSError, ValueError, IndexError) as error:
            messagebox.showerror("Failu neizdevās atvērt", str(error))
            return
        self.load_cells(cells)
        self.fit()


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
