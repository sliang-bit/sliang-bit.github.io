# Simulated Stock Trading Game

A desktop game, written in Python, that lets you practise daily stock trading on real past prices. You get a random stretch of a random stock, read the chart, and choose each day whether to own the stock. You can play alone, against an AI, or against a friend.

**[Play it in your browser](https://sliang-bit.github.io/projects/stock-trading-game/play/)**, with nothing to install. The browser version uses simulated prices.

![One-player mode, with candlesticks and volume on the left and the trading panel on the right](Final_pygame/materials/Single_Ins.png)

This folder holds:

| Folder | Version | Built with |
| --- | --- | --- |
| [`Final_pygame/`](Final_pygame) | **Version 2 (2026).** New AI opponents, a backtest, more charts and keyboard play | pygame-ce |
| [`web/`](web) | What turns version 2 into the browser version | Pyodide |
| [`Final/`](Final) | The original (2024), a term project | CMU Graphics |

[`EXPLANATION.md`](Final_pygame/EXPLANATION.md) has everything that changed, how the AIs decide, and the full test results.

## Run version 2 on your computer

You need Python 3.10 or newer.

1. Install the packages:

   ```
   pip install -r Final_pygame/requirements.txt
   ```

2. Add the price files, which are not included in this repository (see [Price files](#price-files)).

3. Start the game:

   ```
   python Final_pygame/src.py
   ```

On a Mac, use `pip3` and `python3` if `pip` and `python` are not found. Please do not rename or remove anything in `materials`.

## Price files

The game was built with daily prices for ten Shanghai-listed stocks. They came from a stock market API that allows personal use only, so they are not republished here. To run the game, put ten Excel files named `1.xlsx` to `10.xlsx` in `Final_pygame/materials`. In each file:

- The first row holds the stock code in the first cell and nothing else.
- Every later row is one trading day, oldest first, with no header: date, open, high, low, close, volume, amount.

The backtest results below come from the original price files, so other data will give other numbers.

## How to play

You trade at the day's closing price. While you own the stock, each following day's change in % is added to your total revenue. There are no fees. With an opponent, both sides trade the same stock on the same days, and the higher total wins.

| | Buy | Sell | Hold (keep your position) |
| --- | --- | --- | --- |
| One Player, against an AI, and Player 1 | B | S | H |
| Player 2 | 0 | 1 | 2 |

The mouse works too. A round has 20 to 100 days (50 by default), and 10 to 50 of them are on the chart (20 by default).

## The AI opponents

| Level | Strategy | Wins in the backtest |
| --- | --- | --- |
| Easy | Trend chaser: owns the stock while it is above its 10-day average | 46% |
| Medium | Bargain hunter: buys when the stock looks oversold, and protects a big lead by copying the player | 60% |
| Hard | A small regression model, trained on rounds that end before 2019, which protects even a modest lead | 71% |

Run the backtest yourself with `python Final_pygame/backtest.py`. It plays every round that the default settings allow against five simulated players.

## Files in version 2

```
Final_pygame/
  src.py             the screens and the main loop
  drawing.py         drawing helpers on top of pygame-ce
  game_rules.py      price data, rounds and the ranking board
  ai_strategies.py   the three AI opponents
  indicators.py      RSI and MACD
  backtest.py        measures how often each AI wins
  EXPLANATION.md     what changed, how the AIs work, and test results
  materials/         images, and your price files
```

## The browser version

`web/` runs the same game files in a web page. `simulate_prices.py` makes the invented prices, `web_main.py` replaces the main loop, and `build_web.py` packs everything into one file:

```
python web/build_web.py ../../projects/stock-trading-game/play
```

## The original

To run the original instead, put the price files in `Final/materials`, then use `pip install cmu-graphics pandas openpyxl` and `python Final/src.py`.

Made by Sihan Liang. The game is for practice and fun, and is not investment advice.
