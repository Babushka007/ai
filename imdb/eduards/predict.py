"""4. solis: interaktīva pārbaude. Vispirms jāpalaiž experiments.py."""
import joblib

from experiments import MODEL_PATH


def predict_review(model, text):
    """Atgriež (klase, pārliecība procentos)."""
    p_positive = model.predict_proba([text])[0][1]
    label = int(p_positive >= 0.5)
    return label, 100 * (p_positive if label else 1 - p_positive)


def main():
    model = joblib.load(MODEL_PATH)
    print("Ieraksti atsauksmi angļu valodā (tukša rinda - beigt).")
    while True:
        try:
            text = input("> ").strip()
        except EOFError:
            break
        if not text:
            break
        label, confidence = predict_review(model, text)
        print(f"{'POZITĪVA' if label else 'NEGATĪVA'} ({confidence:.1f} %)")


if __name__ == "__main__":
    main()
