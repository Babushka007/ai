# IMDB sentimenta klasifikators

Programma pēc angļu valodā rakstītas filmas atsauksmes nosaka, vai tā ir
pozitīva (1) vai negatīva (0). Uzdevuma apraksts: [UZDEVUMS.md](../UZDEVUMS.md).

## Uzstādīšana

Vajag Python 3 un šīs bibliotēkas:

```powershell
pip install datasets scikit-learn matplotlib pandas pyarrow joblib wordcloud
```

Mapei jāatrodas blakus failam `load_data.py` (`imdb/load_data.py`), jo skripti
datus ielādē ar to. Pirmajā reizē dati tiek lejupielādēti no interneta un
saglabāti failā `imdb/data/imdb.parquet`.

## Palaišana

No repozitorija saknes, šādā secībā:

```powershell
python imdb/eduards/baseline.py      # neobligāts: tikai bāzes modelis
python imdb/eduards/experiments.py   # eksperimenti un labākais modelis
python imdb/eduards/report.py        # obligātie grafiki un kļūdu analīze
python imdb/eduards/extras.py        # papildu grafiki un HTML atskaite
python imdb/eduards/predict.py       # savas atsauksmes pārbaude
```

- `experiments.py` ir jāpalaiž vispirms: pārējie skripti (izņemot `baseline.py`)
  lieto tā saglabāto `model.joblib`. Krosvalidācija var ilgt vairākas minūtes.
- HTML atskaite atsaucas uz PNG failiem mapē `report/`. Mainoties tikai attēliem,
  pietiek pārlādēt lapu. Teksta "rentgenu" HTML failā atjauno `extras.py`.
- `predict.py` gaida atsauksmi angļu valodā; tukša rinda beidz darbu.

Ja konsolē latviešu burti nav redzami, pirms palaišanas izpildi:

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

## Faili

| Fails | Nozīme |
|---|---|
| `baseline.py` | Teksta attīrīšana un bāzes modelis (TF-IDF + loģistiskā regresija) |
| `nbsvm.py` | NB-SVM solis: pazīmes reizina ar Naive Bayes log-attiecībām |
| `experiments.py` | Variantu salīdzināšana, `C` izvēle, galīgā modeļa trenēšana |
| `report.py` | Top vārdi, kļūdu matrica, eksperimentu grafiki, kļūdu analīze |
| `extras.py` | Teksta "rentgens", pārliecība, ROC/PR, vārdu mākoņi, garuma analīze |
| `predict.py` | Interaktīva prognoze ar pārliecības procentu |
| `results.json` | Eksperimentu rezultāti (izveido `experiments.py`) |
| `model.joblib` | Uztrenētais modelis (izveido `experiments.py`, netiek likts Git) |
| `report/` | Attēli, `errors.md` un `highlight.html` |

## Kā apskatīt rezultātus

Atver `report/highlight.html` pārlūkā: tur ir visi grafiki un teksta "rentgens".
Pārsūtot atskaiti, sūti visu mapi `report/`, jo attēli ir atsevišķi faili.
Pārliecinātākās kļūdas ar noteicošajiem vārdiem ir failā `report/errors.md`.

## Vērtēšanas principi

- Varianti tiek salīdzināti ar validācijas daļu (20 % no treniņa kopas).
- Galīgais modelis un `C` tiek izvēlēti ar 5 daļu krosvalidāciju treniņa kopā.
- Testa kopa modeļu izvēlē netiek izmantota; ar to mēra galīgo rezultātu.

## Biežākās problēmas

| Problēma | Risinājums |
|---|---|
| `No module named 'load_data'` | Mapei jābūt `imdb/` apakšmapei, blakus `load_data.py` |
| `FileNotFoundError: model.joblib` vai `results.json` | Vispirms palaid `experiments.py` |
| `No module named 'wordcloud'` | `pip install wordcloud` |
| HTML atskaitē trūkst attēlu | Palaid `report.py` un `extras.py`; PNG failiem jābūt blakus HTML |
