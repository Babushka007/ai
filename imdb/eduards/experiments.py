"""3. solis: eksperimenti.

Varianti tiek salīdzināti ar VALIDĀCIJAS daļu (20 % no treniņa kopas), bet
galīgais modelis un C izvēlēti ar 5 daļu krosvalidāciju treniņa kopā.
Testa kopa tiek izmantota tikai beigās.
Rezultāts: results.json un model.joblib.
"""
import json
import tempfile
import time
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from baseline import build_model, clean_text, get_imdb_data
from nbsvm import NBTransformer

HERE = Path(__file__).resolve().parent
RESULTS_PATH = HERE / "results.json"
MODEL_PATH = HERE / "model.joblib"

# Stop-vārdi, no kuriem izņemti sentimentam svarīgie noliegumi
NEGATIONS = {"no", "not", "nor", "never", "none", "nothing", "cannot", "cant"}
SAFE_STOP_WORDS = sorted(ENGLISH_STOP_WORDS - NEGATIONS)


# Saglabā "don't", vienburta vārdus, ! un ?; ar vērtējumiem arī "9/10"
TOKENS = r"\w+(?:'\w+)?|[!?]"
TOKENS_RATINGS = r"\d+(?:\.\d+)?/10(?!\d)|" + TOKENS
C_GRID = [1, 5, 10, 20, 50]


def make(clf=None, **tfidf):
    tfidf.setdefault("max_features", 5000)
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=clean_text, **tfidf)),
        ("clf", clf or LogisticRegression(max_iter=1000)),
    ])


def make_advanced(nb=False, token_pattern=TOKENS_RATINGS, C=20,
                  max_features=300000, memory=None):
    """1.-3. uzlabojums; ar nb=True arī 4. (NB-SVM)."""
    steps = [("tfidf", TfidfVectorizer(
        preprocessor=clean_text, token_pattern=token_pattern,
        ngram_range=(1, 3), min_df=2, max_features=max_features,
        sublinear_tf=True))]
    if nb:
        steps.append(("nb", NBTransformer()))
    steps.append(("clf", LogisticRegression(C=C, solver="liblinear")))
    return Pipeline(steps, memory=memory)


def get_experiments():
    """(nosaukums, modelis) saraksts."""
    big = dict(ngram_range=(1, 2), max_features=50000, min_df=2, sublinear_tf=True)
    default_tokens = r"(?u)\b\w\w+\b"
    return [
        ("Baseline (1-gr., 5k)", build_model()),
        # Vārdnīcas izmērs un retie vārdi
        ("Vārdnīca 20k", make(max_features=20000)),
        ("Vārdnīca 50k", make(max_features=50000)),
        ("Vārdnīca 50k, min_df=5", make(max_features=50000, min_df=5)),
        # N-grammas
        ("Bigrammas, 5k", make(ngram_range=(1, 2))),
        ("Bigrammas, 50k", make(ngram_range=(1, 2), max_features=50000)),
        # Stop-vārdi
        ("Stop-vārdi: english", make(stop_words="english")),
        ("Stop-vārdi: bez noliegumiem", make(stop_words=SAFE_STOP_WORDS)),
        # Algoritms
        ("Naive Bayes (1-gr., 5k)", make(MultinomialNB())),
        ("Naive Bayes + bigrammas 50k", make(MultinomialNB(), **big)),
        # Apvienotie uzlabojumi
        ("Tuned (C=1)", make(**big)),
        ("Tuned (C=5)", make(LogisticRegression(C=5, max_iter=1000), **big)),
        # Papildu uzlabojumi
        ("Trigrammas 300k", make_advanced(token_pattern=default_tokens)),
        ("+ tokenizācija", make_advanced(token_pattern=TOKENS)),
        ("+ vērtējumi (9/10)", make_advanced()),
        ("NB-SVM", make_advanced(nb=True)),
    ]


def score(model, texts, labels):
    pred = model.predict(texts)
    return {"accuracy": accuracy_score(labels, pred), "f1": f1_score(labels, pred)}


def main():
    train_texts, train_labels, test_texts, test_labels = get_imdb_data()
    # stratify saglabā vienādu klašu attiecību; random_state - atkārtojamību
    x_fit, x_val, y_fit, y_val = train_test_split(
        train_texts, train_labels, test_size=0.2,
        stratify=train_labels, random_state=42,
    )

    validation = []
    models = {}
    for name, model in get_experiments():
        start = time.time()
        model.fit(x_fit, y_fit)
        row = {"name": name, **score(model, x_val, y_val)}
        validation.append(row)
        models[name] = model
        print(f"{name:30} acc={row['accuracy']:.4f} f1={row['f1']:.4f} "
              f"({time.time() - start:.0f} s)", flush=True)

    # C meklēšana ar 5 daļu krosvalidāciju uz visas treniņa kopas.
    # memory kešo vektorizāciju, lai to nepārrēķinātu katram C.
    print("\nKrosvalidācija:")
    cv_rows, searches = [], {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cache:
        candidates = {
            "Tuned": make(LogisticRegression(max_iter=1000), ngram_range=(1, 2),
                          max_features=50000, min_df=2, sublinear_tf=True),
            "Trigrammas": make_advanced(memory=cache),
            "NB-SVM": make_advanced(nb=True, memory=cache),
        }
        candidates["Tuned"].memory = cache
        for name, model in candidates.items():
            search = GridSearchCV(model, {"clf__C": C_GRID}, cv=5,
                                  scoring="accuracy", refit=False)
            search.fit(train_texts, train_labels)
            for C, mean, std in zip(C_GRID,
                                    search.cv_results_["mean_test_score"],
                                    search.cv_results_["std_test_score"]):
                cv_rows.append({"name": f"{name} (C={C})",
                                "mean": mean, "std": std})
                print(f"{name:12} C={C:<3} acc={mean:.4f} +- {std:.4f}", flush=True)
            searches[name] = (search.best_score_, search.best_params_["clf__C"])
        family = max(searches, key=lambda n: searches[n][0])
        best_c = searches[family][1]
        best = f"{family} (C={best_c})"
        print(f"\nLabākais pēc krosvalidācijas: {best}")
        best_model = candidates[family].set_params(memory=None, clf__C=best_c)

    # Pārtrenē uz visas treniņa kopas un vērtē uz testa kopas
    finals = {name: models[name] for name in
              ["Baseline (1-gr., 5k)", "Bigrammas, 50k", "Tuned (C=5)"]}
    finals[best] = best_model
    test = []
    for name, model in finals.items():
        model.fit(train_texts, train_labels)
        row = {"name": name, **score(model, test_texts, test_labels)}
        test.append(row)
        print(f"TESTS {name:24} acc={row['accuracy']:.4f} f1={row['f1']:.4f}")

    joblib.dump(finals[best], MODEL_PATH)
    RESULTS_PATH.write_text(json.dumps(
        {"best": best, "validation": validation, "cv": cv_rows, "test": test},
        ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
