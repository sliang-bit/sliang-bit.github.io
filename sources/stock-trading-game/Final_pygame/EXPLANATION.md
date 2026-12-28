# Simulated Stock Trading Game: how it works and what changed

The game lets you practice daily stock trading on real past prices. You get a random stretch of a random stock, read the chart, and choose each day whether to own the stock. You can play alone, against an AI, or against a friend.

## The game in numbers

| | |
| --- | --- |
| Price data | 10 Shanghai-listed stocks, daily prices from January 2010 to November 2024 |
| Different rounds the game can deal | 28,046 with the default settings |
| Default round | 50 days: 20 are already on the chart, and you trade the other 30 |
| Settings | 20 to 100 days in a round, 10 to 50 days on the chart |
| Game modes | One Player, Game with an AI (Easy, Medium, Hard), Two Players |

**Rules.** You trade at the day's closing price. While you own the stock, each next day's change in % is added to your total revenue. There are no fees. In the two modes with an opponent, both sides trade the same stock on the same days, and the higher total revenue wins.

## What changed from the original version

1. **New AI opponents.** The original Easy AI chose at random, and Medium and Hard mixed random choices with chart patterns. In a test of 5,000 rounds each, all three won about 50%, so the levels were not really different. The new ones win 46%, 60% and 71%.
2. **A backtest.** `backtest.py` plays every round that the default settings allow and measures how often each AI wins, so the difficulty is measured and not guessed.
3. **Rebuilt with pygame-ce.** The original used cmu-graphics. The game now runs on a widely used open-source game library, in a window that can be resized. The rules and the drawing are in separate files. In 600 rounds with the same choices, the cmu-graphics and pygame-ce versions gave the same results.
4. **A second chart.** Volume, RSI (14 days) or MACD (12, 26, 9) is shown below the candlesticks. RSI and MACD also use up to 150 days from before the round, so they are reliable from the first day. They never use a later price.
5. **Price lines.** Three dashed lines mark 20%, 50% and 80% of the price range on the chart, and move with it.
6. **Keyboard play.** B, S and H buy, sell and hold. In Two Players, Player 2 uses 0, 1 and 2. Only the player whose turn it is can choose, and only one key or mouse button counts at a time, so nobody can choose twice by accident.
7. **Fixes.** In Two Players, the first chart no longer runs off its area. The instructions now explain the green and red candlesticks the right way round.

## How the AIs decide

Each day has two steps. First, the AI checks whether it should protect its lead. If not, it follows its own trading strategy.

| Level | Trading strategy | Protects its lead |
| --- | --- | --- |
| Easy | **Trend chaser.** Owns the stock while the price is above its 10-day average. | Never |
| Medium | **Bargain hunter.** Owns the stock when it looks oversold: a low 6-day RSI and a close near the day's low. | Only a big lead |
| Hard | **Trained model.** Owns the stock when a small regression model expects the price to rise the next day. | Even a modest lead |

**Protecting a lead** means copying the player. When both own the stock, or neither does, both earn the same change, so the lead stays the same. The player always chooses first, so the AI knows the player's choice for that day.

**How big a lead must be** depends on how much the stock moves and how many days are left:

    lead needed = factor x typical daily move x square root of the days left

The factor is 0.75 for Medium and 0.25 for Hard. For example, if the stock moves about 2% a day and 16 days are left, Medium protects a lead of 6% and Hard a lead of 2%.

**The Hard model** uses five numbers from the chart: the day's change, the distance from the 10-day average, the 6-day RSI, where the close is in the day's range, and the change from open to close. It was trained only on rounds that end before 2019.

**No AI sees a future price.** They only use days that are already on the chart.

## Test results

All results use the default settings. The AIs played all 28,046 rounds against each of five simulated players: random choices every day, a random change about once a week, always holding, following the trend, and buying after price falls.

### How often the AI wins

| | Easy | Medium | Hard |
| --- | --- | --- | --- |
| **Win rate** (a tie counts as half a win) | **46%** | **60%** | **71%** |
| Lowest to highest, by type of player | 40 to 50% | 57 to 64% | 65 to 77% |
| Win rate in rounds from 2019 on | 46% | 60% | 70% |
| Win rate without copying the player | 46% | 55% | 55% |

- The rounds from 2019 on were not used to train the Hard model. Its result there is almost the same, so it did not just memorize the old prices.
- Without copying, Medium and Hard are equally strong. What makes Hard harder is that it protects its lead much more often, not that it predicts prices much better.

### How often the AI trades in a 30-day round

One buy is one trade, and one sell is one trade.

| | Easy | Medium | Hard |
| --- | --- | --- | --- |
| **Average trades** | **5.7** | **11.2** | **7.4** |
| Usual range (the middle 80% of rounds) | 3 to 9 | 7 to 15 | 3 to 13 |
| Days on which it owns the stock | 49% | 52% | 65% |
| Days on which it copies the player | 0% | 21% | 45% |

Hard depends most on its opponent, because it copies so often: about 5 trades against someone who always holds, and 11 against someone who chooses at random every day.

### Average revenue in a 30-day round

| Easy | Medium | Hard | Owning the stock all the time |
| --- | --- | --- | --- |
| 0.23% | 1.05% | 1.20% | 1.19% |

Even Hard earns about the same as simply owning the stock. It is good at beating an opponent, not at beating the market.

## Good to know

- The win rates come from simulated players. There are no records of real players, so results against people will differ.
- The choice on the last day does not change the result, because the round ends before the next price change.
- The game is for practice and fun. It is not investment advice.

## Run the test yourself

    python backtest.py

This prints the win rates, the average revenue and the share of days on which the AI copies. To make Medium or Hard harder or easier, change its number in `LEAD_FACTOR` in `ai_strategies.py`. A lower number is harder to beat.
