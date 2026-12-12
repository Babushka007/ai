"""A small live GUI demo: train briefly and inspect validation predictions."""

from __future__ import annotations

import sys
import random
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

LIVE_EPOCHS = 5

from load_data import CLASS_NAMES, SEED, get_gtsrb_data, split_train_val  # noqa: E402
from train import (  # noqa: E402
    IMAGE_SIZE,
    channel_stats,
    get_device,
    load_images,
    predict,
    set_seed,
    train_model,
)


class LiveDemo:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("GTSRB // MATRIX SIGN RECOGNITION")
        self.root.geometry("1120x820")
        self.root.configure(bg="#020704")
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.style.configure(
            "Matrix.TLabel",
            background="#020704",
            foreground="#00ff66",
            font=("Consolas", 10),
        )
        self.style.configure(
            "MatrixHeader.TLabel",
            background="#020704",
            foreground="#39ff14",
            font=("Consolas", 15, "bold"),
        )
        self.style.configure(
            "Matrix.Horizontal.TProgressbar",
            troughcolor="#07140b",
            background="#00ff66",
            bordercolor="#07140b",
            lightcolor="#00ff66",
            darkcolor="#008f39",
        )
        ttk.Label(
            root,
            text="GTSRB // NEURAL SIGN RECOGNITION",
            style="MatrixHeader.TLabel",
            padding=(10, 8),
        ).pack(fill="x")
        self.rain = tk.Canvas(
            root, height=82, bg="#010402", highlightthickness=1,
            highlightbackground="#063718",
        )
        self.rain.pack(fill="x", padx=8)
        self.rain_rng = random.Random(SEED)
        self.rain_drops = []
        self.rain.bind("<Configure>", self._reset_rain)
        self._animate_rain()
        self.status = tk.StringVar(value="Sagatavo logu...")
        ttk.Label(
            root, textvariable=self.status, style="Matrix.TLabel", padding=8,
        ).pack(fill="x")
        self.progress = ttk.Progressbar(
            root, style="Matrix.Horizontal.TProgressbar", maximum=100,
        )
        self.progress.pack(fill="x", padx=10, pady=(0, 5))

        self.figure = plt.figure(figsize=(10, 8))
        self.figure.patch.set_facecolor("#020704")
        grid = self.figure.add_gridspec(4, 3, height_ratios=(1.1, 1, 1, 1))
        self.loss_axis = self.figure.add_subplot(grid[0, :])
        self.image_axes = [
            self.figure.add_subplot(grid[row, column])
            for row in range(1, 4)
            for column in range(3)
        ]
        self.figure.tight_layout(pad=2)
        self.canvas = FigureCanvasTkAgg(self.figure, master=root)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        root.after(100, self.start)

    def _reset_rain(self, _=None) -> None:
        width = max(self.rain.winfo_width(), 2)
        count = max(12, width // 24)
        self.rain_drops = [
            {
                "x": int(8 + index * (width - 16) / count),
                "y": self.rain_rng.randint(-500, 0),
                "speed": self.rain_rng.randint(2, 7),
                "length": self.rain_rng.randint(5, 13),
            }
            for index in range(count)
        ]

    def _animate_rain(self) -> None:
        try:
            if not self.rain.winfo_exists():
                return
        except tk.TclError:
            return
        if not self.rain_drops:
            self._reset_rain()
        self.rain.delete("all")
        height = max(self.rain.winfo_height(), 1)
        glyphs = "01010101<>[]{}"
        shades = ("#06451f", "#087b32", "#0cac49", "#39ff14")
        for drop in self.rain_drops:
            for trail in range(drop["length"]):
                y = drop["y"] - trail * 13
                if 0 <= y <= height:
                    color = shades[min(3, trail // 3)]
                    self.rain.create_text(
                        drop["x"], y,
                        text=self.rain_rng.choice(glyphs),
                        fill=color,
                        font=("Consolas", 10, "bold"),
                    )
            drop["y"] += drop["speed"]
            if drop["y"] - drop["length"] * 13 > height:
                drop["y"] = self.rain_rng.randint(-300, -20)
                drop["speed"] = self.rain_rng.randint(2, 7)
                drop["length"] = self.rain_rng.randint(5, 13)
        self.root.after(70, self._animate_rain)

    def start(self) -> None:
        try:
            set_seed(SEED)
            device = get_device()
            train_all, _ = get_gtsrb_data()
            sample = train_all.iloc[::8].reset_index(drop=True)
            train_df, val_df = split_train_val(sample, seed=SEED)
            self.status.set(
                f"Ātrais paraugs: {len(train_df)} treniņa, "
                f"{len(val_df)} validācijas attēli | {device}"
            )
            self.root.update_idletasks()

            x_train = load_images(train_df, roi=True, cache_name="live_train")
            x_val = load_images(val_df, roi=True, cache_name="live_val")
            data = {
                "x_train": x_train,
                "y_train": train_df["ClassId"].to_numpy(dtype=np.int64),
                "x_val": x_val,
                "y_val": val_df["ClassId"].to_numpy(dtype=np.int64),
                "mean": (stats := channel_stats(x_train))[0],
                "std": stats[1],
            }
            self.preview_indices = np.linspace(
                0, len(x_val) - 1, min(9, len(x_val)), dtype=int,
            )
            config = {
                "depth": 3,
                "roi": True,
                "batch_norm": True,
                "dropout": 0.3,
                "augment": True,
                "batch_size": 64,
            }

            def batch_update(epoch: int, step: int, steps: int, loss: float) -> None:
                self.progress["value"] = 100 * step / steps
                self.status.set(
                    f"Epohā {epoch}/{LIVE_EPOCHS} — solis {step}/{steps}, loss {loss:.3f}"
                )
                if step == 1 or step % 5 == 0:
                    self.root.update()

            def epoch_update(record: dict, model) -> None:
                self.draw_epoch(record, model, data, device)

            _, history = train_model(
                config, data, LIVE_EPOCHS, device,
                on_epoch=epoch_update,
                on_batch=batch_update,
            )
            if not history:
                raise RuntimeError("Treniņš netika pabeigts.")
            self.status.set(
                f"Paraugs pabeigts: {len(history)} epoha(s). "
                "Precizitāte attēlota tikai validācijas kopai."
            )
        except Exception as error:
            self.status.set(f"Kļūda: {error}")
            messagebox.showerror("Neizdevās palaist demonstrāciju", str(error))

    def draw_epoch(self, record: dict, model, data: dict, device) -> None:
        self.loss_axis.clear()
        self.loss_axis.set_facecolor("#030a05")
        epochs = [item["epoch"] for item in self.history] if hasattr(self, "history") else []
        epochs.append(record["epoch"])
        train_loss = [item["train_loss"] for item in self.history] if hasattr(self, "history") else []
        train_loss.append(record["train_loss"])
        val_loss = [item["val_loss"] for item in self.history] if hasattr(self, "history") else []
        val_loss.append(record["val_loss"])
        val_acc = [item["val_acc"] for item in self.history] if hasattr(self, "history") else []
        val_acc.append(record["val_acc"])
        self.history = [
            {
                "epoch": epoch,
                "train_loss": train_loss[index],
                "val_loss": val_loss[index],
                "val_acc": val_acc[index],
            }
            for index, epoch in enumerate(epochs)
        ]
        self.loss_axis.plot(
            epochs, train_loss, "o-", color="#00ff66", label="loss — treniņš",
        )
        self.loss_axis.plot(
            epochs, val_loss, "o-", color="#a6ff00", label="loss — validācija",
        )
        self.loss_axis.plot(
            epochs, val_acc, "s-", color="#00d9ff", label="accuracy — validācija",
        )
        self.loss_axis.set(
            title=f"Epoha {record['epoch']} — validācijas accuracy {record['val_acc']:.1%}",
            xlabel="Epoha",
        )
        self.loss_axis.tick_params(colors="#78c98e")
        self.loss_axis.xaxis.label.set_color("#78c98e")
        self.loss_axis.title.set_color("#39ff14")
        for spine in self.loss_axis.spines.values():
            spine.set_color("#155d2e")
        self.loss_axis.grid(alpha=0.25, color="#125329")
        self.loss_axis.legend(
            ncol=3, fontsize=8, facecolor="#07140b", edgecolor="#155d2e",
            labelcolor="#b8ffc8",
        )

        probabilities = predict(
            model, data["x_val"][self.preview_indices], device,
        )
        for axis in self.image_axes:
            axis.clear()
            axis.set_facecolor("#030a05")
        labels = data["y_val"][self.preview_indices]
        for position, (image_index, probs, true_label) in enumerate(
            zip(self.preview_indices, probabilities, labels)
        ):
            axis = self.image_axes[position]
            predicted = int(probs.argmax())
            correct = predicted == int(true_label)
            axis.imshow(data["x_val"][image_index])
            axis.add_patch(
                Rectangle(
                    (0, 0), IMAGE_SIZE - 1, IMAGE_SIZE - 1,
                    fill=False, linewidth=3,
                    edgecolor="#16833b" if correct else "#c62828",
                )
            )
            axis.set_title(
                f"Īstais: {CLASS_NAMES[int(true_label)]}\n"
                f"Minējums: {CLASS_NAMES[predicted]} ({probs[predicted]:.0%})",
                fontsize=8,
                color="#b8ffc8",
            )
            axis.set_axis_off()
        self.figure.tight_layout(pad=1.5)
        self.canvas.draw_idle()
        self.root.update_idletasks()


def main() -> None:
    root = tk.Tk()
    LiveDemo(root)
    root.mainloop()


if __name__ == "__main__":
    main()
