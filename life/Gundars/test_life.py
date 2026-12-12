"""Pārbauda simulācijas noteikumus bez grafiskās saskarnes.

    python -m unittest life/Gundars/test_life.py -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from life import PATTERNS, load_cells, parse_pattern, parse_rule, rotate, save_cells, step  # noqa: E402

CONWAY = parse_rule("B3/S23")


def run(cells, generations, size=20, rule=CONWAY, wrap=True):
    for _ in range(generations):
        cells = step(cells, size, size, *rule, wrap=wrap)
    return cells


def from_pattern(name, top=5, left=5, owner=1):
    return {(top + r, left + c): owner for r, c in parse_pattern(PATTERNS[name])}


class Rules(unittest.TestCase):
    def test_parse_rule(self):
        self.assertEqual(parse_rule("B3/S23"), ({3}, {2, 3}))
        self.assertEqual(parse_rule("b36/s23"), ({3, 6}, {2, 3}))
        self.assertEqual(parse_rule("23/3"), ({3}, {2, 3}))       # vecais formāts
        self.assertEqual(parse_rule("B2/S"), ({2}, set()))
        for bad in ("", "B9/S2", "B3S23", "hello"):
            with self.assertRaises(ValueError):
                parse_rule(bad)

    def test_lonely_cell_dies(self):
        self.assertEqual(run({(5, 5): 1}, 1), {})                # < 2 kaimiņi

    def test_overcrowded_cell_dies(self):
        plus = {(5, 5): 1, (4, 5): 1, (6, 5): 1, (5, 4): 1, (5, 6): 1}
        self.assertNotIn((5, 5), run(plus, 1))                   # 4 kaimiņi -> mirst

    def test_birth_with_three_neighbours(self):
        cells = {(4, 4): 1, (4, 6): 1, (6, 5): 1}
        self.assertIn((5, 5), run(cells, 1))

    def test_all_cells_update_at_once(self):
        blinker = from_pattern("Blinkers (periods 2)")
        once = run(blinker, 1)
        self.assertEqual(sorted(once), [(4, 6), (5, 6), (6, 6)])  # horizontāls -> vertikāls
        self.assertEqual(run(blinker, 2), blinker)

    def test_block_is_still(self):
        block = from_pattern("Bloks (stabils)")
        self.assertEqual(run(block, 5), block)

    def test_glider_moves_diagonally(self):
        glider = from_pattern("Glaiders")
        moved = {(r + 1, c + 1): o for (r, c), o in glider.items()}
        self.assertEqual(run(glider, 4), moved)

    def test_glider_wraps_around_torus(self):
        glider = from_pattern("Glaiders", 0, 0)
        self.assertEqual(run(glider, 4 * 20, size=20), glider)  # 20 soļi pa diagonāli = atpakaļ sākumā

    def test_no_wrap_edges_are_dead(self):
        blinker = {(0, 0): 1, (0, 1): 1, (0, 2): 1}
        self.assertEqual(sorted(run(blinker, 1, wrap=False)), [(0, 1), (1, 1)])

    def test_pulsar_period_3(self):
        pulsar = from_pattern("Pulsārs (periods 3)", 3, 3)
        self.assertNotEqual(run(pulsar, 1), pulsar)
        self.assertEqual(run(pulsar, 3), pulsar)

    def test_highlife_birth_with_six(self):
        # Tukšajai šūnai (5, 5) ir 6 dzīvi kaimiņi: Konvejā tā paliek tukša, HighLife (B36) atdzimst
        cells = {(4, 4): 1, (4, 5): 1, (4, 6): 1, (5, 4): 1, (5, 6): 1, (6, 4): 1}
        self.assertNotIn((5, 5), run(cells, 1))
        self.assertIn((5, 5), run(cells, 1, rule=parse_rule("B36/S23")))


class TwoPlayers(unittest.TestCase):
    def test_newborn_takes_majority_colour(self):
        cells = {(4, 4): 2, (4, 6): 2, (6, 5): 1}
        self.assertEqual(run(cells, 1)[(5, 5)], 2)

    def test_survivor_keeps_colour(self):
        block = from_pattern("Bloks (stabils)", owner=2)
        self.assertTrue(all(o == 2 for o in run(block, 3).values()))


class PatternsAndFiles(unittest.TestCase):
    def test_rotate_four_times_is_identity(self):
        lwss = parse_pattern(PATTERNS["Viegls kosmosa kuģis (LWSS)"])
        self.assertEqual(rotate(rotate(rotate(rotate(lwss)))), sorted(lwss))

    def test_save_and_load(self):
        cells = {(0, 0): 1, (2, 5): 2, (7, 3): 1}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.cells"
            save_cells(path, cells, 10, 8, "B36/S23")
            loaded, width, height, rule = load_cells(path)
        self.assertEqual((loaded, width, height, rule), (cells, 10, 8, "B36/S23"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
