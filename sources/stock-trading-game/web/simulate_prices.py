"""Make the simulated prices for the web version of the game.

    python simulate_prices.py

The web version sends its prices to every visitor, so it cannot use the real ones,
which are for personal use only. These ten stocks are invented: every number comes
from a random generator with a fixed seed, and none is taken from real price data.

Each day's move is random. As in real markets, calm and restless periods alternate,
and busy days have a higher volume. A day moves at most 10%, like on the Shanghai market.
"""
import datetime
import json
import os
import random

STOCKS,DAYS=10,900
OUTPUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'prices.json')

def simulate(rng):
    """The days of one stock: [date, open, high, low, close, volume, amount]."""
    typical=rng.uniform(0.014,0.026)      # the stock's usual daily move
    drift=rng.uniform(-0.0002,0.0008)
    usual_volume=rng.uniform(3e6,60e6)
    close=rng.uniform(8,40)
    move,variance=0,typical**2
    date=datetime.date(2021,1,4)
    days=[]
    while len(days)<DAYS:
        if date.weekday()<5:
            # restless days tend to follow restless days
            variance=0.06*typical**2+0.10*move**2+0.84*variance
            move=max(-0.099,min(0.099,rng.gauss(0,variance**0.5)))
            before,close=close,close*(1+drift+move)
            open_=before*(1+rng.gauss(0,0.25*variance**0.5))
            reach=0.45*variance**0.5
            high=max(open_,close)*(1+abs(rng.gauss(0,reach)))
            low=min(open_,close)*(1-abs(rng.gauss(0,reach)))
            volume=int(usual_volume*rng.lognormvariate(0,0.25)*(0.6+0.5*abs(move)/typical))
            days.append([date.isoformat()]+[round(p,2) for p in (open_,high,low,close)]
                        +[volume,round(volume*close)])
        date+=datetime.timedelta(days=1)
    return days

if __name__=='__main__':
    rng=random.Random(2026)
    with open(OUTPUT,'w') as f:
        json.dump([simulate(rng) for _ in range(STOCKS)],f,separators=(',',':'))
