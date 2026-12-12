"""Full offline Q-learning training for Valters' Snake."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import snake_env
from snake_env import SnakeEnv
from snake import QTable, train_episode

SEED = 42
TABLE_PATH = HERE / "q_table.json"
HISTORY_PATH = HERE / "experiment_history.json"

EXPERIMENTS = (
    {
        "id": "E1",
        "name": "Bāze",
        "episodes": 5000,
        "maps": ("karte_1",),
        "alpha": 0.12,
        "gamma": 0.95,
        "epsilon_start": 1.0,
        "epsilon_min": 0.02,
        "decay_fraction": 0.75,
    },
    {
        "id": "E2",
        "name": "Lēnāka izpēte",
        "episodes": 5000,
        "maps": ("karte_1",),
        "alpha": 0.12,
        "gamma": 0.95,
        "epsilon_start": 1.0,
        "epsilon_min": 0.01,
        "decay_fraction": 0.90,
    },
    {
        "id": "E3",
        "name": "Vairāku karšu treniņš",
        "episodes": 6000,
        "maps": ("karte_1", "karte_2", "karte_3"),
        "alpha": 0.12,
        "gamma": 0.95,
        "epsilon_start": 1.0,
        "epsilon_min": 0.02,
        "decay_fraction": 0.75,
    },
    {
        "id": "E4",
        "name": "Vairākas kartes, γ=0.90",
        "episodes": 6000,
        "maps": ("karte_1", "karte_2", "karte_3"),
        "alpha": 0.10,
        "gamma": 0.90,
        "epsilon_start": 1.0,
        "epsilon_min": 0.01,
        "decay_fraction": 0.85,
    },
)


def make_env(map_name: str, seed: int) -> SnakeEnv:
    if map_name != "karte":
        return SnakeEnv(map_name, seed)
    original = snake_env.MAPS_DIR
    try:
        snake_env.MAPS_DIR = HERE
        return SnakeEnv("karte", seed)
    finally:
        snake_env.MAPS_DIR = original


def epsilon_at(episode: int, experiment: dict) -> float:
    decay_episode = experiment["episodes"] * experiment["decay_fraction"]
    progress = min(1.0, episode / max(1, decay_episode))
    return experiment["epsilon_start"] + (
        experiment["epsilon_min"] - experiment["epsilon_start"]
    ) * progress


def table_payload(table: QTable, experiment: dict) -> dict:
    return {
        "format_version": 1,
        "feature_mode": "basic",
        "metadata": {
            "seed": SEED,
            "episodes": experiment["episodes"],
            "experiment": experiment["id"],
            "maps": list(experiment["maps"]),
            "alpha": experiment["alpha"],
            "gamma": experiment["gamma"],
        },
        "q_values": {
            ",".join(str(value) for value in state): row
            for state, row in table.values.items()
        },
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    history = {"experiments": []}

    for experiment in EXPERIMENTS:
        table = QTable()
        rng = random.Random(SEED)
        scores: list[int] = []
        moving: list[float] = []
        best = 0
        snapshots: dict[str, dict] = {}

        print(f"{experiment['id']} {experiment['name']}...")
        for episode in range(experiment["episodes"]):
            map_name = experiment["maps"][episode % len(experiment["maps"])]
            env = make_env(map_name, 1000 + episode)
            epsilon = epsilon_at(episode, experiment)
            score, _, _ = train_episode(
                env,
                table,
                epsilon,
                rng,
                experiment["alpha"],
                experiment["gamma"],
            )
            scores.append(score)
            best = max(best, score)
            segment = scores[-100:]
            moving.append(sum(segment) / len(segment))

            episode_number = episode + 1
            if episode_number in (10, 100, 1000):
                snapshots[str(episode_number)] = table_payload(table, experiment)

            if episode_number % 1000 == 0:
                print(
                    f"  {episode_number}/{experiment['episodes']} spēles | "
                    f"vidēji 100: {moving[-1]:.2f} | labākais: {best}",
                    flush=True,
                )

        history["experiments"].append({
            "id": experiment["id"],
            "name": experiment["name"],
            "config": experiment,
            "scores": scores,
            "moving_average": moving,
            "best": best,
            "final_average_100": moving[-1],
            "q_states": len(table.values),
            "snapshots": snapshots,
        })

        if experiment["id"] == "E4":
            TABLE_PATH.write_text(
                json.dumps(table_payload(table, experiment), ensure_ascii=False),
                encoding="utf-8",
            )

    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Saglabāta galvenā Q tabula: {TABLE_PATH}")
    print(f"Saglabāta eksperimentu vēsture: {HISTORY_PATH}")


if __name__ == "__main__":
    main()
