# Valters — GTSRB ceļa zīmju atpazīšana

Paša veidots CNN no nulles, 43 klases. Dati tiek dalīti pa zīmju sērijām
(`seed=42`); testa kopa izmantota tikai gala vērtējumam. Attēli pārveidoti uz
32×32 pikseļiem, izgriežot ROI un normalizējot pēc treniņa kopas RGB statistikas.

## Validācijas eksperimenti

| Eksperiments | Izmaiņa | Labākā validācijas accuracy |
|---|---|---:|
| E1 | Bāzes CNN — 2 konvolūciju bloki, pilns attēls | 75.59% |
| E2 | + BatchNorm — normalizācija pēc konvolūcijām | 87.66% |
| E3 | + dziļāks CNN — 3 bloki, 3 konvolūciju slāņi | 94.73% |
| E4 | + ROI izgriešana — izmanto anotēto zīmes apgabalu | 96.85% |
| E5 | + Dropout — Dropout mazina pārmācīšanos | 97.89% |
| E6 | + augmentācija — neliels pagrieziens, mērogs un gaišums; bez spoguļošanas | 98.05% |
| E7 | + klašu svari — retāko klašu kļūdām lielāks svars | 97.92% |

Izvēlēts eksperiments **{'depth': 3, 'roi': True, 'batch_norm': True, 'dropout': 0.3, 'augment': True, 'batch_size': 128}**; labākā validācijas
accuracy 98.97% (15. epoha).
Testa rezultāti netika izmantoti modeļa vai parametru izvēlei.

## Gala testa rezultāts

- **Accuracy:** 98.95%
- **Macro F1:** 0.9866
- **Pārmācīšanās:** šajā treniņā nav skaidras divu secīgu epohu pārmācīšanās pazīmes.

## Trīs pārliecinātākās kļūdas

1. `Test/06960.png`: Iebraukt aizliegts → Galvenais ceļš, pārliecība 100.0%. Patiesā klase ir “Iebraukt aizliegts”, bet modelis ar 102/255 spilgtumu un 72/255 kontrastu izvēlējās “Galvenais ceļš”. Redzamās formas un krāsas, visticamāk, līdzinās prognozētās klases pazīmēm.
2. `Test/02494.png`: 50 km/h → 30 km/h, pārliecība 100.0%. Patiesā klase ir “50 km/h”, bet modelis ar 46/255 spilgtumu un 16/255 kontrastu izvēlējās “30 km/h”. Abas ir apaļas ātruma ierobežojuma zīmes; mazais cipars ir izšķirošā pazīme.
3. `Test/07330.png`: 100 km/h → 120 km/h, pārliecība 100.0%. Patiesā klase ir “100 km/h”, bet modelis ar 89/255 spilgtumu un 74/255 kontrastu izvēlējās “120 km/h”. Abas ir apaļas ātruma ierobežojuma zīmes; mazais cipars ir izšķirošā pazīme.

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
