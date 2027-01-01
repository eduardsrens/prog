"""No kurienes nāk skaitļi VALUE un TEMPO failā bot.py.

1. Bots izspēlē partijas pats pret sevi ar nejaušām atklātnēm.
2. Katrā mierīgā pozīcijā saskaita, cik brīvu rūtiņu dotu katra līmeņa figūru man un pretiniekam.
3. Loģistiskā regresija noskaidro, cik katra figūra maina iespēju uzvarēt. Tie ir svari.

    pip install numpy scikit-learn
    python svari.py 600        # partiju skaits, dažas minūtes

Turnīram šis fails nav vajadzīgs.
"""
import random
import sys
from multiprocessing import Pool

import bot


def is_five(board, r, c):
    mark = board[r][c]
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        length = 1
        for way in (1, -1):
            y, x = r + dr * way, c + dc * way
            while 0 <= y < bot.N and 0 <= x < bot.N and board[y][x] == mark:
                length, y, x = length + 1, y + dr * way, x + dc * way
        if length >= 5:
            return True
    return False


def describe(position, p):
    """[starpība starp maniem un pretinieka TWO..OPEN4 skaitu, mani 4+3 un 3+3, pretinieka 4+3], mierīgi?"""
    counts = [0] * 9
    for i in bot.INSIDE:
        if position.cells[i] == bot.EMPTY:
            for place in range(i, 4 * bot.SIZE, bot.SIZE):
                counts[bot.LEVEL[p][position.codes[place]]] += 1
                counts[bot.LEVEL[3 - p][position.codes[place]]] -= 1
    mine, theirs = position.hot[p], position.hot[3 - p]
    row = counts[bot.TWO:bot.FIVE]
    row.append(sum(i in mine[bot.FOUR] for i in mine[bot.OPEN3]))
    row.append(sum(n >= 2 and i not in mine[bot.FOUR] for i, n in mine[bot.OPEN3].items()))
    row.append(-sum(i in theirs[bot.FOUR] for i in theirs[bot.OPEN3]))
    quiet = not mine[bot.FIVE] and not theirs[bot.FIVE] and position.winning_cell(p) is None
    return row, quiet


def self_play(seed):
    bot.THINK_TIME = 0.03
    rng = random.Random(seed)
    board = [["_"] * bot.N for _ in range(bot.N)]
    start = [(r, c) for r in range(5, 10) for c in range(5, 10)]
    for number, (r, c) in enumerate(rng.sample(start, 6)):
        board[r][c] = "XO"[number % 2]
    rows, mark = [], "X"
    for _ in range(200):
        row, quiet = describe(bot.Position(board), bot.CODE[mark])
        if quiet:
            rows.append((row, mark))
        r, c = bot.get_move(board, mark)
        board[r][c] = mark
        if is_five(board, r, c):
            return [(row, int(who == mark)) for row, who in rows]
        mark = "O" if mark == "X" else "X"
    return []                                  # neizšķirts neko nemāca


if __name__ == "__main__":
    import numpy as np
    from sklearn.linear_model import LogisticRegression

    games = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    with Pool() as pool:
        data = [item for game in pool.imap_unordered(self_play, range(games)) for item in game]
    x, y = np.array([row for row, _ in data], float), np.array([won for _, won in data])
    scale = x.std(axis=0) + 1e-9
    model = LogisticRegression(max_iter=3000).fit(x / scale, y)
    names = ("TWO", "OPEN2", "THREE", "OPEN3", "FOUR", "OPEN4", "mans 4+3", "mans 3+3", "pretinieka 4+3")
    print(f"{len(data)} pozīcijas no {games} partijām, uzvarētāju uzmin {model.score(x / scale, y):.0%}")
    for name, weight in zip(names, model.coef_[0] / scale * 1000):
        print(f"  {name:15s} {weight:7.0f}")
    print(f"  {'TEMPO':15s} {model.intercept_[0] * 1000:7.0f}")
