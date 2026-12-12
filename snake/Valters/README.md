# Valters — Čūska, kas mācās

Šis risinājums izmanto tabulas Q-learning aģentu ar kopīgajām `basic_features`
pazīmēm. Treniņš lieto `seed=42`, maksimāli 5000 epizodes un atsevišķi
treniņa/turnīra sēklu apstākļus.

## Palaišana

No repozitorija saknes:

```powershell
python snake/Valters/live.py
python snake/Valters/train.py
```

`live.py` automātiski sāk treniņu ar režīmu Turbo, bet kombinē ar Tkinter
intervāliem, lai grafika nevarētu vienmērā mazināt treniņa ātrumu.

Pēc `train.py` palaišanas tiek izveidota `q_table.json`. `agent.py` to ielādē
importa laikā un turnīra laikā veic tikai greidzas darbības — tas netrenējas.

## Ātruma režīmi

- **Lēni** — soli pa solim, piemērots čūskas kustības un Q izvēles vērošanai.
- **Ātri** — vairākas spēles starp loga atjauninājumiem.
- **Turbo** — treniņš prioritāri, laukums atjauninās tikai pēc īsiem laika
  intervāliem.

## Pilnā treniņa rezultāts

Pilnais treniņš veikts 30000 spēlēs uz `karte_1`, `karte_2` un `karte_3`.
Pēdējā 1000 spēļu grupā vidējais rezultāts bija 12,11 āboli; labākais
rezultāts treniņā bija 47 āboli. Saglabāti 256 dažādi Q stāvokļi.

## Eksperimentu salīdzinājums

| Eksperiments | Uzlabojums | Pēdējā 100 spēļu vidējais | Labākais |
|---|---|---:|---:|
| E1 | Bāze: karte_1, α=0.12, γ=0.95 | 16.19 | 44 |
| E2 | Lēnāka ε samazināšana | 19.17 | 49 |
| E3 | Treniņš uz karte_1, karte_2 un karte_3 | 11.87 | 42 |
| E4 | Vairāku karšu treniņš ar α=0.10, γ=0.90 | 9.51 | 40 |

## Turnīra novērtējums

20 spēles ar sēklām 42–61 uz katras kartes:

| Aģents | karte_1 | karte_2 | karte_3 | mana karte |
|---|---:|---:|---:|---:|
| Nejaušais | 0.00 | 0.00 | 0.05 | 0.00 |
| Bāzes E1 | 9.40 | 2.55 | 1.45 | 0.30 |
| Labākais Q aģents | 17.75 | 13.05 | 7.10 | 1.20 |

Labākais Q aģents uz savai personīgajai `karte.txt` sasniedza 1.20 ābolus
vidēji 20 spēlēs, ko tas trenējot neredzēja.

## Vizuālā atskaite

[Atvērt pilno HTML atskaiti](report/report.html).

Atskaitei ir piecas sadaļas: mācīšanās līkne, pirms/pēc stāvokļi, aģentu
salīdzinājums, nāves iemesli un siltumkarte.
