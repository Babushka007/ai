import os
import random
import pandas as pd

# Ceļš tiek rēķināts no šī faila, tāpēc skriptu var palaist no jebkuras mapes
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATA_PATH = os.path.join(DATA_DIR, "imdb.parquet")

def get_imdb_data():
    # 1. Ja fails jau saglabāts lokāli, ielādējam uzreiz no diska
    if os.path.exists(DATA_PATH):
        print("Ielādē datus no lokālā faila...")
        df = pd.read_parquet(DATA_PATH)
    else:
        # 2. Tikai pirmajā reizē novelkam no interneta un saglabājam
        print("Lejupielādē IMDB datu kopu (notiek tikai vienreiz)...")
        from datasets import load_dataset  # vajadzīgs tikai lejupielādei

        dataset = load_dataset("stanfordnlp/imdb")

        train_df = pd.DataFrame({
            "split": "train",
            "text": dataset["train"]["text"],
            "label": dataset["train"]["label"]
        })
        test_df = pd.DataFrame({
            "split": "test",
            "text": dataset["test"]["text"],
            "label": dataset["test"]["label"]
        })

        df = pd.concat([train_df, test_df], ignore_index=True)
        os.makedirs(DATA_DIR, exist_ok=True)
        df.to_parquet(DATA_PATH, index=False)
        print(f"Dati saglabāti: {DATA_PATH}")

    train = df[df["split"] == "train"]
    test = df[df["split"] == "test"]

    return (
        train["text"].tolist(),
        train["label"].tolist(),
        test["text"].tolist(),
        test["label"].tolist(),
    )

if __name__ == "__main__":
    train_texts, train_labels, test_texts, test_labels = get_imdb_data()
    print(f"Gatavs! Treniņam: {len(train_texts)}, Testam: {len(test_texts)}")

    # Daži nejauši treniņa piemēri (dati sakārtoti pēc klases, tāpēc neņemam pirmos)
    print("=== Datu paraugs ===")
    for nr, i in enumerate(random.sample(range(len(train_texts)), 3), start=1):
        klase = "POZITĪVA (1)" if train_labels[i] == 1 else "NEGATĪVA (0)"
        # Saīsinām garu tekstu līdz 250 simboliem, lai pārskatāmi izskatās konsolē
        fragments = train_texts[i][:250].replace("\n", " ")
        print(f"[{nr}] Klase: {klase}")
        print(f"    Teksts: {fragments}...")
        print("-" * 60)
