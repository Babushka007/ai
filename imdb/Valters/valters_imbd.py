"""IMDB review sentiment classifier with experiments and a visual report."""

from concurrent.futures import ThreadPoolExecutor
import html
import inspect
import queue
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
    RocCurveDisplay,
    accuracy_score,
    f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from load_data import get_imdb_data

SEED = 42
C_VALUES = (1, 3, 10, 30, 100)
ERROR_NOTES = {
    6245: "Daļa uzslavu attiecas uz aktiera iepriekšējām filmām, nevis uz Killshot. "
          "Vārdu svari neatšķir, uz kuru filmu atsauksmes pozitīvie apraksti attiecas.",
    12061: "Marķējums 0 konfliktē ar atsauksmes izteikti pozitīvo tekstu un autora doto 9.5/10. "
           "Iespējama datu marķējuma kļūda, nevis modeļa kļūdaina teksta izpratne.",
    20621: "Atsauksmē ir pozitīvas piezīmes par komiķiem, bet dominē sižeta kritika un negatīvs "
           "noslēgums. Modelis saskaita šos vārdus, nevis nosaka autora kopējo vērtējumu.",
}
REGULARIZATION_PARAM = (
    "alpha" if "alpha" in inspect.signature(LogisticRegression).parameters else "C"
)


def make_logistic(c, max_iter=1500):
    value = 1 / c if REGULARIZATION_PARAM == "alpha" else c
    return LogisticRegression(
        **{REGULARIZATION_PARAM: value}, max_iter=max_iter, random_state=SEED)


def clean_text(text):
    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.lower().split())


def predict_review(text, vectorizer, model):
    probability = model.predict_proba(vectorizer.transform([clean_text(text)]))[0, 1]
    return ("pozitīva" if probability >= 0.5 else "negatīva",
            probability, max(probability, 1 - probability))


def score(labels, prediction):
    return {
        "accuracy": float(accuracy_score(labels, prediction)),
        "f1": float(f1_score(labels, prediction, zero_division=0)),
    }


def error_details(index, text, label, prediction, confidence, matrix, weights, terms):
    row = matrix.getrow(index)
    contributions = row.data * weights[row.indices]
    top = np.argsort(np.abs(contributions))[::-1][:5]
    evidence = [(str(terms[row.indices[i]]), float(contributions[i])) for i in top]
    predicted_name = "pozitīvā" if prediction else "negatīvā"
    supporting = [word for word, value in evidence
                  if (value > 0) == bool(prediction)]
    factors = ", ".join(supporting[:3]) or "neviena atsevišķa pazīme"

    causes = []
    if re.search(r"\b(?:but|however|although|though|yet)\b", text, re.I):
        causes.append("atsauksmē ir pretstats vai jauktas jūtas")
    if re.search(r"\b(?:not|no|never|don't|doesn't|didn't|isn't|wasn't)\b", text, re.I):
        causes.append("nozīmi var mainīt noliegums")
    if not causes:
        causes.append("iespējams sarkasms, sižeta apraksts vai sentimentu sajaukums")

    explanation = ERROR_NOTES.get(int(index))
    if explanation is None:
        explanation = (
            f"Modelis izvēlējās {predicted_name} klasi; to visvairāk atbalstīja "
            f"{factors}. Iespējamais konteksts: {'; '.join(causes)}."
        )
    return {
        "index": int(index),
        "label": int(label),
        "prediction": int(prediction),
        "confidence": float(confidence),
        "text": text,
        "evidence": evidence,
        "explanation": explanation,
    }


def save_report(results, c_results, baseline, final, errors, labels, prediction,
                probabilities, terms, weights, report_dir):
    fig, axes = plt.subplots(1, 3, figsize=(19, 8))
    selected = np.r_[np.argsort(weights)[:15], np.argsort(weights)[-15:]]
    axes[0].barh(np.arange(30), weights[selected],
                 color=["#c94c4c"] * 15 + ["#3b9b68"] * 15)
    axes[0].set_yticks(np.arange(30), terms[selected], fontsize=8)
    axes[0].axvline(0, color="black", linewidth=0.7)
    axes[0].set_title("15 negatīvas un 15 pozitīvas pazīmes")
    axes[0].set_xlabel("Loģistiskās regresijas svars")

    ConfusionMatrixDisplay.from_predictions(
        labels, prediction, display_labels=["Negatīva", "Pozitīva"],
        cmap="Blues", colorbar=False, ax=axes[1])
    axes[1].set_title("Testa kļūdu matrica")

    positions = np.arange(len(results))
    axes[2].bar(positions - 0.2, [row["accuracy"] for row in results],
                width=0.4, label="Accuracy")
    axes[2].bar(positions + 0.2, [row["f1"] for row in results],
                width=0.4, label="F1")
    axes[2].set_xticks(positions, [row["name"] for row in results],
                       rotation=35, ha="right")
    axes[2].set_ylim(0, 1)
    axes[2].set_title("Eksperimenti (validācijas kopa)")
    axes[2].set_ylabel("Vērtējums")
    axes[2].legend()
    fig.tight_layout()
    fig.savefig(report_dir / "valters_imdb_report.png", dpi=150)
    plt.close(fig)

    confidence = np.maximum(probabilities, 1 - probabilities)
    correct = prediction == labels
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    bins = np.linspace(0.5, 1, 21)
    axes[0, 0].hist(confidence[correct], bins=bins, alpha=0.75,
                    color="#3b9b68", label="Pareizi")
    axes[0, 0].hist(confidence[~correct], bins=bins, alpha=0.75,
                    color="#c94c4c", label="Kļūdaini")
    axes[0, 0].set_title("Pārliecība par prognozēto klasi")
    axes[0, 0].set_xlabel("Pārliecība")
    axes[0, 0].legend()
    RocCurveDisplay.from_predictions(labels, probabilities, ax=axes[0, 1])
    axes[0, 1].set_title("ROC līkne")
    PrecisionRecallDisplay.from_predictions(labels, probabilities, ax=axes[1, 0])
    axes[1, 0].set_title("Precision–Recall līkne")
    axes[1, 1].plot([row["C"] for row in c_results],
                    [row["f1"] for row in c_results], "o-", label="F1")
    axes[1, 1].plot([row["C"] for row in c_results],
                    [row["accuracy"] for row in c_results], "o-", label="Accuracy")
    axes[1, 1].set_xscale("log")
    axes[1, 1].set_ylim(0, 1)
    axes[1, 1].set_title("C parametra izvēle validācijā")
    axes[1, 1].set_xlabel("C (logaritmiska skala)")
    axes[1, 1].legend()
    fig.tight_layout()
    fig.savefig(report_dir / "valters_imdb_diagnostics.png", dpi=150)
    plt.close(fig)

    table = "".join(
        f"<tr><td>{html.escape(row['name'])}</td><td>{row['accuracy']:.2%}</td>"
        f"<td>{row['f1']:.2%}</td></tr>"
        for row in results
    )
    by_name = {row["name"]: row for row in results}
    baseline_val = by_name["Baseline"]["f1"]
    bigram_change = (by_name["+ bigrams"]["f1"] - baseline_val) * 100
    feature_change = (by_name["+ 20k features"]["f1"] - by_name["+ bigrams"]["f1"]) * 100
    stopword_change = (
        by_name["+ stopwords"]["f1"] - by_name["+ 20k features"]["f1"]) * 100
    tuned_change = (by_name["+ sublinear TF"]["f1"] - baseline_val) * 100
    nb_change = (by_name["Naive Bayes"]["f1"] - by_name["+ sublinear TF"]["f1"]) * 100
    selected_c = by_name["+ sublinear TF"]["C"]
    tuning = ", ".join(
        f"C={row['C']}: F1 {row['f1']:.2%}" for row in c_results
    )
    error_html = "".join(
        "<details><summary>"
        f"Kļūda #{item['index']}: patiesā klase {item['label']}, "
        f"prognoze {item['prediction']} ({item['confidence']:.1%} pārliecība)"
        "</summary>"
        f"<p>{html.escape(item['explanation'])}</p>"
        f"<p>Ietekmīgākie vārdi: "
        f"{html.escape(', '.join(f'{word} ({value:+.2f})' for word, value in item['evidence']))}</p>"
        f"<blockquote>{html.escape(item['text'][:250])}</blockquote></details>"
        for item in errors
    ) or "<p>Testa kopā kļūdu nebija.</p>"
    page = f"""<!doctype html>
<html lang="lv"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>IMDb sentimenta klasifikators</title>
<style>
body{{font:16px/1.55 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#20242a}}
h1,h2{{color:#17365d}} img{{max-width:100%;height:auto}} table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ccd2da;padding:.45rem;text-align:left}} th{{background:#eef2f7}}
details{{margin:1rem 0;padding:1rem;background:#f5f7fa}} summary{{cursor:pointer;font-weight:600}}
</style><body>
<h1>IMDb filmu atsauksmju sentimenta klasifikators</h1>
<p>Klases: 0 — negatīva; 1 — pozitīva.</p>
<p>Teksts attīrīts no HTML tagiem, liekām atstarpēm un pārveidots mazajos burtos.
TF–IDF pārveido vārdus un vārdu pārus skaitliskās pazīmēs; loģistiskā regresija
iemācās to svarus. Dati sadalīti stratificēti treniņam un validācijai; testa kopa
izmantota tikai gala novērtējumam. Labāko iestatījumu izvēlas pēc validācijas F1,
vienādas F1 gadījumā — pēc Accuracy.</p>
<p>Bāze testā: accuracy {baseline['accuracy']:.2%}, F1 {baseline['f1']:.2%}.
Labākais modelis testā: accuracy {final['accuracy']:.2%}, F1 {final['f1']:.2%}.</p>
<h2>Eksperimentu rezultāti validācijas kopā</h2>
<table><thead><tr><th>Eksperiments</th><th>Accuracy</th><th>F1</th></tr></thead>
<tbody>{table}</tbody></table>
<p>Loģistiskās regresijas C meklēts tikai validācijā: {html.escape(tuning)}.
Stop-vārdu eksperimentā saglabāti “not”, “no” un “never”.</p>
<h2>Ko rāda eksperimenti</h2>
<ul>
<li>Bigrammu pievienošana mainīja validācijas F1 par {bigram_change:+.2f} procentpunktiem;
tas ļauj modelim apgūt frāzes, piemēram, “not good”.</li>
<li>Vārdnīcas palielināšana no 5 000 līdz 20 000 pazīmēm mainīja F1 par
{feature_change:+.2f} procentpunktiem. Vairāk pazīmju var dot noderīgus vārdus, bet arī troksni.</li>
<li>Stop-vārdu izņemšana, saglabājot svarīgos noliegumus, mainīja F1 par
{stopword_change:+.2f} procentpunktiem.</li>
<li><code>min_df=3</code> atmet pazīmes, kas redzamas mazāk nekā trīs atsauksmēs; to
validācijas rezultāts tabulā ļauj novērtēt, vai retās pazīmes palīdz.</li>
<li>Sublinear TF mazina viena vārda atkārtojumu ietekmi. Validācija izvēlējās C={selected_c};
šis variants uzlaboja F1 par {tuned_change:+.2f} procentpunktiem pret bāzi.
Naive Bayes tajā pašā pazīmju kopā bija {nb_change:+.2f} procentpunktus atšķirīgs.</li>
</ul>
<h2>Obligātās diagrammas</h2><img src="valters_imdb_report.png" alt="Svarīgākie vārdi, kļūdu matrica un eksperimenti">
<h2>Papildu diagnostika</h2><img src="valters_imdb_diagnostics.png" alt="Pārliecība, ROC, PR un C izvēle">
<h2>Trīs pārliecinātākās kļūdainās prognozes</h2>{error_html}
</body></html>"""
    report_path = report_dir / "valters_report.html"
    report_path.write_text(page, encoding="utf-8")
    return report_path


def review_evidence(text, vectorizer, model, count=5):
    row = vectorizer.transform([clean_text(text)])
    terms = vectorizer.get_feature_names_out()
    weights = model.coef_[0]
    evidence = [
        (str(terms[index]), float(value * weights[index]))
        for index, value in zip(row.indices, row.data)
    ]
    return sorted(evidence, key=lambda item: abs(item[1]), reverse=True)[:count]


def launch_ui():
    import tkinter as tk
    from tkinter import messagebox, ttk

    vectorizer = None
    model = None
    training_future = None
    updates = queue.Queue()
    executor = ThreadPoolExecutor(max_workers=1)
    root = tk.Tk()
    root.title("IMDB // Sentimenta terminālis")
    root.geometry("860x760")
    root.minsize(720, 650)
    root.configure(background="#030806")

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure("App.TFrame", background="#030806")
    style.configure("Card.TFrame", background="#07120a", borderwidth=1,
                    relief="solid")
    style.configure("Title.TLabel", background="#030806", foreground="#00ff41",
                    font=("Consolas", 22, "bold"))
    style.configure("Subtitle.TLabel", background="#030806", foreground="#5a9b68",
                    font=("Consolas", 10))
    style.configure("Code.TLabel", background="#030806", foreground="#267d3a",
                    font=("Consolas", 9))
    style.configure("CardTitle.TLabel", background="#07120a", foreground="#00ff41",
                    font=("Consolas", 11, "bold"))
    style.configure("Metric.TLabel", background="#0b1c10", foreground="#00ff41",
                    font=("Consolas", 10, "bold"), padding=(12, 8))
    style.configure("Result.TLabel", background="#07120a", foreground="#75b681",
                    font=("Consolas", 15, "bold"))
    style.configure("Positive.TLabel", background="#07120a", foreground="#00ff41",
                    font=("Consolas", 18, "bold"))
    style.configure("Negative.TLabel", background="#07120a", foreground="#ff5555",
                    font=("Consolas", 18, "bold"))
    style.configure("Info.TLabel", background="#07120a", foreground="#75b681",
                    font=("Consolas", 10))
    style.configure("Error.TLabel", background="#07120a", foreground="#ff5555",
                    font=("Consolas", 10))
    style.configure("TButton", background="#0b1c10", foreground="#00ff41",
                    font=("Consolas", 10, "bold"), padding=(12, 8),
                    borderwidth=1, relief="solid")
    style.map("TButton", background=[("active", "#12351b"), ("pressed", "#164c25"),
                                    ("disabled", "#07120a")],
              foreground=[("disabled", "#47704e"), ("active", "#b7ffbe")])
    style.configure("Matrix.Horizontal.TProgressbar", troughcolor="#0b160e",
                    background="#00ff41", bordercolor="#164c25",
                    lightcolor="#00ff41", darkcolor="#008f11")
    style.configure("Positive.Horizontal.TProgressbar", troughcolor="#0b160e",
                    background="#00ff41", bordercolor="#164c25",
                    lightcolor="#00ff41", darkcolor="#008f11")
    style.configure("Negative.Horizontal.TProgressbar", troughcolor="#0b160e",
                    background="#ff5555", bordercolor="#5c2020",
                    lightcolor="#ff5555", darkcolor="#b82e2e")
    style.configure("Matrix.Vertical.TScrollbar", background="#0b1c10",
                    troughcolor="#030806", bordercolor="#164c25",
                    arrowcolor="#00ff41")

    page = ttk.Frame(root, style="App.TFrame", padding=24)
    page.pack(fill="both", expand=True)
    page.columnconfigure(0, weight=1)
    page.rowconfigure(3, weight=1)

    header = ttk.Frame(page, style="App.TFrame")
    header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
    header.columnconfigure(0, weight=1)
    ttk.Label(header, text="IMDB // SENTIMENT TERMINAL",
              style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(header, text="Ievadi atsauksmi angļu valodā un analizē tās noskaņojumu.",
              style="Subtitle.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
    ttk.Label(header, text="01001001 01001101 01000100 01000010  //  SENTIMENT MODULE",
              style="Code.TLabel").grid(row=2, column=0, sticky="w", pady=(7, 0))
    metrics_text = tk.StringVar(value="SYSTEM // BOOTING")
    ttk.Label(header, textvariable=metrics_text, style="Metric.TLabel").grid(
        row=0, column=1, rowspan=3, sticky="e", padx=(16, 0))

    training_status = tk.StringVar(value="> Sākam modeļa inicializāciju...")
    ttk.Label(page, textvariable=training_status, style="Subtitle.TLabel").grid(
        row=1, column=0, sticky="w", pady=(0, 6))
    training_bar = ttk.Progressbar(page, mode="indeterminate",
                                   style="Matrix.Horizontal.TProgressbar")
    training_bar.grid(row=2, column=0, sticky="ew", pady=(0, 14))

    editor_card = ttk.Frame(page, style="Card.TFrame", padding=18)
    editor_card.grid(row=3, column=0, sticky="nsew", pady=(0, 16))
    editor_card.columnconfigure(0, weight=1)
    ttk.Label(editor_card, text="REVIEW INPUT // ATSAUKSME", style="CardTitle.TLabel").grid(
        row=0, column=0, sticky="w")
    ttk.Label(editor_card, text="Vari ierakstīt tekstu vai ielādēt piemēru.",
              style="Info.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 10))

    examples = ttk.Frame(editor_card, style="Card.TFrame")
    examples.grid(row=2, column=0, sticky="w", pady=(0, 10))
    editor = tk.Text(editor_card, height=8, wrap="word", undo=True,
                     font=("Consolas", 11), background="#020503", foreground="#00ff41",
                     insertbackground="#b7ffbe", selectbackground="#164c25",
                     selectforeground="#eaffed", relief="solid", borderwidth=1,
                     highlightthickness=1, highlightbackground="#164c25",
                     highlightcolor="#00ff41",
                     padx=10, pady=10)
    scrollbar = ttk.Scrollbar(editor_card, orient="vertical", command=editor.yview,
                              style="Matrix.Vertical.TScrollbar")
    editor.configure(yscrollcommand=scrollbar.set)
    editor.grid(row=3, column=0, sticky="nsew")
    scrollbar.grid(row=3, column=1, sticky="ns")
    editor_card.rowconfigure(3, weight=1)

    count_text = tk.StringVar(value="0 rakstzīmes")
    ttk.Label(editor_card, textvariable=count_text, style="Info.TLabel").grid(
        row=4, column=0, sticky="e", pady=(6, 0))

    result_card = ttk.Frame(page, style="Card.TFrame", padding=18)
    result_card.grid(row=4, column=0, sticky="ew")
    result_card.columnconfigure(0, weight=1)
    ttk.Label(result_card, text="ANALĪZES IZVADS // OUTPUT", style="CardTitle.TLabel").grid(
        row=0, column=0, sticky="w")
    result_label = ttk.Label(result_card, text="Ievadi atsauksmi un sāc analīzi.",
                             style="Result.TLabel")
    result_label.grid(row=1, column=0, sticky="w", pady=(12, 4))
    probability_text = tk.StringVar(value="P(positive): —    Pārliecība: —")
    ttk.Label(result_card, textvariable=probability_text, style="Info.TLabel").grid(
        row=2, column=0, sticky="w")
    confidence_bar = ttk.Progressbar(result_card, maximum=100, mode="determinate",
                                     style="Matrix.Horizontal.TProgressbar")
    confidence_bar.grid(row=3, column=0, sticky="ew", pady=(10, 4))
    evidence_text = tk.StringVar(value="Ietekmīgākie vārdi parādīsies pēc analīzes.")
    ttk.Label(result_card, textvariable=evidence_text, style="Info.TLabel",
              wraplength=760, justify="left").grid(row=4, column=0, sticky="w", pady=(6, 0))
    status_text = tk.StringVar(value="> MODEL TRAINING IN BACKGROUND")
    status_label = ttk.Label(result_card, textvariable=status_text, style="Info.TLabel")
    status_label.grid(row=5, column=0, sticky="w", pady=(12, 0))

    def update_count(event=None):
        source = event.widget if event else editor
        count_text.set(f"{len(source.get('1.0', 'end-1c')):,} rakstzīmes")

    def insert_example(text):
        editor.delete("1.0", "end")
        editor.insert("1.0", text)
        update_count()
        editor.focus_set()

    def analyze():
        review = editor.get("1.0", "end-1c").strip()
        if not review:
            status_text.set("Vispirms ievadi vai izvēlies atsauksmes piemēru.")
            status_label.configure(style="Error.TLabel")
            editor.focus_set()
            return "break"
        if vectorizer is None or model is None:
            status_text.set("Pagaidi, līdz modeļa apmācība ir pabeigta.")
            status_label.configure(style="Error.TLabel")
            return "break"

        sentiment, probability, confidence = predict_review(review, vectorizer, model)
        positive = sentiment == "pozitīva"
        result_label.configure(
            text=f"{'Pozitīva' if positive else 'Negatīva'} atsauksme",
            style="Positive.TLabel" if positive else "Negative.TLabel")
        probability_text.set(
            f"P(positive): {probability:.1%}    Modeļa pārliecība: {confidence:.1%}")
        confidence_bar.configure(
            style="Positive.Horizontal.TProgressbar" if positive
            else "Negative.Horizontal.TProgressbar")
        confidence_bar["value"] = confidence * 100
        evidence = review_evidence(review, vectorizer, model)
        evidence_text.set(
            "Ietekmīgākie vārdi: " + (", ".join(
                f"{word} ({value:+.2f})" for word, value in evidence)
                or "tekstā nav pazīmju no modeļa vārdnīcas.")
        )
        status_text.set("Prognoze ir gatava. Var ievadīt citu atsauksmi.")
        status_label.configure(style="Info.TLabel")
        return "break"

    def clear():
        editor.delete("1.0", "end")
        update_count()
        result_label.configure(text="Ievadi atsauksmi un sāc analīzi.",
                               style="Result.TLabel")
        probability_text.set("P(positive): —    Pārliecība: —")
        confidence_bar["value"] = 0
        evidence_text.set("Ietekmīgākie vārdi parādīsies pēc analīzes.")
        status_text.set(
            "> SYSTEM READY" if model is not None else "> MODEL TRAINING...")
        status_label.configure(style="Info.TLabel")
        editor.focus_set()

    def shortcut_analyze(event):
        event.widget.focus_set()
        return analyze()

    def start_training():
        nonlocal training_future
        training_bar.start(12)
        training_status.set("Sākam datu ielādi un modeļa apmācību...")
        training_future = executor.submit(main, updates.put)
        root.after(100, poll_training)

    def poll_training():
        nonlocal vectorizer, model
        while not updates.empty():
            training_status.set(updates.get())
        if training_future is None:
            return
        if not training_future.done():
            root.after(100, poll_training)
            return

        training_bar.stop()
        training_bar.grid_remove()
        error = training_future.exception()
        if error is not None:
            message = f"{type(error).__name__}: {error}"
            training_status.set("Apmācība neizdevās.")
            status_text.set(message)
            status_label.configure(style="Error.TLabel")
            messagebox.showerror("Neizdevās sagatavot modeli", message)
            executor.shutdown(wait=False)
            return

        vectorizer, model, metrics = training_future.result()
        metrics_text.set(
            f"Testa accuracy {metrics['accuracy']:.1%}  •  F1 {metrics['f1']:.1%}")
        training_status.set("Modelis ir gatavs.")
        status_text.set("Ievadi atsauksmi vai izvēlies piemēru.")
        status_label.configure(style="Info.TLabel")
        analyze_button.configure(state="normal")
        executor.shutdown(wait=False)

    def close_window():
        if training_future is not None and not training_future.done():
            messagebox.showinfo(
                "Apmācība notiek",
                "Pagaidi, līdz statusā parādās “Modelis ir gatavs.”, un tad aizver logu.")
            return
        executor.shutdown(wait=False)
        root.destroy()

    ttk.Button(examples, text="Pozitīvs piemērs",
               command=lambda: insert_example(
                   "A wonderful, moving film with excellent performances. I loved every minute."
               )).pack(side="left", padx=(0, 8))
    ttk.Button(examples, text="Negatīvs piemērs",
               command=lambda: insert_example(
                   "A boring, badly written film. The plot was predictable and the acting was awful."
               )).pack(side="left")

    actions = ttk.Frame(page, style="App.TFrame")
    actions.grid(row=5, column=0, sticky="ew", pady=(14, 0))
    analyze_button = ttk.Button(actions, text="ANALIZĒT >>",
                                command=analyze, state="disabled")
    analyze_button.pack(side="left")
    ttk.Button(actions, text="Notīrīt", command=clear).pack(side="left", padx=(8, 0))
    ttk.Label(actions, text="Īsceļš: Ctrl + Enter", style="Subtitle.TLabel").pack(
        side="right")

    editor.bind("<KeyRelease>", update_count)
    root.bind("<Control-Return>", shortcut_analyze)
    root.protocol("WM_DELETE_WINDOW", close_window)
    editor.focus_set()
    root.after(100, start_training)
    root.mainloop()


def main(progress=None):
    def notify(message):
        if progress is not None:
            progress(message)

    notify("Ielādē IMDB datus...")
    train_texts, train_labels, test_texts, test_labels = get_imdb_data()
    train_labels, test_labels = np.asarray(train_labels), np.asarray(test_labels)

    notify("Attīra tekstu un sadala treniņa/validācijas kopas...")
    cleaned_train = [clean_text(text) for text in train_texts]
    cleaned_test = [clean_text(text) for text in test_texts]
    fit_texts, val_texts, fit_labels, val_labels = train_test_split(
        cleaned_train, train_labels, test_size=0.2, random_state=SEED,
        stratify=train_labels)
    safe_stop_words = sorted(ENGLISH_STOP_WORDS - {"not", "no", "never"})
    experiments = [
        ("Baseline", {"ngram_range": (1, 1), "max_features": 5000}),
        ("+ bigrams", {"ngram_range": (1, 2), "max_features": 5000}),
        ("+ 20k features", {"ngram_range": (1, 2), "max_features": 20000}),
        ("+ stopwords", {"ngram_range": (1, 2), "max_features": 20000,
                         "stop_words": safe_stop_words}),
        ("+ min_df=3", {"ngram_range": (1, 2), "min_df": 3}),
    ]

    results = []
    for number, (name, options) in enumerate(experiments, 1):
        notify(f"Eksperiments {number}/{len(experiments)}: {name}")
        vectorizer = TfidfVectorizer(**options)
        x_fit = vectorizer.fit_transform(fit_texts)
        x_val = vectorizer.transform(val_texts)
        model = make_logistic(1, max_iter=1000).fit(x_fit, fit_labels)
        row = {"name": name, **score(val_labels, model.predict(x_val)),
               "options": options, "C": 1, "x_fit": x_fit, "x_val": x_val}
        results.append(row)
    notify("Sagatavo pielāgotā modeļa TF-IDF pazīmes...")
    tuned_options = {"ngram_range": (1, 2), "min_df": 2, "sublinear_tf": True}
    tuned_vectorizer = TfidfVectorizer(**tuned_options)
    tuned_fit = tuned_vectorizer.fit_transform(fit_texts)
    tuned_val = tuned_vectorizer.transform(val_texts)
    c_results = []
    for c in C_VALUES:
        notify(f"Meklē labāko C parametru: C={c}")
        model = make_logistic(c).fit(tuned_fit, fit_labels)
        row = {"C": c, **score(val_labels, model.predict(tuned_val))}
        c_results.append(row)
    best_c = max(c_results, key=lambda row: (row["f1"], row["accuracy"]))["C"]
    tuned_result = next(row for row in c_results if row["C"] == best_c)
    results.append({
        "name": "+ sublinear TF",
        "accuracy": tuned_result["accuracy"],
        "f1": tuned_result["f1"],
        "options": tuned_options,
        "C": best_c,
        "x_fit": tuned_fit,
        "x_val": tuned_val,
    })

    best = max(results, key=lambda row: (row["f1"], row["accuracy"]))
    notify("Salīdzina klasifikatorus...")
    nb = MultinomialNB().fit(best["x_fit"], fit_labels)
    nb_result = {"name": "Naive Bayes", **score(val_labels, nb.predict(best["x_val"]))}
    results.append(nb_result)
    notify("Pārbauda bāzes modeli...")
    baseline = TfidfVectorizer(ngram_range=(1, 1), max_features=5000)
    baseline_x = baseline.fit_transform(cleaned_train)
    baseline_model = make_logistic(1, max_iter=1000).fit(baseline_x, train_labels)
    baseline_metrics = score(
        test_labels, baseline_model.predict(baseline.transform(cleaned_test)))
    notify("Apmāca izvēlēto modeli...")
    vectorizer = TfidfVectorizer(**best["options"])
    x_train = vectorizer.fit_transform(cleaned_train)
    x_test = vectorizer.transform(cleaned_test)
    model = make_logistic(best["C"]).fit(x_train, train_labels)
    prediction = model.predict(x_test)
    probabilities = model.predict_proba(x_test)[:, 1]
    final_metrics = score(test_labels, prediction)
    weights = model.coef_[0]
    terms = vectorizer.get_feature_names_out()
    errors = np.flatnonzero(prediction != test_labels)
    worst = sorted(errors, key=lambda i: max(probabilities[i], 1 - probabilities[i]),
                   reverse=True)[:3]
    error_rows = []
    for index in worst:
        confidence = max(probabilities[index], 1 - probabilities[index])
        item = error_details(index, test_texts[index], test_labels[index],
                             prediction[index], confidence, x_test, weights, terms)
        error_rows.append(item)
    notify("Veido grafikus un HTML atskaiti...")
    report_dir = HERE / "report"
    report_dir.mkdir(exist_ok=True)
    save_report(
        results, c_results, baseline_metrics, final_metrics, error_rows,
        test_labels, prediction, probabilities, terms, weights, report_dir)
    notify("Modelis ir gatavs.")
    return vectorizer, model, final_metrics


if __name__ == "__main__":
    launch_ui()
