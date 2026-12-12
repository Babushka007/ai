"""Matrix-style Tkinter maze solver and visual comparison tool."""

from __future__ import annotations

import heapq
import os
import sys
import tkinter as tk
from collections import Counter, deque
from pathlib import Path
from time import perf_counter
from tkinter import filedialog, ttk


MAZE_DIRECTORY = Path(__file__).resolve().parent.parent

DIRS = ((-1, 0), (0, 1), (1, 0), (0, -1))
ALLOWED = set("# AB")
ALIASES = {
    "X": "#",
    "1": "#",
    ".": " ",
    "0": " ",
    "S": "A",
    "E": "B",
    "G": "B",
}

BG = "#020704"
PANEL = "#07140b"
FREE = "#0b2815"
WALL = "#183f25"
GREEN = "#39ff14"
GREEN_DIM = "#16833b"
CYAN = "#00d9ff"
RED = "#c62828"
TEXT = "#b8ffc8"

COLORS = (
    "#39ff14",
    "#00d9ff",
    "#a6ff00",
    "#7cffb2",
    "#20e3b2",
    "#ffe066",
    "#ff8c42",
)


def parse_maze(text: str) -> tuple[list[list[str]], tuple[int, int], tuple[int, int]]:
    lines = [line.replace("\t", "    ") for line in text.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("Fails ir tukss.")

    width = len(lines[0])
    if any(len(line) != width for line in lines):
        raise ValueError("Visam rindam jabut vienaada garuma.")

    grid = [[ALIASES.get(char, char) for char in line] for line in lines]
    start = goal = None
    starts = goals = 0
    for row, cells in enumerate(grid):
        for column, char in enumerate(cells):
            if char not in ALLOWED:
                raise ValueError(f"Nederiga simbola {char!r} rinda {row + 1}.")
            if char == "A":
                start = (row, column)
                starts += 1
            elif char == "B":
                goal = (row, column)
                goals += 1
    if starts != 1 or goals != 1:
        raise ValueError(f"Jabut vienam A un vienam B, atrasts {starts} A un {goals} B.")
    return grid, start, goal


def discover_maze_files() -> list[Path]:
    paths: list[Path] = []
    for path in MAZE_DIRECTORY.rglob("*.txt"):
        if path.name.lower() == "requirements.txt":
            continue
        try:
            parse_maze(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        paths.append(path)
    return sorted(paths, key=lambda item: str(item).casefold())


def is_open(grid: list[list[str]], row: int, column: int) -> bool:
    return 0 <= row < len(grid) and 0 <= column < len(grid[0]) and grid[row][column] != "#"


def neighbors(grid: list[list[str]], cell: tuple[int, int]):
    row, column = cell
    for row_step, column_step in DIRS:
        next_row = row + row_step
        next_column = column + column_step
        if is_open(grid, next_row, next_column):
            yield next_row, next_column


def trace_path(
    parent: dict[tuple[int, int], tuple[int, int]],
    start: tuple[int, int],
    goal: tuple[int, int],
) -> list[tuple[int, int]] | None:
    if goal != start and goal not in parent:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def bfs(grid, start, goal):
    parent = {}
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        yield "visit", current
        if current == goal:
            break
        for neighbor in neighbors(grid, current):
            if neighbor not in seen:
                seen.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)
    yield "path", trace_path(parent, start, goal)


def dfs(grid, start, goal):
    parent = {}
    seen = set()
    stack = [start]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        yield "visit", current
        if current == goal:
            break
        for neighbor in neighbors(grid, current):
            if neighbor not in seen:
                parent[neighbor] = current
                stack.append(neighbor)
    yield "path", trace_path(parent, start, goal)


def astar(grid, start, goal):
    def heuristic(cell):
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])

    cost = {start: 0}
    parent = {}
    closed = set()
    heap = [(heuristic(start), 0, start)]

    while heap:
        _, current_cost, current = heapq.heappop(heap)
        if current in closed:
            continue
        closed.add(current)
        yield "visit", current
        if current == goal:
            break
        for neighbor in neighbors(grid, current):
            next_cost = current_cost + 1
            if neighbor not in closed and next_cost < cost.get(neighbor, float("inf")):
                cost[neighbor] = next_cost
                parent[neighbor] = current
                heapq.heappush(
                    heap,
                    (next_cost + heuristic(neighbor), next_cost, neighbor),
                )
    yield "path", trace_path(parent, start, goal)


def flood_fill(grid, start, goal):
    distance = {start: 0}
    wave = [start]
    while wave and goal not in distance:
        next_wave = []
        for current in wave:
            yield "visit", current
            for neighbor in neighbors(grid, current):
                if neighbor not in distance:
                    distance[neighbor] = distance[current] + 1
                    next_wave.append(neighbor)
        wave = next_wave

    path = None
    if goal in distance:
        path = [goal]
        current = goal
        while current != start:
            current = next(
                neighbor
                for neighbor in neighbors(grid, current)
                if neighbor in distance and distance[neighbor] == distance[current] - 1
            )
            path.append(current)
        path.reverse()
    yield "path", path


def dead_end_fill(grid, start, goal):
    open_cells = {
        (row, column)
        for row in range(len(grid))
        for column in range(len(grid[0]))
        if grid[row][column] != "#"
    }
    protected = {start, goal}

    def degree(cell):
        row, column = cell
        return sum(
            (row + row_step, column + column_step) in open_cells
            for row_step, column_step in DIRS
        )

    queue = deque(
        cell
        for cell in open_cells
        if degree(cell) <= 1 and cell not in protected
    )
    while queue:
        current = queue.popleft()
        if current not in open_cells or current in protected or degree(current) > 1:
            continue
        open_cells.remove(current)
        yield "fill", current
        row, column = current
        for row_step, column_step in DIRS:
            neighbor = (row + row_step, column + column_step)
            if neighbor in open_cells and neighbor not in protected and degree(neighbor) <= 1:
                queue.append(neighbor)

    parent = {}
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if current == goal:
            break
        for neighbor in neighbors(grid, current):
            if neighbor in open_cells and neighbor not in seen:
                seen.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)
    yield "path", trace_path(parent, start, goal)


def push_route(route: list[tuple[int, int]], current: tuple[int, int]) -> None:
    if current in route:
        del route[route.index(current) + 1:]
    else:
        route.append(current)


def tremaux(grid, start, goal, max_steps=None):
    if max_steps is None:
        max_steps = 20 * len(grid) * len(grid[0])
    passes = Counter()
    current = start
    previous = None
    route = [start]
    yield "visit", current
    for _ in range(max_steps):
        if current == goal:
            break
        options = []
        for neighbor in neighbors(grid, current):
            marks = passes[(current, neighbor)] + passes[(neighbor, current)]
            if marks < 2:
                options.append((marks, neighbor == previous, neighbor))
        if not options:
            break
        _, _, next_cell = min(options)
        passes[(current, next_cell)] += 1
        push_route(route, next_cell)
        previous, current = current, next_cell
        yield "visit", current
    yield "path", route if current == goal else None


def wall_follower(grid, start, goal, max_steps=None):
    if max_steps is None:
        max_steps = 20 * len(grid) * len(grid[0])
    heading = 1
    current = start
    route = [start]
    yield "visit", current
    for _ in range(max_steps):
        if current == goal:
            break
        moved = False
        for turn in (-1, 0, 1, 2):
            direction = (heading + turn) % 4
            row_step, column_step = DIRS[direction]
            next_cell = (current[0] + row_step, current[1] + column_step)
            if is_open(grid, *next_cell):
                heading = direction
                current = next_cell
                push_route(route, current)
                yield "visit", current
                moved = True
                break
        if not moved:
            break
    yield "path", route if current == goal else None


METHODS = (
    ("A*", astar),
    ("BFS", bfs),
    ("DFS", dfs),
    ("Dead-end filling", dead_end_fill),
    ("Flood fill", flood_fill),
    ("Tremaux", tremaux),
    ("Wall follower", wall_follower),
)


class MazeViewer:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Valters // MAZE MATRIX")
        root.configure(bg=BG)
        root.geometry("1120x760")

        self.paths = discover_maze_files()
        self.current_path: Path | None = None
        self.grid: list[list[str]] = []
        self.start = (0, 0)
        self.goal = (0, 0)
        self.runs: list[dict] = []
        self.step = 0
        self.total_steps = 0
        self.playing = False
        self.after_id: str | None = None
        self.last_frame_time = 0.0
        self.last_status_time = 0.0
        self.step_accumulator = 0.0

        self.method_vars: dict[str, tk.BooleanVar] = {}
        self.map_name = tk.StringVar(value="")
        self.speed = tk.IntVar(value=8)
        self.status_text = tk.StringVar(value="Sagatavo labirintu...")

        self.build_ui()
        root.bind("<space>", lambda _event: self.toggle_play())
        root.bind("<Key-r>", lambda _event: self.reset())
        root.bind("<Right>", lambda _event: self.move_step(1))
        root.bind("<Left>", lambda _event: self.move_step(-1))

        own_map = MAZE_DIRECTORY / "Valters_labirints.txt"
        if own_map.exists():
            self.load_file(own_map)
        elif self.paths:
            self.load_file(self.paths[0])
        else:
            self.status_text.set("Nav atrasta neviena deriga .txt karte.")

    def build_ui(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Matrix.TLabel", background=BG, foreground=GREEN,
                        font=("Consolas", 10))
        style.configure("MatrixTitle.TLabel", background=BG, foreground=GREEN,
                        font=("Consolas", 16, "bold"))
        style.configure("Matrix.TFrame", background=BG)
        style.configure("Matrix.TCombobox", fieldbackground=PANEL,
                        background=PANEL, foreground=TEXT)
        style.configure("Matrix.TCheckbutton", background=PANEL,
                        foreground=TEXT, font=("Consolas", 11),
                        indicatorbackground=PANEL,
                        indicatorforeground=GREEN,
                        padding=5)

        header = ttk.Frame(self.root, style="Matrix.TFrame", padding=(12, 8))
        header.pack(fill="x")
        ttk.Label(
            header,
            text="VALTERS // MAZE MATRIX",
            style="MatrixTitle.TLabel",
        ).pack(side="left")
        ttk.Label(
            header,
            textvariable=self.status_text,
            style="Matrix.TLabel",
        ).pack(side="right")

        content = ttk.Frame(self.root, style="Matrix.TFrame", padding=10)
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content, style="Matrix.TFrame")
        left.pack(side="left", fill="both")
        self.canvas = tk.Canvas(
            left,
            width=620,
            height=620,
            bg=PANEL,
            highlightthickness=2,
            highlightbackground=GREEN_DIM,
        )
        self.canvas.pack()

        right = ttk.Frame(content, style="Matrix.TFrame", padding=(12, 0))
        right.pack(side="left", fill="both", expand=True)

        ttk.Label(right, text="KARTES IZVĒLE", style="MatrixTitle.TLabel").pack(
            anchor="w", pady=(0, 6)
        )
        map_frame = ttk.Frame(right, style="Matrix.TFrame")
        map_frame.pack(fill="x", pady=(0, 12))

        map_values = [path.name for path in self.paths]
        self.map_menu = ttk.Combobox(
            map_frame,
            textvariable=self.map_name,
            values=map_values,
            state="readonly",
            width=30,
            style="Matrix.TCombobox",
        )
        self.map_menu.pack(side="left")
        self.map_menu.bind("<<ComboboxSelected>>", lambda _event: self.change_discovered_map())

        tk.Button(
            map_frame,
            text="Browse",
            command=self.browse,
            bg=GREEN_DIM,
            fg=TEXT,
            activebackground=GREEN,
            activeforeground=BG,
            relief="flat",
            padx=10,
        ).pack(side="left", padx=(8, 0))

        ttk.Label(right, text="ALGORITMI", style="MatrixTitle.TLabel").pack(
            anchor="w", pady=(4, 6)
        )
        check_frame = tk.Frame(right, bg=PANEL, padx=10, pady=8)
        check_frame.pack(fill="x")
        for name, _method in METHODS:
            variable = tk.BooleanVar(value=True)
            self.method_vars[name] = variable
            tk.Checkbutton(
                check_frame,
                text=name,
                variable=variable,
                command=self.draw,
                bg=PANEL,
                fg=TEXT,
                activebackground=PANEL,
                activeforeground=GREEN,
                selectcolor=GREEN_DIM,
                highlightthickness=0,
                bd=0,
                font=("Consolas", 12, "bold"),
                anchor="w",
                padx=8,
                pady=7,
            ).pack(fill="x", pady=2)

        ttk.Label(right, text="ĀTRUMS", style="MatrixTitle.TLabel").pack(
            anchor="w", pady=(14, 4)
        )
        speed_frame = tk.Frame(right, bg=BG)
        speed_frame.pack(fill="x")
        tk.Label(
            speed_frame,
            text="Soļu mērķis sekundē",
            bg=BG,
            fg=TEXT,
            font=("Consolas", 10),
        ).pack(anchor="w")
        self.speed_scale = tk.Scale(
            speed_frame,
            from_=1,
            to=60,
            orient="horizontal",
            variable=self.speed,
            bg=PANEL,
            fg=TEXT,
            troughcolor=GREEN_DIM,
            activebackground=GREEN,
            highlightthickness=0,
            length=300,
            showvalue=True,
            resolution=1,
        )
        self.speed_scale.pack(fill="x")

        button_frame = tk.Frame(right, bg=BG)
        button_frame.pack(fill="x", pady=(16, 8))
        self.play_button = tk.Button(
            button_frame,
            text="Palaist",
            command=self.toggle_play,
            bg=GREEN_DIM,
            fg=TEXT,
            activebackground=GREEN,
            activeforeground=BG,
            relief="flat",
            font=("Consolas", 11, "bold"),
            padx=12,
            pady=8,
        )
        self.play_button.pack(side="left", padx=(0, 8))
        for label, command in (
            ("Solis >>", lambda: self.move_step(1)),
            ("Atpakaļ", lambda: self.move_step(-1)),
            ("Reset", self.reset),
        ):
            tk.Button(
                button_frame,
                text=label,
                command=command,
                bg=PANEL,
                fg=TEXT,
                activebackground=GREEN_DIM,
                relief="flat",
                font=("Consolas", 10),
                padx=8,
                pady=8,
            ).pack(side="left", padx=4)

        ttk.Label(right, text="STATISTIKA", style="MatrixTitle.TLabel").pack(
            anchor="w", pady=(14, 4)
        )
        self.stats = tk.Text(
            right,
            height=10,
            bg=PANEL,
            fg=TEXT,
            font=("Consolas", 10),
            relief="flat",
            state="disabled",
            wrap="none",
            padx=8,
            pady=8,
        )
        self.stats.pack(fill="x")

    def change_discovered_map(self) -> None:
        name = self.map_name.get()
        for path in self.paths:
            if path.name == name:
                self.load_file(path)
                break

    def browse(self) -> None:
        path = filedialog.askopenfilename(
            title="Izvēlies labirinta karti",
            filetypes=(("Teksta kartes", "*.txt"), ("Visi faili", "*.*")),
            initialdir=MAZE_DIRECTORY,
        )
        if path:
            self.load_file(Path(path))

    def load_file(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8-sig")
            grid, start, goal = parse_maze(text)
        except (OSError, UnicodeDecodeError, ValueError) as error:
            self.status_text.set(f"Kļūda: {error}")
            return

        self.current_path = path
        self.grid = grid
        self.start = start
        self.goal = goal
        self.map_name.set(path.name)
        self.runs = []

        for name, method in METHODS:
            started = perf_counter()
            events = list(method(grid, start, goal))
            elapsed = perf_counter() - started
            path_event = events[-1][1] if events else None
            visit_count = sum(1 for event, _ in events if event in ("visit", "fill"))
            self.runs.append({
                "name": name,
                "events": events,
                "visit_events": [
                    value for event, value in events if event in ("visit", "fill")
                ],
                "path": path_event,
                "elapsed": elapsed,
                "visited": visit_count,
                "rendered_count": 0,
                "path_drawn": False,
            })

        self.step = 0
        self.total_steps = max(
            (sum(1 for event, _ in run["events"] if event in ("visit", "fill"))
             for run in self.runs),
            default=0,
        )
        self.playing = False
        self.play_button.configure(text="Palaist")
        self.status_text.set(
            f"{path.name} | {len(grid)}x{len(grid[0])} | atrasta karte"
        )
        self.draw()

    def reset(self) -> None:
        self.stop_animation()
        self.step = 0
        self.draw()

    def move_step(self, amount: int) -> None:
        self.stop_animation()
        self.step = max(0, min(self.total_steps, self.step + amount))
        self.draw()

    def toggle_play(self) -> None:
        if not self.runs:
            return
        if self.step >= self.total_steps:
            self.step = 0
            self.draw()
        if self.playing:
            self.stop_animation()
            return
        self.playing = True
        self.step_accumulator = 0.0
        self.last_frame_time = perf_counter()
        self.last_status_time = self.last_frame_time
        self.play_button.configure(text="Pauze")
        self.schedule_animation()

    def stop_animation(self) -> None:
        self.playing = False
        self.play_button.configure(text="Palaist")
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def schedule_animation(self) -> None:
        if not self.playing:
            return
        now = perf_counter()
        elapsed = now - self.last_frame_time
        self.last_frame_time = now
        self.step_accumulator += elapsed * self.speed.get()
        steps_to_advance = int(self.step_accumulator)
        if steps_to_advance:
            self.step_accumulator -= steps_to_advance
            self.step = min(self.total_steps, self.step + steps_to_advance)
            self.draw_progress()
        if now - self.last_status_time >= 0.1 or self.step >= self.total_steps:
            self.update_status()
            self.last_status_time = now
        if self.step >= self.total_steps:
            self.stop_animation()
            self.update_status()
            return
        self.after_id = self.root.after(5, self.schedule_animation)

    def draw(self) -> None:
        if not self.grid:
            return
        canvas = self.canvas
        canvas.delete("all")

        height = len(self.grid)
        width = len(self.grid[0])
        cell = min(590 // width, 590 // height)
        offset_x = (620 - width * cell) // 2
        offset_y = (620 - height * cell) // 2

        for row in range(height):
            for column in range(width):
                x1 = offset_x + column * cell
                y1 = offset_y + row * cell
                char = self.grid[row][column]
                fill = WALL if char == "#" else FREE
                if (row, column) == self.start:
                    fill = "#16833b"
                if (row, column) == self.goal:
                    fill = RED
                canvas.create_rectangle(
                    x1,
                    y1,
                    x1 + cell,
                    y1 + cell,
                    fill=fill,
                    outline="#0b2815",
                    width=1,
                )

        for run in self.runs:
            run["rendered_count"] = 0
            run["path_drawn"] = False
        self.draw_progress()
        self.update_status()

    def draw_progress(self) -> None:
        canvas = self.canvas
        if not self.grid:
            return

        height = len(self.grid)
        width = len(self.grid[0])
        cell = min(590 // width, 590 // height)
        offset_x = (620 - width * cell) // 2
        offset_y = (620 - height * cell) // 2

        for method_index, run in enumerate(self.runs):
            name = run["name"]
            if not self.method_vars[name].get():
                run["rendered_count"] = min(self.step, len(run["visit_events"]))
                continue

            color = COLORS[method_index]
            target_count = min(self.step, len(run["visit_events"]))
            start_index = run["rendered_count"]
            for row, column in run["visit_events"][start_index:target_count]:
                if (row, column) in (self.start, self.goal):
                    continue
                x1 = offset_x + column * cell
                y1 = offset_y + row * cell
                canvas.create_rectangle(
                    x1 + 1,
                    y1 + 1,
                    x1 + cell - 1,
                    y1 + cell - 1,
                    fill=color,
                    outline="",
                )
            run["rendered_count"] = target_count

            path = run["path"]
            if path and target_count >= len(run["visit_events"]) and not run["path_drawn"]:
                for (row1, column1), (row2, column2) in zip(path, path[1:]):
                    canvas.create_line(
                        offset_x + (column1 + 0.5) * cell,
                        offset_y + (row1 + 0.5) * cell,
                        offset_x + (column2 + 0.5) * cell,
                        offset_y + (row2 + 0.5) * cell,
                        fill=color,
                        width=max(2, cell // 5),
                        capstyle="round",
                    )
                run["path_drawn"] = True

    def update_status(self) -> None:
        lines = [f"SOļI: {self.step}/{self.total_steps}"]
        if self.current_path:
            lines.append(f"Karte: {self.current_path.name}")
        lines.append("")
        for index, run in enumerate(self.runs):
            if not self.method_vars[run["name"]].get():
                continue
            path = run["path"]
            step_text = f"{len(path) - 1} soļi" if path else "nav ceļa"
            lines.append(
                f"{index + 1}. {run['name']:<17} "
                f"{step_text:<12} {run['elapsed'] * 1000:.3f} ms "
                f"| {run['visited']} šūnas"
            )
        self.stats.configure(state="normal")
        self.stats.delete("1.0", "end")
        self.stats.insert("1.0", "\n".join(lines))
        self.stats.configure(state="disabled")
        speed = self.speed.get()
        self.status_text.set(
            f"{self.current_path.name if self.current_path else 'labirints'}"
            f" | solis {self.step}/{self.total_steps}"
            f" | {speed} soļi/s"
            f" | {'darbojas' if self.playing else 'pauze'}"
        )


def main() -> None:
    root = tk.Tk()
    MazeViewer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
