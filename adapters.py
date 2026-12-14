import datetime as dt, re, requests, io
import pandas as pd

def get(url, **kw):
 r=requests.get(url,timeout=12,headers={'User-Agent':'Mozilla/5.0'},**kw)
 if not r.ok: raise ValueError(f'HTTP {r.status_code} {url}')
 return r

def foreign(now):
 errors=[]
 for offset in range(7):
  d=now.astimezone(dt.timezone(dt.timedelta(hours=8))).date()-dt.timedelta(days=offset)
  if d.weekday()>4:continue
  for url in ['https://www.twse.com.tw/rwd/zh/fund/BFI82','https://www.twse.com.tw/fund/BFI82']:
   try:
    j=get(url,params={'response':'json','dayDate':d.strftime('%Y%m%d'),'date':d.strftime('%Y%m%d'),'type':'day'}).json()
    row=next(r for r in j['data'] if '外資及陸資' in str(r[0]) and '自營商' not in str(r[0])); v=float(str(row[3]).replace(',','')); raw=str(j.get('date','')); assert raw==d.strftime('%Y%m%d');return {'series':[[d.isoformat(),v]],'source':url+' 外資及陸資 TWD','asof':d.isoformat(),'status':'ok'}
   except Exception as e:errors.append(f'{url}: {type(e).__name__} {str(e)[:100]}')
 raise ValueError('; '.join(errors[-4:]))

def nyfed():
 errors=[]
 for url in ['https://markets.newyorkfed.org/api/tsy/purchases/results/last/30.json','https://markets.newyorkfed.org/api/tsy/all/results/last/30.json']:
  try:
   j=get(url).json(); rows=[]
   for o in j.get('operations',[]):
    if 'purchase' not in str(o.get('operationType','')).lower() and '/purchases/' not in url:continue
    if o.get('totalAmtAccepted') is not None:rows.append([str(o['operationDate']),float(o['totalAmtAccepted'])])
   if not rows:raise ValueError('no purchase records; keys '+str(list(j)))
   return {'series':sorted(rows),'source':url+' accepted USD','asof':max(x[0] for x in rows),'status':'ok'}
  except Exception as e:errors.append(str(e)[:180])
 raise ValueError('; '.join(errors))

def shiller():
 url='https://www.econ.yale.edu/~shiller/data/ie_data.xls'; r=get(url); f=pd.read_excel(io.BytesIO(r.content),sheet_name='Data',header=None); out={}
 for row in f.itertuples(index=False,name=None):
  try:
   y=float(row[0]); year=int(y); month=round((y-year)*100); p=float(row[1]); e=float(row[4]); assert 1900<=year<=dt.date.today().year and 1<=month<=12 and 0<p/e<150;out[f'{year:04}-{month:02}-01']=p/e
  except Exception:continue
 if len(out)<120:raise ValueError('Shiller format or coverage insufficient')
 return out,url+' monthly average price / trailing earnings (Shiller)'
