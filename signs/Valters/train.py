"""Train a validation-selected CNN for the 43 GTSRB traffic-sign classes."""

from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Callable

import numpy as np
import torch
from PIL import Image
from torch import Tensor, nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from load_data import (  # noqa: E402
    DATA_DIR as GTSRB_DIR,
    NUM_CLASSES,
    SEED,
    get_gtsrb_data,
    split_train_val,
)

ARTIFACT_DIR = HERE / "data"
REPORT_DIR = HERE / "report"
WEIGHTS_PATH = ARTIFACT_DIR / "best_model.pt"
HISTORY_PATH = ARTIFACT_DIR / "history.json"
IMAGE_SIZE = 32
BATCH_SIZE = 128
EXPERIMENT_EPOCHS = 4
FINAL_EPOCHS = 22

EXPERIMENTS = (
    {
        "id": "E1",
        "title": "Bāzes CNN",
        "change": "2 konvolūciju bloki, pilns attēls",
        "config": {"depth": 2, "roi": False},
    },
    {
        "id": "E2",
        "title": "+ BatchNorm",
        "change": "normalizācija pēc konvolūcijām",
        "config": {"depth": 2, "roi": False, "batch_norm": True},
    },
    {
        "id": "E3",
        "title": "+ dziļāks CNN",
        "change": "3 bloki, 3 konvolūciju slāņi",
        "config": {"depth": 3, "roi": False, "batch_norm": True},
    },
    {
        "id": "E4",
        "title": "+ ROI izgriešana",
        "change": "izmanto anotēto zīmes apgabalu",
        "config": {"depth": 3, "roi": True, "batch_norm": True},
    },
    {
        "id": "E5",
        "title": "+ Dropout",
        "change": "Dropout mazina pārmācīšanos",
        "config": {
            "depth": 3, "roi": True, "batch_norm": True, "dropout": 0.3,
        },
    },
    {
        "id": "E6",
        "title": "+ augmentācija",
        "change": "neliels pagrieziens, mērogs un gaišums; bez spoguļošanas",
        "config": {
            "depth": 3, "roi": True, "batch_norm": True, "dropout": 0.3,
            "augment": True,
        },
    },
    {
        "id": "E7",
        "title": "+ klašu svari",
        "change": "retāko klašu kļūdām lielāks svars",
        "config": {
            "depth": 3, "roi": True, "batch_norm": True, "dropout": 0.3,
            "augment": True, "class_weights": True,
        },
    },
)


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def get_device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    torch.set_num_threads(min(8, torch.get_num_threads()))
    return torch.device("cpu")


def load_image(row, size: int = IMAGE_SIZE, roi: bool = True) -> np.ndarray:
    """Read an RGB sign image and optionally crop its annotated region."""
    with Image.open(GTSRB_DIR / row["Path"]) as source:
        image = source.convert("RGB")
        if roi:
            left = max(0, int(row["Roi.X1"]))
            top = max(0, int(row["Roi.Y1"]))
            right = min(image.width, int(row["Roi.X2"]) + 1)
            bottom = min(image.height, int(row["Roi.Y2"]) + 1)
            if right > left and bottom > top:
                image = image.crop((left, top, right, bottom))
        return np.asarray(
            image.resize((size, size), Image.Resampling.BILINEAR),
            dtype=np.uint8,
        )


def load_images(
    frame,
    size: int = IMAGE_SIZE,
    roi: bool = True,
    cache_name: str | None = None,
) -> np.ndarray:
    """Load uint8 NHWC images; cache prepared arrays in the ignored data folder."""
    cache_path = None
    if cache_name:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        cache_path = ARTIFACT_DIR / f"{cache_name}_{size}_{'roi' if roi else 'full'}.npy"
        if cache_path.exists():
            return np.load(cache_path, mmap_mode="r")

    rows = frame.to_dict("records")
    images = np.empty((len(rows), size, size, 3), dtype=np.uint8)
    for index, row in enumerate(rows):
        images[index] = load_image(row, size, roi)
        if index and index % 5000 == 0:
            print(f"  Ielādēti {index}/{len(rows)} attēli", flush=True)
    if cache_path is not None:
        np.save(cache_path, images)
        return np.load(cache_path, mmap_mode="r")
    return images


def channel_stats(images: np.ndarray) -> tuple[list[float], list[float]]:
    """Calculate RGB mean/std in small chunks to avoid a large float copy."""
    total = np.zeros(3, dtype=np.float64)
    squared_total = np.zeros(3, dtype=np.float64)
    pixel_count = 0
    for start in range(0, len(images), 256):
        values = images[start:start + 256].astype(np.float32) / 255.0
        total += values.sum(axis=(0, 1, 2), dtype=np.float64)
        squared_total += np.square(values).sum(axis=(0, 1, 2), dtype=np.float64)
        pixel_count += values.shape[0] * values.shape[1] * values.shape[2]
    mean = total / pixel_count
    std = np.sqrt(np.maximum(squared_total / pixel_count - mean ** 2, 1e-8))
    return mean.tolist(), std.tolist()


def to_tensor(images: np.ndarray, device: torch.device) -> Tensor:
    values = np.array(images, dtype=np.uint8, copy=True, order="C")
    return (
        torch.from_numpy(values)
        .to(device=device, dtype=torch.float32)
        .permute(0, 3, 1, 2)
        .div_(255.0)
    )


class SignCNN(nn.Module):
    """CNN built from scratch; the experiment config selects depth and regularization."""

    def __init__(
        self,
        config: dict,
        mean: list[float] | tuple[float, ...],
        std: list[float] | tuple[float, ...],
    ) -> None:
        super().__init__()
        self.register_buffer("mean", torch.tensor(mean).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(std).clamp_min(1e-6).view(1, 3, 1, 1))
        widths = (32, 64, 128)[:int(config.get("depth", 3))]
        batch_norm = bool(config.get("batch_norm", False))
        dropout = float(config.get("dropout", 0.0))
        blocks: list[nn.Module] = []
        input_channels = 3

        for width in widths:
            layers: list[nn.Module] = [
                nn.Conv2d(input_channels, width, kernel_size=3, padding=1,
                          bias=not batch_norm),
                nn.BatchNorm2d(width) if batch_norm else nn.Identity(),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(2),
            ]
            if dropout:
                layers.append(nn.Dropout2d(min(dropout / 2, 0.2)))
            blocks.append(nn.Sequential(*layers))
            input_channels = width

        self.features = nn.Sequential(*blocks)
        self.pool = nn.AdaptiveAvgPool2d((4, 4))
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(input_channels * 4 * 4, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout) if dropout else nn.Identity(),
            nn.Linear(256, NUM_CLASSES),
        )

    def first_layer_maps(self, images: Tensor) -> Tensor:
        """Return first-convolution activations for the feature-map figure."""
        first_block = self.features[0]
        values = (images - self.mean) / self.std
        return first_block[2](first_block[1](first_block[0](values)))

    def forward(self, images: Tensor) -> Tensor:
        values = (images - self.mean) / self.std
        return self.classifier(self.pool(self.features(values)))


def build_model(config: dict, mean: list[float], std: list[float]) -> SignCNN:
    return SignCNN(config, mean, std)


def _augment(images: Tensor, generator: torch.Generator) -> Tensor:
    """Use mild affine/lighting changes; never flip directional signs."""
    count = images.shape[0]
    device = images.device

    def uniform(low: float, high: float) -> Tensor:
        return torch.rand(count, device=device, generator=generator) * (high - low) + low

    angle = uniform(-math.radians(10), math.radians(10))
    scale = uniform(0.9, 1.1)
    cosine, sine = torch.cos(angle) / scale, torch.sin(angle) / scale
    theta = torch.stack(
        (
            torch.stack((cosine, -sine, uniform(-0.08, 0.08)), dim=1),
            torch.stack((sine, cosine, uniform(-0.08, 0.08)), dim=1),
        ),
        dim=1,
    )
    grid = F.affine_grid(theta, images.shape, align_corners=False)
    transformed = F.grid_sample(
        images, grid, padding_mode="border", align_corners=False,
    )
    contrast = uniform(0.8, 1.2).view(count, 1, 1, 1)
    brightness = uniform(-0.12, 0.12).view(count, 1, 1, 1)
    average = transformed.mean(dim=(2, 3), keepdim=True)
    return ((transformed - average) * contrast + average + brightness).clamp_(0, 1)


def _evaluate_loss_accuracy(
    model: SignCNN,
    images: np.ndarray,
    labels: Tensor,
    device: torch.device,
    batch_size: int,
) -> tuple[float, float]:
    model.eval()
    loss_sum = 0.0
    correct = 0
    with torch.no_grad():
        for start in range(0, len(images), batch_size):
            batch = to_tensor(images[start:start + batch_size], device)
            targets = labels[start:start + batch_size]
            logits = model(batch)
            loss_sum += F.cross_entropy(logits, targets, reduction="sum").item()
            correct += int((logits.argmax(dim=1) == targets).sum().item())
    return loss_sum / len(images), correct / len(images)


def train_model(
    config: dict,
    data: dict,
    epochs: int,
    device: torch.device,
    on_epoch: Callable[[dict, SignCNN], None] | None = None,
    on_batch: Callable[[int, int, int, float], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
    patience: int | None = None,
) -> tuple[SignCNN, list[dict]]:
    """Train from scratch and restore the epoch with the best validation accuracy."""
    set_seed(SEED)
    images = data["x_train"]
    train_targets = torch.as_tensor(
        np.array(data["y_train"], dtype=np.int64, copy=True),
        dtype=torch.long,
        device=device,
    )
    val_targets = torch.as_tensor(
        np.array(data["y_val"], dtype=np.int64, copy=True),
        dtype=torch.long,
        device=device,
    )
    model = build_model(config, data["mean"], data["std"]).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=1e-3, weight_decay=1e-4,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    batch_size = int(config.get("batch_size", BATCH_SIZE))
    shuffle_rng = torch.Generator().manual_seed(SEED)
    augment_rng = torch.Generator(device=device).manual_seed(SEED)

    weights = None
    if config.get("class_weights"):
        counts = np.bincount(data["y_train"], minlength=NUM_CLASSES)
        values = 1.0 / np.sqrt(np.maximum(counts, 1))
        values /= values.mean()
        weights = torch.tensor(values, dtype=torch.float32, device=device)

    history = []
    best_state = None
    best_accuracy = -1.0
    best_loss = float("inf")
    stale_epochs = 0

    for epoch in range(1, epochs + 1):
        started = time.perf_counter()
        model.train()
        order = torch.randperm(len(images), generator=shuffle_rng).numpy()
        loss_total = 0.0
        correct_total = 0
        steps = math.ceil(len(order) / batch_size)
        stopped = False

        for step, start in enumerate(range(0, len(order), batch_size), start=1):
            if should_stop and should_stop():
                stopped = True
                break
            indices = order[start:start + batch_size]
            batch = to_tensor(images[indices], device)
            targets = train_targets[indices]
            if config.get("augment"):
                batch = _augment(batch, augment_rng)
            logits = model(batch)
            loss = F.cross_entropy(logits, targets, weight=weights)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()

            loss_total += loss.item() * len(indices)
            correct_total += int((logits.argmax(dim=1) == targets).sum().item())
            if on_batch:
                on_batch(epoch, step, steps, float(loss.item()))
        if stopped:
            break

        scheduler.step()
        val_loss, val_accuracy = _evaluate_loss_accuracy(
            model, data["x_val"], val_targets, device, batch_size * 2,
        )
        record = {
            "epoch": epoch,
            "train_loss": loss_total / len(images),
            "train_acc": correct_total / len(images),
            "val_loss": val_loss,
            "val_acc": val_accuracy,
            "seconds": time.perf_counter() - started,
        }
        history.append(record)

        if val_accuracy > best_accuracy:
            best_accuracy = val_accuracy
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }
        if val_loss < best_loss:
            best_loss = val_loss
            stale_epochs = 0
        else:
            stale_epochs += 1
        if on_epoch:
            on_epoch(record, model)
        if patience is not None and stale_epochs >= patience:
            break

    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model, history


@torch.no_grad()
def predict(
    model: SignCNN,
    images: np.ndarray,
    device: torch.device,
    batch_size: int = 512,
) -> np.ndarray:
    model.eval()
    probabilities = []
    for start in range(0, len(images), batch_size):
        batch = to_tensor(images[start:start + batch_size], device)
        probabilities.append(torch.softmax(model(batch), dim=1).cpu().numpy())
    return np.concatenate(probabilities, axis=0)


def _get_data(
    train_df,
    val_df,
    roi: bool,
    cache: dict,
) -> dict:
    key = bool(roi)
    if key not in cache:
        print(f"Ielādē {'ROI' if roi else 'pilna attēla'} variantu ...", flush=True)
        x_train = load_images(train_df, roi=roi, cache_name="train")
        x_val = load_images(val_df, roi=roi, cache_name="validation")
        mean, std = channel_stats(x_train)
        cache[key] = {
            "x_train": x_train,
            "y_train": train_df["ClassId"].to_numpy(dtype=np.int64),
            "x_val": x_val,
            "y_val": val_df["ClassId"].to_numpy(dtype=np.int64),
            "mean": mean,
            "std": std,
        }
    return cache[key]


def _save_curves(history: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    epochs = [item["epoch"] for item in history]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for axis, key, title in (
        (axes[0], "loss", "Loss"),
        (axes[1], "acc", "Accuracy"),
    ):
        axis.plot(epochs, [item[f"train_{key}"] for item in history],
                  marker="o", label="treniņš")
        axis.plot(epochs, [item[f"val_{key}"] for item in history],
                  marker="o", label="validācija")
        axis.set(title=title, xlabel="epoha")
        axis.grid(alpha=0.25)
        axis.legend()
    marker = None
    for index in range(2, len(history)):
        earlier, previous, current = history[index - 2:index + 1]
        if (
            current["val_loss"] > previous["val_loss"] > earlier["val_loss"]
            and current["train_loss"] < previous["train_loss"] < earlier["train_loss"]
        ):
            marker = int(current["epoch"])
            break
    if marker is not None:
        for axis in axes:
            axis.axvline(marker, color="#b44343", linestyle="--")
        axes[0].annotate(
            f"iespējamā pārmācīšanās, {marker}. epoha",
            xy=(marker, history[marker - 1]["val_loss"]),
            xytext=(8, 12), textcoords="offset points", fontsize=8,
        )
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "training_curves.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    set_seed(SEED)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    device = get_device()
    train_all, _ = get_gtsrb_data()
    train_df, val_df = split_train_val(train_all, seed=SEED)
    print(
        f"Ierīce: {device}; treniņam {len(train_df)}, "
        f"validācijai {len(val_df)} attēli."
    )

    cache = {}
    experiments = []
    best_accuracy = -1.0
    best_config = None
    for experiment in EXPERIMENTS:
        config = {**experiment["config"], "batch_size": BATCH_SIZE}
        data = _get_data(train_df, val_df, config.get("roi", False), cache)
        print(
            f"{experiment['id']} {experiment['title']} "
            f"({EXPERIMENT_EPOCHS} epohas)",
            flush=True,
        )
        _, history = train_model(
            config, data, EXPERIMENT_EPOCHS, device, patience=None,
        )
        accuracy = max(item["val_acc"] for item in history)
        experiments.append({
            "id": experiment["id"],
            "title": experiment["title"],
            "change": experiment["change"],
            "config": config,
            "val_acc": accuracy,
            "history": history,
        })
        print(f"  labākā validācijas accuracy: {accuracy:.2%}", flush=True)
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_config = config

    if best_config is None:
        raise RuntimeError("Neviens eksperiments nav devis derīgu modeli.")
    final_data = _get_data(
        train_df, val_df, best_config.get("roi", False), cache,
    )
    final_history = []

    def report_epoch(record: dict, model: SignCNN) -> None:
        final_history.append(record)
        if record["epoch"] == 1:
            parameter_count = sum(parameter.numel() for parameter in model.parameters())
            print(f"Modeļa apmācāmo parametru skaits: {parameter_count:,}")
        print(
            f"Epohā {record['epoch']:02d}/{FINAL_EPOCHS}: "
            f"loss {record['train_loss']:.4f}/{record['val_loss']:.4f}; "
            f"accuracy {record['train_acc']:.2%}/{record['val_acc']:.2%}",
            flush=True,
        )
        _save_curves(final_history)

    model, final_history = train_model(
        best_config,
        final_data,
        FINAL_EPOCHS,
        device,
        on_epoch=report_epoch,
        patience=7,
    )
    best_epoch = max(final_history, key=lambda item: item["val_acc"])
    torch.save(
        {
            "state_dict": model.state_dict(),
            "config": best_config,
            "mean": final_data["mean"],
            "std": final_data["std"],
            "best_epoch": best_epoch["epoch"],
            "val_accuracy": best_epoch["val_acc"],
        },
        WEIGHTS_PATH,
    )
    HISTORY_PATH.write_text(
        json.dumps(
            {
                "seed": SEED,
                "device": str(device),
                "split": {
                    "train": len(train_df),
                    "validation": len(val_df),
                },
                "experiment_epochs": EXPERIMENT_EPOCHS,
                "experiments": experiments,
                "final": {
                    "config": best_config,
                    "epochs": len(final_history),
                    "history": final_history,
                    "best_epoch": best_epoch["epoch"],
                    "val_acc": best_epoch["val_acc"],
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"Saglabāts labākais modelis ({best_epoch['val_acc']:.2%} "
        f"validācijas accuracy, {best_epoch['epoch']}. epoha): {WEIGHTS_PATH}"
    )


if __name__ == "__main__":
    main()
