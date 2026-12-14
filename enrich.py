"""Optional public-source adapters. Missing values are never fabricated."""
import re, datetime as dt, concurrent.futures as cf
from bs4 import BeautifulSoup
import requests
import yfinance as yf

def enrich(now, old, macro, extra, diagnostics):
 def fetch(url):
  r=requests.get(url,timeout=15,headers={'User-Agent':'Market research dashboard/2.1'});r.raise_for_status();return r
 def record(value,source,asof=None,**kw):return dict(value=value,source=source,asof=asof,status='ok',retrieved=now.isoformat(),**kw)
 def sep():
  for day in range(120):
   d=now.date()-dt.timedelta(days=day)
   if d.month not in (3,6,9,12) or d.weekday()!=2:continue
   url=f'https://www.federalreserve.gov/monetarypolicy/fomcprojtabl{d:%Y%m%d}.htm'
   try:
    soup=BeautifulSoup(fetch(url).text,'html.parser')
    rows=soup.select('tr'); out={}
    for label,pattern in [('GDP','change in real gdp'),('點陣圖中位數','federal funds rate')]:
     row=next(r for r in rows if pattern in r.get_text(' ',strip=True).lower() and len(r.select('td'))>=3)
     vals=[float(t.get_text(strip=True)) for t in row.select('td')[:3]]
     out[label]={str(d.year+i):v for i,v in enumerate(vals)}
    return record(out,url,str(d),basis='GDP Q4/Q4；利率年底中位數')
   except Exception:continue
  raise ValueError('SEP table not parsed')
 def news():
  url='https://news.google.com/rss/search?q=Reuters+LSEG+Lipper+global+fund+flows+when:14d&hl=en-US&gl=US&ceid=US:en'
  soup=BeautifulSoup(fetch(url).content,'xml'); rows=[]
  for item in soup.find_all('item')[:12]:
   rows.append(dict(title=item.title.get_text(),url=item.link.get_text(),published=item.pubDate.get_text() if item.pubDate else ''))
  if not rows:raise ValueError('No headlines')
  return record(rows,url,basis='新聞索引，未驗證數字，不納入評分')
 def twmoney():
  url='https://www.cbc.gov.tw/tw/lp-302-1.html'
  soup=BeautifulSoup(fetch(url).text,'html.parser'); links=[]
  for a in soup.select('a[href]'):
   t=a.get_text(' ',strip=True)
   if '金融情況' in t:links.append({'title':t,'url':requests.compat.urljoin(url,a['href'])})
  if not links:raise ValueError('No release links')
  return record(links[:8],url,basis='官方發布索引，尚未解析數值')
 def twforecast():
  from gdp import taiwan_release
  return taiwan_release(fetch,now.date())
 def twgdp():
  url='https://www.dgbas.gov.tw/'
  soup=BeautifulSoup(fetch(url).text,'html.parser'); links=[]
  for a in soup.select('a[href]'):
   t=a.get_text(' ',strip=True)
   if '經濟成長' in t or '國民所得' in t:links.append({'title':t,'url':requests.compat.urljoin(url,a['href'])})
  if not links:raise ValueError('No release links')
  return record(links[:10],url,basis='官方發布索引，尚未解析數值')
 def valuation(t):
  i=yf.Ticker(t).info; v={k:i[k] for k in ['trailingEps','forwardEps','trailingPE','forwardPE','earningsGrowth','currency'] if i.get(k) is not None}
  if not v:raise ValueError('No valuation')
  return v
 def valuations():
  out={}
  with cf.ThreadPoolExecutor(max_workers=4) as pool:
   jobs={pool.submit(valuation,t):t for t in ['2330.TW','2308.TW','2382.TW','NVDA','MSFT','AAPL','AMZN','GOOG','META','TSLA']}
   for f,t in jobs.items():
    try:out[t]=f.result()
    except Exception:pass
  if not out:raise ValueError('No valuation')
  return record(out,'Yahoo Finance 非官方',basis='個股估值快照，非指數估值')
 for k,fn in [('FED SEP',sep),('台灣GDP官方',twforecast),('基金流向新聞索引',news),('台灣央行發布索引',twmoney),('主計總處發布索引',twgdp),('企業估值',valuations)]:
  try:extra[k]=fn()
  except Exception as e:
   extra[k]=dict(old.get('extra',{}).get(k,{}),status='stale' if old.get('extra',{}).get(k,{}).get('value') else 'missing');diagnostics[k]=type(e).__name__
 # Optional verified releases supplied by operator, with publication date and source.
 import pathlib,json
 p=pathlib.Path('releases.json')
 if p.exists():
  for k,v in json.loads(p.read_text()).items():
   if isinstance(v,dict) and v.get('source') and v.get('asof') and v.get('value') is not None:extra[k]=dict(v,status='manual')
 # Align weekly observations by date, never subtract unrelated latest dates.
 keys=['FED總資產','財政部TGA','逆回購']; maps=[dict((p[0][:10],p[1]) for p in macro.get(k,{}).get('series',[])) for k in keys]
 dates=sorted(set(maps[0])&set(maps[1])&set(maps[2])); pts=[[d,maps[0][d]-maps[1][d]-1000*maps[2][d]] for d in dates]
 if pts:macro['FED淨流動性']={'series':pts,'source':'FRED WALCL − WTREGEN − RRPONTSYD × 1000；百萬美元，代理','asof':pts[-1][0],'status':'ok' if all(macro[k].get('status')=='ok' for k in keys) else 'stale'}
