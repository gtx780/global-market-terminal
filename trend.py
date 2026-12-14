"""Independent, descriptive trend scores. Inputs are exchange-local daily closes."""
from datetime import date, time, timedelta
from zoneinfo import ZoneInfo
import math
import pandas as pd

MARKETS = {'台股': ('Asia/Taipei', time(13,45)), '美股': ('America/New_York', time(16,15))}
# MA periods, slope lookback, momentum lookbacks, drawdown window, drawdown cutoffs
RULES = {
    '短期': ([5,20],5,[20],20,(.03,.07)),
    '中期': ([20,60,120],20,[60],60,(.05,.10)),
    '長期': ([60,120,200],60,[120,252],252,(.10,.20)),
}

def rsi14(series):
    delta = series.diff().dropna()
    def wilder(values):
        avg = values.iloc[:14].mean()
        for value in values.iloc[14:]:
            avg = (13*avg + value)/14
        return avg
    gain,loss = wilder(delta.clip(lower=0)), wilder((-delta).clip(lower=0))
    return 100*gain/(gain+loss) if gain+loss else 50.

def direction(x):
    return 100 if x>0 else 0 if x<0 else 50

def mean(items):
    return sum(items)/len(items)

def grade(score):
    return ['強勢空頭','偏空','震盪中性','偏多','強勢多頭'][min(4,int(score//20))]

def risk(loss):
    return '極高' if loss>=.2 else '高' if loss>=.1 else '中' if loss>=.05 else '低'

def analyze(rows, market, now, source):
    tz, cutoff = MARKETS[market]
    local = now.astimezone(ZoneInfo(tz))
    end = local.date()-timedelta(days=int(local.time()<cutoff))
    observed = {}
    for stamp, value in rows:
        day = date.fromisoformat(stamp[:10])
        if day<=end and value is not None and math.isfinite(value) and value>0:
            observed[day]=float(value)
    days=sorted(observed)[-480:]
    if len(days)<260 or any((b-a).days>16 for a,b in zip(days,days[1:])):
        raise ValueError('日線不足或有過長缺口')
    prices=pd.Series([observed[d] for d in days],dtype=float)
    last=prices.iloc[-1]
    averages={n:prices.rolling(n).mean() for n in (5,20,60,120,200)}
    diff=prices.ewm(span=12,adjust=False).mean()-prices.ewm(span=26,adjust=False).mean()
    signal=diff.ewm(span=9,adjust=False).mean()
    histogram=float(diff.iloc[-1]-signal.iloc[-1])
    rsi=rsi14(prices)
    horizons={}
    for name,(periods,lag,windows,length,(low,high)) in RULES.items():
        slopes={str(n):float(averages[n].iloc[-1]/averages[n].iloc[-1-lag]-1) for n in periods}
        returns={str(n):float(last/prices.iloc[-1-n]-1) for n in windows}
        high_idx=int(prices.tail(length).idxmax())
        drawdown=round(float(last/prices.iloc[high_idx]-1),10)
        components={
            '收盤相對均線':mean([direction(last-averages[n].iloc[-1]) for n in periods]),
            '均線斜率':mean([direction(v) for v in slopes.values()]),
            '價格動能':mean([direction(v) for v in returns.values()]),
            'MACD 柱值':direction(histogram),
            '高點回撤':0 if -drawdown>=high else 50 if -drawdown>=low else 100,
        }
        if name!='長期':
            components['RSI 14']=100 if rsi>=55 else 0 if rsi<=45 else 50
        score=round(mean(list(components.values())),1)
        horizons[name]=dict(score=score,label=grade(score),slopes=slopes,lag=lag,returns=returns,
            components={k:round(v,2) for k,v in components.items()},window=length,
            drawdown=drawdown,peak=float(prices.iloc[high_idx]),peak_date=days[high_idx].isoformat())
    return dict(asof=days[-1].isoformat(),source=source,close=float(last),
        status='stale' if (local.date()-days[-1]).days>5 else 'ok',
        ma={str(n):round(float(s.iloc[-1]),4) for n,s in averages.items()},
        rsi=round(rsi,4),macd=round(float(diff.iloc[-1]),4),signal=round(float(signal.iloc[-1]),4),
        histogram=round(histogram,4),horizons=horizons,risk=risk(-horizons['長期']['drawdown']),
        series=[[d.isoformat(),observed[d]] for d in days])

def refresh(rows, market, now, source, previous):
    try:
        result=analyze(rows,market,now,source)
        if not previous or result['asof']>=previous.get('asof',''):
            return result
    except (ValueError,TypeError,IndexError):
        pass
    return dict(previous,status='stale') if previous and previous.get('horizons') else {'status':'missing'}
