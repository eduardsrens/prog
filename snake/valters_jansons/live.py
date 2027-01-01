"""Logs, kurā redzams, kā čūska mācās. Palaist: python live.py

Treniņš iet atsevišķā pavedienā, bet logs 30 reizes sekundē uzzīmē jaunāko stāvokli. Tāpēc ātrumā "Maks."
zīmēšana treniņu gandrīz nebremzē. Pēc pēdējās spēles čūska turpina spēlēt bez mācīšanās, ar iemācīto tabulu.
"""
import dataclasses
import threading
import time
import tkinter as tk
from tkinter import ttk

from train import MAPS, MY_MAP, PLANS, TRAIN_SEED, Learner, SnakeEnv, play

GAMES = 1500
PLAN = dataclasses.replace(PLANS[5], games=GAMES)                 # E6: visas pazīmes, viens cikls
CHOICES = {"Visas 3 turnīra kartes": MAPS, "karte_1": MAPS[:1], "karte_2": MAPS[1:2], "karte_3": MAPS[2:],
           "karte_4": ("karte_4",), "karte_5": ("karte_5",), "Mana karte": (MY_MAP,)}
SPEEDS = (("Lēni", 0.15), ("Vidēji", 0.03), ("Ātri", 0.002), ("Maks.", 0.0))   # pauze pēc katra gājiena
BG, CARD, TEXT, DIM = "#f4f6f2", "#ffffff", "#1c2b22", "#66756b"
WALL, SNAKE, HEAD, APPLE, POINTS = "#5b6b61", "#3fa66a", "#1f7a47", "#e2483d", "#c9d8ce"


class Training(threading.Thread):
    """Viss treniņš. Logs no šejienes tikai lasa."""

    def __init__(self, maps, pause):
        super().__init__(daemon=True)
        self.plan = dataclasses.replace(PLAN, maps=maps)
        self.learner = Learner(self.plan)
        self.pause, self.stopped, self.waiting = pause, False, False
        self.scores, self.game, self.view, self.learning = [], 0, None, True

    def show(self, view):
        self.view = view
        if self.pause:
            time.sleep(self.pause)
        while self.waiting and not self.stopped:
            time.sleep(0.05)
        if self.stopped:
            raise SystemExit                 # beidz tikai šo pavedienu

    def run(self):
        maps = self.plan.maps
        for self.game in range(GAMES):
            env = SnakeEnv(maps[self.game % len(maps)], TRAIN_SEED + self.game)
            self.scores.append(self.learner.play(env, self.game, self.show))
        self.learning = False
        number = 0
        while True:                          # treniņš beidzies: rāda, ko iemācījās
            self.pause = max(self.pause, 0.02)
            play(self.learner.policy, maps[number % len(maps)], 3000 + number, self.show)
            number += 1


class App:
    def __init__(self, root):
        self.root = root
        root.title("Čūska, kas mācās - Valters Jansons")
        root.configure(bg=BG)
        root.geometry("1120x680")
        root.minsize(900, 600)
        ttk.Style().theme_use("clam")

        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=16, pady=12)
        self.map_name = tk.StringVar(value=next(iter(CHOICES)))
        box = ttk.Combobox(bar, textvariable=self.map_name, values=list(CHOICES), state="readonly", width=24)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda _e: self.restart())
        self.speed = tk.IntVar(value=1)
        for number, (name, _) in enumerate(SPEEDS):
            tk.Radiobutton(bar, text=name, value=number, variable=self.speed, command=self.set_speed,
                           indicatoron=False, bg=CARD, fg=TEXT, selectcolor="#bfe5cd", relief="flat", bd=0,
                           padx=12, pady=5, font=("Segoe UI", 10)).pack(side="left", padx=(12 if not number else 2, 0))
        self.wait_button = self.button(bar, "Pauze", self.wait)
        self.button(bar, "No sākuma", self.restart)

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        body.columnconfigure(0, weight=1, uniform="half")
        body.columnconfigure(1, weight=1, uniform="half")
        body.rowconfigure(0, weight=1)
        self.board = tk.Canvas(body, bg=CARD, highlightthickness=0)
        self.board.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        side = tk.Frame(body, bg=BG)
        side.grid(row=0, column=1, sticky="nsew")
        numbers = tk.Frame(side, bg=BG)
        numbers.pack(fill="x")
        self.numbers = {}
        for column, name in enumerate(("Spēle", "ε (nejaušība)", "Šajā spēlē", "Labākais", "Stāvokļi")):
            cell = tk.Frame(numbers, bg=CARD, padx=10, pady=8)
            cell.grid(row=0, column=column, sticky="ew", padx=(0, 6))
            numbers.columnconfigure(column, weight=1)
            tk.Label(cell, text=name, bg=CARD, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w")
            self.numbers[name] = tk.Label(cell, bg=CARD, fg=TEXT, font=("Segoe UI", 15, "bold"))
            self.numbers[name].pack(anchor="w")
        self.note = tk.Label(side, bg=BG, fg=DIM, font=("Segoe UI", 10), anchor="w", justify="left")
        self.note.pack(fill="x", pady=(10, 4))
        self.curve = tk.Canvas(side, bg=CARD, highlightthickness=0)
        self.curve.pack(fill="both", expand=True)

        self.training = None
        self.restart()
        self.refresh()

    def button(self, parent, text, command):
        widget = tk.Button(parent, text=text, command=command, bg="#1f7a47", fg="white", relief="flat", bd=0,
                           padx=14, pady=5, font=("Segoe UI", 10), activebackground="#2b9459",
                           activeforeground="white")
        widget.pack(side="left", padx=(12, 0))
        return widget

    # --- vadība ---
    def restart(self):
        if self.training:
            self.training.stopped = True
        self.training = Training(CHOICES[self.map_name.get()], SPEEDS[self.speed.get()][1])
        self.training.start()
        self.wait_button.configure(text="Pauze")

    def set_speed(self):
        self.training.pause = SPEEDS[self.speed.get()][1]

    def wait(self):
        self.training.waiting = not self.training.waiting
        self.wait_button.configure(text="Turpināt" if self.training.waiting else "Pauze")

    # --- zīmēšana ---
    def refresh(self):
        t = self.training
        if t.view:
            self.draw_board(t.view)
            values = (f"{t.game + 1}/{GAMES}", f"{t.plan.epsilon(t.game):.3f}".replace(".", ",") if t.learning else "0",
                      len(t.view.snake) - 3, max(t.scores, default=0), len(t.learner.q))
            for label, value in zip(self.numbers.values(), values):
                label.configure(text=value)
            self.note.configure(text="Mācīšanās līkne: āboli katrā spēlē (gaiši) un pēdējo 50 spēļu vidējais (tumši)"
                                if t.learning else "Treniņš pabeigts. Čūska spēlē ar iemācīto Q tabulu, bez nejaušības.")
            self.draw_curve(t.scores[:])
        self.root.after(33, self.refresh)

    def draw_board(self, view):
        c = self.board
        c.delete("all")
        size = min(c.winfo_width() / view.width, c.winfo_height() / view.height)
        left, top = (c.winfo_width() - size * view.width) / 2, (c.winfo_height() - size * view.height) / 2

        def box(cell, colour, gap):
            x, y = left + cell[1] * size, top + cell[0] * size
            return x + gap, y + gap, x + size - gap, y + size - gap, colour

        for cell in view.walls:
            *place, colour = box(cell, WALL, 0)
            c.create_rectangle(*place, fill=colour, outline="")
        if view.food:
            *place, colour = box(view.food, APPLE, size * 0.15)
            c.create_oval(*place, fill=colour, outline="")
        for number, cell in enumerate(view.snake):
            *place, colour = box(cell, HEAD if number == 0 else SNAKE, 1)
            c.create_rectangle(*place, fill=colour, outline="")

    def draw_curve(self, scores):
        c = self.curve
        c.delete("all")
        w, h, left, bottom = c.winfo_width(), c.winfo_height(), 40, 30
        high = max(10, max(scores, default=0) * 1.1)
        x = lambda game: left + game / GAMES * (w - left - 22)
        y = lambda apples: h - bottom - apples / high * (h - bottom - 14)
        step = next(n for n in (2, 5, 10, 20, 50) if high / n <= 6 or n == 50)
        for value in range(0, int(high) + 1, step):
            c.create_line(left, y(value), w - 22, y(value), fill="#e4e9e5")
            c.create_text(left - 6, y(value), text=value, anchor="e", fill=DIM, font=("Segoe UI", 9))
        for game in range(0, GAMES + 1, GAMES // 5):
            c.create_text(x(game), h - 14, text=game, fill=DIM, font=("Segoe UI", 9))
        if len(scores) < 2:
            return
        jump = max(1, len(scores) // 500)
        c.create_line([(x(i), y(scores[i])) for i in range(0, len(scores), jump)] + [(x(len(scores)), y(scores[-1]))],
                      fill=POINTS)
        total, smooth = 0, []
        for i, value in enumerate(scores):
            total += value - (scores[i - 50] if i >= 50 else 0)
            smooth.append((x(i), y(total / min(50, i + 1))))
        c.create_line(smooth, fill=HEAD, width=2)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
