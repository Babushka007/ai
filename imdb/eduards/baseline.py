"""IMDB sentimenta bāzes modelis: TF-IDF + loģistiskā regresija."""
import html
import re
import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import Pipeline

# load_data.py atrodas vienu mapi augstāk
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from load_data import get_imdb_data  # noqa: E402


def clean_text(text):
    """Noņem HTML tagus un liekās atstarpes, pārveido uz mazajiem burtiem."""
    text = re.sub(r"<[a-zA-Z/][^>]*>", " ", text)  # <br /> -> atstarpe
    text = html.unescape(text)                     # &amp; -> &
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def build_model():
    """Pipeline nodrošina, ka vārdnīca tiek iemācīta tikai no treniņa datiem."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            preprocessor=clean_text,
            ngram_range=(1, 1),
            max_features=5000,
        )),
        ("clf", LogisticRegression(max_iter=1000)),
    ])


def main():
    train_texts, train_labels, test_texts, test_labels = get_imdb_data()

    model = build_model()
    print("Trenē bāzes modeli...")
    model.fit(train_texts, train_labels)

    predictions = model.predict(test_texts)
    print(f"Accuracy: {accuracy_score(test_labels, predictions):.4f}")
    print(f"F1-score: {f1_score(test_labels, predictions):.4f}")
    print(classification_report(
        test_labels, predictions, target_names=["negatīva", "pozitīva"]
    ))


if __name__ == "__main__":
    main()
