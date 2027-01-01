"""Pārbauda bota gājienus zināmās situācijās. Palaist: python -m unittest test_bot -v"""
import copy
import random
import time
import unittest

import bot


def board_with(x=(), o=()):
    board = [["_"] * 15 for _ in range(15)]
    for cells, mark in ((x, "X"), (o, "O")):
        for r, c in cells:
            board[r][c] = mark
    return board


class Shapes(unittest.TestCase):
    def level(self, board, r, c, direction=0):
        i = (r + bot.PAD) * bot.W + c + bot.PAD
        return bot.LEVEL[bot.ME_X][bot.Position(board).codes[direction * bot.SIZE + i]]

    def test_levels(self):
        three = board_with(x=[(7, 5), (7, 6), (7, 7)])
        self.assertEqual(self.level(three, 7, 8), bot.OPEN4)
        self.assertEqual(self.level(three, 7, 4), bot.OPEN4)
        self.assertEqual(self.level(three, 7, 9), bot.FOUR)
        closed = board_with(x=[(7, 5), (7, 6), (7, 7)], o=[(7, 4)])
        self.assertEqual(self.level(closed, 7, 8), bot.FOUR)
        four = board_with(x=[(7, 0), (7, 1), (7, 3), (7, 4)])
        self.assertEqual(self.level(four, 7, 2), bot.FIVE)

    def test_undo_restores_everything(self):
        rng, position = random.Random(42), bot.Position(board_with())
        state = lambda: copy.deepcopy((position.codes, position.value, position.attack, position.hot, position.hash))
        before, played = state(), rng.sample(bot.INSIDE, 80)
        for number, i in enumerate(played):
            position.place(i, 1 + number % 2)
        for i in reversed(played):
            position.undo(i)
        self.assertEqual(state(), before)


class Moves(unittest.TestCase):
    def test_wins_at_once(self):
        row = [(7, c) for c in range(3, 7)]
        self.assertIn(bot.get_move(board_with(x=row, o=[(8, c) for c in range(3, 7)]), "X"), [(7, 2), (7, 7)])

    def test_blocks_four(self):
        self.assertEqual(bot.get_move(board_with(x=[(7, c) for c in range(4)], o=[(0, 0), (1, 5), (9, 9)]), "O"), (7, 4))

    def test_finds_win_by_fours(self):
        """Divi aizvērti trijnieki krustojas: gājiens krustpunktā dod divus četriniekus reizē."""
        x = [(7, 4), (7, 5), (7, 6), (4, 7), (5, 7), (6, 7)]
        o = [(7, 3), (3, 7), (0, 0), (14, 14), (0, 14), (14, 0)]
        self.assertEqual(bot.get_move(board_with(x, o), "X"), (7, 7))

    def test_random_boards_time_and_legality(self):
        rng, slowest = random.Random(42), 0
        for number in range(12):
            cells = rng.sample([(r, c) for r in range(15) for c in range(15)], number * 18 + 4)
            board = board_with(cells[::2], cells[1::2])
            before = copy.deepcopy(board)
            began = time.perf_counter()
            r, c = bot.get_move(board, "X")
            slowest = max(slowest, time.perf_counter() - began)
            self.assertEqual(board, before)
            self.assertEqual(board[r][c], "_")
        self.assertLess(slowest, 0.5)

    def test_last_free_cell(self):
        board = [["X" if (r // 2 + c) % 2 else "O" for c in range(15)] for r in range(15)]
        board[3][11] = "_"
        self.assertEqual(bot.get_move(board, "O"), (3, 11))


class Swap2(unittest.TestCase):
    def test_formats(self):
        for _ in range(20):
            moves = bot.swap2_propose(board_with())
            self.assertEqual(sorted(mark for _, _, mark in moves), ["O", "X", "X"])
            self.assertEqual(len({(r, c) for r, c, _ in moves}), 3)
            self.assertTrue(all(0 <= r < 15 and 0 <= c < 15 for r, c, _ in moves))
        board = board_with(x=[(7, 7), (6, 9)], o=[(8, 8)])
        self.assertIn(bot.swap2_respond(board), ({"action": "TAKE_X"}, {"action": "TAKE_O"}))
        board[5][5], board[9][9] = "X", "O"
        self.assertIn(bot.swap2_final_choice(board), ("X", "O"))


if __name__ == "__main__":
    unittest.main()
