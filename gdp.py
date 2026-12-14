"""GDP signals in percentage points. Archive by market, target year and release."""
from datetime import date
from math import isfinite
from copy import deepcopy

INITIAL = {
    '台股': {'2027': {'2026-08-14': {'value': 6.04, 'source': 'https://eng.dgbas.gov.tw/News_Content.aspx?n=4438&s=236587'}}},
    '美股': {'2027': {'2026-09-16': {'value': 2.4, 'source': 'https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20260916.htm'}}}
}

def valid(x):
    return type(x) in (int, float) and isfinite(x)

def calculate(current, target, baseline, previous=None):
    level = target - baseline
    momentum = target - current
    revision = None if previous is None else target - previous
    total = .2*level + .4*momentum
    if revision is not None:
        total += .4*revision
    else:
        total /= .6
    return dict(level=round(level,6), momentum=round(momentum,6),
                revision=None if revision is None else round(revision,6),
                score=round(max(-2,min(2,total/2)),8))

def evaluate(extra, old, today):
    archive = deepcopy(old.get('gdp_archive', INITIAL))
    details = {}
    year, target = str(today.year), str(today.year+1)
    for market, key, country, base in [('台股','台灣GDP官方','TWN',3),('美股','FED SEP','USA',2)]:
        entry = extra.get(key) or {}
        values = entry.get('value') or {}
        if market=='美股':
            values = values.get('GDP') or {}
        try:
            issued = date.fromisoformat(entry.get('asof',''))
        except (TypeError, ValueError):
            issued = None
        label = '主計總處' if market=='台股' else 'Fed SEP Q4/Q4'
        current, nxt = values.get(year), values.get(target)
        previous = None
        prior_date = None
        previous_url = None
        source = entry.get('source','')
        official = (entry.get('status') in ('seed','ok','manual') and issued is not None
                    and 0 <= (today-issued).days <= 120 and valid(current) and valid(nxt))
        if official:
            # Manual series with unknown conventions cannot be mixed into official history.
            trusted = source.startswith('https://eng.dgbas.gov.tw/' if market=='台股'
                                        else 'https://www.federalreserve.gov/monetarypolicy/fomcprojtabl')
            if trusted and entry.get('status')!='manual':
                book = archive.setdefault(market,{})
                for y,v in values.items():
                    if y.isdigit() and valid(v):
                        book.setdefault(y,{})[issued.isoformat()] = dict(value=v,source=source)
                history = book[target]
                prior_date = max((d for d in history if d<issued.isoformat()),default=None)
                if prior_date:
                    previous = history[prior_date]['value']
                    previous_url = history[prior_date]['source']
            elif entry.get('status')=='manual':
                label='人工提供預測'
        else:
            entry = extra.get('台美全年GDP預測') or {}
            values = entry.get('value') or {}
            current,nxt = [values.get(country+' '+y) for y in (year,target)]
            if entry.get('status')!='ok' or not all(map(valid,[current,nxt])):
                continue
            label='IMF 全年備援'
            issued=None
            source=entry.get('source')
        detail = calculate(current,nxt,base,previous)
        detail.update(year=year,target=target,current=current,next=nxt,baseline=base,
                      previous=previous,previous_date=prior_date,previous_source=previous_url,
                      asof=issued.isoformat() if issued else None,source=source,label=label,
                      note=label+' GDP（'+('含修正' if previous is not None else '缺前期，僅水準與動能')+'，未回測）')
        details[market]=detail
    return archive,details

def taiwan_release(fetch, today):
    """Only accept explicit annual forecast pairs with an official publication date."""
    import re, html
    base='https://eng.dgbas.gov.tw/'
    listing=fetch(base+'News.aspx?n=4438').content.decode('utf-8')
    for href,title in re.findall(r'<a\s+href="(News_Content\.aspx\?n=4438&(?:amp;)?s=\d+)"\s+title="([^"]+)"',listing,re.I):
        if 'GDP' not in title or 'Outlook' not in title:
            continue
        url=base+html.unescape(href)
        page=fetch(url).content.decode('utf-8')
        text=' '.join(html.unescape(re.sub('<[^>]*>',' ',page)).split())
        stamp=re.search(r'PostDate\s*[:：]\s*(\d{4}-\d{2}-\d{2})',text)
        pair=re.search(r'real GDP is predicted to grow (?:by )?(-?\d+(?:\.\d+)?)% and (-?\d+(?:\.\d+)?)% in (\d{4}) and (\d{4}), respectively',text,re.I)
        if not stamp or not pair:
            raise ValueError('No verified annual GDP pair')
        a,b,y,z=pair.groups()
        if int(y)!=today.year or int(z)!=today.year+1 or not 0<=(today-date.fromisoformat(stamp[1])).days<=120:
            raise ValueError('GDP forecast dates outside usable range')
        return dict(value={y:float(a),z:float(b)},source=url,asof=stamp[1],status='ok',basis='全年實質 GDP 年增率')
    raise ValueError('No DGBAS GDP outlook')
