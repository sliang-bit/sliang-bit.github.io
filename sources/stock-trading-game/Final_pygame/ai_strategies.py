"""The three AI opponents.

Every AI sees only the days already shown on the chart, never a future price.
A "day" is a row of the price data: [date, open, high, low, close, volume, ...].

Easy    Trend chaser.    Holds when the price is above its 10-day average.
Medium  Bargain hunter.  Holds when the price looks oversold, and protects a
                         big lead by copying the player.
Hard    Match player.    Holds when a small trained model expects a rise, and
                         protects even a modest lead by copying the player.

Copying works because two players with the same position earn the same change,
so the lead stays where it is. The player always chooses first, so the AI knows
that day's choice.

backtest.py measures these same functions.
"""

LOOKBACK=10   # the shortest chart the settings allow

# How large a lead must be before the AI protects it, as a multiple of the
# stock's typical move over the days left. Lower is harder to beat.
# None means that the AI never protects its lead.
LEAD_FACTOR={'Easy': None, 'Medium': 0.75, 'Hard': 0.25}

# (feature, mean, spread, weight), fitted by "python backtest.py --fit" on
# rounds that end before 2019. The model predicts the next day's change in %.
HARD_MODEL=[
    ('change', 0.00032, 0.02602, 0.0882),
    ('average_gap', 0.00028, 0.04326, -0.0177),
    ('rsi', 0.49514, 0.24588, -0.0487),
    ('close_position', 0.51085, 0.29481, -0.0301),
    ('body', 0.00132, 0.02465, -0.0330),
]
HARD_BASE=0.0337

def moving_average_gap(days):
    """How far the close is above (+) or below (-) its 10-day average."""
    closes=[day[4] for day in days[-LOOKBACK:]]
    return closes[-1]/(sum(closes)/len(closes))-1

def rsi(days):
    """6-day relative strength: 0 is all losses, 1 is all gains."""
    closes=[day[4] for day in days[-7:]]
    changes=[b-a for a,b in zip(closes,closes[1:])]
    gains=sum(c for c in changes if c>0)
    losses=-sum(c for c in changes if c<0)
    return gains/(gains+losses) if gains+losses>0 else 0.5

def close_position(days):
    """Where the close sits in the day's range: 0 is the low, 1 is the high."""
    high,low,close=days[-1][2:5]
    return (close-low)/(high-low) if high>low else 0.5

def volatility(days):
    """Typical daily move in %, the standard deviation of recent changes."""
    closes=[day[4] for day in days[-LOOKBACK:]]
    changes=[(b/a-1)*100 for a,b in zip(closes,closes[1:])]
    mean=sum(changes)/len(changes)
    return (sum((c-mean)**2 for c in changes)/(len(changes)-1))**0.5

def features(days):
    return {
        'change': days[-1][4]/days[-2][4]-1,
        'average_gap': moving_average_gap(days),
        'rsi': rsi(days),
        'close_position': close_position(days),
        'body': days[-1][4]/days[-1][1]-1,
    }

def predicted_change(days):
    values=features(days)
    total=HARD_BASE
    for name,mean,spread,weight in HARD_MODEL:
        score=(values[name]-mean)/spread
        total+=weight*max(-4,min(4,score))
    return total

def wants_to_hold(level,days):
    """What the AI would do if it were only trading the market."""
    if level=='Easy':
        return moving_average_gap(days)>0
    if level=='Medium':
        return rsi(days)+close_position(days)<1
    return predicted_change(days)>0

def lead_is_safe(level,lead,daily_move,days_left):
    """Is the lead (in %) worth protecting? Also works on numpy arrays."""
    factor=LEAD_FACTOR[level]
    if factor is None:
        return lead!=lead   # always False, also for arrays
    return (lead>1e-6)&(lead>=factor*daily_move*days_left**0.5)

def choose(level,days,holding,lead,player_holds,days_left):
    """Return the AI's operation for today.

    lead          AI revenue minus player revenue, today's change included
    player_holds  whether the player holds the stock after today's choice
    days_left     how many more daily changes will count in this round
    """
    if lead_is_safe(level,lead,volatility(days),days_left):
        hold=player_holds
    else:
        hold=wants_to_hold(level,days)
    if holding:
        return 'Keep Holding' if hold else 'Sell'
    return 'Buy' if hold else 'Keep Not Holding'
