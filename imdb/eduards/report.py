"""Grafiskā atskaite un kļūdu analīze. Vispirms jāpalaiž experiments.py."""
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")  # saglabā failos, neatverot logu
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay

from baseline import clean_text, get_imdb_data
from experiments import MODEL_PATH, RESULTS_PATH

OUT = Path(__file__).resolve().parent / "report"
GREEN, RED, BLUE = "#0ca30c", "#d03b3b", "#2a78d6"


def tidy(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def word_weights(model):
    """Pazīmes un svari. NB-SVM gadījumā svars = coef * r."""
    weights = model.named_steps["clf"].coef_[0]
    if "nb" in model.named_steps:
        weights = weights * model.named_steps["nb"].r_
    return model.named_steps["tfidf"].get_feature_names_out(), weights


def plot_top_words(model, n=15):
    words, weights = word_weights(model)
    order = np.argsort(weights)
    chosen = np.concatenate([order[:n], order[-n:]])
    values = weights[chosen]
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.barh(range(2 * n), values, height=0.7,
            color=[GREEN if v > 0 else RED for v in values])
    ax.set_yticks(range(2 * n), words[chosen])
    ax.axvline(0, color="#555", lw=0.8)
    ax.set_xlabel("Svars: negatīva (sarkans, pa kreisi) / pozitīva (zaļš, pa labi)")
    ax.set_title(f"{n} + {n} spēcīgākie vārdi un frāzes")
    ax.grid(axis="x", color="#e5e5e5")
    tidy(ax)
    save(fig, "top_words.png")


def plot_confusion(labels, predictions):
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay.from_predictions(
        labels, predictions, display_labels=["negatīva", "pozitīva"],
        cmap="Blues", values_format="d", ax=ax)
    ax.set(title="Kļūdu matrica (testa kopa)",
           xlabel="Modeļa prognoze", ylabel="Patiesā klase")
    save(fig, "confusion_matrix.png")


def plot_rows(rows, title, name):
    """Accuracy un F1 katrai versijai. Ass nesākas no 0, tāpēc punkti, nevis stabi."""
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=(9, 1.8 + 0.4 * len(rows)))
    acc = [100 * r["accuracy"] for r in rows]
    f1 = [100 * r["f1"] for r in rows]
    ax.plot(acc, y, "o", ms=9, color=BLUE, label="Accuracy")
    ax.plot(f1, y, "D", ms=6, color="#eb6834", label="F1", alpha=0.9)
    for value, pos in zip(acc, y):
        ax.annotate(f"{value:.1f}", (value, pos), xytext=(0, 8),
                    textcoords="offset points", ha="center", fontsize=8)
    ax.set_yticks(y, [r["name"] for r in rows])
    ax.set_ylim(-0.6, len(rows) - 0.2)
    ax.set_xlabel("%")
    ax.set_title(title)
    ax.grid(axis="both", color="#e5e5e5")
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
    tidy(ax)
    save(fig, name)


def plot_progress(rows):
    """Obligātā stabiņu diagramma: versijas uz testa kopas, ass no 0."""
    x = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(8, 5))
    for shift, key, color, label in [(-0.2, "accuracy", BLUE, "Accuracy"),
                                     (0.2, "f1", "#eb6834", "F1")]:
        bars = ax.bar(x + shift, [100 * r[key] for r in rows], 0.37,
                      color=color, label=label)
        ax.bar_label(bars, fmt="%.1f", padding=2)
    ax.set_xticks(x, [r["name"] for r in rows])
    ax.set(ylim=(0, 100), ylabel="%", title="Modeļa versijas uz testa kopas")
    ax.grid(axis="y", color="#e5e5e5")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
    tidy(ax)
    save(fig, "experiments_test.png")


def explain(model, text, n=6):
    """Vārdi ar lielāko ieguldījumu (TF-IDF vērtība * svars) šajā tekstā."""
    words, weights = word_weights(model)
    row = model.named_steps["tfidf"].transform([text])
    contrib = row.data * weights[row.indices]
    order = np.argsort(-np.abs(contrib))[:n]
    return ", ".join(f"{words[row.indices[i]]} ({contrib[i]:+.2f})" for i in order)


def write_errors(model, texts, labels, proba, n=3):
    labels = np.array(labels)
    wrong = np.where((proba >= 0.5).astype(int) != labels)[0]
    confidence = np.maximum(proba, 1 - proba)
    worst = wrong[np.argsort(-confidence[wrong])][:n]
    names = ["negatīva", "pozitīva"]
    lines = ["# Pārliecinātākās kļūdas (testa kopa)", ""]
    for nr, i in enumerate(worst, 1):
        lines += [
            f"## {nr}. Testa indekss {i}", "",
            f"- Patiesā klase: {names[labels[i]]}",
            f"- Prognoze: {names[int(proba[i] >= 0.5)]} ({100 * confidence[i]:.1f} %)",
            f"- Noteicošie vārdi: {explain(model, texts[i])}", "",
            "```text", clean_text(texts[i]), "```", "",
        ]
    (OUT / "errors.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    model = joblib.load(MODEL_PATH)
    _, _, texts, labels = get_imdb_data()
    proba = model.predict_proba(texts)[:, 1]

    plot_top_words(model)
    plot_confusion(labels, (proba >= 0.5).astype(int))
    plot_rows(results["validation"], "Visi eksperimenti (validācijas kopa)",
              "experiments_validation.png")
    plot_progress(results["test"])
    write_errors(model, texts, labels, proba)
    print(f"Atskaite saglabāta: {OUT}")


if __name__ == "__main__":
    main()
