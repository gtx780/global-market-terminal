"""Public data adapters and citation-linked AI observations. No invented values."""
import datetime as dt, re, math, statistics, json
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup

def number(x):
 if isinstance(x,bool): raise ValueError('boolean')
 v=float(str(x).replace(',','')); assert math.isfinite(v); return v

def date(x,now,age):
 d=dt.date.fromisoformat(x); assert 0 <= (now.date()-d).days <= age; return d

def parse_rows(text,sources,now):
 # Each JSON line must carry an exact evidence URL from the search response.
 out={}
 for line in text.splitlines():
  try:
   x=json.loads(line.strip()); k=x['key']; v=number(x['value']); d=x['asof']; date(d,now,45); u=x['url']; assert u in sources; assert x['quote'] and len(x['quote'])<=400
   if k.startswith(('global:','us:')):
    assert x['unit']=='USD billion' and x['period']=='week' and abs(v)<10000
   elif k in ('TW:forward','US:forward','TW:pe','US:pe','TW:pb','US:pb','TW:yield'):
    assert x['unit']==('percent' if k.endswith(':yield') else 'multiple') and 0<v<150
   else:continue
   out[k]={'value':v,'asof':d,'source':u,'status':'ai_cited','quote':x['quote'],'basis':x['period']}
  except (ValueError,TypeError,KeyError,AssertionError):continue
 return out

def integrate(now,old,extra,diag,macro):
 rows=dict(old.get('metric_rows',{}))
 for k,x in list(rows.items()):
  try:date(x['asof'],now,45); rows[k]=dict(x,status='stale')
  except Exception:rows.pop(k)
 for name in ('AI｜基金資金流','AI｜政策與總經'):
  x=extra.get(name,{})
  if x.get('status')=='research':
   found=parse_rows(x['value'],{s['uri'] for s in x.get('sources',[])},now); rows.update(found);diag[name+' 結構化數據']=str(len(found))+' 筆；引用匹配非獨立核實'
 for prefix,name in [('global:','全球基金流向'),('us:','美國基金流向')]:
  subset={k[len(prefix):]:v for k,v in rows.items() if k.startswith(prefix)}
  if subset:
   latest=max(x['asof'] for x in subset.values()); subset={k:v for k,v in subset.items() if v['asof']==latest}; existing=extra.get(name,{})
   if existing.get('status') not in ('ok','manual'):extra[name]={'value':{k:v['value']*10 for k,v in subset.items()},'asof':latest,'source':'AI 引用匹配；未獨立核實；億美元','status':'ai_cited' if any(v['status']=='ai_cited' for v in subset.values()) else 'stale','items':subset}
 valuations={}
 for c in ('TW','US'):
  hist={p[0]:p[1] for p in old.get('valuations',{}).get(c,{}).get('series',[])}; source=''
  if c=='US':
   try:
    url='https://www.multpl.com/s-p-500-pe-ratio/table/by-month'; r=requests.get(url,timeout=20);r.raise_for_status(); h={}
    for tr in BeautifulSoup(r.text,'html.parser').select('tr'):
     td=tr.select('td')
     if len(td)!=2:continue
     try:d=dt.datetime.strptime(td[0].get_text(strip=True),'%b %d, %Y').date(); v=number(td[1].get_text(strip=True)); assert 0<v<150; h[d.isoformat()]=v
     except Exception:continue
    assert len(h)>=60;hist=h;source=url
   except Exception as e:
    diag['US PE history']=type(e).__name__+' '+str(e)[:180]
    try:
     from adapters import shiller
     h,source=shiller()
     # Do not mix monthly-average Shiller and another provider's series.
     hist=h;diag['US PE history fallback']=source
    except Exception as e:diag['US PE history fallback']=type(e).__name__+' '+str(e)[:180]
  else:
   try:
    import zipfile,io,pandas as pd
    # Incremental monthly backfill, bounded to 12 downloads per run.
    months=[(now.date().replace(day=1)-dt.timedelta(days=1)).replace(day=1)]
    for i in range(1,120):months.append((months[-1]-dt.timedelta(days=1)).replace(day=1))
    done={d[:7] for d in hist}; pending=[d for d in months if d.isoformat()[:7] not in done][:12]
    for d in pending:
     try:
      url=f'https://www.twse.com.tw/staticFiles/inspection/inspection/04/001/{d:%Y%m}_C04001.zip'; r=requests.get(url,timeout=8);r.raise_for_status()
      with zipfile.ZipFile(io.BytesIO(r.content)) as z:
       for n in z.namelist():
        if not n.lower().endswith('.csv'):continue
        raw=z.read(n); txt=raw.decode('utf-8-sig',errors='replace')
        if '本益比' not in txt:txt=raw.decode('cp950',errors='replace')
        import csv
        table=list(csv.reader(io.StringIO(txt))); idx=None
        for row in table:
         if any('本益比' in s for s in row):idx=next(i for i,s in enumerate(row) if '本益比' in s);continue
         if idx is not None and len(row)>idx and any(s.strip() in ('大盤','全體上市股票','全體上市公司','全市場','合計') for s in row[:idx]):
          v=number(row[idx]);assert 0<v<150;hist[d.isoformat()]=v;break
     except Exception as e:diag['TW PE '+d.strftime('%Y-%m')]=type(e).__name__+' '+str(e)[:120];continue
    source='TWSE C04001 月報（上市市場口徑）';diag['TW PE history']=f'{len(hist)} 月；逐次回補，未解析月份保留缺值'
   except Exception as e:diag['TW PE history']=type(e).__name__
  pts=sorted([d,v] for d,v in hist.items()); latest=pts[-1] if pts else None; ai=rows.get(c+':pe',{}); current=latest[1] if latest else ai.get('value'); asof=latest[0] if latest else ai.get('asof'); status='ok' if latest and (now.date()-dt.date.fromisoformat(latest[0])).days<=65 else 'stale' if latest else ai.get('status','missing')
  if ai.get('value') is not None and (not asof or ai['asof']>asof):
   current=ai['value'];asof=ai['asof'];status=ai['status']
  # Monthly samples, not daily-weighted. Require at least 90% coverage.
  stats={}
  for years in (5,10):
   monthly={d[:7]:v for d,v in pts if 0<=(now.date()-dt.date.fromisoformat(d)).days<=365.25*years}; vals=list(monthly.values());stats[str(years)]={'count':len(vals),'mean':statistics.mean(vals) if len(vals)>=years*12*.9 else None,'percentile':100*sum(v<=current for v in vals)/len(vals) if current and len(vals)>=years*12*.9 else None}
  y=macro.get('美國10年公債殖利率',{}); bond=y.get('series',[])[-1][1] if c=='US' and y.get('status')=='ok' and y.get('series') else rows.get('TW:yield',{}).get('value') if c=='TW' else None
  valuations[c]={'series':pts,'source':(ai.get('source') if status=='ai_cited' else None) or source or old.get('valuations',{}).get(c,{}).get('source') or ai.get('source'),'asof':asof,'status':status,'pe':current,'forward':rows.get(c+':forward',{}),'pb':rows.get(c+':pb',{}),'stats':stats,'earnings_yield':100/current if current else None,'bond':bond,'spread':100/current-bond if current and bond is not None else None}
 return rows,valuations
