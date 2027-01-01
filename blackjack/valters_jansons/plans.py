"""Kāpēc bot.py liek 200 žetonus līdz 1950 un pēc tam 10. Turnīram šis fails nav vajadzīgs.

    python plans.py            # ap 2 minūtēm

1. Izspēlē daudz roku un saskaita, cik bieži roka dod -2, -1, 0, +1, +1,5, +2 likmes.
2. Zina, ar cik žetoniem turnīrā uzvarēja citi boti (40 turnīri bez manis).
3. Katram mērķim un likmei izrēķina iespēju pēc 100 partijām būt pirmajam. Nejaušības šeit vairs nav:
   iet no beigām uz sākumu un katram žetonu skaitam svērti saskaita visus iznākumus.
"""
import bisect
import random
from collections import Counter

import bot

# Uzvarētāja žetoni 40 turnīros (tournament_cli.py --turniri 40 --seed 100), kad manis tur vēl nebija
WINNERS = (814, 1090, 1152, 1155, 1202, 1280, 1288, 1502, 1523, 1565, 1620, 1664, 1670, 1675, 1680, 1724, 1754, 1769, 1770, 1780, 1887, 1900, 1933, 1940, 1975, 1988, 1992, 2300, 2400, 2491, 2564, 2778, 3000, 3600)
STEP, SIZE, ROUNDS = 10, 601, 100         # žetoni ar soli 10, no 0 līdz 6000


def play_hand(rng):
    """Viena roka no svaigas kurpes. Atgriež peļņu likmēs."""
    shoe = [value + suit for value in bot.POINTS for suit in "HDCS"] * bot.DECKS
    rng.shuffle(shoe)
    hand, dealer = [shoe.pop(), shoe.pop()], [shoe.pop(), shoe.pop()]
    natural = lambda cards: len(cards) == 2 and bot.total_of(cards)[0] == 21
    if natural(hand):
        return 0 if natural(dealer) else 1.5
    waiting, done = [(hand, False)], []
    while waiting:
        hand, was_split = waiting.pop()
        bet = 1
        while bot.total_of(hand)[0] < 21 and not (was_split and hand[0][0] == "A"):
            two = len(hand) == 2
            pair = two and not was_split and bot.POINTS[hand[0][:-1]] == bot.POINTS[hand[1][:-1]]
            action = bot.decide_action(hand, dealer[0], hand + dealer[:1], two, pair)
            if action == "SPLIT":
                waiting += [([card, shoe.pop()], True) for card in hand]
                hand = None
                break
            if action == "STAND":
                break
            hand = hand + [shoe.pop()]
            if action == "DOUBLE":
                bet = 2
                break
        if hand:
            done.append((bot.total_of(hand)[0], bet))
    while bot.total_of(dealer)[0] < 17:
        dealer.append(shoe.pop())
    end, result = bot.total_of(dealer)[0], 0
    for total, bet in done:
        if total > 21 or natural(dealer) or total < end <= 21:
            result -= bet
        elif end > 21 or total > end:
            result += bet
    return result


def chance_to_win(results, target, big_bet):
    """Iespēja būt pirmajam, ja sāk ar 1000 un līdz mērķim liek big_bet, pēc tam 10."""
    value = [bisect.bisect_left(WINNERS, k * STEP) / len(WINNERS) for k in range(SIZE)]
    for _ in range(ROUNDS):
        following = value[:]
        for k in range(1, SIZE):
            bet = 1 if k * STEP >= target else max(1, min(big_bet // STEP, k // 2))
            total = 0.0
            for result, p in results:
                place = min(SIZE - 1, max(0, k + result * bet))
                low = int(place)
                high = min(SIZE - 1, low + 1)
                total += p * (value[low] + (place - low) * (value[high] - value[low]))
            following[k] = total
        value = following
    return value[1000 // STEP]


if __name__ == "__main__":
    rng, count = random.Random(42), 20_000
    tally = Counter(play_hand(rng) for _ in range(count))
    results = sorted((result, n / count) for result, n in tally.items())
    print("Rokas iznākumi:", ", ".join(f"{r:+g}: {p:.1%}" for r, p in results))
    print(f"Vidēji {sum(r * p for r, p in results):+.4f} likmes no {count} rokām\n")
    bets = (10, 50, 100, 200)
    print("Mērķis  " + "".join(f"likme {bet:<6}" for bet in bets))
    for target in (1300, 1500, 1700, 1850, 1950, 2050, 2300, 2600):
        print(f"{target:<8}" + "".join(f"{chance_to_win(results, target, bet):<12.1%}" for bet in bets))
