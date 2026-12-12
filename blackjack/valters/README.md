# Valters Blackjack Bot

`bot.py` contains the tournament bot and a Tkinter blackjack simulator. The
tournament imports `BOT_NAME`, `place_bet`, and `decide_action`; importing the
module does not start the simulator or run strategy training.

## Run the simulator

From the repository root:

```powershell
python blackjack\valters\bot.py
```

The simulator plays automatically and lets you set the starting bankroll and
play speed. Strategy simulations run in the background.

## Tournament interface

- `place_bet(bankroll, history, decks_remaining)` returns a whole-number bet.
- `decide_action(hand, dealer_upcard, history, can_double, can_split)` returns
  `HIT`, `STAND`, `DOUBLE`, or `SPLIT`.

The bot uses only Python's standard library. Tournament play skips bots whose
bankroll is below the $10 minimum bet.

## Local data

The simulator stores its play statistics and selected strategy under
`Path.home() / ".valters_blackjack"` rather than in this submission folder.
These generated files are local state and should not be committed.

## Tests

Run from the repository root:

```powershell
python -m unittest discover -s blackjack\valters -p "test_*.py" -v
```
