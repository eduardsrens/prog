"""Taktisks 5-rindu bots 15x15 laukumam ar Swap2 atklātni."""

from __future__ import annotations

import time

BOT_NAME = "Enia — līniju taktika"
SIZE = 15
EMPTY = "_"
PLAYERS = ("X", "O")
AXES = ((0, 1), (1, 0), (1, 1), (1, -1))
MOVE_BUDGET = 0.72


def _other(player: str) -> str:
    return "O" if player == "X" else "X"


def _validate(board):
    if len(board) != SIZE or any(len(row) != SIZE for row in board):
        raise ValueError("Laukumam jābūt 15x15.")
    if any(cell not in (EMPTY, "X", "O") for row in board for cell in row):
        raise ValueError("Atļautie simboli ir _, X un O.")


def _empty_squares(board):
    return [(r, c) for r in range(SIZE) for c in range(SIZE)
            if board[r][c] == EMPTY]


def _nearby_squares(board):
    stones = [(r, c) for r in range(SIZE) for c in range(SIZE)
              if board[r][c] in PLAYERS]
    if not stones:
        return [(7, 7)]
    pool = set()
    for r, c in stones:
        for nr in range(max(0, r - 2), min(SIZE, r + 3)):
            for nc in range(max(0, c - 2), min(SIZE, c + 3)):
                if board[nr][nc] == EMPTY:
                    pool.add((nr, nc))
    return list(pool) if pool else _empty_squares(board)


def _ray_length(board, r, c, dr, dc, player):
    count = 0
    r += dr
    c += dc
    while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
        count += 1
        r += dr
        c += dc
    open_end = 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == EMPTY
    return count, int(open_end)


def _run_points(length, open_ends):
    """Punkti par vienu nepārtrauktu virkni un tās brīvajiem galiem."""
    if length >= 5:
        return 10_000_000
    base = (0, 3, 22, 240, 8_000)[length]
    if open_ends == 0:
        return base // 4
    return base * open_ends


def _line_points(board, square, player):
    r, c = square
    score = 0
    for dr, dc in AXES:
        left, left_open = _ray_length(board, r, c, -dr, -dc, player)
        right, right_open = _ray_length(board, r, c, dr, dc, player)
        score += _run_points(1 + left + right, left_open + right_open)
    return score


def _makes_five(board, square, player):
    return _line_points(board, square, player) >= 10_000_000


def _winning_squares(board, player, choices=None):
    if choices is None:
        choices = _nearby_squares(board)
    return [square for square in choices if _makes_five(board, square, player)]


def _score_move(board, square, player):
    """Uzbrukuma un aizsardzības vērtība ap kandidāta lauciņu."""
    r, c = square
    board[r][c] = player
    try:
        attack = _line_points(board, square, player)
        block = _line_points(board, square, _other(player))
    finally:
        board[r][c] = EMPTY
    center = 20 - abs(r - 7) - abs(c - 7)
    return attack + (block * 4 // 5) + center


def _ranked(board, player, choices, limit):
    return sorted(choices, key=lambda sq: _score_move(board, sq, player), reverse=True)[:limit]


def _fork_starts(board, player, choices, deadline=None):
    """Atrod gājienus, kas rada vismaz divas tūlītējas uzvaras vietas."""
    result = []
    for square in _ranked(board, player, choices, min(18, len(choices))):
        if deadline is not None and time.perf_counter() >= deadline:
            break
        r, c = square
        board[r][c] = player
        try:
            if len(_winning_squares(board, player)) >= 2:
                result.append(square)
        finally:
            board[r][c] = EMPTY
    return result


def _reply_risk(board, square, player, deadline):
    """Novērtē pretinieka bīstamākās atbildes pēc kandidāta gājiena."""
    foe = _other(player)
    r, c = square
    board[r][c] = player
    risk = 0
    try:
        options = _ranked(board, foe, _nearby_squares(board), 10)
        for reply in options:
            if time.perf_counter() >= deadline:
                break
            rr, cc = reply
            if _makes_five(board, reply, foe):
                risk = max(risk, 4)
                continue
            board[rr][cc] = foe
            try:
                threats = len(_winning_squares(board, foe))
                if threats >= 2:
                    risk = max(risk, 3)
                elif threats == 1:
                    risk = max(risk, 2)
            finally:
                board[rr][cc] = EMPTY
    finally:
        board[r][c] = EMPTY
    return risk


def get_move(board: list[list[str]], player: str) -> tuple[int, int]:
    """Atgriež legālu (rinda, kolonna) gājienu, nemainot ievades laukumu."""
    _validate(board)
    if player not in PLAYERS:
        raise ValueError("Spēlētājam jābūt X vai O.")

    deadline = time.perf_counter() + MOVE_BUDGET
    work = [row[:] for row in board]
    empty = _empty_squares(work)
    if not empty:
        raise ValueError("Laukumā nav brīvu rūtiņu.")
    candidates = _nearby_squares(work)
    foe = _other(player)

    own_wins = _winning_squares(work, player, candidates)
    if own_wins:
        return own_wins[0]
    enemy_wins = _winning_squares(work, foe, candidates)
    if len(enemy_wins) == 1:
        return enemy_wins[0]

    own_forks = _fork_starts(work, player, candidates, deadline)
    if own_forks:
        return own_forks[0]
    enemy_forks = _fork_starts(work, foe, candidates, deadline)
    if len(enemy_forks) == 1:
        return enemy_forks[0]

    shortlist = _ranked(work, player, candidates, min(12, len(candidates)))
    best_move = shortlist[0]
    best_value = float("-inf")
    for square in shortlist:
        if time.perf_counter() >= deadline:
            break
        value = _score_move(work, square, player)
        r, c = square
        work[r][c] = player
        try:
            continuations = len(_winning_squares(work, player))
            value += 2_000_000 if continuations >= 2 else 450_000 if continuations == 1 else 0
        finally:
            work[r][c] = EMPTY
        risk = _reply_risk(work, square, player, deadline)
        value -= (0, 0, 500_000, 1_500_000, 2_400_000)[risk]
        if value > best_value:
            best_move, best_value = square, value
    return best_move


def swap2_propose(board: list[list[str]]) -> list[tuple[int, int, str]]:
    """Piedāvā tuvu centram izvietotus, ne vienā taisnā rindā esošus akmeņus."""
    _validate(board)
    if any(cell != EMPTY for row in board for cell in row):
        raise ValueError("Swap2 sākuma laukumam jābūt tukšam.")
    return [(6, 7, "X"), (7, 7, "O"), (8, 8, "X")]


def _position_grade(board, player):
    choices = _nearby_squares(board)
    if not choices:
        return 0
    top = _ranked(board, player, choices, min(3, len(choices)))
    weights = (1.0, 0.35, 0.15)
    return int(sum(_score_move(board, sq, player) * weights[i]
                   for i, sq in enumerate(top)))


def swap2_respond(board) -> dict:
    """Izvēlas krāsu vai PLACE_TWO, salīdzinot pozīcijas pēc papildu gājieniem."""
    _validate(board)
    if sum(cell != EMPTY for row in board for cell in row) != 3:
        raise ValueError("Swap2 atbildei laukumā jābūt trim akmeņiem.")
    if sum(row.count("X") for row in board) != 2 or sum(row.count("O") for row in board) != 1:
        raise ValueError("Sākuma pozīcijā jābūt diviem X un vienam O.")

    work = [row[:] for row in board]
    grade_x = _position_grade(work, "X")
    grade_o = _position_grade(work, "O")
    take = {"action": "TAKE_X" if grade_x >= grade_o else "TAKE_O"}

    choices = _nearby_squares(work)
    x_options = _ranked(work, "X", choices, min(7, len(choices)))
    best_pair = None
    best_pair_score = None
    for x_sq in x_options:
        xr, xc = x_sq
        work[xr][xc] = "X"
        try:
            o_options = _ranked(work, "O", _nearby_squares(work), 7)
            for o_sq in o_options:
                if o_sq == x_sq:
                    continue
                orow, ocol = o_sq
                work[orow][ocol] = "O"
                try:
                    after_x = _position_grade(work, "X")
                    after_o = _position_grade(work, "O")
                    gap = abs(after_x - after_o)
                    quality = min(after_x, after_o) - gap // 3
                    if best_pair_score is None or quality > best_pair_score:
                        best_pair_score = quality
                        best_pair = (x_sq, o_sq, after_x, after_o)
                finally:
                    work[orow][ocol] = EMPTY
        finally:
            work[xr][xc] = EMPTY

    if best_pair is not None:
        x_sq, o_sq, after_x, after_o = best_pair
        before_gap = abs(grade_x - grade_o)
        after_gap = abs(after_x - after_o)
        if before_gap and after_gap * 100 < before_gap * 60:
            return {"action": "PLACE_TWO", "moves": [
                (x_sq[0], x_sq[1], "X"),
                (o_sq[0], o_sq[1], "O"),
            ]}
    return take


def swap2_final_choice(board) -> str:
    """Pēc PLACE_TWO izvēlas krāsu ar labāko tuvāko turpinājumu."""
    _validate(board)
    if sum(cell != EMPTY for row in board for cell in row) != 5:
        raise ValueError("Krāsas izvēlei laukumā jābūt pieciem akmeņiem.")
    if {sum(row.count(mark) for row in board) for mark in PLAYERS} != {2, 3}:
        raise ValueError("Pēc PLACE_TWO jābūt trim vienas un diviem otras krāsas akmeņiem.")
    x_grade = _position_grade(board, "X")
    o_grade = _position_grade(board, "O")
    return "X" if x_grade >= o_grade else "O"
