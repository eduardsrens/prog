"""Palaist: python -m unittest test_bot -v"""
import random
import time
import unittest

import bot

DECK = [value + suit for value in bot.POINTS for suit in "HDCS"] * 4


def best(hand, upcard, can_double=True, can_split=False):
    return bot.decide_action(hand, upcard, hand + [upcard], can_double, can_split)


class Decisions(unittest.TestCase):
    def test_known_answers(self):
        """Ar svaigu kurpi aprēķinam jāsakrīt ar labi zināmiem pamatstratēģijas gājieniem."""
        for hand, upcard, answer in ((["TH", "7S"], "TD", "STAND"), (["TH", "2S"], "TD", "HIT"),
                                     (["TH", "6S"], "6D", "STAND"), (["5H", "6S"], "6D", "DOUBLE"),
                                     (["AH", "7S"], "9D", "HIT"), (["AH", "8S"], "7D", "STAND")):
            self.assertEqual(best(hand, upcard), answer, (hand, upcard))
        self.assertEqual(best(["8H", "8S"], "6D", can_split=True), "SPLIT")
        self.assertEqual(best(["TH", "KS"], "6D", can_split=True), "STAND")

    def test_aces(self):
        self.assertEqual(bot.total_of(["AH", "6S"]), (17, True))
        self.assertEqual(bot.total_of(["AH", "6S", "TD"]), (17, False))
        self.assertEqual(bot.total_of(["AH", "AS", "9D"]), (21, True))

    def test_dealer_chances_sum_to_one(self):
        for upcard in range(1, 11):
            table = bot.Table(upcard, bot.chances([]))
            self.assertAlmostEqual(table.bust + table.blackjack + sum(table.ends.values()), 1)

    def test_random_hands_are_legal_and_fast(self):
        rng, slowest = random.Random(42), 0
        for _ in range(400):
            rng.shuffle(DECK)
            history = DECK[:rng.randrange(3, 200)]
            hand, upcard = history[:rng.choice((2, 2, 3))], history[-1]
            can_double = len(hand) == 2 and rng.random() < 0.8
            can_split = can_double and bot.POINTS[hand[0][:-1]] == bot.POINTS[hand[1][:-1]]
            began = time.perf_counter()
            action = bot.decide_action(hand, upcard, history, can_double, can_split)
            slowest = max(slowest, time.perf_counter() - began)
            allowed = {"HIT", "STAND"} | ({"DOUBLE"} if can_double else set()) | ({"SPLIT"} if can_split else set())
            self.assertIn(action, allowed)
        self.assertLess(slowest, 0.25)


class Bets(unittest.TestCase):
    def test_always_a_legal_integer(self):
        for bankroll in list(range(10, 3000, 7)) + [10.5, 1234.5]:
            bet = bot.place_bet(bankroll, [], 4.0)
            self.assertIs(type(bet), int)
            self.assertTrue(10 <= bet <= min(200, bankroll), bankroll)

    def test_stops_risking_at_target(self):
        self.assertEqual(bot.place_bet(bot.TARGET - 1, [], 4.0), 200)
        self.assertEqual(bot.place_bet(bot.TARGET, [], 4.0), 10)


if __name__ == "__main__":
    unittest.main()
