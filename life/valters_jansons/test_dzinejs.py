"""Pārbaudes ar figūrām, kuru uzvedība ir zināma. Palaist: python -m unittest test_dzinejs -v"""
import random
import unittest

import dzinejs as d


def run(cells, generations, rule="B3/S23"):
    cells, (born, survive) = dict.fromkeys(cells, 1), d.parse_rule(rule)
    for _ in range(generations):
        cells = d.step(cells, born, survive)
    return set(cells)


class Rules(unittest.TestCase):
    def test_every_neighbour_count(self):
        """Visi 18 gadījumi: dzīva vai tukša šūna ar 0-8 kaimiņiem."""
        for alive in (False, True):
            for n in range(9):
                cells = set(d.NEIGHBOURS[:n]) | ({(0, 0)} if alive else set())
                self.assertEqual((0, 0) in run(cells, 1), n == 3 or (alive and n == 2), (alive, n))

    def test_glider_moves_diagonally(self):
        glider = d.from_rle(d.FIGURES["Glaiders"])
        self.assertEqual(run(glider, 4), {(r + 1, c + 1) for r, c in glider})

    def test_oscillator_periods(self):
        for name, period in (("Mirgotājs", 2), ("Pulsārs", 3), ("Pentadekatlons", 15)):
            cells = d.from_rle(d.FIGURES[name])
            self.assertEqual(run(cells, period), cells, name)
            self.assertNotEqual(run(cells, 1), cells, name)

    def test_gun_shoots_one_glider_in_30_generations(self):
        gun = d.from_rle(d.FIGURES["Gospera lielgabals"])
        self.assertEqual(len(gun), 36)
        self.assertEqual(len(run(gun, 30)), 36 + 5)

    def test_diehard_dies_at_130(self):
        cells = d.from_rle(d.FIGURES["Diehard (izmirst 130. paaudzē)"])
        self.assertTrue(run(cells, 129))
        self.assertFalse(run(cells, 130))

    def test_age_grows(self):
        block = dict.fromkeys(d.from_rle("2o$2o!"), 1)
        self.assertEqual(set(d.step(d.step(block)).values()), {3})

    def test_lonely_cell_with_s0(self):
        self.assertEqual(run({(0, 0)}, 5, "B3/S0"), {(0, 0)})

    def test_bad_rules_are_rejected(self):
        for text in ("", "3/23", "B3", "B0/S23", "B9/S2", "Bx/S2"):
            with self.assertRaises(ValueError, msg=text):
                d.parse_rule(text)


class Tools(unittest.TestCase):
    def test_rle_round_trip(self):
        rng = random.Random(42)
        for size in (1, 5, 20):
            cells = d.soup(size, 0.5, rng) | {(0, 0)}
            self.assertEqual(d.from_rle(d.to_rle(cells)), set(d.normalise(cells)))

    def test_four_rotations_give_the_same(self):
        ship = d.from_rle(d.FIGURES["Vieglais kosmosa kuģis"])
        turned = ship
        for _ in range(4):
            turned = d.rotate(turned)
        self.assertEqual(turned, ship)

    def test_objects_are_named_in_every_phase(self):
        glider = {(r + 20, c) for r, c in d.from_rle("bo$2bo$3o!")}
        cells = glider | d.from_rle("2o$2o!") | {(0, c + 10) for c in range(3)}
        for generation in range(4):
            self.assertEqual(d.objects(run(cells, generation)), {"glaiders": 1, "bloks": 1, "mirgotājs": 1})

    def test_r_pentomino_lifetime(self):
        cells = d.from_rle(d.FIGURES["R-pentomino"])
        self.assertAlmostEqual(d.lifetime(cells, *d.parse_rule("B3/S23")), 1103, delta=15)


if __name__ == "__main__":
    unittest.main()
