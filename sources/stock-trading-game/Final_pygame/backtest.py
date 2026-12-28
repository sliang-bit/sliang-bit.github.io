"""Backtest the AI opponents on every round that the game can deal.

    python backtest.py         win rates of the three AIs
    python backtest.py --fit   refit the Hard AI's model and print its weights

It uses the game's own rules: choose at the day's close, earn the next day's
change, no fees. There is no record of real players, so five simple players
stand in for them.
"""
import os
import sys
import numpy as np
import pandas as pd
import ai_strategies as ai

HERE=os.path.dirname(os.path.abspath(__file__))
LEVELS=['Easy','Medium','Hard']
EXTENSION,DISPLAY=50,20            # the game's default settings
SPLIT=np.datetime64('2019-01-01')  # the model is fitted only on rounds before this

def load_stocks():
    return [pd.read_excel(os.path.join(HERE,'materials',f'{i}.xlsx')).dropna().values.tolist()
            for i in range(1,11)]

def start_days(rows):
    """The same rule as start_days in game_rules.py."""
    starts,usable=[],0
    for i in range(len(rows)):
        if min(rows[i][1:5])<=0:
            usable=0
        elif usable>0 and abs(rows[i][4]/rows[i-1][4]-1)>0.11:
            usable=1
        else:
            usable+=1
        if usable>=EXTENSION:
            starts.append(i-EXTENSION+1)
    return starts

def prepare(stocks):
    """Work out each AI's market view for every day, using the game's functions."""
    data={name: [] for name in ['change','move','gap3','average_gap']+LEVELS}
    starts,stock_of,first,last,used=[],[],[],[],set()
    offset=0
    for number,rows in enumerate(stocks):
        for s in start_days(rows):
            starts.append(s+offset)
            stock_of.append(number)
            first.append(rows[s][0])
            last.append(rows[s+EXTENSION-1][0])
            used.update(range(s+offset+DISPLAY-1,s+offset+EXTENSION-1))
        for i in range(len(rows)):
            row=dict.fromkeys(data,0.0)
            if i+offset in used:
                days=rows[i-ai.LOOKBACK+1:i+1]
                row['change']=int((days[-1][4]-days[-2][4])/days[-2][4]*100*100)/100
                row['move']=ai.volatility(days)
                row['gap3']=days[-1][4]/days[-4][4]-1
                row['average_gap']=ai.moving_average_gap(days)
                for level in LEVELS:
                    row[level]=ai.wants_to_hold(level,days)
            for name in data:
                data[name].append(row[name])
        offset+=len(rows)
    data={name: np.array(values) for name,values in data.items()}
    rounds={'start': np.array(starts),'stock': np.array(stock_of),
            'first': np.array(first,'datetime64[D]'),'last': np.array(last,'datetime64[D]')}
    return data,rounds

# The stand-in players. Each returns who holds after today's choice.
def coin_flip(data,i,holding,rng):
    return rng.random(len(i))<0.5
def patient(data,i,holding,rng):          # changes position about once a week
    return np.where(rng.random(len(i))<0.2,~holding,holding)
def always_hold(data,i,holding,rng):
    return np.ones(len(i),bool)
def trend_follower(data,i,holding,rng):
    return data['average_gap'][i]>0
def dip_buyer(data,i,holding,rng):        # buys a 2% three-day fall, sells a 2% rise
    return np.where(data['gap3'][i]<-0.02,True,np.where(data['gap3'][i]>0.02,False,holding))
PLAYERS={'Coin flip': coin_flip,'Patient random': patient,'Always hold': always_hold,
         'Trend follower': trend_follower,'Dip buyer': dip_buyer}

def play(data,starts,level,player,rng):
    """Play every round at once. Returns AI revenue, player revenue, share copied."""
    n=len(starts)
    ai_holds,player_holds=np.zeros(n,bool),np.zeros(n,bool)
    ai_total,player_total=np.zeros(n),np.zeros(n)
    copied=0
    for t in range(DISPLAY-1,EXTENSION-1):
        i=starts+t
        ai_total+=ai_holds*data['change'][i]
        player_total+=player_holds*data['change'][i]
        player_holds=player(data,i,player_holds,rng)
        safe=ai.lead_is_safe(level,ai_total-player_total,data['move'][i],EXTENSION-2-t)
        ai_holds=np.where(safe,player_holds,data[level][i].astype(bool))
        copied+=safe.mean()/(EXTENSION-DISPLAY)
    return ai_total,player_total,copied

def win_rate(ai_total,player_total,stock):
    """A tie counts as half a win. The game picks a stock first, so stocks weigh the same."""
    lead=np.round(ai_total-player_total,6)
    score=(lead>0)+0.5*(lead==0)
    return 100*np.mean([score[stock==k].mean() for k in np.unique(stock)])

def report(data,rounds):
    groups={'All rounds': np.ones(len(rounds['start']),bool),
            'Rounds from 2019 on (not used for fitting)': rounds['first']>=SPLIT}
    for title,chosen in groups.items():
        starts,stock=rounds['start'][chosen],rounds['stock'][chosen]
        print(f'\n{title}: {len(starts)} rounds, AI win rate in %')
        print(f"{'':8}"+''.join(f'{name:>16}' for name in PLAYERS)
              +f"{'AVERAGE':>10}{'AI return':>11}{'Copying':>9}{'By stock':>10}")
        for level in LEVELS:
            rng=np.random.default_rng(1)
            rates,returns,copies=[],[],[]
            per_stock=np.zeros(len(np.unique(stock)))
            for player in PLAYERS.values():
                a,p,copied=play(data,starts,level,player,rng)
                rates.append(win_rate(a,p,stock))
                returns.append(np.mean([a[stock==k].mean() for k in np.unique(stock)]))
                copies.append(copied)
                per_stock+=[win_rate(a[stock==k],p[stock==k],stock[stock==k])/len(PLAYERS)
                            for k in np.unique(stock)]
            print(f'{level:8}'+''.join(f'{r:16.1f}' for r in rates)
                  +f'{np.mean(rates):10.1f}{np.mean(returns):10.2f}%{100*np.mean(copies):8.0f}%'
                  +f'{per_stock.min():6.0f}-{per_stock.max():.0f}')

def fit(stocks):
    """Ridge regression of the next day's change on the Hard AI's features."""
    names,x,y=None,[],[]
    for rows in stocks:
        used=set()
        for s in start_days(rows):
            if np.datetime64(rows[s+EXTENSION-1][0],'D')<SPLIT:
                used.update(range(s+DISPLAY-1,s+EXTENSION-1))
        for i in sorted(used):
            values=ai.features(rows[i-ai.LOOKBACK+1:i+1])
            names=list(values)
            x.append(list(values.values()))
            y.append((rows[i+1][4]/rows[i][4]-1)*100)
    x,y=np.array(x),np.array(y)
    mean,spread=x.mean(axis=0),x.std(axis=0)
    z=np.clip((x-mean)/spread,-4,4)
    weights=np.linalg.solve(z.T@z+3000*np.eye(len(names)),z.T@(y-y.mean()))
    print('HARD_MODEL=[')
    for row in zip(names,mean,spread,weights):
        print("    ('%s', %.5f, %.5f, %.4f),"%row)
    print(']\nHARD_BASE=%.4f'%y.mean())

if __name__=='__main__':
    stocks=load_stocks()
    if '--fit' in sys.argv:
        fit(stocks)
    else:
        report(*prepare(stocks))
