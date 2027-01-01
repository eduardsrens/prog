"""Blackjack bots. Autors: Valters Jansons.

GĀJIENS. Bots neizmanto gatavu stratēģijas tabulu. No kurpes atņem visas redzētās kārtis, izrēķina, ar kādu
varbūtību nāk katra nākamā kārts, un katrai atļautai darbībai aprēķina sagaidāmo peļņu (EV). Izvēlas lielāko.

LIKME. Turnīrā uzvar tikai pirmā vieta, tāpēc mērķis nav "vidēji nezaudēt", bet "biežāk būt pirmajam".
Kamēr mērķis nav sasniegts, bots liek daudz, un pēc tam pārsvaru sargā. Mērķi aprēķina plans.py.
"""

BOT_NAME = "Valters Jansons"

DECKS = 4
TARGET = 1950                # ar tik žetoniem parasti var uzvarēt turnīru
MIN_BET, MAX_BET = 10, 200
POINTS = {**{str(n): n for n in range(2, 10)}, "T": 10, "J": 10, "Q": 10, "K": 10, "A": 1}
CARDS = range(1, 11)


# ------------------------------------------------------------------ kārtis
def add(total, soft, card):
    """Pieliek kārti. soft = vai kāds dūzis tiek skaitīts kā 11."""
    total += card
    if card == 1 and total + 10 <= 21:
        return total + 10, True
    if soft and total > 21:
        return total - 10, False
    return total, soft


def total_of(hand):
    total, soft = 0, False
    for card in hand:
        total, soft = add(total, soft, POINTS[card[:-1]])
    return total, soft


def chances(history):
    """Varbūtība, ka nākamā kārts ir ar 1, 2, ..., 10 punktiem (0. vieta netiek lietota)."""
    left = [0] + [4 * DECKS] * 9 + [16 * DECKS]
    for card in history:
        left[POINTS[card[:-1]]] -= 1
    left = [max(0, n) for n in left]
    size = sum(left)
    return [n / size for n in left] if size else [0] + [1 / 13] * 9 + [4 / 13]


# ------------------------------------------------------------------ sagaidāmā peļņa
class Table:
    """Visi aprēķini vienam gājienam: dīlera atvērtā kārts un atlikušo kāršu varbūtības nemainās."""

    def __init__(self, upcard, chance):
        self.chance = chance
        self.known = {}                          # jau izrēķinātās HIT vērtības
        self.ends = dict.fromkeys(range(17, 22), 0.0)
        self.bust = self.blackjack = 0.0
        self._dealer(*add(0, False, upcard), 1, 1.0)

    def _dealer(self, total, soft, cards, probability):
        """Izstaigā visus veidus, kā dīleris var vilkt kārtis, un saskaita, ar ko viņš beidz."""
        if total > 21:
            self.bust += probability
        elif total == 21 and cards == 2:
            self.blackjack += probability        # uzvar pat manu 21, ja man nav blackjack
        elif total >= 17:
            self.ends[total] += probability
        else:
            for card in CARDS:
                if self.chance[card]:
                    self._dealer(*add(total, soft, card), cards + 1, probability * self.chance[card])

    def stand(self, total):
        if total > 21:
            return -1.0
        win = self.bust + sum(p for end, p in self.ends.items() if end < total)
        lose = self.blackjack + sum(p for end, p in self.ends.items() if end > total)
        return win - lose

    def play_on(self, total, soft):
        """Labākais, ko var iegūt ar HIT vai STAND. Pie 21 un vairāk roka beidzas pati."""
        return self.stand(total) if total >= 21 else max(self.stand(total), self.hit(total, soft))

    def hit(self, total, soft):
        if (total, soft) not in self.known:
            self.known[total, soft] = sum(self.chance[card] * self.play_on(*add(total, soft, card))
                                          for card in CARDS if self.chance[card])
        return self.known[total, soft]

    def double(self, total, soft):
        return 2 * sum(self.chance[card] * self.stand(add(total, soft, card)[0]) for card in CARDS)

    def split(self, card):
        """Divas vienādas rokas. Dūžiem katrā rokā dod tikai vienu kārti, pārējās drīkst arī dubultot."""
        value = 0.0
        for new in CARDS:
            total, soft = add(*add(0, False, card), new)
            if card == 1 or total >= 21:
                best = self.stand(total)
            else:
                best = max(self.play_on(total, soft), self.double(total, soft))
            value += self.chance[new] * best
        return 2 * value


def values(hand, dealer_upcard, history, can_double, can_split):
    """{darbība: sagaidāmā peļņa likmēs}"""
    table = Table(POINTS[dealer_upcard[:-1]], chances(history))
    total, soft = total_of(hand)
    result = {"STAND": table.stand(total), "HIT": table.hit(total, soft)}
    if can_double:
        result["DOUBLE"] = table.double(total, soft)
    if can_split:
        result["SPLIT"] = table.split(POINTS[hand[0][:-1]])
    return result


# ------------------------------------------------------------------ turnīra funkcijas
def place_bet(bankroll, history, decks_remaining):
    """Līdz mērķim liek maksimumu, pēc tam minimumu.

    Vidējā peļņa vienā partijā ir ap nulli, tāpēc ar mazām likmēm žetonu skaits gandrīz nemainās. Dažas
    lielas likmes dod daudz lielāku iespēju tikt līdz mērķim. Tas pats iemesls, kāpēc bots mērķī apstājas.
    """
    try:
        if bankroll >= TARGET:
            return MIN_BET
        # Pusi žetonu patur, lai pietiktu dubultošanai vai dalīšanai
        return int(max(MIN_BET, min(MAX_BET, bankroll // 2)))
    except Exception:
        return MIN_BET


def decide_action(hand, dealer_upcard, history, can_double, can_split):
    try:
        options = values(hand, dealer_upcard, history, can_double, can_split)
        return max(options, key=options.get)
    except Exception:                            # drošības tīkls: vienmēr atļauta darbība
        return "HIT" if total_of(hand)[0] < 17 else "STAND"
