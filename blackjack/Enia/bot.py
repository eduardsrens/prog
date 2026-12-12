"""Finite-shoe Blackjack bot using Monte Carlo action evaluation."""

from __future__ import annotations

import random
import time


BOT_NAME = "Enia"

_RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "T", "A")
_HI_LO = {
    "2": 1, "3": 1, "4": 1, "5": 1, "6": 1,
    "7": 0, "8": 0, "9": 0, "T": -1, "A": -1,
}
_DEFAULT_DECKS = 4
_decks_in_shoe = _DEFAULT_DECKS


def _shoe_counts(decks: int) -> dict[str, int]:
    """Return rank counts for the configured number of standard decks."""
    return {rank: (16 if rank == "T" else 4) * decks for rank in _RANKS}


def _rank(card: str) -> str:
    if not isinstance(card, str) or len(card) < 2:
        return ""
    value = card[:-1].upper()
    if value in ("10", "T", "J", "Q", "K"):
        return "T"
    return value if value in _RANKS else ""


def _value(rank: str) -> int:
    if rank == "A":
        return 11
    if rank == "T":
        return 10
    if rank and rank in "23456789":
        return int(rank)
    return 0


def _hand_value(cards: list[str]) -> tuple[int, bool]:
    """Return the best total and whether an Ace still counts as eleven."""
    total = sum(_value(card) for card in cards)
    aces = cards.count("A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0


def _known_shoe(history: list[str], decks: int) -> dict[str, int]:
    """Count unseen ranks; tournament history already includes visible cards."""
    seen = {rank: 0 for rank in _RANKS}
    if isinstance(history, (list, tuple)):
        for card in history:
            rank = _rank(card)
            if rank:
                seen[rank] += 1
    full_shoe = _shoe_counts(decks)
    return {rank: max(0, full_shoe[rank] - seen[rank]) for rank in _RANKS}


def _draw(shoe: dict[str, int], rng: random.Random) -> str:
    remaining = sum(shoe.values())
    if remaining <= 0:
        raise RuntimeError("Simulated shoe exhausted")
    ticket = rng.randrange(remaining)
    for rank in _RANKS:
        ticket -= shoe[rank]
        if ticket < 0:
            shoe[rank] -= 1
            return rank
    raise RuntimeError("Invalid simulated shoe counts")


def _dealer_play(
    upcard: str,
    hole: str,
    shoe: dict[str, int],
    rng: random.Random,
) -> tuple[int, bool]:
    """Dealer draws after player action and stands on every 17, including soft 17."""
    cards = [upcard, hole]
    total, _ = _hand_value(cards)
    while total < 17:
        cards.append(_draw(shoe, rng))
        total, _ = _hand_value(cards)
    return total, total > 21


def _settle(
    player_total: int,
    player_bust: bool,
    dealer_total: int,
    dealer_bust: bool,
    stake: int,
    natural: bool = False,
) -> float:
    """Return net profit in units of the original wager (dealer BJ resolved first)."""
    if player_bust:
        return -float(stake)
    if natural:
        return 1.5 * stake
    if dealer_bust or player_total > dealer_total:
        return float(stake)
    if player_total < dealer_total:
        return -float(stake)
    return 0.0


def _continue_hand(
    cards: list[str],
    dealer: str,
    shoe: dict[str, int],
    rng: random.Random,
    allow_double: bool = False,
) -> tuple[int, bool, int]:
    """Complete a simulated hand with a basic-strategy follow-up policy."""
    stake = 1
    while True:
        total, soft = _hand_value(cards)
        if total >= 21:
            return total, total > 21, stake

        dealer_value = _value(dealer)
        double_now = allow_double and len(cards) == 2
        if soft:
            if total >= 20:
                move = "STAND"
            elif total == 19:
                move = "DOUBLE" if double_now and dealer_value == 6 else "STAND"
            elif total == 18:
                if double_now and 3 <= dealer_value <= 6:
                    move = "DOUBLE"
                elif dealer_value in (2, 7, 8):
                    move = "STAND"
                else:
                    move = "HIT"
            elif total == 17:
                move = "DOUBLE" if double_now and 3 <= dealer_value <= 6 else "HIT"
            elif total in (15, 16):
                move = "DOUBLE" if double_now and 4 <= dealer_value <= 6 else "HIT"
            elif total in (13, 14):
                move = "DOUBLE" if double_now and 5 <= dealer_value <= 6 else "HIT"
            else:
                move = "HIT"
        elif total >= 17:
            move = "STAND"
        elif 13 <= total <= 16:
            move = "STAND" if 2 <= dealer_value <= 6 else "HIT"
        elif total == 12:
            move = "STAND" if 4 <= dealer_value <= 6 else "HIT"
        elif total == 11:
            move = "DOUBLE" if double_now and 2 <= dealer_value <= 10 else "HIT"
        elif total == 10:
            move = "DOUBLE" if double_now and 2 <= dealer_value <= 9 else "HIT"
        elif total == 9:
            move = "DOUBLE" if double_now and 3 <= dealer_value <= 6 else "HIT"
        else:
            move = "HIT"

        if move == "STAND":
            return total, False, stake
        if move == "DOUBLE":
            stake = 2
            cards.append(_draw(shoe, rng))
            total, _ = _hand_value(cards)
            return total, total > 21, stake
        cards.append(_draw(shoe, rng))


def _rollout(
    action: str,
    hand: list[str],
    up: str,
    base_shoe: dict[str, int],
    rng: random.Random,
    can_double: bool,
) -> float:
    """Simulate one action and resolve it against one sampled dealer hand."""
    shoe = base_shoe.copy()

    # The hidden card was dealt before player actions, but is absent from history.
    hole = _draw(shoe, rng)
    player_total, _ = _hand_value(hand)
    player_natural = len(hand) == 2 and player_total == 21
    dealer_natural = (up == "A" and hole == "T") or (up == "T" and hole == "A")

    if dealer_natural:
        if player_natural:
            return 0.0
        return -2.0 if action in ("DOUBLE", "SPLIT") else -1.0
    if player_natural:
        return 1.5

    player_hands: list[tuple[int, bool, int]]
    if action == "STAND":
        player_hands = [(player_total, False, 1)]
    elif action == "HIT":
        cards = hand[:] + [_draw(shoe, rng)]
        total, bust, _ = _continue_hand(cards, up, shoe, rng)
        player_hands = [(total, bust, 1)]
    elif action == "DOUBLE":
        if len(hand) != 2 or not can_double:
            return -1.0
        cards = hand[:] + [_draw(shoe, rng)]
        total, _ = _hand_value(cards)
        if total > 21:
            return -2.0
        dealer_total, dealer_bust = _dealer_play(up, hole, shoe, rng)
        return _settle(total, False, dealer_total, dealer_bust, 2)
    elif action == "SPLIT":
        if len(hand) != 2 or _value(hand[0]) != _value(hand[1]):
            return -1.0
        split_aces = hand[0] == "A"
        # Match the engine: deal one replacement to each hand before playing either.
        first = [hand[0], _draw(shoe, rng)]
        second = [hand[1], _draw(shoe, rng)]
        player_hands = []
        for cards in (first, second):
            if split_aces:
                total, _ = _hand_value(cards)
                player_hands.append((total, total > 21, 1))
            else:
                # Post-split doubling is optional; omit it because bankroll after
                # paying the split wager is not exposed by the bot interface.
                total, bust, stake = _continue_hand(
                    cards, up, shoe, rng, allow_double=False
                )
                player_hands.append((total, bust, stake))
    else:
        return -1.0

    dealer_total, dealer_bust = _dealer_play(up, hole, shoe, rng)
    return sum(
        _settle(total, bust, dealer_total, dealer_bust, stake)
        for total, bust, stake in player_hands
    )


def place_bet(bankroll: int, history: list[str], decks_remaining: float) -> int:
    """Choose a wager from the Hi-Lo true count and cache the configured shoe size."""
    global _decks_in_shoe
    try:
        funds = max(0, int(bankroll))
        seen_cards = len(history) if isinstance(history, (list, tuple)) else 0
        remaining_decks = max(0.0, float(decks_remaining))
        _decks_in_shoe = max(1, min(16, round(seen_cards / 52 + remaining_decks)))
        if funds < 10:
            return 10

        running_count = sum(
            _HI_LO.get(_rank(card), 0)
            for card in history
            if isinstance(card, str)
        )
        true_count = running_count / max(0.25, remaining_decks)
        units = max(1, min(6, 1 + int(max(0.0, true_count))))
        return min(funds, 200, units * 10)
    except (TypeError, ValueError, OverflowError):
        return 10


def decide_action(
    hand: list[str],
    dealer_upcard: str,
    history: list[str],
    can_double: bool,
    can_split: bool,
) -> str:
    """Compare legal actions by finite-shoe Monte Carlo average return."""
    try:
        if not isinstance(hand, (list, tuple)) or not hand:
            return "STAND"
        ranks = [_rank(card) for card in hand]
        up = _rank(dealer_upcard)
        if not up or any(not rank for rank in ranks):
            return "STAND"

        total, _ = _hand_value(ranks)
        if total >= 21:
            return "STAND"

        options = ["STAND", "HIT"]
        if can_double and len(ranks) == 2:
            options.append("DOUBLE")
        if can_split and len(ranks) == 2 and _value(ranks[0]) == _value(ranks[1]):
            options.append("SPLIT")

        base_shoe = _known_shoe(history, _decks_in_shoe)
        seed = 2166136261
        history_ranks = [
            _rank(card) for card in history if isinstance(card, str)
        ]
        for rank in ranks + [up] + history_ranks:
            for char in rank:
                seed = ((seed ^ ord(char)) * 16777619) & 0xFFFFFFFF
        for rank in _RANKS:
            seed ^= base_shoe[rank]

        started = time.perf_counter()
        budget = 0.35
        max_trials = 80
        totals = {action: 0.0 for action in options}
        counts = {action: 0 for action in options}

        for trial in range(max_trials):
            # Common random seeds reduce noise when comparing different actions.
            for action in options:
                rng = random.Random(seed + trial * 104729)
                result = _rollout(
                    action,
                    ranks,
                    up,
                    base_shoe,
                    rng,
                    bool(can_double and len(ranks) == 2),
                )
                totals[action] += result
                counts[action] += 1
            if time.perf_counter() - started > budget:
                break

        sampled = [action for action in options if counts[action] > 0]
        if len(sampled) != len(options):
            return "STAND"
        return max(sampled, key=lambda action: totals[action] / counts[action])
    except Exception:
        return "STAND"


def _run_checks() -> None:
    """Deterministic rule and timing checks; not run during module import."""
    global _dealer_play

    class FirstCardRng:
        @staticmethod
        def randrange(_stop: int) -> int:
            return 0

    rng = FirstCardRng()
    empty = {rank: 0 for rank in _RANKS}

    assert _rank("10H") == _rank("TH") == _rank("JD") == "T"
    assert _rank("AS") == "A"
    assert _value("") == 0
    assert _hand_value(["A", "7"]) == (18, True)
    assert _hand_value(["A", "7", "9"]) == (17, False)
    assert _hand_value(["A", "A", "9"]) == (21, True)
    assert sum(_shoe_counts(1).values()) == 52
    assert _shoe_counts(1)["T"] == 16
    assert _shoe_counts(4)["A"] == 16

    unseen = _known_shoe(["2S", "TH", "JD", "AC"], 4)
    assert unseen["2"] == 15
    assert unseen["T"] == 62
    assert unseen["A"] == 15

    assert _settle(19, False, 18, False, 1) == 1.0
    assert _settle(17, False, 18, False, 1) == -1.0
    assert _settle(18, False, 18, False, 2) == 0.0

    dealer_bj_shoe = empty.copy()
    dealer_bj_shoe["A"] = 1
    assert _rollout("STAND", ["9", "7"], "T", dealer_bj_shoe, rng, False) == -1.0
    assert _rollout("DOUBLE", ["5", "6"], "T", dealer_bj_shoe, rng, True) == -2.0
    assert _rollout("SPLIT", ["8", "8"], "T", dealer_bj_shoe, rng, True) == -2.0
    assert _rollout("STAND", ["A", "T"], "T", dealer_bj_shoe, rng, False) == 0.0

    natural_shoe = empty.copy()
    natural_shoe["2"] = 1
    assert _rollout("STAND", ["A", "T"], "2", natural_shoe, rng, False) == 1.5

    split_aces_shoe = empty.copy()
    split_aces_shoe["7"] = 1
    split_aces_shoe["9"] = 2
    original_dealer_play = _dealer_play
    dealer_calls = 0

    def fixed_dealer(*_args: object) -> tuple[int, bool]:
        nonlocal dealer_calls
        dealer_calls += 1
        return 18, False

    _dealer_play = fixed_dealer
    try:
        split_result = _rollout(
            "SPLIT", ["A", "A"], "T", split_aces_shoe, rng, True
        )
    finally:
        _dealer_play = original_dealer_play
    assert split_result == 2.0
    assert dealer_calls == 1, "split hands must share one dealer hand"

    for bankroll in (10, 25, 1000):
        bet = place_bet(bankroll, [], 4.0)
        assert isinstance(bet, int)
        assert 10 <= bet <= min(200, bankroll)

    pair_history = ["8S", "8H", "6C"]
    action = decide_action(["8S", "8H"], "6C", pair_history, True, True)
    assert action in {"HIT", "STAND", "DOUBLE", "SPLIT"}
    restricted = decide_action(
        ["5S", "6H"], "6C", ["5S", "6H", "6C"], False, False
    )
    assert restricted in {"HIT", "STAND"}

    place_bet(1000, [], 16.0)
    started = time.perf_counter()
    timed_action = decide_action(
        ["8S", "8H"], "6C", pair_history, True, True
    )
    elapsed = time.perf_counter() - started
    assert timed_action in {"HIT", "STAND", "DOUBLE", "SPLIT"}
    assert elapsed < 0.5, f"decide_action took {elapsed:.3f}s"
    place_bet(1000, [], 4.0)
    print(f"Bot checks passed; 4-option decision: {elapsed:.3f}s.")


if __name__ == "__main__":
    _run_checks()
