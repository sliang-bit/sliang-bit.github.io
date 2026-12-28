"""The numbers behind the RSI and MACD charts.

Each function takes a list of closing prices, oldest first, and returns one value
for every price. A value only uses the prices up to its own day, never a later one.
"""

RSI_DAYS=14
FAST_DAYS,SLOW_DAYS,SIGNAL_DAYS=12,26,9

# Both indicators need earlier prices to settle down, so the game also
# gives them this many days from before the round, if there are that many.
WARM_UP_DAYS=150

def rsi(closes):
    """Relative strength from 0 to 100, with Wilder's smoothing.

    The first RSI_DAYS values are None, because there are too few prices for them.
    """
    values=[None]*len(closes)
    gain=loss=0
    for i in range(1,len(closes)):
        change=closes[i]-closes[i-1]
        if i<=RSI_DAYS:
            gain+=max(change,0)/RSI_DAYS
            loss+=max(-change,0)/RSI_DAYS
        else:
            gain+=(max(change,0)-gain)/RSI_DAYS
            loss+=(max(-change,0)-loss)/RSI_DAYS
        if i>=RSI_DAYS:
            values[i]=100*gain/(gain+loss) if gain+loss>0 else 50
    return values

def moving_average(values,days):
    """The exponential moving average."""
    average=values[0]
    averages=[]
    for value in values:
        average+=(value-average)*2/(days+1)
        averages.append(average)
    return averages

def macd(closes):
    """Three lists: MACD, its signal line, and the difference between the two."""
    fast,slow=moving_average(closes,FAST_DAYS),moving_average(closes,SLOW_DAYS)
    line=[a-b for a,b in zip(fast,slow)]
    signal=moving_average(line,SIGNAL_DAYS)
    return line,signal,[a-b for a,b in zip(line,signal)]
