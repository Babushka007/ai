"""Tabular Q-learning helpers for Valters' Snake agent."""

from __future__ import annotations

import random

from snake_env import ACTIONS, SnakeEnv, basic_features


ALPHA = 0.12
GAMMA = 0.95


class QTable:
    def __init__(self) -> None:
        self.values: dict[tuple[int, ...], list[float]] = {}

    def state_key(self, view) -> tuple[int, ...]:
        return basic_features(view)

    def row(self, state: tuple[int, ...]) -> list[float]:
        return self.values.setdefault(state, [0.0, 0.0, 0.0])

    def update(
        self,
        state: tuple[int, ...],
        action: int,
        reward: float,
        next_state: tuple[int, ...],
        done: bool,
        alpha: float = ALPHA,
        gamma: float = GAMMA,
    ) -> None:
        row = self.row(state)
        target = reward
        if not done:
            target += gamma * max(self.row(next_state))
        row[action] += alpha * (target - row[action])


def epsilon_greedy(
    table: QTable,
    view,
    epsilon: float,
    rng: random.Random,
) -> int:
    if rng.random() < epsilon:
        return rng.choice(ACTIONS)
    values = table.row(table.state_key(view))
    best = max(values)
    choices = [action for action, value in enumerate(values) if value == best]
    return rng.choice(choices)


def train_episode(
    env: SnakeEnv,
    table: QTable,
    epsilon: float,
    rng: random.Random,
    alpha: float = ALPHA,
    gamma: float = GAMMA,
    max_steps: int = 5000,
) -> tuple[int, float, int]:
    view = env.view()
    total_reward = 0.0
    steps = 0
    while not env.done and steps < max_steps:
        state = table.state_key(view)
        action = epsilon_greedy(table, view, epsilon, rng)
        next_view, reward, done = env.step(action)
        table.update(
            state,
            action,
            reward,
            table.state_key(next_view),
            done,
            alpha,
            gamma,
        )
        total_reward += reward
        steps += 1
        view = next_view
    return env.score, total_reward, steps
