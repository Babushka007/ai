# AI kursa projekti

## Iesniegtie darbi

Atjaunots 2026-12-10. Skaitlis — darba vērtējums punktos, **X** — iesniegts, vēl nav novērtēts,
**–** — nav iesniegts, tukšs lauks — darbs vēl nav uzdots.
Par ko atņemti punkti, jautājumi aizstāvēšanai un piezīmes (liekie faili, kas jāizlabo) ir sadaļā
[Vērtējumi](#vērtējumi) faila beigās.

| Students | Game of Life | Labirints | Tic-Tac-Toe | Blackjack | IMDB | Ceļa zīmes | Čūska |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [Ance](https://github.com/Babushka007/ai) | X | 1,0 | – | 1,0 | X | X | – |
| [Artūrs Krauklis](https://github.com/Krauklitis349-cloud/ai) | X | 0,6 | – | 1,0 | X | – | X |
| [Karlis](https://github.com/Shamejs/ai) | X | 0,7 | – | 1,0 | – | – | X |
| [Klāvs Barons-Kaupa](https://github.com/Klaavs451/ai) | X | 0,9 | X | 1,0 | X | X | X |
| [Undine Stafecka](https://github.com/undinestafecka1/ai) | X | 1,0 | X | 1,0 | – | – | – |
| [Valters](https://github.com/valt3rs/MI_kurss) | X | 0,7 | – | 0,9 | – | – | – |
| [Zane Goldmane](https://github.com/littlezany/ai) | X | 1,0 | X | 1,0 | X | X | X |
| [Žans Sulojevs](https://github.com/exploit123321/ai) | X | 1,0 | X | 1,0 | X | X | X |
| [Ņikita](https://github.com/nikadon54-pixel/ai) | – | – | – | – | – | – | – |

Ja tavs darbs ir gatavs, bet tabulā nav atzīmēts, iesūti to ar Pull Request.

## Darbi

- **Game of Life** — Konveja šūnu simulācija ar grafisko saskarni un paša izdomātiem papildinājumiem. [Noteikumi](game-of-life/RULES.md) · [Apraksts](game-of-life/README.md)
- **Labirints** — programma, kas nolasa labirintu no teksta faila, atrod un parāda ceļu no sākuma līdz mērķim. [Noteikumi](maze/RULES.md) · [Apraksts](maze/README.md)
- **Tic-Tac-Toe** — bots 15 × 15 laukumam: uzvar 5 simboli pēc kārtas, atklātne Swap2. [Noteikumi](tic-tac-toe/RULES.md) · [Apraksts](tic-tac-toe/README.md)
- **Blackjack** — bots, kas izvēlas likmi un gājienus un sacenšas turnīrā ar citiem botiem. [Noteikumi](blackjack/RULES.md) · [Apraksts](blackjack/README.md)
- **IMDB** — modelis, kas pēc filmas atsauksmes teksta nosaka, vai tā ir pozitīva vai negatīva. [Noteikumi](imdb/RULES.md) · [Apraksts](imdb/README.md)
- **Ceļa zīmes** — neironu tīkls, kas attēlā atpazīst vienu no 43 ceļa zīmju klasēm. [Noteikumi](signs/RULES.md) · [Apraksts](signs/README.md)
- **Čūska** — čūska, kas spēlē pati un mācās no atalgojuma (Q-learning) kartēs ar sienām. [Noteikumi](snake/RULES.md) · [Apraksts](snake/README.md)

## Jaunākā versija citā datorā

Ja strādā vairākos datoros, pirms darba otrā datorā ielādē jaunāko versiju no GitHub:

```
git fetch origin
git reset --hard origin/main
git clean -fd
```

Pēc šīm komandām mape būs tieši tāda pati kā `origin/main` GitHub.

**Uzmanību, šīs komandas neatgriezeniski izdzēš lokālās izmaiņas:**

- `git reset --hard` izdzēš visas nesaglabātās (ne-commit) izmaiņas failos, kas jau ir repozitorijā.
- `git reset --hard` izdzēš arī lokālos commit, kas nav aizsūtīti ar `git push`.
- `git clean -fd` izdzēš jaunus failus un mapes, kas vēl nav pievienoti ar `git add`, piemēram, tikko izveidotu `bot.py`.
- Faili, kas minēti `.gitignore` (dati mapē `data/`, `*.csv`, uztrenētie svari `*.pt` un `*.keras`, `.venv/`), paliek, jo `git clean` bez `-x` tos neaiztiek.

Pirms palaišanas pārbaudi, vai nekas netiks pazaudēts:

```
git status                  # nesaglabātās izmaiņas un jaunie faili
git log origin/main..HEAD   # lokālie commit, kas nav GitHub
git clean -nd               # ko izdzēstu git clean (neko nedzēš)
```

Ja kaut ko gribi paturēt, pirms aiziešanas no pirmā datora izpildi `git add`, `git commit` un `git push`,
vai arī noglabā izmaiņas ar `git stash -u` un vēlāk atjauno ar `git stash pop`.

<!-- vertejumi:sakums -->

## Vērtējumi

Novērtētajiem darbiem tabulā X vietā ir punkti. Iesniegts darbs dod 0,5 punktus, un vēl 0,1 par katru izpildīto
kritēriju (kritēriji ir zemāk). Ja punkti nav pilni, pie darba ir norādīts, par ko atņemts: to var izlabot un
iesūtīt ar Pull Request. Uz jautājumiem jāspēj atbildēt aizstāvēšanā, izskaidrojot savu darbu.

### Ance

**Labirints: 1,0**

Papildus: divu spēlētāju spēle ar LAN režīmu un rezultātu tabulu. Testi iziet.

Jautājumi:

1. Kāpēc BFS vienmēr atrod īsāko ceļu, bet DFS ne? Kartē `maze_25x41` BFS atrod 76 soļus, DFS 240.
2. Kāda datu struktūra ir BFS un kāda DFS? Kas mainītos, ja BFS rindu aizstātu ar sarakstu un `pop(0)`?
3. Kāda ir BFS sarežģītība atkarībā no šūnu skaita?
4. Kartē `Ances labirints.txt` BFS un DFS atrod vienādu ceļu (202). Kāpēc tā var būt?
5. Ko nozīmē „apskatītās šūnas”, un kāpēc tas ir labāks salīdzinājums nekā laiks milisekundēs?

**Blackjack: 1,0**

Jautājumi:

1. Kā darbojas Hi-Lo skaitīšana? Kāda ir atšķirība starp tekošo un patieso skaitu, un kāpēc dala ar atlikušo kavu
   skaitu?
2. Likme aug kā 10 · 2^(TC−1), līdz 200. Kāpēc eksponenciāli? Kāds ir bankrota risks?
3. Kāpēc pie 16 pret 10 bots paliek, ja patiesais skaits ≥ 0, bet citādi velk?
4. Kāpēc `decide_action` atlikušās kavas rēķina no `len(history)`, nevis izmanto `decks_remaining`?
5. Kāpēc dubulto mīksto 19 pret 6? Vai tas ir pareizi, ja dīleris apstājas pie mīkstā 17?

### Artūrs Krauklis

**Labirints: 0,6**

Atņemts:

- L1 Kopīgais formāts, atrisina (−0,1): Nelasa `.txt` failus; karte ierakstīta kodā. Risināšanas algoritma nav.
- L3 Soļi un laiks (−0,1): Skaita tikai paša spēlētāja gājienus un laiku; algoritmu vai karšu salīdzinājuma nav.
- L4 Pats atrod kartes (−0,1)
- L5 Sava karte (−0,1): Kartes faila nav.

Jautājumi:

1. Kur tavā programmā ir algoritms, kas atrod ceļu? Ja tāda nav, kā tu to uzrakstītu?
2. Kā atrast īsāko ceļu līdz tuvākajai no 3 izejām?
3. Spēlē jāsavāc 4 atslēgas. Kāds ir meklēšanas stāvoklis, ja jāatrod īsākais ceļš ar visām atslēgām?
4. Kā tu nolasītu karti no `.txt` faila ar `#`, atstarpēm, `A` un `B`?

**Blackjack: 1,0**

Jautājumi:

1. No kurienes ir tava pamatstratēģijas tabula, un kāpēc tā dod labāko sagaidāmo vērtību?
2. Kā darbojas Hi-Lo, un kāpēc dala ar atlikušajām kavām?
3. Tava likme ir 50 jau pie patiesā skaita 1 un 200 pie 4. Kāds tad ir spēlētāja pārsvars?
4. Kāpēc tik agresīvas likmes palielina bankrota risku?
5. Tu dubulto mīksto 13–16 pret dīlera 3. Ko par to saka pamatstratēģija?

**Piezīmes**

Game of Life, IMDB un Čūska paņemti no Artūra repozitorija 2026-12-04 bez Pull Request: tie bija mapē
`tic-tac-toe/Arturs bez z/`. Tagad tie ir mapēs `game-of-life/Arturs/`, `imdb/Arturs/` un `snake/Arturs/`.

Tic-Tac-Toe: mapē `Arturs bez z/` ir tikai `gui.py`, identisks kopīgajam. Lai ieskaitītu darbu, jāiesūta savs `bot.py`.

Čūska: aģents trenēts ar paša pārveidotu vidi un citām kartēm (12 × 16 bez malu sienām, papildu `karte_4`), tāpēc
README rezultāti nav salīdzināmi. `agent.py` turnīrā darbojas, bet `train.py`, `live.py` un `test_snake.py` meklē
`karte_4` un ar kopīgo vidi nestrādā. Jāpārtrenē ar kopīgo `snake_env.py`.

### Kārlis

**Labirints: 0,7**

Atņemts:

- L1 Kopīgais formāts, atrisina (−0,1): Sākumu pazīst tikai kā `S/P/@`, mērķi kā `E/G/F/T`. `A` un `B` nepazīst, tāpēc neatver nevienu kursa karti: „neatpazīts simbols 'A'”.
- L4 Pats atrod kartes (−0,1): Meklē mapē `maze/` un `maps/`, bet visas kartes noraida (L1 dēļ): „Mapē nav atrasta derīga .txt karte”.
- L5 Sava karte (−0,1): Nav.

Jautājumi:

1. Kāpēc programma neatver nevienu kartes failu mapē `maze/`? Ko vajadzētu mainīt?
2. Kāda ir atšķirība starp Dijkstra un BFS šajā uzdevumā?
3. Kāda heiristika ir A*? Kāpēc tā nekad nepārvērtē attālumu, un kāpēc tas ir svarīgi?
4. Ko dara rinda `if cost != costs[current]: continue`?
5. Tavā DFS šūnai vecāku pieraksta, kad to ieliek stekā, nevis kad to izņem. Vai tas ir „īsts” DFS?

**Blackjack: 1,0**

Jautājumi:

1. Bots saucas `MonteCarloBot`. Kur kodā ir Montekarlo metode?
2. Kas ir indeksu spēles (`_count_deviation`)? Izskaidro vienu, piemēram, 15 pret 10 pie patiesā skaita ≥ 4.
3. Kāpēc likme ir ierobežota līdz 5 vienībām (50)?
4. Kāpēc `bot.py` ielādē citu failu caur `importlib`, nevis ar parastu `import`?

**Piezīmes**

Game of Life: fails `Game of life Kārlis.py` ir mapes `game-of-life/` saknē, nevis savā mapē `game-of-life/Karlis/`.

Čūska: aģents kartēs, kuru sienas tas atpazīst, iet pa iepriekš aprēķinātu Hamiltona ciklu (`cycle.py`), un Q tabulu
lieto tikai kā rezervi. Tā ir ar roku rakstīta stratēģija, ko noteikumi (4.1) aizliedz; aģentam jāmācās pašam.

### Klāvs Barons-Kaupa

**Labirints: 0,9**

Atņemts:

- L5 Sava karte (−0,1): Karte ir, bet ejas apzīmētas ar `.`, nevis atstarpi; noteikumi prasa savā kartē kopīgo formātu. Ances un Valtera programma to neatver.

Piezīme: `Klavs_maze_kopija.py` ir lieks fails (tas pats kods, atšķiras viena docstring rinda).

Jautājumi:

1. Kā darbojas divvirzienu BFS? Kāpēc tas parasti apskata mazāk šūnu nekā BFS?
2. Kā tu izvēlies satikšanās punktu, ja vienā slānī satiekas vairākas šūnas? Vai atrastais ceļš tad noteikti ir
   īsākais?
3. Kādu algoritmu izmanto `generate_maze`? Kāpēc pēc tā 3 % sienu nejauši nojauc?
4. Kāpēc DFS kartē ar cilpām atrod garāku ceļu?
5. Kāpēc savā kartē lietoji `.`, ja kopīgajā formātā eja ir atstarpe?

**Blackjack: 1,0**

Jautājumi:

1. Uzraksti Kellija formulu. Ko nozīmē `KELLY_FRACTION = 0.25`?
2. Aprēķini savu likmi pie patiesā skaita +4 un 1000 žetoniem.
3. Ko pārbauda `audit_public_shoe`? Kāpēc dispersijā ir reizinātājs (N − n)/(N − 1)?
4. Kāpēc „aizdomīgā” kurpē bots nedala un nedubulto? Vai turnīrā tas kādreiz notiek?
5. Kāpēc nedubulto 11 pret dūzi?

**Piezīmes**

Čūska: iesniegtas divas versijas, `snake/Klavs/Klavs_v1/` un `snake/Klavs/Klavs_v2/`, un turnīrā piedalās abas.
Jānorāda, kura ir galvenā, vai otra jāizņem.

### Undīne Stafecka

**Labirints: 1,0**

Bez parametriem atveras spēle ar kāmīti (ģenerēti līmeņi, atslēga sānu atzarā, vārti, enerģija).

Jautājumi:

1. Kāda heiristika ir tavā A*, un kāpēc A* šajos labirintos apskata gandrīz tikpat daudz šūnu kā BFS?
   Kartē `maze_201x301`: BFS 27 870, A* 26 781.
2. Kāpēc laikam ņem mediānu, nevis vienu mērījumu vai vidējo?
3. Kā spēlē atslēga tiek novietota sānu atzarā? Kā tu atrodi šūnu, kas nav uz galvenā ceļa?
4. Kāds algoritms ģenerē līmeņus (`generate_level`), un kāpēc labirints vienmēr ir sasniedzams?
5. Kāpēc DFS kartē `mana_maze.txt` apskata tikpat šūnu kā BFS?

**Blackjack: 1,0**

Jautājumi:

1. Kā `_dealer_outcomes` aprēķina dīlera beigu punktu varbūtības? Kāpēc rekursija ar `lru_cache`?
2. `_stand_value` atgriež uzvaras varbūtību, kur neizšķirts skaitās 0,5. Kā no tā iegūst EV?
3. Rekursijā kāršu sastāvs pēc katras izvilktās kārts nemainās. Kāds tas ir tuvinājums, un kad kļūda ir liela?
4. Kāpēc dīlera rekursija apstājas pēc 4 kārtīm, bet spēlētāja pēc 3? Ko tas maina?
5. Kāpēc dalīšanu izvēlas pēc tabulas, nevis pēc EV aprēķina?
6. Kā tavs bots ņem vērā, ka turnīrā dīleris pirms gājieniem nepārbauda Blackjack?

**Piezīmes**

Game of Life: liekie faili `Thumbs.db` un divi `.webp` attēli; programma tos tieši nepiemin.

### Valters

**Labirints: 0,7**

Atņemts:

- L3 Soļi un laiks (−0,1): Salīdzina soļus un apmeklētās šūnas, bet laiku nemēra.
- L4 Pats atrod kartes (−0,1): Karte jāatver ar „Browse” vai jānorāda komandrindā.
- L5 Sava karte (−0,1): Kartes faila nav; ir tikai kodā iebūvēts labirints.

Piezīme: `numpy` un `matplotlib` nav pievienoti `maze/requirements.txt`.

Jautājumi:

1. Pastāsti par strupceļu aizpildīšanu (dead-end filling). Kad tā atrod tieši vienu ceļu, un kad paliek vairāki?
2. Kad sienas sekošana (kreisās rokas likums) nestrādā?
3. Kāds ir Trémaux noteikums? Kāpēc tava versija dažās kartēs ceļu neatrod?
4. Kāda ir atšķirība starp plūdu aizpildīšanu un BFS?
5. Kā tu salīdzinātu algoritmus pēc laika, nevis tikai pēc soļiem?

**Blackjack: 0,9**

Atņemts:

- B5 Kārtīga mape (−0,1): Lieks `final bot.py` (cits funkciju formāts). README apraksta failu `blackjack_bot.py`, kura nav, un 6 kavas.

Jautājumi:

1. Kā `StrategyTrainer` izvēlas profilu? Kāpēc ir atsevišķas apmācības un validācijas sēklas?
2. Kāpēc profilu pieņem tikai tad, ja 95 % intervāla apakšējā robeža ir virs 0? Vai 1,96 ir pareizs reizinātājs,
   ja ir tikai 4 validācijas sēklas?
3. Apmācības simulācija lieto 6 kavu kurpi, turnīrs 4. Kā tas ietekmē rezultātu?
4. Kāpēc likme ir ne vairāk kā 3 vienības (30)? Ko tas dod salīdzinājumā ar agresīvākiem botiem?
5. Izskaidro 16 pret 10 novirzi. Kāpēc tā atkarīga no patiesā skaita?

### Zane Goldmane

**Labirints: 1,0**

Piezīme: animācijai vajag `seaborn`, kas ir `Zane/requirements.txt`, bet ne kopīgajā `maze/requirements.txt`.

Jautājumi:

1. Kā darbojas BFS, un kāpēc tas atrod īsāko ceļu?
2. Kā no BFS rezultāta atjauno pašu ceļu?
3. No kā ir atkarīgs risināšanas laiks? Kāpēc `maze_201x301` ir daudz lēnāks par `maze_25x41`?
4. Kāpēc izvēlējies tikai vienu algoritmu? Kurš otrs būtu interesants salīdzinājumam?
5. Kā `discover_maze_files` atrod kartes arī apakšmapēs, un kā tas atšķir karti no cita `.txt` faila?

**Blackjack: 1,0**

Jautājumi:

1. Kā darbojas Montekarlo novērtējums `_action_values`? Cik simulāciju, un kāda ir EV standartkļūda?
2. Kāpēc simulācijā izlaiž gadījumus, kad dīlerim ir Blackjack? Vai tas atbilst šim turnīram?
3. Kāpēc gadījumu skaitļu sēkla ir atkarīga no kurpes sastāva un rokas?
4. Kodā ir Q-mācīšanās, bet turnīrā `use_learning=False`. Kāpēc? Kā darbotos `_update_q`?
5. Tava likme ir `bankroll · pārsvars / 1,3` ar robežu bankroll/10. Tā ir Kellija formula. Kāpēc pie patiesā
   skaita +5 likme ir tikai 17?

### Žans Sulojevs

**Labirints: 1,0**

Jautājumi:

1. Kāda ir atšķirība starp A* un Greedy? Kāpēc Greedy dažreiz atrod garāku ceļu?
2. Kāpēc A* šajās kartēs gandrīz neietaupa apmeklētās šūnas salīdzinājumā ar BFS, bet ir lēnāks laikā?
3. Karte glabāta kā viendimensijas masīvs ar `stride`. Kā no indeksa iegūst rindu un kolonnu, un kāpēc tas ir ātrāk?
4. Kāpēc laiku mēra vairākas reizes un ņem labāko rezultātu?
5. Kāpēc kaudzē „jaunākais elements uzvar” neizšķirta gadījumā? Kā tas ietekmē Greedy?

**Blackjack: 1,0**

Jautājumi:

1. Kā tu aprēķini dīlera beigu punktu sadalījumu no kurpes sastāva?
2. README apraksta tuvinājumu: pirmā kārts precīzi, tālāk „ar atlikšanu”. Kāpēc tā, un kā tu pārbaudīji kļūdu?
3. Kā novērtē nākamās partijas pārsvaru pirms likmes? Kāpēc likme nav lielāka par bankroll/4?
4. Stāvākas likmju kāpnes dod lielāku vidējo rezultātu, bet mediāna krīt zem 1000. Izskaidro atšķirību starp vidējo
   un mediānu.
5. Pāru mērījumā gājienu ieguvums bija 0,19 ± 0,22 procentpunkti. Ko nozīmē „nav droši izmērīts”?
6. Kāpēc 11 pret 10 pilnā kurpē nedubulto, lai gan pamatstratēģija to dara?

**Piezīmes**

Visi darbi iesniegti ar Pull Request #35–#41 un apvienoti ar `main` 2026-12-04. Agrāk iesniegtā spēle
Pocket Party (PR #6) no repozitorija ir izņemta.

### Kritēriji

#### Labirints (`maze/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| L1 | Nolasa kopīgo formātu (`#`, atstarpe, `A`, `B`) un atrisina kursa kartes | 0,1 |
| L2 | Vizuāli parāda karti un risinājumu (ceļu vai kustību) | 0,1 |
| L3 | Salīdzina soļu skaitu **un** laiku dažādiem algoritmiem vai kartēm | 0,1 |
| L4 | Pats atrod kursa biedru `.txt` kartes mapē `maze/` | 0,1 |
| L5 | Sava karte mapē `maze/`, kopīgajā formātā | 0,1 |

#### Tic-Tac-Toe (`tic-tac-toe/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| T1 | `tic-tac-toe/<vārds>/bot.py` ar `BOT_NAME` un visām 4 funkcijām; importējot nekas nepalaižas, nav `input()` | 0,1 |
| T2 | `get_move` vienmēr atgriež brīvu rūtiņu laukumā un nemaina `board` | 0,1 |
| T3 | `swap2_propose`, `swap2_respond`, `swap2_final_choice` atgriež noteikumos prasīto formātu | 0,1 |
| T4 | Ievēro laika limitu 1 s (lielākais izmērītais laiks zem 0,5 s) | 0,1 |
| T5 | Spēlējams: turnīrā un pret cilvēku nospēlē pilnas partijas bez tehniskiem zaudējumiem | 0,1 |

#### Blackjack (`blackjack/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| B1 | `blackjack/<vārds>/bot.py` ar `BOT_NAME`, `place_bet`, `decide_action`; tikai standarta bibliotēka; importējot nekas netiek rēķināts | 0,1 |
| B2 | `place_bet` vienmēr atgriež `int` robežās 10–`min(200, bankroll)` | 0,1 |
| B3 | `decide_action` atgriež tikai atļautas darbības un nemet kļūdas | 0,1 |
| B4 | Ievēro laika limitu 0,5 s (lielākais izmērītais laiks zem 0,25 s) | 0,1 |
| B5 | Kārtīga mape: nav lieku failu, apraksts atbilst kodam | 0,1 |

#### IMDB (`imdb/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| I1 | Teksta attīrīšana un bāzes modelis; *accuracy* un *F1* testa kopā | 0,1 |
| I2 | Vismaz 3 eksperimenti (n-grammas, vārdnīca, stop-vārdi, cits klasifikators), rezultāti pierakstīti | 0,1 |
| I3 | Interaktīva pārbaude ar `predict_proba` un 3 pārliecinātākās kļūdas izskaidrotas | 0,1 |
| I4 | Obligātie grafiki: 15 + 15 svarīgākie vārdi, kļūdu matrica, eksperimentu salīdzinājums | 0,1 |
| I5 | Palaižams; datu kopa nav repozitorijā; atskaite iesniegta | 0,1 |

#### Ceļa zīmes (`signs/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| S1 | `live.py` bez slēdžiem atver logu: līknes, epoha, ≥ 9 zīmes ar rāmīšiem; darbs beidzas 1–2 minūtēs | 0,1 |
| S2 | Savs CNN no nulles; `split_train_val`, `seed=42`; testa kopa tikai gala vērtējumam | 0,1 |
| S3 | ≥ 3 eksperimenti tabulā; testa *accuracy* un *macro F1*; 3 kļūdas izskaidrotas | 0,1 |
| S4 | `report/report.html` ģenerē programma: līknes, minēšanas režģis, 43 × 43 matrica, *feature maps*; numuri, satura rādītājs, relatīvi ceļi | 0,1 |
| S5 | Testa precizitāte ≥ 95 %; iesniegšanas struktūra (README ar saiti, `train.py`, `evaluate.py`, nav svaru un datu) | 0,1 |

#### Čūska (`snake/RULES.md`)

| # | Kritērijs | Punkti |
|---|---|:---:|
| C1 | Aģents mācās ar Q tabulu; nav BFS vai ar roku rakstītas stratēģijas; kopīgā `snake_env.py` nav mainīta | 0,1 |
| C2 | `agent.py`: `AGENT_NAME`, `act(view)`, zem 0,05 s; importējot netrenē; `q_table.json` blakus | 0,1 |
| C3 | `live.py`: laukums, mācīšanās līkne, spēles numurs, ε, labākais rezultāts, ātruma maiņa, kartes izvēle | 0,1 |
| C4 | ≥ 3 uzlabojumi, salīdzinājums ar nejaušo aģentu, sava karte un pārnese uz to | 0,1 |
| C5 | `report/report.html` ar 5 atskaitēm (līkne, pirms/pēc, salīdzinājums, nāves iemesli, siltumkarte) | 0,1 |

<!-- vertejumi:beigas -->
