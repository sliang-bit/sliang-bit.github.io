"""The rules of the game: price data, rounds, traders and the ranking board.

Nothing in this file draws anything, so the rules can be read, tested or reused
without the window.
A "day" is a row of the price data: [date, open, high, low, close, volume, ...].
"""
import functools
import math
import os
import random

import pandas as pd

import ai_strategies
import indicators

MATERIALS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'materials')
RANKING_FILE=os.path.join(MATERIALS,'highscore.txt')
STOCKS=10          # 1.xlsx to 10.xlsx
RANKING_SIZE=10

# The limits of the two settings, in days
MIN_DURATION,MAX_DURATION=20,100
MIN_CHART,MAX_CHART=10,50

def truncate(value):
    """Cut a number to two decimals, without rounding."""
    return math.trunc(value*100)/100

# ---------- Price data ----------

@functools.lru_cache(maxsize=None)
def load_stock(number):
    file=os.path.join(MATERIALS,f'{number}.xlsx')
    return pd.read_excel(file).dropna().values.tolist()

def start_days(rows,duration):
    """The days on which a round of this duration can start.

    Some of the older adjusted prices are close to zero or negative, which makes
    the daily change meaningless. Shanghai limits a daily move to about 10%, so
    a round only covers days on which every price and change is usable.
    """
    starts,usable=[],0
    for i in range(len(rows)):
        if min(rows[i][1:5])<=0:
            usable=0
        elif usable>0 and abs(rows[i][4]/rows[i-1][4]-1)>0.11:
            usable=1
        else:
            usable+=1
        if usable>=duration:
            starts.append(i-duration+1)
    return starts

def random_days(duration):
    """A random stretch of a random stock: the days before the round, and the round."""
    rows=load_stock(random.randint(1,STOCKS))
    first=random.choice(start_days(rows,duration))
    return history_before(rows,first),rows[first:first+duration]

def history_before(rows,first):
    """The usable days just before a round, for the RSI and MACD charts."""
    start=first
    while (start>0 and first-start<indicators.WARM_UP_DAYS and min(rows[start-1][1:5])>0
           and abs(rows[start][4]/rows[start-1][4]-1)<=0.11):
        start-=1
    return rows[start:first]

# ---------- Rounds ----------

class Trader:
    def __init__(self,name):
        self.name=name
        self.holding=False
        self.revenue=0       # in %
        self.operation=None  # the last choice

    def choose(self,hold,change):
        """Hold the stock or not from now on. A holder earns today's change."""
        if self.holding:
            self.revenue+=change
            self.operation='Keep Holding' if hold else 'Sell'
        else:
            self.operation='Buy' if hold else 'Keep Not Holding'
        self.holding=hold

class Round:
    """One round. The chart always shows the latest chart_days days."""
    def __init__(self,history,days,chart_days,*names):
        self.days=days
        closes=[day[4] for day in history+days]
        self.rsi=indicators.rsi(closes)[len(history):]
        self.macd=[values[len(history):] for values in indicators.macd(closes)]
        self.chart_days=chart_days
        self.traders=[Trader(name) for name in names]
        self.turn=0          # which trader chooses next
        self.moves=0         # how many days have been played

    def on_chart(self,values):
        """The part of a list with one value per day that is on the chart now."""
        return values[self.moves:self.moves+self.chart_days]

    @property
    def visible(self):
        return self.on_chart(self.days)

    @property
    def today(self):
        return self.visible[-1]

    @property
    def previous_close(self):
        return self.visible[-2][4]

    @property
    def change(self):
        """Today's change in %."""
        return truncate((self.today[4]-self.previous_close)/self.previous_close*100)

    @property
    def day_number(self):
        return self.moves+1

    @property
    def days_left(self):
        return len(self.days)-self.chart_days-self.moves-1

    @property
    def finished(self):
        return self.moves+self.chart_days>=len(self.days)

    def choose(self,hold):
        """The next trader chooses. The day ends when everyone has chosen."""
        self.traders[self.turn].choose(hold,self.change)
        self.turn+=1
        if self.turn==len(self.traders):
            self.turn=0
            self.moves+=1

    def winner(self):
        """The trader with the highest revenue, or None for a tie."""
        first,second=self.traders
        if first.revenue==second.revenue:
            return None
        return first if first.revenue>second.revenue else second

class AIRound(Round):
    """A round against an AI, which answers each choice of the player at once."""
    def __init__(self,history,days,chart_days,level):
        super().__init__(history,days,chart_days,'Human Player',f'{level} AI')
        self.level=level

    def choose(self,hold):
        player,computer=self.traders
        # both revenues with today's change included
        lead=computer.revenue-player.revenue
        if computer.holding:
            lead+=self.change
        if player.holding:
            lead-=self.change
        # the player chooses first, so the AI knows the player's choice
        operation=ai_strategies.choose(self.level,self.visible,computer.holding,
                                       lead,hold,self.days_left)
        super().choose(hold)
        super().choose(operation in ('Buy','Keep Holding'))

# ---------- Ranking board ----------

def read_ranking():
    if not os.path.exists(RANKING_FILE):
        return []
    with open(RANKING_FILE) as f:
        return [float(line) for line in f if line.strip()]

def write_ranking(grades):
    with open(RANKING_FILE,'w') as f:
        for grade in grades:
            f.write(f'{grade}\n')

def add_to_ranking(revenue):
    """Save a one-player result. Returns True if it is a new high score."""
    grades=read_ranking()
    new_record=not grades or revenue>max(grades)
    write_ranking(sorted(grades+[revenue],reverse=True)[:RANKING_SIZE])
    return new_record
