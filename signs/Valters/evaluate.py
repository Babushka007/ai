"""Evaluate the saved model once on the held-out test set and build the report."""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image, ImageFilter
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from load_data import CLASS_NAMES, DATA_DIR, NUM_CLASSES, get_gtsrb_data  # noqa: E402
from train import (  # noqa: E402
    ARTIFACT_DIR,
    HISTORY_PATH,
    REPORT_DIR,
    WEIGHTS_PATH,
    build_model,
    get_device,
    load_images,
    predict,
    set_seed,
    to_tensor,
)

README_PATH = HERE / "README.md"
FIGURES = (
    ("class_examples.png", "Datu piemēri no katras klases"),
    ("class_distribution.png", "Treniņa klašu sadalījums"),
    ("training_curves.png", "Treniņa un validācijas līknes"),
    ("prediction_grid.png", "Modeļa minējumi testa attēliem"),
    ("confusion_matrix.png", "Testa kopas kļūdu matrica"),
    ("feature_maps.png", "Pirmā konvolūcijas slāņa filtri"),
)


def _figure_examples(train_df) -> None:
    fig, axes = plt.subplots(5, 9, figsize=(13, 8))
    for class_id, axis in enumerate(axes.flat):
        if class_id >= NUM_CLASSES:
            axis.set_axis_off()
            continue
        row = train_df[train_df["ClassId"] == class_id].iloc[0]
        with Image.open(DATA_DIR / row["Path"]) as image:
            axis.imshow(image.convert("RGB"))
        axis.set_title(f"{class_id}: {CLASS_NAMES[class_id]}", fontsize=6)
        axis.set_axis_off()
    fig.suptitle("Viens treniņa attēls no katras GTSRB klases")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "class_examples.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def _figure_distribution(train_df) -> None:
    counts = train_df["ClassId"].value_counts().reindex(
        range(NUM_CLASSES), fill_value=0,
    )
    fig, axis = plt.subplots(figsize=(13, 4))
    axis.bar(range(NUM_CLASSES), counts.to_numpy(), color="#2a7895")
    axis.set(
        title="Attēlu skaits katrā treniņa klasē",
        xlabel="Klases ID",
        ylabel="Attēlu skaits",
        xticks=range(NUM_CLASSES),
    )
    axis.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "class_distribution.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def _overfit_epoch(history: list[dict]) -> int | None:
    for index in range(2, len(history)):
        earlier, previous, current = history[index - 2:index + 1]
        loss_rising = current["val_loss"] > previous["val_loss"] > earlier["val_loss"]
        train_improving = current["train_loss"] < previous["train_loss"] < earlier["train_loss"]
        if loss_rising and train_improving:
            return int(current["epoch"])
    return None


def _figure_curves(history: list[dict]) -> int | None:
    epochs = [item["epoch"] for item in history]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(epochs, [item["train_loss"] for item in history], "o-", label="treniņš")
    axes[0].plot(epochs, [item["val_loss"] for item in history], "o-", label="validācija")
    axes[0].set(title="Loss", xlabel="Epoha")
    axes[0].legend()
    axes[1].plot(epochs, [item["train_acc"] for item in history], "o-", label="treniņš")
    axes[1].plot(epochs, [item["val_acc"] for item in history], "o-", label="validācija")
    axes[1].set(title="Accuracy", xlabel="Epoha", ylim=(0, 1))
    axes[1].legend()
    for axis in axes:
        axis.grid(alpha=0.25)

    overfit = _overfit_epoch(history)
    if overfit is not None:
        for axis in axes:
            axis.axvline(overfit, color="#b44343", linestyle="--")
        axes[0].annotate(
            f"iespējamā pārmācīšanās, {overfit}. epoha",
            xy=(overfit, history[overfit - 1]["val_loss"]),
            xytext=(8, 12), textcoords="offset points", fontsize=8,
        )
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "training_curves.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return overfit


def _image_quality(path: Path) -> tuple[float, float, float, float]:
    with Image.open(path) as source:
        image = source.convert("RGB")
        gray = image.convert("L")
        brightness = float(np.asarray(gray, dtype=np.float32).mean())
        contrast = float(np.asarray(gray, dtype=np.float32).std())
        sharpness = float(
            np.asarray(gray.filter(ImageFilter.FIND_EDGES), dtype=np.float32).var()
        )
        edges = np.asarray(gray.filter(ImageFilter.FIND_EDGES), dtype=np.float32)
        edge_y, edge_x = np.nonzero(edges > max(45, float(edges.mean())))
        tilt = 0.0
        if len(edge_x) >= 20:
            coordinates = np.column_stack((edge_x, edge_y)).astype(np.float32)
            covariance = np.cov(coordinates, rowvar=False)
            eigenvalues, eigenvectors = np.linalg.eigh(covariance)
            anisotropy = float(
                (eigenvalues[-1] - eigenvalues[0]) / max(eigenvalues[-1], 1)
            )
            if anisotropy > 0.15:
                vector = eigenvectors[:, -1]
                angle = abs(float(np.degrees(np.arctan2(vector[1], vector[0]))))
                tilt = abs((angle + 45) % 90 - 45) * anisotropy
        return brightness, contrast, sharpness, tilt


def _choose_grid_indices(images: np.ndarray, paths: list[Path], probs: np.ndarray) -> list[int]:
    qualities = [_image_quality(path) for path in paths]
    criteria = [
        sorted(range(len(images)), key=lambda i: qualities[i][0])[:5],
        sorted(range(len(images)), key=lambda i: qualities[i][1])[:5],
        sorted(range(len(images)), key=lambda i: qualities[i][2])[:5],
        sorted(range(len(images)), key=lambda i: -qualities[i][3])[:5],
        sorted(range(len(images)), key=lambda i: -float(probs[i].max()))[:5],
    ]
    selected = []
    for group in criteria:
        for index in group:
            if index not in selected:
                selected.append(index)
            if len(selected) == 16:
                return selected
    return selected


def _figure_predictions(images, y_true, probabilities, paths) -> list[int]:
    indices = _choose_grid_indices(images, paths, probabilities)
    fig, axes = plt.subplots(4, 4, figsize=(12, 12))
    for index, axis in zip(indices, axes.flat):
        predicted = int(probabilities[index].argmax())
        confidence = float(probabilities[index, predicted])
        correct = predicted == int(y_true[index])
        axis.imshow(images[index])
        color = "#188038" if correct else "#c62828"
        for spine in axis.spines.values():
            spine.set_edgecolor(color)
            spine.set_linewidth(3)
        axis.set_title(
            f"Īstais: {CLASS_NAMES[int(y_true[index])]}\n"
            f"Minējums: {CLASS_NAMES[predicted]} ({confidence:.0%})",
            fontsize=8,
            color=color,
        )
        axis.set_xticks([])
        axis.set_yticks([])
    fig.suptitle("Testa piemēri: tumši, zema kontrasta, izplūduši, slīpi un pārliecināti")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "prediction_grid.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return indices


def _figure_confusion(matrix: np.ndarray, common_pairs: list[tuple[int, int, int]]) -> None:
    fig, axis = plt.subplots(figsize=(12, 10))
    image = axis.imshow(matrix, interpolation="nearest", cmap="Blues")
    fig.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    ticks = np.arange(NUM_CLASSES)
    axis.set(
        title="43 × 43 testa kopas kļūdu matrica",
        xlabel="Modeļa prognozētā klase",
        ylabel="Patiesā klase",
        xticks=ticks,
        yticks=ticks,
    )
    axis.tick_params(axis="x", labelsize=7)
    axis.tick_params(axis="y", labelsize=7)
    for true_id, predicted_id, count in common_pairs[:3]:
        axis.add_patch(
            plt.Rectangle(
                (predicted_id - 0.5, true_id - 0.5), 1, 1,
                fill=False, edgecolor="#e53935", linewidth=1.5,
            )
        )
        axis.annotate(str(count), (predicted_id, true_id), color="#b71c1c",
                      ha="center", va="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "confusion_matrix.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


@torch.no_grad()
def _figure_feature_maps(model, image: np.ndarray, device) -> None:
    tensor = to_tensor(image[None, ...], device)
    maps = model.first_layer_maps(tensor)[0].cpu().numpy()
    fig, axes = plt.subplots(3, 3, figsize=(10, 7))
    axes[0, 0].imshow(image)
    axes[0, 0].set_title("Ievades zīme")
    axes[0, 0].set_axis_off()
    for index, axis in enumerate(axes.flat[1:9]):
        axis.imshow(maps[index], cmap="gray")
        axis.set_title(f"Filtrs {index + 1}")
        axis.set_axis_off()
    fig.suptitle("Pirmā Conv2D slāņa aktivācijas vienai testa zīmei")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "feature_maps.png", dpi=140, bbox_inches="tight")
    plt.close(fig)


def _likely_reason(true_id: int, predicted_id: int, quality: tuple[float, float, float]) -> str:
    true_name, predicted_name = CLASS_NAMES[true_id], CLASS_NAMES[predicted_id]
    brightness, contrast, sharpness, tilt = quality
    if "km/h" in true_name and "km/h" in predicted_name:
        reason = "Abas ir apaļas ātruma ierobežojuma zīmes; mazais cipars ir izšķirošā pazīme."
    elif tilt >= 12:
        reason = (
            f"Malu virzienu novērtējums rāda ap {tilt:.0f}° slīpumu, "
            "kas var apgrūtināt zīmes simbola nolasīšanu."
        )
    elif brightness < 65:
        reason = "Attēls ir tumšs, tāpēc zīmes krāsa un detaļas var būt grūtāk atšķiramas."
    elif contrast < 35:
        reason = "Zemais kontrasts var sapludināt zīmes simbolu ar fonu."
    elif sharpness < 80:
        reason = "Zemā malu asuma pazīme liecina par izplūdumu, kas paslēpj sīkas detaļas."
    else:
        reason = "Redzamās formas un krāsas, visticamāk, līdzinās prognozētās klases pazīmēm."
    return (
        f"Patiesā klase ir “{true_name}”, bet modelis ar {quality[0]:.0f}/255 "
        f"spilgtumu un {quality[1]:.0f}/255 kontrastu izvēlējās “{predicted_name}”. "
        f"{reason}"
    )


def _report_html(
    accuracy: float,
    macro_f1: float,
    overfit_epoch: int | None,
    common_pairs: list[tuple[int, int, int]],
    errors: list[dict],
) -> str:
    conclusions = [
        "Attēli no visām 43 klasēm parāda vizuāli atšķirīgus, bet reizēm līdzīgus ceļa zīmju paraugus.",
        "Klašu biežumi ir nevienādi, tāpēc accuracy papildina macro F1.",
        (
            f"Validācijas loss un accuracy parāda mācīšanās gaitu; pārmācīšanās pazīme "
            f"novērota no {overfit_epoch}. epohas."
            if overfit_epoch is not None
            else "Līknēs nav skaidras divu secīgu epohu pārmācīšanās pazīmes."
        ),
        "Režģī zaļais rāmis nozīmē pareizu minējumu, sarkanais — kļūdu.",
        "Diagonāle ir pareizie minējumi; sarkanās šūnas atzīmē biežākās klašu sajaukšanas.",
        "Pirmā konvolūcija reaģē uz lokālām malām, krāsu pārejām un vienkāršām formām.",
    ]
    figure_blocks = []
    for index, ((filename, title), conclusion) in enumerate(zip(FIGURES, conclusions), 1):
        figure_blocks.append(
            f'<section id="fig-{index}"><h2>{index}. att. {html.escape(title)}</h2>'
            f'<p>{html.escape(conclusion)}</p>'
            f'<img src="{html.escape(filename)}" alt="{html.escape(title)}">'
            f'<p class="caption">{index}. attēls — {html.escape(title)}.</p></section>'
        )
    toc = "\n".join(
        f'<li><a href="#fig-{index}">{index}. att. {html.escape(title)}</a></li>'
        for index, (_, title) in enumerate(FIGURES, 1)
    )
    confusion_text = "; ".join(
        f"{CLASS_NAMES[truth]} → {CLASS_NAMES[predicted]} ({count})"
        for truth, predicted, count in common_pairs[:5]
    ) or "Nepareizu klašu pāru nav."
    error_rows = "".join(
        "<tr>"
        f"<td>{item['rank']}</td><td>{html.escape(item['path'])}</td>"
        f"<td>{html.escape(CLASS_NAMES[item['truth']])}</td>"
        f"<td>{html.escape(CLASS_NAMES[item['predicted']])}</td>"
        f"<td>{item['confidence']:.1%}</td>"
        f"<td>{html.escape(item['reason'])}</td></tr>"
        for item in errors
    )
    return f"""<!doctype html>
<html lang="lv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>GTSRB — Valters</title>
<style>
body{{font:16px/1.6 system-ui,sans-serif;max-width:1050px;margin:2rem auto;padding:0 1rem;color:#222}}
img{{display:block;max-width:100%;height:auto;margin:1rem auto}}section{{border-top:1px solid #ddd;padding:1rem 0}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{border:1px solid #ccc;padding:.45rem;text-align:left}}
.caption{{text-align:center;color:#555;font-size:.9rem}}code{{background:#eee;padding:.15rem .3rem}}
</style></head><body>
<h1>Ceļa zīmju atpazīšana — GTSRB</h1>
<p>Paša veidots CNN, kas apmācīts no nulles. Treniņa/validācijas dalījums veikts pa sērijām;
testa kopa izmantota tikai vienreizējam gala novērtējumam.</p>
<h2>Rezultāts</h2><p>Testa accuracy: <strong>{accuracy:.2%}</strong>;
macro F1: <strong>{macro_f1:.4f}</strong>. Testa piemēros biežāk sajauktie pāri:
{html.escape(confusion_text)}.</p>
<h2>Satura rādītājs</h2><ol>{toc}</ol>
<p>Klases un datu nelīdzsvarotība redzama 1.–2. att.; mācīšanās gaita — 3. att.;
testa piemēri un kļūdas — 4.–5. att.; filtrus var apskatīt 6. att.</p>
{''.join(figure_blocks)}
<h2>Trīs pārliecinātākās kļūdas</h2>
<p>Atlasītas kļūdaini klasificētās testa zīmes ar lielāko prognozētās klases varbūtību.
Paskaidrojumi izmanto attēla spilgtuma, kontrasta/asuma rādītājus un zīmju kategorijas.</p>
<table><thead><tr><th>#</th><th>Fails</th><th>Patiesā klase</th><th>Prognoze</th>
<th>Pārliecība</th><th>Iespējamais iemesls</th></tr></thead><tbody>{error_rows}</tbody></table>
</body></html>"""


def _write_readme(
    history: dict,
    accuracy: float,
    macro_f1: float,
    errors: list[dict],
    overfit_epoch: int | None,
) -> None:
    experiment_rows = "\n".join(
        f"| {item['id']} | {item['title']} — {item['change']} | "
        f"{item['val_acc']:.2%} |"
        for item in history["experiments"]
    )
    error_lines = "\n".join(
        f"{item['rank']}. `{item['path']}`: "
        f"{CLASS_NAMES[item['truth']]} → {CLASS_NAMES[item['predicted']]}, "
        f"pārliecība {item['confidence']:.1%}. {item['reason']}"
        for item in errors
    )
    overfit_text = (
        f"treniņa loss turpināja krist, bet validācijas loss pieauga no "
        f"{overfit_epoch}. epohas."
        if overfit_epoch is not None
        else "šajā treniņā nav skaidras divu secīgu epohu pārmācīšanās pazīmes."
    )
    README_PATH.write_text(
        f"""# Valters — GTSRB ceļa zīmju atpazīšana

Paša veidots CNN no nulles, 43 klases. Dati tiek dalīti pa zīmju sērijām
(`seed=42`); testa kopa izmantota tikai gala vērtējumam. Attēli pārveidoti uz
32×32 pikseļiem, izgriežot ROI un normalizējot pēc treniņa kopas RGB statistikas.

## Validācijas eksperimenti

| Eksperiments | Izmaiņa | Labākā validācijas accuracy |
|---|---|---:|
{experiment_rows}

Izvēlēts eksperiments **{history['final']['config']}**; labākā validācijas
accuracy {history['final']['val_acc']:.2%} ({history['final']['best_epoch']}. epoha).
Testa rezultāti netika izmantoti modeļa vai parametru izvēlei.

## Gala testa rezultāts

- **Accuracy:** {accuracy:.2%}
- **Macro F1:** {macro_f1:.4f}
- **Pārmācīšanās:** {overfit_text}

## Trīs pārliecinātākās kļūdas

{error_lines}

## Vizuālā atskaite

[Atvērt pilno HTML atskaiti](report/report.html).

## Palaišana

Ja vajadzīgās bibliotēkas vēl nav instalētas:

```powershell
python -m pip install pandas pillow matplotlib scikit-learn torch
```

No repozitorija saknes palaid:

```powershell
python signs/Valters/live.py
python signs/Valters/train.py
python signs/Valters/evaluate.py
```

`live.py` atver melni zaļu Matrix stila GUI ar animētu digitālo lietu.

Lejupielādētie dati, kešatmiņa un svari atrodas ignorētajā `signs/data/` vai
`signs/Valters/data/` mapē; tos repozitorijā nepievieno.
""",
        encoding="utf-8",
    )


def main() -> None:
    set_seed()
    if not WEIGHTS_PATH.exists():
        raise FileNotFoundError(
            f"Nav {WEIGHTS_PATH}; vispirms palaid train.py, lai apmācītu modeli."
        )
    if not HISTORY_PATH.exists():
        raise FileNotFoundError(
            f"Nav {HISTORY_PATH}; vispirms palaid train.py, lai iegūtu eksperimentu datus."
        )
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    device = get_device()
    checkpoint = torch.load(WEIGHTS_PATH, map_location=device, weights_only=True)
    model = build_model(
        checkpoint["config"], checkpoint["mean"], checkpoint["std"],
    ).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()

    train_df, test_df = get_gtsrb_data()
    test_images = load_images(test_df, roi=checkpoint["config"].get("roi", True),
                              cache_name="test")
    y_true = test_df["ClassId"].to_numpy(dtype=np.int64)
    probabilities = predict(model, test_images, device)
    y_pred = probabilities.argmax(axis=1)
    confidence = probabilities.max(axis=1)
    accuracy = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    matrix = confusion_matrix(y_true, y_pred, labels=range(NUM_CLASSES))
    common_pairs = [
        (truth, predicted, int(matrix[truth, predicted]))
        for truth in range(NUM_CLASSES)
        for predicted in range(NUM_CLASSES)
        if truth != predicted and matrix[truth, predicted]
    ]
    common_pairs.sort(key=lambda pair: pair[2], reverse=True)

    image_paths = [DATA_DIR / path for path in test_df["Path"].tolist()]
    _figure_examples(train_df)
    _figure_distribution(train_df)
    with HISTORY_PATH.open(encoding="utf-8") as file:
        history = json.load(file)
    final_history = history["final"]["history"]
    overfit_epoch = _figure_curves(final_history)
    _figure_predictions(test_images, y_true, probabilities, image_paths)
    _figure_confusion(matrix, common_pairs)
    _figure_feature_maps(model, test_images[0], device)

    errors = []
    for index in np.flatnonzero(y_true != y_pred):
        errors.append({
            "index": int(index),
            "confidence": float(confidence[index]),
        })
    errors.sort(key=lambda item: item["confidence"], reverse=True)
    error_details = []
    for rank, error in enumerate(errors[:3], start=1):
        index = error["index"]
        quality = _image_quality(image_paths[index])
        error_details.append({
            "rank": rank,
            "path": str(test_df.iloc[index]["Path"]),
            "truth": int(y_true[index]),
            "predicted": int(y_pred[index]),
            "confidence": error["confidence"],
            "reason": _likely_reason(int(y_true[index]), int(y_pred[index]), quality),
        })
    (REPORT_DIR / "report.html").write_text(
        _report_html(
            accuracy, macro_f1, overfit_epoch, common_pairs, error_details,
        ),
        encoding="utf-8",
    )
    _write_readme(history, accuracy, macro_f1, error_details, overfit_epoch)
    print(f"Testa accuracy: {accuracy:.2%}; macro F1: {macro_f1:.4f}")
    print(f"Atskaite: {REPORT_DIR / 'report.html'}")
    if accuracy < 0.95:
        print("Brīdinājums: testa accuracy nesasniedz prasīto 95% mērķi.")


if __name__ == "__main__":
    main()
