# Tic-Tac-Toe botu turnīrs (15 × 15, Swap2)

Noteikumi un bota specifikācija: [RULES.md](RULES.md).

Turnīrs atrod botus pēc ceļa `tic-tac-toe/<mape>/bot.py`. Dziļākas mapes netiek pārbaudītas. Ja failā trūkst kādas
obligātās funkcijas, bots tiek izlaists, un konsolē parādās iemesls.

## Faili

| Fails | Nozīme |
|---|---|
| `main.py` | Turnīrs |
| `gui.py` | Spēle pret botu: var izvēlēties standarta, vieglo vai gudro botu un to, kurš sāk |
| `bot.py`, `bot_easy.py`, `bot_smart.py` | Boti, ko lieto `gui.py` (turnīrā nepiedalās) |
| `test_game.py` | Testi failam `bot.py` |
| `Test1` – `Test4` | Testa boti |
