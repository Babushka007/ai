"""Evaluate Valters' Snake experiments and create report/report.html."""

from __future__ import annotations

import html
import json
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for search_path in (HERE, ROOT):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

import snake_env
from snake_env import ACTIONS, SnakeEnv, basic_features

from snake import QTable
from train import EXPERIMENTS, HISTORY_PATH, TABLE_PATH, make_env

REPORT_DIR = HERE / "report"
EVALUATION_SEEDS = range(42, 62)
MAP_NAMES = ("karte_1", "karte_2", "karte_3", "karte")


def load_table(path: Path) -> dict[str, list[float]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["q_values"]


def load_experiment_tables() -> dict[str, dict[str, list[float]]]:
    history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    return {
        item["id"]: item["snapshots"].get("1000", {}).get(
            "q_values",
            {},
        )
        for item in history["experiments"]
    }


class RandomAgent:
    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def act(self, view) -> int:
        return self.rng.choice(ACTIONS)


class TableAgent:
    def __init__(self, values: dict[str, list[float]]) -> None:
        self.values = values

    def act(self, view) -> int:
        state = ",".join(str(value) for value in basic_features(view))
        row = self.values.get(state)
        if row is None:
            return 0
        return max(ACTIONS, key=lambda action: row[action])


def evaluate_agent(agent_kind: str, table: dict[str, list[float]] | None = None) -> dict:
    results: dict[str, dict] = {}
    for map_name in MAP_NAMES:
        scores = []
        deaths = {"Siena/mala": 0, "Ķermenis": 0, "Riņķošana": 0}
        heat: dict[tuple[int, int], int] = {}

        for seed in EVALUATION_SEEDS:
            env = make_env(map_name, seed)
            view = env.view()
            agent = RandomAgent(seed) if agent_kind == "random" else TableAgent(table or {})

            while not env.done:
                old_view = view
                action = agent.act(view)
                view, _, done = env.view(), 0.0, False
                view, reward, done = env.step(action)

                if done:
                    head = old_view.snake[0]
                    target = (head[0], head[1])
                    drdc = ((-1, 0), (0, 1), (1, 0), (0, -1))
                    dr, dc = drdc[(old_view.direction + {0: 0, 1: 1, 2: -1}[action]) % 4]
                    target = (head[0] + dr, head[1] + dc)
                    heat[target] = heat.get(target, 0) + 1

                    if env.hunger > len(env.free):
                        deaths["Riņķošana"] += 1
                    elif (
                        not (0 <= target[0] < env.height and 0 <= target[1] < env.width)
                        or target in env.walls
                    ):
                        deaths["Siena/mala"] += 1
                    elif target in old_view.snake[:-1]:
                        deaths["Ķermenis"] += 1
                    else:
                        deaths["Riņķošana"] += 1

            scores.append(env.score)
        results[map_name] = {
            "average": sum(scores) / len(scores),
            "scores": scores,
            "deaths": deaths,
            "heat": heat,
        }
    return results


def _save_learning_curve(history: dict) -> None:
    fig, axis = plt.subplots(figsize=(11, 5))
    for item in history["experiments"]:
        axis.plot(item["moving_average"], label=item["id"] + " " + item["name"])
    axis.set(
        title="Čūskas mācīšanās līkne",
        xlabel="Treniņa spēle",
        ylabel="Āboli, slīdošais vidējais 100 spēlēm",
    )
    axis.grid(alpha=0.25)
    axis.legend()
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "learning_curves.png", dpi=140)
    plt.close(fig)


def _greedy_view(table: dict[str, list[float]], map_name: str, seed: int):
    env = make_env(map_name, seed)
    agent = TableAgent(table)
    view = env.view()
    steps = 0
    while not env.done and steps < 500:
        view, _, done = env.step(agent.act(view))
        steps += 1
    return env, view


def _save_before_after(final_table: dict[str, list[float]]) -> None:
    history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    experiments = history["experiments"]
    snapshot_ids = ("10", "100", "1000")
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))

    for axis, snapshot_id in zip(axes, snapshot_ids):
        snapshot = experiments[0]["snapshots"].get(snapshot_id)
        values = snapshot["q_values"] if snapshot else final_table
        env, view = _greedy_view(values, "karte_1", 100000)
        rows, columns = view.height, view.width
        grid = np.zeros((rows, columns, 3))
        for row in range(rows):
            for column in range(columns):
                grid[row, column] = (0.9, 0.9, 0.9)
        for row, column in view.walls:
            grid[row, column] = (0.2, 0.25, 0.3)
        for index, (row, column) in enumerate(view.snake):
            grid[row, column] = (0.1, 0.8, 0.2) if index == 0 else (0.3, 0.6, 0.35)
        if view.food:
            row, column = view.food
            grid[row, column] = (0.9, 0.15, 0.15)
        axis.imshow(grid)
        axis.set_title(f"Pēc {snapshot_id} spēlēm\n{env.score} āboli")
        axis.set_axis_off()
    fig.suptitle("Aģents pirms un pēc treniņa")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "before_after.png", dpi=140)
    plt.close(fig)


def _save_comparison(random_results: dict, base_results: dict, best_results: dict) -> None:
    map_names = MAP_NAMES
    labels = ("Nejaušais", "Bāzes E1", "Labākais")
    all_results = (random_results, base_results, best_results)
    x = np.arange(len(map_names))
    fig, axis = plt.subplots(figsize=(10, 5))
    width = 0.25
    for index, (label, results) in enumerate(zip(labels, all_results)):
        values = [results[name]["average"] for name in map_names]
        bars = axis.bar(x + (index - 1) * width, values, width, label=label)
        for bar, value in zip(bars, values):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                value + 0.1,
                f"{value:.1f}",
                ha="center",
                fontsize=8,
            )
    axis.set(
        title="Aģentu salīdzinājums turnīra sēklās 42–61",
        xticks=x,
        xticklabels=["karte_1", "karte_2", "karte_3", "mana karte"],
        ylabel="Vidēji āboli",
    )
    axis.grid(axis="y", alpha=0.25)
    axis.legend()
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "comparison.png", dpi=140)
    plt.close(fig)


def _save_deaths(random_results: dict, base_results: dict, best_results: dict) -> None:
    labels = ("Nejaušais", "Bāzes E1", "Labākais")
    all_results = (random_results, base_results, best_results)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    colors = {"Siena/mala": "#4a6fd0", "Ķermenis": "#e08a2e", "Riņķošana": "#c04545"}
    for axis, label, results in zip(axes, labels, all_results):
        bottom = np.zeros(len(MAP_NAMES))
        for reason, color in colors.items():
            values = np.array([
                results[name]["deaths"][reason] for name in MAP_NAMES
            ])
            axis.bar(range(len(MAP_NAMES)), values, bottom=bottom, label=reason, color=color)
            bottom += values
        axis.set_title(label)
        axis.set_xticks(range(len(MAP_NAMES)))
        axis.set_xticklabels(["1", "2", "3", "mana"])
    axes[0].set_ylabel("Nāves (20 spēles)")
    axes[-1].legend()
    fig.suptitle("Nāves iemesli")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "deaths.png", dpi=140)
    plt.close(fig)


def _save_heatmap(best_results: dict) -> None:
    fig, axes = plt.subplots(1, 4, figsize=(12, 3))
    for axis, map_name in zip(axes, MAP_NAMES):
        env = make_env(map_name, 42)
        grid = np.zeros((env.height, env.width))
        for (row, column), count in best_results[map_name]["heat"].items():
            if 0 <= row < env.height and 0 <= column < env.width:
                grid[row, column] += count
        axis.imshow(grid, cmap="hot", interpolation="nearest")
        for row, column in env.walls:
            grid[row, column] = -1
        axis.imshow(np.ma.masked_where(grid == 0, grid), cmap="Blues", alpha=0.55)
        axis.set_title(map_name)
        axis.set_axis_off()
    fig.suptitle("Labākā aģenta bojājuma pozīcijas")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "heatmap.png", dpi=140)
    plt.close(fig)


def write_report(
    history: dict,
    random_results: dict,
    base_results: dict,
    best_results: dict,
) -> None:
    sections = (
        ("1", "Mācīšanās līkne", "learning_curves.png",
         "Slīdošais vidējais parāda katra eksperimenta mācīšanās progresu."),
        ("2", "Pirms un pēc", "before_after.png",
         "Attēli rāda čūskas stāvokli pēc 10, 100 un 1000 treniņa spēlēm."),
        ("3", "Aģentu salīdzinājums", "comparison.png",
         "Nejaušais aģents, E1 bāze un labākais Q aģents tiek vērtēti vienās sēklās."),
        ("4", "Nāves iemesli", "deaths.png",
         "Nāves sadalās pa sienām/malu, ķermeni un riņķošanu katrā kartē."),
        ("5", "Siltumkarte", "heatmap.png",
         "Karstākās šūnas rāda, kur labākais aģents visbiežāk zaudē."),
    )
    figure_html = "".join(
        f'<section id="fig-{number}"><h2>{number}. att. {html.escape(title)}</h2>'
        f'<p>{html.escape(conclusion)}</p>'
        f'<img src="{filename}" alt="{html.escape(title)}"></section>'
        for number, title, filename, conclusion in sections
    )
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(item['id'])}</td>"
        f"<td>{html.escape(item['name'])}</td>"
        f"<td>{item['final_average_100']:.2f}</td>"
        f"<td>{item['best']}</td>"
        f"<td>{item['q_states']}</td>"
        "</tr>"
        for item in history["experiments"]
    )
    random_text = "; ".join(
        f"{name}: {random_results[name]['average']:.2f}"
        for name in MAP_NAMES
    )
    base_text = "; ".join(
        f"{name}: {base_results[name]['average']:.2f}"
        for name in MAP_NAMES
    )
    best_text = "; ".join(
        f"{name}: {best_results[name]['average']:.2f}"
        for name in MAP_NAMES
    )
    toc = "".join(
        f'<li><a href="#fig-{number}">{number}. att. {html.escape(title)}</a></li>'
        for number, title, _, _ in sections
    )
    (REPORT_DIR / "report.html").write_text(
        f"""<!doctype html>
<html lang="lv"><head><meta charset="utf-8">
<title>Čūska — Valters</title>
<style>
body{{font:16px/1.6 system-ui,sans-serif;max-width:1050px;margin:2rem auto;padding:0 1rem;color:#222}}
img{{display:block;max-width:100%;height:auto;margin:1rem auto}}
section{{border-top:1px solid #ddd;padding:1rem 0}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ccc;padding:.45rem;text-align:left}}
</style></head><body>
<h1>Čūska, kas mācās — Valters</h1>
<p>Aģents no nulles apgūst Q tabulu ar kopīgajām <code>basic_features</code> pazīmēm.
Treniņš un turnīra vērtēšana ir atdalīti.</p>
<h2>Satura rādītājs</h2><ol>{toc}</ol>
<h2>Eksperimentu tabula</h2>
<table><thead><tr><th>ID</th><th>Izmaiņa</th><th>Pēdējā 100 vidējā</th><th>Labākais</th><th>Q stāvokļi</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Gala rezultāti</h2>
<p>Nejaušais: {html.escape(random_text)}.</p>
<p>Bāzes E1: {html.escape(base_text)}.</p>
<p>Labākais: {html.escape(best_text)}.</p>
{figure_html}
</body></html>""",
        encoding="utf-8",
    )


def main() -> None:
    if not HISTORY_PATH.exists():
        raise FileNotFoundError("Vispirms palaid train.py.")
    if not TABLE_PATH.exists():
        raise FileNotFoundError("Vispirms palaid train.py.")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))

    final_table = load_table(TABLE_PATH)
    base_table = history["experiments"][0]["snapshots"].get("1000", {}).get(
        "q_values",
        {},
    )
    random_results = evaluate_agent("random")
    base_results = evaluate_agent("table", base_table)
    best_results = evaluate_agent("table", final_table)

    _save_learning_curve(history)
    _save_before_after(final_table)
    _save_comparison(random_results, base_results, best_results)
    _save_deaths(random_results, base_results, best_results)
    _save_heatmap(best_results)
    write_report(history, random_results, base_results, best_results)
    print(f"Atskaite: {REPORT_DIR / 'report.html'}")


if __name__ == "__main__":
    main()
