"""Papildu vizualizācijas. Vispirms jāpalaiž experiments.py un report.py.

Nepieciešams arī: pip install wordcloud
"""
import html
import re

import joblib
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import (
    average_precision_score, precision_recall_curve, roc_auc_score, roc_curve,
)

from baseline import clean_text, get_imdb_data
from experiments import MODEL_PATH, SAFE_STOP_WORDS
from report import BLUE, OUT, RED, plt, save, tidy, word_weights

# Attēli, uz kuriem atsaucas HTML atskaite (pirmos četrus izveido report.py)
IMAGES = [
    ("experiments_test.png", "Modeļa versijas (tests)"),
    ("experiments_validation.png", "Visi eksperimenti (validācija)"),
    ("confusion_matrix.png", "Kļūdu matrica"),
    ("top_words.png", "Spēcīgākie vārdi"),
    ("confidence_histogram.png", "Modeļa pārliecība"),
    ("roc_pr.png", "ROC un Precision-Recall"),
    ("wordclouds.png", "Vārdu mākoņi"),
    ("length.png", "Atsauksmes garuma ietekme"),
]


def token_contributions(model, text):
    """Atgriež (teksts, [(sākums, beigas, ieguldījums)]).

    Ieguldījums = TF-IDF * svars. Ja vārds tekstā ir vairākkārt, ieguldījumu
    sadala vienādi; n-grammas ieguldījumu dala vienādi starp tās vārdiem.
    """
    tfidf = model.named_steps["tfidf"]
    _, weights = word_weights(model)
    cleaned = clean_text(text)
    spans = [(m.start(), m.end()) for m in re.finditer(tfidf.token_pattern, cleaned)]
    tokens = [cleaned[a:b] for a, b in spans]
    row = tfidf.transform([text])
    contrib = dict(zip(row.indices, row.data * weights[row.indices]))

    places = {}  # pazīmes indekss -> vietas, kur tā sastopama
    lo, hi = tfidf.ngram_range
    for size in range(lo, hi + 1):
        for i in range(len(tokens) - size + 1):
            idx = tfidf.vocabulary_.get(" ".join(tokens[i:i + size]))
            if idx in contrib:
                places.setdefault(idx, []).append(range(i, i + size))
    scores = np.zeros(len(tokens))
    for idx, occurrences in places.items():
        for positions in occurrences:
            for i in positions:
                scores[i] += contrib[idx] / len(occurrences) / len(positions)
    return cleaned, [(a, b, s) for (a, b), s in zip(spans, scores)]


def write_highlight(model, texts, labels, proba):
    """2 pareizas un 3 pārliecinātākās kļūdainās atsauksmes."""
    predicted = (proba >= 0.5).astype(int)
    confidence = np.maximum(proba, 1 - proba)
    wrong = np.where(predicted != labels)[0]
    lengths = np.array([len(t) for t in texts])
    chosen = []
    for c in (0, 1):  # katrai klasei: pārliecinātākā pareizā, kas nav pārāk gara
        ok = np.where((predicted == labels) & (labels == c) & (lengths < 1500))[0]
        chosen.append(ok[np.argmax(confidence[ok])])
    chosen += list(wrong[np.argsort(-confidence[wrong])][:3])

    names = ["negatīva", "pozitīva"]
    parts = []
    for i in chosen:
        cleaned, scored = token_contributions(model, texts[i])
        top = max((abs(s) for *_, s in scored), default=0) or 1
        out, last = [], 0
        for a, b, s in scored:
            out.append(html.escape(cleaned[last:a]))
            rgb = "12,163,12" if s > 0 else "208,59,59"
            out.append(f'<span title="{s:+.3f}" style="background:rgba('
                       f'{rgb},{0.85 * abs(s) / top:.2f})">'
                       f"{html.escape(cleaned[a:b])}</span>")
            last = b
        out.append(html.escape(cleaned[last:]))
        status = "pareizi" if predicted[i] == labels[i] else "KĻŪDA"
        parts.append(f"<h2>Nr. {i}: {status}</h2><p>Patiesā: {names[labels[i]]}; "
                     f"prognoze: {names[predicted[i]]} "
                     f"({100 * confidence[i]:.1f} %)</p><p>{''.join(out)}</p>")
    images = "".join(
        f'<h2>{title}</h2><img alt="{title}" src="{name}">'
        for name, title in IMAGES
    )
    page = f"""<!DOCTYPE html>
<html lang="lv">
<head>
<meta charset="utf-8">
<title>IMDB sentimenta atskaite</title>
<style>
body {{ font: 16px/1.7 sans-serif; max-width: 900px; margin: 2em auto;
       padding: 0 1em; background: #fff; color: #111; }}
span {{ border-radius: 3px; }}
img {{ max-width: 100%; height: auto; }}
</style>
</head>
<body>
<h1>IMDB sentimenta atskaite</h1>
{images}
<h1>Teksta rentgens</h1>
<p>Zaļš velk uz pozitīvu, sarkans uz negatīvu. Uzbrauc vārdam ar peli,
lai redzētu ieguldījumu. Krāsas spilgtums ir relatīvs katrā atsauksmē.</p>
{"".join(parts)}
</body>
</html>
"""
    (OUT / "highlight.html").write_text(page, encoding="utf-8")


def plot_confidence(labels, proba):
    correct = (proba >= 0.5).astype(int) == labels
    bins = np.linspace(0, 1, 21)
    fig, axes = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    for ax, mask, color, title in [
        (axes[0], correct, BLUE, "Pareizās prognozes"),
        (axes[1], ~correct, RED, "Kļūdainās prognozes (cita y skala)"),
    ]:
        ax.hist(proba[mask], bins=bins, color=color, edgecolor="white")
        ax.set(title=f"{title}: {mask.sum()}", ylabel="Atsauksmes")
        ax.grid(axis="y", color="#e5e5e5")
        tidy(ax)
    axes[1].set_xlabel("Prognozētā varbūtība, ka atsauksme ir pozitīva")
    save(fig, "confidence_histogram.png")
    errors = proba[~correct]
    for lo, hi in [(0.45, 0.55), (0.1, 0.9)]:
        inside = ((errors >= lo) & (errors <= hi)).mean()
        print(f"Kļūdas ar varbūtību {lo}-{hi}: {100 * inside:.1f} %")


def plot_curves(labels, proba):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5))
    fpr, tpr, _ = roc_curve(labels, proba)
    auc = roc_auc_score(labels, proba)
    a.plot(fpr, tpr, color=BLUE, lw=2)
    a.plot([0, 1], [0, 1], "--", color="#888", lw=1)
    a.set(title=f"ROC (AUC = {auc:.3f})", xlabel="False positive rate",
          ylabel="True positive rate")
    precision, recall, _ = precision_recall_curve(labels, proba)
    ap = average_precision_score(labels, proba)
    b.plot(recall, precision, color=BLUE, lw=2)
    b.set(title=f"Precision-Recall (AP = {ap:.3f})", xlabel="Recall",
          ylabel="Precision", ylim=(0.45, 1.02))
    for ax in (a, b):
        ax.grid(color="#e5e5e5")
        tidy(ax)
    save(fig, "roc_pr.png")
    print(f"ROC AUC={auc:.4f}, AP={ap:.4f}")


def plot_wordclouds(texts, labels):
    """Vārda izmērs = par cik reizēm vairāk tas sastopams šajā klasē nekā otrā."""
    from wordcloud import WordCloud
    vec = CountVectorizer(preprocessor=clean_text, stop_words=SAFE_STOP_WORDS,
                          max_features=5000)
    counts = vec.fit_transform(texts)
    words = vec.get_feature_names_out()
    diff = (np.asarray(counts[labels == 1].sum(axis=0)).ravel()
            - np.asarray(counts[labels == 0].sum(axis=0)).ravel())
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for ax, sign, color, title in [(axes[0], 1, "#006c10", "Pozitīvās"),
                                   (axes[1], -1, "#a82020", "Negatīvās")]:
        freq = {w: int(sign * d) for w, d in zip(words, diff) if sign * d > 0}
        cloud = WordCloud(width=800, height=600, background_color="white",
                          max_words=80, random_state=42,
                          color_func=lambda *a, c=color, **k: c)
        ax.imshow(cloud.generate_from_frequencies(freq))
        ax.set_title(f"{title}: vārdi, kas šajā klasē ir biežāki")
        ax.axis("off")
    save(fig, "wordclouds.png")


def plot_length(texts, labels, proba):
    n_words = np.array([len(clean_text(t).split()) for t in texts])
    edges = [0, 100, 150, 200, 300, 500, np.inf]
    names = ["<100", "100-149", "150-199", "200-299", "300-499", "500+"]
    correct = (proba >= 0.5).astype(int) == labels
    group = np.digitize(n_words, edges) - 1
    masks = [group == g for g in range(len(names))]
    ticks = [f"{n}\n(n={m.sum()})" for n, m in zip(names, masks)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, vals, title in [
        (axes[0], [100 * (labels[m] == 0).mean() for m in masks],
         "Negatīvo atsauksmju īpatsvars, %"),
        (axes[1], [100 * correct[m].mean() for m in masks],
         "Modeļa Accuracy, %"),
    ]:
        ax.bar_label(ax.bar(ticks, vals, 0.65, color=BLUE), fmt="%.1f", padding=2)
        ax.set(title=title, ylim=(0, 105), xlabel="Vārdu skaits atsauksmē")
        ax.grid(axis="y", color="#e5e5e5")
        tidy(ax)
    save(fig, "length.png")


def main():
    OUT.mkdir(exist_ok=True)
    model = joblib.load(MODEL_PATH)
    train_texts, train_labels, texts, labels = get_imdb_data()
    labels = np.array(labels)
    proba = model.predict_proba(texts)[:, 1]

    plot_confidence(labels, proba)
    plot_curves(labels, proba)
    plot_wordclouds(train_texts, np.array(train_labels))
    plot_length(texts, labels, proba)
    write_highlight(model, texts, labels, proba)
    print(f"Papildu atskaite saglabāta: {OUT}")


if __name__ == "__main__":
    main()
