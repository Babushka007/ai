# labirints

## 1. Mērķis

Izveidot programmu, kas nolasa labirintu no teksta faila, atrod ceļu no sākuma līdz mērķim un parāda to vizuāli.

## 2. Prasības

1. Programma atrisina labirintu.
2. Atrisinājumu parāda vizuāli, piemēram (bet ne obligāti), kā PacMan.
3. Programma salīdzina soļu skaitu un laikus, piemēram, dažādiem algoritmiem vai kartēm.
4. Programma strādā ar dažādām kartēm. Katrs izveido arī savu karti.
5. Programma automātiski atrod kursa biedru kartes (`.txt` failus savā mapē).

## 3. Kartes formāts

Karte ir teksta fails `.txt`. Drošākais variants, ko saprot visas programmas, kas lasa kartes:

| Simbols | Nozīme |
|---|---|
| `#` | siena |
| atstarpe | eja |
| `A` | sākums (tieši viens) |
| `B` | mērķis (tieši viens) |

- Visām rindām ir vienāds garums (taisnstūris).
- Daļa programmu saprot arī citus apzīmējumus (piemēram, `X` sienai, `.` ejai, `S` sākumam, `E` mērķim), taču savā
  kartē lieto tabulā dotos, lai to varētu atvērt visi.

## 4. Iesniegšana

Ar Pull Request mapē `maze/`:

- programma `JusuVards_maze.py`;
- sava karte `.txt` failā;
- ja vajadzīgas papildu bibliotēkas, pievieno tās failam `maze/requirements.txt`.
