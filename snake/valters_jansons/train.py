"""Q-learning, eksperimenti un pilnais treniņš.

    python train.py         # trenē labāko aģentu (E8) un saglabā q_table.json

Visur seed=42. Spēļu sēklas nepārklājas:
    treniņš 10000+, kontrolpunktu izvēle 500-514, eksperimentu salīdzinājums 2000-2019,
    nāves iemesli 3000-3099, turnīrs 42-61 (tikai gala rezultātam).
"""
import json
import random
import statistics
import sys
import time
from dataclasses import dataclass

from agent import FEATURES, HERE, MIRROR, TABLE_FILE, best_action
from snake_env import ACTIONS, SEED, SnakeEnv, is_deadly, next_cell

MAPS = ("karte_1", "karte_2", "karte_3")
MY_MAP = f"../{HERE.name}/karte"            # ceļš no mapes snake/maps/
TRAIN_SEED, CHECK_SEEDS, DEV_SEEDS = 10_000, range(500, 515), range(2000, 2020)
DEATH_SEEDS, TOURNAMENT_SEEDS = range(3000, 3100), range(SEED, SEED + 20)
MAX_STEPS = 5000                            # tikpat, cik turnīrā


@dataclass(frozen=True)
class Plan:
    """Viena eksperimenta iestatījumi."""
    name: str
    title: str
    features: str = "basic"
    maps: tuple = MAPS
    games: int = 6000
    alpha: tuple = (0.1, 0.01)              # mācīšanās ātrums cikla sākumā un beigās
    gamma: float = 0.95
    epsilon_end: float = 0.003
    closer_reward: float = 0.0              # papildu atalgojums treniņā par tuvošanos ābolam
    cycles: int = 1                         # cik reižu α un ε sāk no jauna
    checkpoints: bool = False               # vai paturēt labāko tabulu, nevis pēdējo

    def progress(self, game):
        """(cikla numurs, cik tālu ciklā no 0 līdz 1)."""
        cycle, rest = divmod(game * self.cycles, self.games)
        return cycle, rest / self.games

    def epsilon(self, game):
        """Pirmajā ciklā izpēte sākas no 1, nākamajos no 0,1: čūska jau kaut ko prot."""
        cycle, p = self.progress(game)
        start, until = (1.0, 0.6) if cycle == 0 else (0.1, 0.4)
        return max(self.epsilon_end, start + (self.epsilon_end - start) * p / until)

    def rate(self, game):
        first, last = self.alpha
        return first * (last / first) ** self.progress(game)[1]


PLANS = (
    Plan("E1", "Bāze: basic_features, tikai karte_1", maps=("karte_1",)),
    Plan("E2", "Bāze, treniņš 3 kartēs"),
    Plan("E3", "Ābols un briesmas no čūskas skatpunkta", "relative"),
    Plan("E4", "+ drošības līmeņi 0-3", "safety"),
    Plan("E5", "+ vai ābola virziens ir aizšķērsots", "blocked"),
    Plan("E6", "+ spoguļošana", "mirror"),
    Plan("E7", "E6 + atalgojums par tuvošanos ābolam", "mirror", closer_reward=0.1),
    Plan("E8", "E6 + 10 cikli un kontrolpunkti", "mirror", games=30_000, alpha=(0.4, 0.02), cycles=10,
         checkpoints=True),
)
BASE, BEST = PLANS[0], PLANS[-1]


class Learner:
    """Q tabula: stāvoklis -> trīs skaitļi, cik labi ir iet taisni, pa labi un pa kreisi."""

    def __init__(self, plan):
        self.plan, self.features = plan, FEATURES[plan.features]
        self.q = {}
        self.rng = random.Random(SEED)

    def policy(self, view):
        """Labākais gājiens pēc tabulas, bez nejaušības."""
        state, mirrored = self.features(view)
        action = best_action(self.q[state]) if state in self.q else 0
        return MIRROR[action] if mirrored else action

    def play(self, env, game, on_step=None):
        """Viena treniņa spēle. Q(s,a) <- Q(s,a) + α (r + γ max Q(s',a') - Q(s,a))"""
        plan, q, rng = self.plan, self.q, self.rng
        epsilon, alpha, gamma = plan.epsilon(game), plan.rate(game), plan.gamma
        view = env.view()
        state, mirrored = self.features(view)
        values = q.setdefault(state, [0.0, 0.0, 0.0])
        for _ in range(MAX_STEPS):
            action = rng.choice(ACTIONS) if rng.random() < epsilon else best_action(values)
            before = view
            view, reward, done = env.step(MIRROR[action] if mirrored else action)
            if on_step:
                on_step(view)
            if done:                         # nākotnes vairs nav, tāpēc bez γ max Q
                values[action] += alpha * (reward - values[action])
                break
            if plan.closer_reward and reward < 1:
                reward += plan.closer_reward * (apple_distance(before) - apple_distance(view))
            state, mirrored = self.features(view)
            following = q.setdefault(state, [0.0, 0.0, 0.0])
            values[action] += alpha * (reward + gamma * max(following) - values[action])
            values = following
        return env.score

    def table(self):
        return {state: list(values) for state, values in self.q.items()}


def apple_distance(view):
    (r, c), (fr, fc) = view.snake[0], view.food
    return abs(r - fr) + abs(c - fc)


def play(policy, map_name, seed, on_step=None):
    """Spēle bez mācīšanās. Atgriež (āboli, nāves iemesls, nāves šūna)."""
    env = SnakeEnv(map_name, seed)
    view = env.view()
    for _ in range(MAX_STEPS):
        action = policy(view)
        cell, before = next_cell(view, action), view
        view, _, done = env.step(action)
        if on_step:
            on_step(view)
        if done:
            if env.food is None:
                return env.score, "uzvara", None
            if not is_deadly(before, cell):
                return env.score, "riņķošana", cell
            in_body = cell in before.snake
            return env.score, "ķermenis" if in_body else "siena", cell
    return env.score, "soļu limits", None


def average(policy, map_name, seeds):
    return statistics.mean(play(policy, map_name, seed)[0] for seed in seeds)


def train(plan, snapshots=(), log=None):
    """Atgriež (Learner, āboli katrā treniņa spēlē, {spēles nr.: tabula}, [(spēle, validācija)])."""
    learner, scores, saved, checks = Learner(plan), [], {}, []
    best = (-1.0, None)
    for game in range(plan.games):
        env = SnakeEnv(plan.maps[game % len(plan.maps)], TRAIN_SEED + game)
        scores.append(learner.play(env, game))
        if game + 1 in snapshots:
            saved[game + 1] = learner.table()
        # Kad α cikla beigās ir maza, ik pēc 200 spēlēm pārbauda un patur labāko tabulu
        if plan.checkpoints and plan.progress(game)[1] > 0.7 and (game + 1) % 200 == 0:
            value = statistics.mean(average(learner.policy, name, CHECK_SEEDS) for name in plan.maps)
            checks.append((game + 1, value))
            if value > best[0]:
                best = (value, learner.table())
            if log:
                log(f"spēle {game + 1}/{plan.games}: validācija {value:.1f}, labākā {best[0]:.1f}")
    if best[1]:
        learner.q = best[1]
    return learner, scores, saved, checks


def save_table(learner):
    rows = {"".join(map(str, state)): [round(x, 4) for x in q] for state, q in sorted(learner.q.items())}
    text = ",\n".join(f'"{state}": {json.dumps(q)}' for state, q in rows.items())
    TABLE_FILE.write_text(f'{{"features": "{learner.plan.features}", "q": {{\n{text}\n}}}}\n', encoding="utf-8")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # vecāka konsole var nemācēt ā, ē, γ
    began = time.perf_counter()
    print(f"{BEST.name}: {BEST.title}, {BEST.games} spēles")
    learner, scores, _, checks = train(BEST, log=lambda text: print(text, flush=True))
    save_table(learner)
    (HERE / "report").mkdir(exist_ok=True)
    (HERE / "report" / "trenins.json").write_text(json.dumps({"scores": scores, "checks": checks}), encoding="utf-8")
    print(f"Gatavs {(time.perf_counter() - began) / 60:.1f} min, {len(learner.q)} stāvokļi")
    for name in (*MAPS, MY_MAP):
        print(f"  {name:28s} {average(learner.policy, name, DEV_SEEDS):.1f}")


if __name__ == "__main__":
    main()
