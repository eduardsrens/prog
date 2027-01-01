"""Izveido report/report.html ar visiem grafikiem.

    python report.py              # eksperimenti E1-E7 (ap 10 min) un atskaite. Vispirms palaid train.py
    python report.py --atri       # tikai atskaite no jau saglabātajiem eksperimentiem

Vajag numpy, matplotlib un pillow (requirements.txt).
"""
import json
import random
import sys
from collections import Counter
from multiprocessing import Pool

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image, ImageDraw, ImageFont

import agent
from train import (BASE, BEST, DEATH_SEEDS, DEV_SEEDS, HERE, MAPS, MY_MAP, PLANS, TOURNAMENT_SEEDS, Learner, average,
                   play, train)
from snake_env import ACTIONS, load_map

REPORT = HERE / "report"
RESULTS = REPORT / "eksperimenti.json"
ALL_MAPS = (*MAPS, "karte_4", "karte_5", MY_MAP)
STAGES = (10, 100, 1000)
INK, DIM, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
CAUSES = {"siena": BLUE, "ķermenis": ORANGE, "riņķošana": AQUA, "uzvara": YELLOW}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": DIM,
                     "xtick.color": DIM, "ytick.color": DIM, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 130})


def label(name):
    return "mana karte" if name == MY_MAP else name


def apples(n):
    return f"{n} ābols" if n % 10 == 1 and n % 100 != 11 else f"{n} āboli"


def comma(number, digits=1):
    return f"{number:.{digits}f}".replace(".", ",")


# ------------------------------------------------------------------ dati
def table_policy(features, table):
    learner = Learner(next(plan for plan in PLANS if plan.features == features))
    learner.q = table
    return learner.policy


def random_policy():
    rng = random.Random(42)
    return lambda _view: rng.choice(ACTIONS)


def pack(table):
    return {"".join(map(str, state)): values for state, values in table.items()}


def unpack(table):
    return {tuple(map(int, state)): values for state, values in table.items()}


def run_experiment(index):
    plan = PLANS[index]
    learner, scores, saved, _ = train(plan, snapshots=STAGES)
    row = {name: average(learner.policy, name, DEV_SEEDS) for name in (*MAPS, MY_MAP)}
    print(f"{plan.name} gatavs: {row}", flush=True)
    return {"name": plan.name, "scores": scores, "row": row, "states": len(learner.q), "table": pack(learner.q),
            "saved": {game: pack(table) for game, table in saved.items()}}


def deaths(name):
    """100 spēles vienā kartē ar labāko aģentu: iemesli un vietas."""
    causes, cells = Counter(), Counter()
    for seed in DEATH_SEEDS:
        _, cause, cell = play(agent.act, name, seed)
        causes[cause] += 1
        if cell:
            cells[cell] += 1
    return name, causes, cells


# ------------------------------------------------------------------ attēli
def smooth(values, window=200):
    total = np.cumsum(np.insert(np.asarray(values, float), 0, 0))
    start = np.maximum(0, np.arange(1, len(values) + 1) - window)
    end = np.arange(1, len(values) + 1)
    return (total[end] - total[start]) / (end - start)


def learning_curves(experiments, best_run):
    """Mazi vienādi grafiki: katrā viens eksperiments izcelts, pārējie pelēki."""
    figure, axes = plt.subplots(2, 4, figsize=(13, 6), sharey=True)
    curves = [(plan, smooth(run["scores"])) for plan, run in zip(PLANS, experiments + [best_run])]
    for axis, (plan, curve) in zip(axes.flat, curves):
        for _, other in curves[:-1]:
            axis.plot(np.linspace(0, 1, len(other)), other, color="#d5d5d5", lw=1)
        axis.plot(np.linspace(0, 1, len(curve)), curve, color=BLUE, lw=2)
        axis.set_title(f"{plan.name}: {plan.title.replace('Bāze, treniņš', 'bāze,')}"[:44], loc="left", fontsize=9.5)
        axis.set_xticks([0, 0.5, 1], ["0", f"{plan.games // 2}", f"{plan.games}"])
        axis.grid(axis="y", color=GRID, lw=0.8)
        axis.set_ylim(0, 62)
        if plan is not BEST:
            axis.text(0.97, 0.95, f"beigās {comma(curve[-1])}", transform=axis.transAxes, ha="right", va="top")
    for axis in axes[:, 0]:
        axis.set_ylabel("āboli spēlē")
    for axis in axes[1]:
        axis.set_xlabel("treniņa spēle")
    figure.tight_layout()
    figure.savefig(REPORT / "1_macisanas.png")
    plt.close(figure)


def draw_view(view, size=14):
    image = Image.new("RGB", (view.width * size, view.height * size), "white")
    pen = ImageDraw.Draw(image)

    def box(cell, colour, gap=0):
        r, c = cell
        pen.rectangle((c * size + gap, r * size + gap, (c + 1) * size - 1 - gap, (r + 1) * size - 1 - gap), fill=colour)

    for cell in view.walls:
        box(cell, "#5b6b61")
    if view.food:
        box(view.food, "#e2483d", 3)
    for number, cell in enumerate(view.snake):
        box(cell, "#1f7a47" if number == 0 else "#3fa66a", 1)
    return image


def before_after(stages, map_name="karte_2", seed=2003):
    """Viena un tā pati spēle ar tabulu pēc 10, 100, 1000 spēlēm un ar gala tabulu: GIF."""
    font = ImageFont.truetype(matplotlib.get_data_path() + "/fonts/ttf/DejaVuSans.ttf", 13)
    films = []
    for title, policy in stages:
        views = []
        score, cause, _ = play(policy, map_name, seed, views.append)
        films.append((title, views, score, cause))
    count = 110
    frames = []
    for k in range(count + 15):
        frame = Image.new("RGB", (len(films) * 236, 268), "white")
        pen = ImageDraw.Draw(frame)
        for column, (title, views, score, cause) in enumerate(films):
            # Īsās spēles rāda gājienu pa gājienam, garās paātrina, lai visas ietilpst vienā filmā
            step = max(1.0, len(views) / count)
            view = views[min(len(views) - 1, int(k * step))]
            frame.paste(draw_view(view), (column * 236 + 6, 24))
            pen.text((column * 236 + 6, 4), title, fill=INK, font=font)
            over = int(k * step) >= len(views) - 1
            text = apples(len(view.snake) - 3) + (f", beigas: {cause}" if over else "")
            pen.text((column * 236 + 6, 250), text, fill=DIM, font=font)
        frames.append(frame.quantize(24))
    frames[0].save(REPORT / "2_pirms_pec.gif", save_all=True, append_images=frames[1:], duration=90, loop=0)
    return [(title, score, cause) for title, _, score, cause in films]


def comparison(rows):
    figure, axis = plt.subplots(figsize=(11, 4.4))
    place = np.arange(len(ALL_MAPS))
    for number, (name, colour) in enumerate((("Nejaušais", AQUA), ("Bāze E1", ORANGE), ("Labākais E8", BLUE))):
        values = [rows[name][m] for m in ALL_MAPS]
        bars = axis.bar(place + (number - 1) * 0.26, values, 0.235, color=colour, label=name)
        axis.bar_label(bars, [comma(v) for v in values], padding=2, fontsize=9, color=INK)
    axis.set_xticks(place, [label(m) for m in ALL_MAPS])
    axis.set_ylabel("vidēji āboli 20 spēlēs")
    axis.grid(axis="y", color=GRID, lw=0.8)
    axis.tick_params(length=0)
    axis.legend(loc="upper right", ncols=3)
    figure.tight_layout()
    figure.savefig(REPORT / "3_salidzinajums.png")
    plt.close(figure)


def death_causes(results):
    figure, axis = plt.subplots(figsize=(11, 3.8))
    names = [label(name) for name, _, _ in results][::-1]
    left = np.zeros(len(names))
    for cause, colour in CAUSES.items():
        values = np.array([causes[cause] for _, causes, _ in results][::-1])
        if not values.any():
            continue
        bars = axis.barh(names, values, 0.55, left=left, color=colour, edgecolor="white", lw=2, label=cause)
        axis.bar_label(bars, [str(v) if v >= 5 else "" for v in values], label_type="center", fontsize=9,
                       color=INK if colour != BLUE else "white")
        left += values
    axis.set_xlabel("spēles no 100")
    axis.set_xlim(0, 100)
    axis.tick_params(length=0)
    axis.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=4)
    figure.tight_layout()
    figure.savefig(REPORT / "4_naves_iemesli.png")
    plt.close(figure)


def heatmaps(results):
    ramp = LinearSegmentedColormap.from_list("blue", ["#ffffff", "#9cc6f5", "#257de0", "#0b3a75"])
    figure, axes = plt.subplots(2, 3, figsize=(11.5, 7.6))
    high = max(max(cells.values(), default=1) for _, _, cells in results)
    for axis, (name, _, cells) in zip(axes.flat, results):
        height, width, walls, _ = load_map(name)
        grid = np.zeros((height, width))
        for (r, c), n in cells.items():
            if 0 <= r < height and 0 <= c < width:
                grid[r, c] = n
        picture = axis.imshow(grid, cmap=ramp, vmin=0, vmax=high)
        for r, c in walls:                      # sienas ir pelēkas; ja čūska tajā ietriekusies, redzams punkts
            axis.add_patch(plt.Rectangle((c - .5, r - .5), 1, 1, color="#c9cdd1", lw=0))
            if grid[r, c]:
                axis.add_patch(plt.Circle((c, r), 0.36, color=ramp(grid[r, c] / high), lw=0))
        axis.set_title(label(name), loc="left", fontsize=10)
        axis.set_xticks([])
        axis.set_yticks([])
        for spine in axis.spines.values():
            spine.set_visible(False)
    figure.colorbar(picture, ax=axes, shrink=0.6, label="nāves šajā šūnā (no 100 spēlēm)")
    figure.savefig(REPORT / "5_siltumkarte.png", bbox_inches="tight")
    plt.close(figure)


# ------------------------------------------------------------------ atskaite
def experiment_rows(experiments, best_run):
    rows = []
    for plan, run in zip(PLANS, experiments + [best_run]):
        values = [run["row"][name] for name in (*MAPS, MY_MAP)]
        rows.append((plan, values[:3], sum(values[:3]) / 3, values[3], run["states"]))
    return rows


def write_html(rows, stages, comparison_rows, death_rows, best_run):
    table = "".join(
        f"<tr{' class=best' if plan is BEST else ''}><td>{plan.name}</td><td class=l>{plan.title}</td>"
        f"<td>{plan.games}</td><td>{states}</td>" + "".join(f"<td>{comma(v)}</td>" for v in values)
        + f"<td><b>{comma(mean)}</b></td><td>{comma(own)}</td></tr>" for plan, values, mean, own, states in rows)
    mean3 = {name: sum(row[m] for m in MAPS) / 3 for name, row in comparison_rows.items()}
    best, base = comparison_rows["Labākais E8"], comparison_rows["Bāze E1"]
    total = Counter()
    for _, causes, _ in death_rows[:3]:          # tikai turnīra kartes
        total += causes
    main_cause, main_count = total.most_common(1)[0]
    circling = max(death_rows, key=lambda row: row[1]["riņķošana"])
    hot_map, _, hot_cells = max(death_rows, key=lambda row: max(row[2].values(), default=0))
    hot_cell, hot_count = hot_cells.most_common(1)[0]
    by_name = {plan.name: mean for plan, _, mean, _, _ in rows}
    jumps = {b: by_name[b] - by_name[a] for a, b in zip(("E1", "E2", "E3", "E4", "E5"), ("E2", "E3", "E4", "E5", "E6"))}
    jump = max(jumps, key=jumps.get)
    figures = (
        ("Mācīšanās līkne", "1_macisanas.png",
         f"Katrā lodziņā zilā līnija ir viens eksperiments (pēdējo 200 spēļu vidējais), pelēkās ir pārējie. Lielāko "
         f"lēcienu starp E1 un E6 deva {jump}: {comma(jumps[jump])} āboli vairāk nekā iepriekšējam (sk. arī tabulu). E8 līkne ir "
         f"zobaina, jo katra cikla sākumā čūska atkal vairāk izmēģina."),
        ("Pirms un pēc", "2_pirms_pec.gif",
         "Viena un tā pati spēle kartē karte_2 ar tabulu pēc dažāda treniņa: "
         + ", ".join(f"{title.lower()}: {apples(score)}" for title, score, _ in stages) + "."),
        ("Nejaušais, bāzes un labākais aģents", "3_salidzinajums.png",
         f"Turnīra sēklas 42-61. Labākais aģents trijās turnīra kartēs apēd vidēji {comma(mean3['Labākais E8'])} ābolus, "
         f"bāze {comma(mean3['Bāze E1'])}, nejaušais {comma(mean3['Nejaušais'])}. Savā kartē, kurā tas nav trenēts, "
         f"tas apēd {comma(best[MY_MAP])} (bāze {comma(base[MY_MAP])})."),
        ("Nāves iemesli", "4_naves_iemesli.png",
         f"Turnīra kartēs biežākais iemesls ir {main_cause}: {main_count} no {sum(total.values())} spēlēm. Riņķošana "
         f"visbiežāk ir {label(circling[0])} ({circling[1]['riņķošana']} no 100): tajā aģents nav trenēts, un ābols "
         f"bieži ir aiz vairākiem stūriem."),
        ("Kur čūska iet bojā", "5_siltumkarte.png",
         f"Sienas ir pelēkas, un punkts uz sienas nozīmē, ka čūska tajā ietriecās. Visvairāk nāvju vienā šūnā ir "
         f"{label(hot_map)}, rindā {hot_cell[0]}, kolonnā {hot_cell[1]} (skaitot no 0): {hot_count} no 100. "
         f"Iemeslus sk. 4. attēlā."),
    )
    contents = "".join(f'<li><a href="#a{n}">{n}. attēls. {title}</a></li>' for n, (title, _, _) in enumerate(figures, 1))
    pictures = "".join(
        f'<section id="a{n}"><h2>{n}. attēls. {title}</h2><img src="{file}" alt="{title}"><p>{text}</p></section>'
        for n, (title, file, text) in enumerate(figures, 1))
    values = "".join(f"<tr><td class=l>{name}</td>" + "".join(f"<td>{comma(row[m])}</td>" for m in ALL_MAPS)
                     + f"<td><b>{comma(mean3[name])}</b></td></tr>" for name, row in comparison_rows.items())
    (REPORT / "report.html").write_text(f"""<!DOCTYPE html>
<html lang="lv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Čūska, kas mācās - Valters Jansons</title><style>
body{{font:16px/1.55 "Segoe UI",system-ui,sans-serif;color:#191919;max-width:1040px;margin:36px auto;padding:0 20px}}
h1{{margin-bottom:4px}} h2{{margin-top:44px;font-size:21px}} img{{max-width:100%}} a{{color:#1b62b3}}
.wide{{overflow-x:auto}} table{{border-collapse:collapse;font-size:14.5px}} td,th{{padding:6px 10px;text-align:right;
border-bottom:1px solid #e6e6e6}} th{{color:#666;font-weight:600}} .l{{text-align:left}} .best{{background:#eaf3fd}}
</style></head><body>
<h1>Čūska, kas mācās</h1><p>Valters Jansons. Q tabula ar {best_run['states']} stāvokļiem, {BEST.games} treniņa spēles.</p>
<ul>{contents}<li><a href="#eksperimenti">Eksperimentu tabula</a></li></ul>
<h2 id="eksperimenti">Eksperimenti</h2>
<p>Vidēji āboli 20 spēlēs ar sēklām 2000-2019, kuras nav ne treniņā, ne turnīrā. Mācīšanās gaita ir
<a href="#a1">1. attēlā</a>, gala salīdzinājums <a href="#a3">3. attēlā</a>.</p>
<div class="wide"><table><tr><th>Nr.</th><th class=l>Kas mainīts</th><th>Spēles</th><th>Stāvokļi</th><th>karte_1</th>
<th>karte_2</th><th>karte_3</th><th>Vidēji</th><th>Mana karte</th></tr>{table}</table></div>
{pictures}
<h2>3. attēla skaitļi</h2><div class="wide"><table><tr><th class=l>Aģents</th>
{''.join(f'<th>{label(m)}</th>' for m in ALL_MAPS)}<th>Turnīra vidējais</th></tr>{values}</table></div>
</body></html>
""", encoding="utf-8")


def main():
    REPORT.mkdir(exist_ok=True)
    if "--atri" not in sys.argv:
        with Pool() as pool:
            experiments = pool.map(run_experiment, range(len(PLANS) - 1), chunksize=1)
        RESULTS.write_text(json.dumps(experiments), encoding="utf-8")
    experiments = json.loads(RESULTS.read_text(encoding="utf-8"))

    agent.load_table()
    history = json.loads((REPORT / "trenins.json").read_text(encoding="utf-8"))
    best_run = {"scores": history["scores"], "states": len(agent._table[1]),
                "row": {name: average(agent.act, name, DEV_SEEDS) for name in (*MAPS, MY_MAP)}}
    base = table_policy(BASE.features, unpack(experiments[0]["table"]))
    comparison_rows = {
        "Nejaušais": {name: average(random_policy(), name, TOURNAMENT_SEEDS) for name in ALL_MAPS},
        "Bāze E1": {name: average(base, name, TOURNAMENT_SEEDS) for name in ALL_MAPS},
        "Labākais E8": {name: average(agent.act, name, TOURNAMENT_SEEDS) for name in ALL_MAPS},
    }
    with Pool() as pool:
        death_rows = pool.map(deaths, ALL_MAPS, chunksize=1)

    stages = [(f"Pēc {game} spēlēm", table_policy("mirror", unpack(experiments[5]["saved"][str(game)])))
              for game in STAGES] + [("Gala tabula", agent.act)]
    learning_curves(experiments, best_run)
    films = before_after(stages)
    comparison(comparison_rows)
    death_causes(death_rows)
    heatmaps(death_rows)
    rows = experiment_rows(experiments, best_run)
    write_html(rows, films, comparison_rows, death_rows, best_run)
    print("| Nr. | Kas mainīts | Spēles | Stāvokļi | karte_1 | karte_2 | karte_3 | Vidēji | Mana karte |")
    for plan, values, mean, own, states in rows:
        print(f"| {plan.name} | {plan.title} | {plan.games} | {states} | " + " | ".join(map(comma, values))
              + f" | {comma(mean)} | {comma(own)} |")
    for name, row in comparison_rows.items():
        print(name, {label(m): round(v, 1) for m, v in row.items()})
    for name, causes, _ in death_rows:
        print(label(name), dict(causes))


if __name__ == "__main__":
    main()
