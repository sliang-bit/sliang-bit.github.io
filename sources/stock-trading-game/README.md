# Simulated Stock Trading Game

A desktop game, written in Python, that lets you practise daily stock trading on real historical prices. Each round drops you at a random point in the history of a random stock. You read the candlestick chart, decide whether to buy, hold, sell or stay out, and move on to the next day.

![Start page with the three game modes and the ranking board](Final/materials/Mainpage_Ins.png)

## Features

- **Three ways to play:** alone, against an AI, or against a friend on the same computer.
- **Real market data:** daily prices for ten Shanghai-listed stocks, from January 2010 to November 2024.
- **Candlestick chart:** green for days that closed up, red for days that closed down, with the day's open, close, high, low, change and volume beside it.
- **Three AI opponents:** Easy, Medium and Hard (see [How the AI decides](#how-the-ai-decides)).
- **Ranking board:** keeps the ten best one-player results.
- **Adjustable rounds:** choose how long a round lasts and how many days the chart shows.
- **Built-in instructions:** a help page for each mode, opened with the "i" button on the start page.

## Getting started

You need Python 3 and three packages.

1. Install the packages:

   ```
   pip install cmu-graphics pandas openpyxl
   ```

2. Add the price files, which are not included in this repository (see [Price files](#price-files)).

3. Start the game from the project folder:

   ```
   python Final/src.py
   ```

4. The window opens at 1540 × 800. If part of it is off your screen, maximise it.

On a Mac, use `pip3` and `python3` if `pip` and `python` are not found. Please do not rename or remove anything in `materials`.

## Price files

The original game uses daily prices for ten Shanghai-listed stocks. That data came from a third party, so it is not republished here. To run the game, put ten Excel files named `1.xlsx` to `10.xlsx` in `Final/materials`. In each file:

- The first row holds the stock code in the first cell and nothing else.
- Every later row is one trading day, oldest first, with no header: date, open, high, low, close, volume, amount.

## How to play

Everything is controlled with the mouse.

| Your position | Your choices each day |
| --- | --- |
| Not holding the stock | **Buy**, or **Keep Not Holding** |
| Holding the stock | **Sell**, or **Keep Holding** |

- After you choose, the game moves to the next day. In two-player mode, it moves on once both players have chosen.
- You trade at the day's closing price. While you hold the stock, each following day's percentage change is added to your total revenue. There are no trading fees.
- When the days run out, the round ends and you see your result. The highest total revenue wins.
- Use the exit button to return to the start page at any time.

![One-player mode, with the chart on the left and the trading panel on the right](Final/materials/Single_Ins.png)

### Settings

| Setting | Range | Default |
| --- | --- | --- |
| Duration of the game | 20 to 100 days | 50 |
| Days shown on the chart | 10 to 50 days | 20 |

The days on the chart count towards the duration, so the default gives you 30 days to trade. The duration always stays at least one day longer than the chart. The settings page can also clear the ranking board.

## How the AI decides

| Level | Behaviour |
| --- | --- |
| Easy | Picks at random every day |
| Medium | Picks at random on about half of the days, and checks its pattern rules on the rest |
| Hard | Picks at random on about a third of the days, and checks its pattern rules on the rest |

The rules look for classic chart signals, such as a ten-day climb or slide of 12% or more backed by trading volume, a sharp three-day fall that may bounce, or a sharp three-day rise that may be running out.

## Project structure

```
README.md
Final/
  src.py            the whole game
  materials/        images, your price files (1.xlsx to 10.xlsx) and the ranking board file
  video-demo.txt    link to a video demo
```

## Built with

Python, [CMU Graphics](https://academy.cs.cmu.edu/desktop) for the interface, and pandas for loading the price data.

Made by Sihan Liang as a term project in 2024.
