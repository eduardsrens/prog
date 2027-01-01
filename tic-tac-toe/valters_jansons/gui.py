"""Spēle pret botu. Palaist: python gui.py

Logs tikai zīmē laukumu un padod to bot.py funkcijām. Visa domāšana ir failā bot.py.
"""
import queue
import threading
import tkinter as tk

import bot

CELL, EDGE = 42, 34
SIDE = 2 * EDGE + 14 * CELL
WOOD, LINE, INK = "#e9c98f", "#8b6b3a", "#2a2118"


def winning_line(board, r, c):
    """5 vai vairāk vienādi simboli caur (r, c) vai None."""
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        line = [(r, c)]
        for way in (1, -1):
            y, x = r + dr * way, c + dc * way
            while 0 <= y < 15 and 0 <= x < 15 and board[y][x] == board[r][c]:
                line.append((y, x))
                y, x = y + dr * way, x + dc * way
        if len(line) >= 5:
            return line
    return None


class Game:
    def __init__(self, root):
        self.root = root
        root.title("5 rindā pret " + bot.BOT_NAME)
        root.configure(bg="#f6ead2")
        root.resizable(False, False)
        self.status = tk.Label(root, bg="#f6ead2", fg=INK, font=("Segoe UI", 13, "bold"))
        self.status.pack(pady=(10, 4))
        self.canvas = tk.Canvas(root, width=SIDE, height=SIDE, bg=WOOD, highlightthickness=0)
        self.canvas.pack(padx=12)
        self.canvas.bind("<Button-1>", self.click)
        self.bar = tk.Frame(root, bg="#f6ead2")
        self.bar.pack(pady=10)
        self.answers = queue.Queue()
        self.round = 0
        self.new_game(human_starts=True)
        self.poll()

    # --- pogas un zīmēšana ---
    def buttons(self, *choices):
        for widget in self.bar.winfo_children():
            widget.destroy()
        for text, action in (*choices, ("Jauna: sāku es", lambda: self.new_game(True)),
                             ("Jauna: sāk bots", lambda: self.new_game(False))):
            tk.Button(self.bar, text=text, command=action, font=("Segoe UI", 10), padx=10, pady=4,
                      relief="flat", bg="#fff7e6", fg=INK).pack(side="left", padx=4)

    def draw(self):
        c = self.canvas
        c.delete("all")
        for k in range(15):
            at = EDGE + k * CELL
            c.create_line(EDGE, at, SIDE - EDGE, at, fill=LINE)
            c.create_line(at, EDGE, at, SIDE - EDGE, fill=LINE)
            c.create_text(at, 13, text=k, fill=LINE, font=("Segoe UI", 9))
            c.create_text(13, at, text=k, fill=LINE, font=("Segoe UI", 9))
        for r in range(15):
            for k in range(15):
                if self.board[r][k] != "_":
                    x, y, black = EDGE + k * CELL, EDGE + r * CELL, self.board[r][k] == "X"
                    c.create_oval(x - 17, y - 17, x + 17, y + 17, fill=INK if black else "#fffdf8", outline=INK)
        if self.last:
            r, k = self.last
            c.create_oval(EDGE + k * CELL - 5, EDGE + r * CELL - 5, EDGE + k * CELL + 5, EDGE + r * CELL + 5,
                          fill="#e4572e", outline="")
        for r, k in self.line or ():
            c.create_oval(EDGE + k * CELL - 19, EDGE + r * CELL - 19, EDGE + k * CELL + 19, EDGE + r * CELL + 19,
                          outline="#e4572e", width=3)

    # --- bots domā atsevišķā pavedienā, lai logs nesastingst ---
    def ask(self, function, *args, then):
        self.thinking = True
        ticket = self.round
        copy = [list(row) for row in self.board]
        threading.Thread(target=lambda: self.answers.put((ticket, then, function(copy, *args))), daemon=True).start()

    def poll(self):
        while not self.answers.empty():
            ticket, then, answer = self.answers.get()
            if ticket == self.round:           # atbilde uz iepriekšēju spēli vairs neinteresē
                self.thinking = False
                then(answer)
        self.root.after(40, self.poll)

    # --- Swap2 atklātne ---
    def new_game(self, human_starts):
        self.round += 1
        self.board = [["_"] * 15 for _ in range(15)]
        self.last = self.line = None
        self.human, self.turn, self.thinking = None, None, False
        self.placing = []                      # simboli, kas cilvēkam atklātnē vēl jānoliek
        self.buttons()
        if human_starts:
            self.after_placing = lambda: self.ask(bot.swap2_respond, then=self.bot_responded)
            self.place_next(["X", "O", "X"])
        else:
            self.ask(bot.swap2_propose, then=self.bot_proposed)
            self.status.configure(text="Bots liek atklātni")
        self.draw()

    def place_next(self, marks):
        self.placing = marks
        name = {"X": "melno (X)", "O": "balto (O)"}
        if marks:
            self.status.configure(text=f"Atklātne: noliec {name[marks[0]]}, vēl {len(marks)}")
        else:
            self.status.configure(text="Bots izvēlas krāsu")
            self.after_placing()

    def bot_proposed(self, moves):
        for r, c, mark in moves:
            self.board[r][c] = mark
        self.status.configure(text="Izvēlies krāsu. Nākamais gājiens ir baltajiem")
        self.buttons(("Ņemu melnos", lambda: self.start("X")), ("Ņemu baltos", lambda: self.start("O")),
                     ("Lieku vēl divus", self.human_places_two))
        self.draw()

    def human_places_two(self):
        self.buttons()
        self.after_placing = lambda: self.ask(
            bot.swap2_final_choice, then=lambda mark: self.start("O" if mark == "X" else "X"))
        self.place_next(["X", "O"])

    def bot_responded(self, answer):
        if answer["action"] == "PLACE_TWO":
            for r, c, mark in answer["moves"]:
                self.board[r][c] = mark
            self.buttons(("Ņemu melnos", lambda: self.start("X")), ("Ņemu baltos", lambda: self.start("O")))
            self.draw()
        else:
            self.start("O" if answer["action"] == "TAKE_X" else "X")

    # --- partija ---
    def start(self, human):
        self.human, self.turn = human, "O"
        self.buttons()
        self.next_turn()

    def next_turn(self):
        self.draw()
        colour = "melnie" if self.human == "X" else "baltie"
        if self.turn == self.human:
            self.status.configure(text=f"Tavs gājiens ({colour})")
        else:
            self.status.configure(text="Bots domā")
            self.ask(bot.get_move, self.turn, then=lambda move: self.play(*move))

    def play(self, r, c):
        self.board[r][c], self.last = self.turn, (r, c)
        self.line = winning_line(self.board, r, c)
        full = all(mark != "_" for row in self.board for mark in row)
        if self.line or full:
            text = "Neizšķirts" if not self.line else "Tu uzvarēji!" if self.turn == self.human else "Bots uzvarēja"
            self.turn = None
            self.status.configure(text=text)
            self.draw()
            return
        self.turn = "O" if self.turn == "X" else "X"
        self.next_turn()

    def click(self, event):
        r, c = round((event.y - EDGE) / CELL), round((event.x - EDGE) / CELL)
        if self.thinking or not (0 <= r < 15 and 0 <= c < 15) or self.board[r][c] != "_":
            return
        if self.placing:
            self.board[r][c] = self.placing[0]
            self.place_next(self.placing[1:])
            self.draw()
        elif self.turn and self.turn == self.human:
            self.play(r, c)


if __name__ == "__main__":
    window = tk.Tk()
    Game(window)
    window.mainloop()
