# AI kursa projekti

## Iesniegtie darbi

Atjaunots 2026-12-04 13:58. **X** — darbs ir iesniegts, **–** — nav iesniegts,
tukšs lauks — darbs vēl nav uzdots.
Tabula rāda tikai to, vai darbs ir iesniegts, nevis tā vērtējumu.
Piezīmēs zem tabulas norādīti arī liekie faili un tas, kas vēl jāizlabo.

| Students | Game of Life | Labirints | Tic-Tac-Toe | Blackjack | IMDB | Ceļa zīmes | Čūska |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [Anete / Ance](https://github.com/Babushka007/ai) | X ³ | X | – | X ⁴ | X | – | – |
| [Artūrs Krauklis](https://github.com/Krauklitis349-cloud/ai) | – | X | – ⁵ | X | – | – | – |
| [Karlis](https://github.com/Shamejs/ai) | – | X | – | – ¹ | – | – | – |
| [Klāvs Barons-Kaupa](https://github.com/Klaavs451/ai) | – | X | X | X | – | – | – |
| [Undine Stafecka](https://github.com/undinestafecka1/ai) | X ⁶ | X | X | X | – | – | – |
| [Valters](https://github.com/valt3rs/MI_kurss) | X | X | – | X ⁷ | – | – | – |
| [Zane Goldmane](https://github.com/littlezany/ai) | X ⁸ | X | X ⁹ | X ¹⁰ | X | – | – |
| [Žans Sulojevs](https://github.com/exploit123321/ai) ² | X | X | X | X | X | X | X |
| [Ņikita](https://github.com/nikadon54-pixel/ai) | – | – | – | – | – | – | – |

¹ Fails [`MonteCarloBot.py`](blackjack/Karlis/MonteCarloBot.py) ir pievienots, bet ir tukšs (0 baitu).
Lai ieskaitītu darbu, jāiesūta bota kods failā `bot.py`.

² Visi darbi iesniegti ar Pull Request #35–#41 un apvienoti ar `main` 2026-12-04.
Katrs darbs ir savā mapē `<darbs>/zans_sulojevs/`. Agrāk iesniegtā spēle Pocket Party (PR #6) no repozitorija ir izņemta.

³ Liekie faili: `23_10_py` un `test_23_10_py.py` (intervālu uzdevums, nevis Game of Life).

⁴ Lieks fails: `AnceBlack/RULES.md`, veca kopija no kopīgajiem noteikumiem.

⁵ Mapē `Arturs bez z/` ir tikai `gui.py`, identisks kopīgajam. Lai ieskaitītu darbu, jāiesūta savs `bot.py`.

⁶ Liekie faili: `Thumbs.db` un divi `.webp` attēli; programma tos tieši nepiemin.

⁷ Lieks fails: `final bot.py` (cits funkciju formāts, turnīrs to nelieto).

⁸ Liekie faili: `__pycache__/` un mape `zane/blackjack/` (Artūra Blackjack; nav Game of Life).

⁹ Mapē `Zane G/` ir arī `RULES.py`: tā ir cita bota versija, nevis noteikumi. Turnīrs lieto tikai `bot.py`.

¹⁰ Blackjack darbs ir mapē `zanylegoat/`. Lieka mape: `zanylegoat/__pycache__/`.

Ja tavs darbs ir gatavs, bet tabulā nav atzīmēts, iesūti to ar Pull Request.

## Darbi

- **Game of Life** — Konveja šūnu simulācija ar grafisko saskarni un paša izdomātiem papildinājumiem. [Noteikumi](game-of-life/RULES.md) · [Apraksts](game-of-life/README.md)
- **Labirints** — programma, kas nolasa labirintu no teksta faila, atrod un parāda ceļu no sākuma līdz mērķim. [Noteikumi](maze/RULES.md) · [Apraksts](maze/README.md)
- **Tic-Tac-Toe** — bots 15 × 15 laukumam: uzvar 5 simboli pēc kārtas, atklātne Swap2. [Noteikumi](tic-tac-toe/RULES.md) · [Apraksts](tic-tac-toe/README.md)
- **Blackjack** — bots, kas izvēlas likmi un gājienus un sacenšas turnīrā ar citiem botiem. [Noteikumi](blackjack/RULES.md) · [Apraksts](blackjack/README.md)
- **IMDB** — modelis, kas pēc filmas atsauksmes teksta nosaka, vai tā ir pozitīva vai negatīva. [Noteikumi](imdb/RULES.md) · [Apraksts](imdb/README.md)
- **Ceļa zīmes** — neironu tīkls, kas attēlā atpazīst vienu no 43 ceļa zīmju klasēm. [Noteikumi](signs/RULES.md) · [Apraksts](signs/README.md)
- **Čūska** — čūska, kas spēlē pati un mācās no atalgojuma (Q-learning) kartēs ar sienām. [Noteikumi](snake/RULES.md) · [Apraksts](snake/README.md)
