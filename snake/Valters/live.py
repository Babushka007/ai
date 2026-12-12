"""Matrix-style live Q-learning trainer for Valters' Snake."""

from __future__ import annotations

import random
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for search_path in (HERE, ROOT):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

import snake_env
from snake_env import SnakeEnv
from snake import ALPHA, GAMMA, QTable, epsilon_greedy, train_episode

EPISODES = 5000
SEED = 42

BG = "#020704"
PANEL = "#07140b"
GREEN = "#39ff14"
GREEN_DIM = "#16833b"
CYAN = "#00d9ff"
RED = "#c62828"
TEXT = "#b8ffc8"


class LiveSnake:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Valters // SNAKE Q-LEARNING")
        root.geometry("1120x760")
        root.configure(bg=BG)

        self.table = QTable()
        self.rng = random.Random(SEED)
        self.map_name = tk.StringVar(value="karte_1")
        self.speed_name = tk.StringVar(value="Turbo")
        self.paused = False
        self.games = 0
        self.best = 0
        self.scores: list[int] = []
        self.epsilon = 1.0
        self.env = self.make_env("karte_1", SEED)
        self.view = self.env.view()
        self.last_action = None

        self._build()
        root.bind("<space>", lambda _event: self.toggle_pause())
        root.bind("<Key-r>", lambda _event: self.reset())
        self.reset_view()
        self.root.after(10, self.tick)

    def make_env(self, map_name: str, seed: int) -> SnakeEnv:
        if map_name != "karte":
            return SnakeEnv(map_name, seed)
        original = snake_env.MAPS_DIR
        try:
            snake_env.MAPS_DIR = HERE
            return SnakeEnv("karte", seed)
        finally:
            snake_env.MAPS_DIR = original

    def _build(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Matrix.TLabel", background=BG, foreground=GREEN,
                        font=("Consolas", 10))
        style.configure("MatrixTitle.TLabel", background=BG, foreground=GREEN,
                        font=("Consolas", 15, "bold"))
        style.configure("Matrix.TFrame", background=BG)
        style.configure("Matrix.TCombobox", fieldbackground=PANEL,
                        background=PANEL, foreground=TEXT)

        header = ttk.Frame(self.root, style="Matrix.TFrame", padding=(12, 8))
        header.pack(fill="x")
        ttk.Label(
            header,
            text="SNAKE // Q-LEARNING MATRIX",
            style="MatrixTitle.TLabel",
        ).pack(side="left")
        self.status = tk.StringVar(value="Sagatavo treniņu...")
        ttk.Label(header, textvariable=self.status, style="Matrix.TLabel").pack(
            side="right"
        )

        content = ttk.Frame(self.root, style="Matrix.TFrame", padding=10)
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content, style="Matrix.TFrame")
        left.pack(side="left", fill="both", padx=(0, 12))
        self.board = tk.Canvas(
            left, width=500, height=500, bg=PANEL,
            highlightthickness=1, highlightbackground=GREEN_DIM,
        )
        self.board.pack()
        self.decision = ttk.Label(
            left, text="", style="Matrix.TLabel", justify="left", wraplength=500
        )
        self.decision.pack(anchor="w", pady=(8, 0))

        right = ttk.Frame(content, style="Matrix.TFrame")
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Mācīšanās līkne", style="MatrixTitle.TLabel").pack(
            anchor="w"
        )
        self.plot = tk.Canvas(
            right, width=560, height=300, bg=PANEL,
            highlightthickness=1, highlightbackground=GREEN_DIM,
        )
        self.plot.pack(pady=(6, 10))

        stats = ttk.Frame(right, style="Matrix.TFrame")
        stats.pack(fill="x")
        self.stat_vars = {
            "Spēle": tk.StringVar(value="0"),
            "ε": tk.StringVar(value="1.000"),
            "Āboli": tk.StringVar(value="0"),
            "Rekords": tk.StringVar(value="0"),
            "Vidējais 50": tk.StringVar(value="-"),
            "Q stāvokļi": tk.StringVar(value="0"),
        }
        for index, (name, variable) in enumerate(self.stat_vars.items()):
            row, column = divmod(index, 3)
            ttk.Label(
                stats, text=f"{name}:",
                style="Matrix.TLabel",
            ).grid(row=row, column=column * 2, sticky="w", padx=(0, 4), pady=4)
            ttk.Label(
                stats, textvariable=variable,
                style="MatrixTitle.TLabel",
            ).grid(row=row, column=column * 2 + 1, sticky="w", padx=(0, 18), pady=4)

        controls = ttk.Frame(right, style="Matrix.TFrame")
        controls.pack(fill="x", pady=(14, 0))
        ttk.Label(controls, text="Karte:", style="Matrix.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        map_choices = ["karte_1", "karte_2", "karte_3", "karte_4",
                       "karte_5", "karte"]
        map_menu = ttk.Combobox(
            controls, textvariable=self.map_name, values=map_choices,
            state="readonly", width=14, style="Matrix.TCombobox",
        )
        map_menu.grid(row=0, column=1, padx=6)
        map_menu.bind("<<ComboboxSelected>>", lambda _event: self.change_map())

        ttk.Label(controls, text="Ātrums:", style="Matrix.TLabel").grid(
            row=0, column=2, sticky="w", padx=(12, 4)
        )
        speeds = ttk.Combobox(
            controls, textvariable=self.speed_name,
            values=["Lēni", "Ātri", "Turbo"], state="readonly",
            width=10, style="Matrix.TCombobox",
        )
        speeds.grid(row=0, column=3)

        buttons = ttk.Frame(right, style="Matrix.TFrame")
        buttons.pack(fill="x", pady=(12, 0))
        self.pause_button = tk.Button(
            buttons, text="Pauze (atstarpe)", command=self.toggle_pause,
            bg=GREEN_DIM, fg=TEXT, activebackground=GREEN,
            activeforeground=BG, relief="flat", padx=10,
        )
        self.pause_button.pack(side="left")
        tk.Button(
            buttons, text="No jauna (R)", command=self.reset,
            bg=PANEL, fg=TEXT, activebackground=GREEN_DIM,
            relief="flat", padx=10,
        ).pack(side="left", padx=8)

    def epsilon_at(self) -> float:
        progress = min(1.0, self.games / (EPISODES * 0.75))
        return 1.0 + (0.02 - 1.0) * progress

    def reset(self) -> None:
        self.table = QTable()
        self.rng = random.Random(SEED)
        self.games = 0
        self.best = 0
        self.scores.clear()
        self.epsilon = 1.0
        self.paused = False
        self.pause_button.configure(text="Pauze (atstarpe)")
        self.reset_view()

    def reset_view(self) -> None:
        self.env = self.make_env(self.map_name.get(), 1000 + self.games)
        self.view = self.env.view()
        self.last_action = None
        self.draw_board()
        self.draw_plot()
        self.draw_stats()

    def change_map(self) -> None:
        self.reset_view()

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self.pause_button.configure(
            text="Turpināt (atstarpe)" if self.paused else "Pauze (atstarpe)"
        )

    def finish_episode(self) -> None:
        self.scores.append(self.env.score)
        self.best = max(self.best, self.env.score)
        self.games += 1
        self.epsilon = self.epsilon_at()
        if self.games >= EPISODES:
            self.paused = True
            self.status.set(
                f"Pabeigts: {EPISODES} spēles; labākais {self.best} āboli"
            )
            self.pause_button.configure(text="Pabeigts")
        self.env = self.make_env(
            self.map_name.get(), 1000 + self.games
        )
        self.view = self.env.view()

    def slow_step(self) -> None:
        state = self.table.state_key(self.view)
        action = epsilon_greedy(
            self.table, self.view, self.epsilon, self.rng
        )
        self.last_action = action
        next_view, reward, done = self.env.step(action)
        self.table.update(
            state, action, reward,
            self.table.state_key(next_view), done,
            ALPHA, GAMMA,
        )
        self.view = next_view
        if done:
            self.finish_episode()

    def batch_train(self, episode_count: int) -> None:
        for _ in range(episode_count):
            if self.games >= EPISODES:
                break
            env = self.make_env(
                self.map_name.get(), 1000 + self.games
            )
            epsilon = self.epsilon_at()
            score, _, _ = train_episode(
                env, self.table, epsilon, self.rng, ALPHA, GAMMA,
            )
            self.scores.append(score)
            self.best = max(self.best, score)
            self.games += 1
            self.env = env
            self.view = env.view()
        self.epsilon = self.epsilon_at()
        if self.games >= EPISODES:
            self.paused = True
            self.status.set(
                f"Pabeigts: {EPISODES} spēles; labākais {self.best} āboli"
            )

    def tick(self) -> None:
        if not self.paused:
            if self.speed_name.get() == "Lēni":
                self.slow_step()
                delay = 80
            elif self.speed_name.get() == "Ātri":
                self.batch_train(5)
                delay = 20
            else:
                started = time.perf_counter()
                while self.games < EPISODES:
                    self.batch_train(250)
                    if time.perf_counter() - started >= 0.035:
                        break
                delay = 1
        else:
            delay = 50

        self.draw_board()
        self.draw_plot()
        self.draw_stats()
        self.status.set(
            f"Spēle {min(self.games + 1, EPISODES)}/{EPISODES} | "
            f"ε {self.epsilon:.3f} | Q {len(self.table.values)}"
        )
        self.root.after(delay, self.tick)

    def draw_board(self) -> None:
        canvas = self.board
        canvas.delete("all")
        view = self.view
        cell = min(470 // view.height, 470 // view.width)
        offset_x = (500 - view.width * cell) // 2
        offset_y = (500 - view.height * cell) // 2

        for row in range(view.height):
            for column in range(view.width):
                x1 = offset_x + column * cell
                y1 = offset_y + row * cell
                fill = "#183f25" if (row, column) in view.walls else PANEL
                canvas.create_rectangle(
                    x1, y1, x1 + cell - 1, y1 + cell - 1,
                    fill=fill, outline=GREEN_DIM if fill != PANEL else "#0b2815",
                    width=1,
                )

        if view.food is not None:
            row, column = view.food
            x1 = offset_x + column * cell
            y1 = offset_y + row * cell
            canvas.create_oval(
                x1 + 4, y1 + 4, x1 + cell - 4, y1 + cell - 4,
                fill=RED, outline="#ff8a80",
            )

        for index, (row, column) in enumerate(view.snake):
            x1 = offset_x + column * cell
            y1 = offset_y + row * cell
            canvas.create_rectangle(
                x1 + 2, y1 + 2, x1 + cell - 2, y1 + cell - 2,
                fill=GREEN if index == 0 else "#16833b",
                outline="#8cff66",
            )

        action_names = ("taisni", "pa labi", "pa kreisi")
        if self.last_action is not None:
            self.decision.configure(
                text=f"Pēdējais gājiens: {action_names[self.last_action]}\n"
                     f"Karte: {self.map_name.get()}  |  "
                     f"Q stāvokļi: {len(self.table.values)}"
            )
        else:
            self.decision.configure(
                text=f"Karte: {self.map_name.get()}  |  "
                     f"Q stāvokļi: {len(self.table.values)}"
            )

    def draw_plot(self) -> None:
        canvas = self.plot
        canvas.delete("all")
        width = 560
        height = 300
        left, bottom = 42, 28
        if not self.scores:
            canvas.create_text(
                width // 2, height // 2, text="GAIDA DATU PLŪSMU...",
                fill=GREEN_DIM, font=("Consolas", 13),
            )
            return

        window = 50
        moving = []
        for index in range(len(self.scores)):
            start = max(0, index - window + 1)
            segment = self.scores[start:index + 1]
            moving.append(sum(segment) / len(segment))
        maximum = max(5, max(self.scores) + 1)
        plot_width = width - left - 20
        plot_height = height - bottom - 20
        count = len(self.scores)

        canvas.create_line(left, 10, left, height - bottom,
                           fill=GREEN_DIM, width=1)
        canvas.create_line(left, height - bottom, width - 10,
                           height - bottom, fill=GREEN_DIM, width=1)

        points = []
        for index, value in enumerate(moving):
            x = left + plot_width * index / max(1, count - 1)
            y = height - bottom - plot_height * value / maximum
            points.extend((x, y))
        if len(points) >= 4:
            canvas.create_line(*points, fill=CYAN, width=2)

        canvas.create_text(
            left + 8, 12,
            text=f"50 spēļu vidējais; labākais {self.best}",
            fill=TEXT, anchor="w", font=("Consolas", 9),
        )

    def draw_stats(self) -> None:
        recent = self.scores[-50:]
        average = sum(recent) / len(recent) if recent else None
        values = {
            "Spēle": str(self.games),
            "ε": f"{self.epsilon:.3f}",
            "Āboli": str(self.env.score),
            "Rekords": str(self.best),
            "Vidējais 50": f"{average:.2f}" if average is not None else "-",
            "Q stāvokļi": str(len(self.table.values)),
        }
        for name, value in values.items():
            self.stat_vars[name].set(value)


def main() -> None:
    root = tk.Tk()
    LiveSnake(root)
    root.mainloop()


if __name__ == "__main__":
    main()
