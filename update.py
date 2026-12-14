import json, datetime as dt, pathlib, io, os
import pandas as pd
import math
from urllib.parse import urlsplit
import requests
import yfinance as yf
P=pathlib.Path('site/data.json'); now=dt.datetime.now(dt.timezone.utc)
old=json.loads(P.read_text()) if P.exists() else {}
markets={'台股':'^TWII','美股':'^GSPC','Nasdaq':'^IXIC','科技七巨頭':'MAGS','美國半導體':'SOXX','美國金融':'XLF','美國能源':'XLE','美國公用事業':'XLU','台灣晶圓代工':'2330.TW','台灣伺服器':'2382.TW','台灣散熱':'3017.TW','台灣PCB':'2368.TW','台灣電源':'2308.TW','台灣記憶體':'2408.TW','台灣金融':'2881.TW','大宗商品':'DBC','WTI原油':'CL=F','Brent原油':'BZ=F','天然氣':'NG=F','黃金':'GC=F','白銀':'SI=F','銅':'HG=F','短期美國公債':'SHY','中期美國公債':'IEF','長期美國公債':'TLT','短期投資級公司債':'VCSH','長期投資級公司債':'VCLT','短期高收益公司債':'SJNK','高收益公司債':'HYG','短期國庫券':'BIL','USD/TWD':'TWD=X','USD/JPY':'JPY=X','USD/KRW':'KRW=X','美元指數':'DX-Y.NYB'}
markets.update({'道瓊':'^DJI','費城半導體':'^SOX','日經':'^N225','韓國股市':'^KS11','鉑金':'PL=F','鈀金':'PA=F','玉米':'ZC=F','小麥':'ZW=F','黃豆':'ZS=F'})
fred={'M2':'M2SL','FED總資產':'WALCL','財政部TGA':'WTREGEN','逆回購':'RRPONTSYD','金融緊縮NFCI':'NFCI','高收益信用利差':'BAMLH0A0HYM2','有效聯邦基金利率':'DFF','美國10年公債殖利率':'DGS10'}
def points(s):
 return [[str(i.isoformat()),round(float(v),6)] for i,v in s.dropna().items()]
def entry(s,source):
 p=points(s); assert p
 return {'series':p,'source':source,'asof':p[-1][0],'status':'ok'}
def fallback(group,k,e):
 print(k,type(e).__name__); return dict(old.get(group,{}).get(k,{}),status='stale' if old.get(group,{}).get(k,{}).get('series') or old.get(group,{}).get(k,{}).get('value') else 'missing')
a={}; b={}; intr={}; diagnostics={}
fred.update({'FED持有公債':'TREAST','FED持有MBS':'WSHOMCB','美國2年公債殖利率':'DGS2','美國30年公債殖利率':'DGS30','殖利率曲線':'T10Y2Y','VIX':'VIXCLS','GDPNow':'GDPNOW','政策利率上限':'DFEDTARU','政策利率下限':'DFEDTARL','台幣官方日線':'DEXTAUS','日圓官方日線':'DEXJPUS','韓元官方日線':'DEXKOUS'})
fred.update({'美國3個月公債殖利率':'DGS3MO','美國5年公債殖利率':'DGS5','美國20年公債殖利率':'DGS20','10年－3個月利差':'T10Y3M','投資級信用利差':'BAMLC0A0CM'})
def get(url,**kw):
 r=requests.get(url,timeout=20,**kw);r.raise_for_status();return r

def fredseries(t):
 key=os.getenv('FRED_API_KEY')
 if key:
  try:
   j=get('https://api.stlouisfed.org/fred/series/observations',params={'series_id':t,'api_key':key,'file_type':'json','observation_start':str((now-dt.timedelta(days=800)).date())}).json()['observations']
   s=pd.Series([float(x['value']) if x['value']!='.' else float('nan') for x in j],index=pd.to_datetime([x['date'] for x in j]));return entry(s,'FRED API '+t)
  except Exception as e:diagnostics['FRED API '+t]=type(e).__name__+'；改用 CSV'
 r=get('https://fred.stlouisfed.org/graph/fredgraph.csv',params={'id':t,'cosd':str((now-dt.timedelta(days=800)).date())});f=pd.read_csv(io.StringIO(r.text));return entry(pd.Series(pd.to_numeric(f.iloc[:,1],errors='coerce').values,index=pd.to_datetime(f.iloc[:,0])),'FRED CSV '+t)

for k,t in markets.items():
 try:
  h=yf.Ticker(t).history(period='3mo',interval='1d',auto_adjust=True,timeout=15); a[k]=entry(h.Close,'Yahoo Finance '+t)
 except Exception as e:a[k]=fallback('market',k,e)
 if k.startswith('USD/'):
  try:intr[k]=entry(yf.Ticker(t).history(period='1d',interval='5m',timeout=15).Close,'Yahoo Finance '+t)
  except Exception as e:intr[k]=fallback('intraday',k,e)
for k,t in fred.items():
 try:
  b[k]=fredseries(t)
 except Exception as e:b[k]=fallback('macro',k,e)
def change(d,k,n):
 x=d.get(k,{});p=x.get('series',[]);return (p[-1][1]/p[-n-1][1]-1)*100 if x.get('status')=='ok' and len(p)>n and p[-n-1][1]!=0 else None
def signal(v,scale=1):return None if v is None else max(-2,min(2,v/scale))
manual=json.loads(pathlib.Path('manual.json').read_text()) if pathlib.Path('manual.json').exists() else {};
# Manual data requires explicit expiration and provenance; never invent observations.
for k,v in manual.items():
 if not v.get('source') or not v.get('expires') or v['expires']<now.date().isoformat():v['status']='missing'
 else:v['status']='ok'
def mv(k):
 v=manual.get(k,{});return v.get('signal') if v.get('status')=='ok' else None
# Explicitly separate estimates and actual flows.
extra={}; details={}
def collect(k,fn):
 try:extra[k]=fn()
 except Exception as e:extra[k]=fallback('extra',k,e);diagnostics[k]=type(e).__name__+' '+str(e)[:500]
def imf():
 j=get('https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/USA/TWN').json()['values']['NGDP_RPCH']; out={}
 for c in ['USA','TWN']:
  for y in [now.year,now.year+1]:out[c+' '+str(y)]=float(j[c][str(y)])
 return {'value':out,'source':'IMF WEO DataMapper NGDP_RPCH','asof':now.date().isoformat(),'status':'ok'}
collect('台美全年GDP預測',imf)
def foreign():
 j=get('https://www.twse.com.tw/rwd/zh/fund/BFI82',params={'response':'json','date':now.astimezone(dt.timezone(dt.timedelta(hours=8))).strftime('%Y%m%d'),'type':'day'}).json()
 rows=j['data']; row=next(r for r in rows if '外資及陸資' in str(r[0]) and '自營商' not in str(r[0])); v=float(str(row[3]).replace(',',''))
 date=str(j.get('date','')); assert len(date)==8 and date.isdigit()
 return {'series':[[date[:4]+'-'+date[4:6]+'-'+date[6:],v]],'source':'TWSE BFI82 外資及陸資淨買賣超 TWD','asof':date[:4]+'-'+date[4:6]+'-'+date[6:],'status':'ok'}
from adapters import foreign as foreign_v32, nyfed as nyfed_v32
collect('台股外資淨買賣超',lambda:foreign_v32(now))
def nyfed():
 j=get('https://markets.newyorkfed.org/api/tsy/all/results/last/30.json').json(); ops=j.get('operations',[]); rows=[]
 for o in ops:
  if 'purchase' in str(o.get('operationType','')).lower() and o.get('totalAmtAccepted') is not None:rows.append([str(o['operationDate']),float(o['totalAmtAccepted'])])
 if not rows:raise ValueError('No verified purchase records')
 return {'series':sorted(rows),'source':'NY Fed Treasury operations accepted amounts USD','asof':max(x[0] for x in rows),'status':'ok'}
collect('NY Fed 公債購買成交',nyfed_v32)
from enrich import enrich
enrich(now,old,b,extra,diagnostics)
from ai_research import research
try: ai_budget=research(now,old,extra,diagnostics)
except Exception as e:
 diagnostics["AI research"]=type(e).__name__; ai_budget=old.get("ai_budget",{})
from metrics import integrate
try: metric_rows,valuations=integrate(now,old,extra,diagnostics,b)
except Exception as e:
 diagnostics['V3.1 metrics']=type(e).__name__;metric_rows=old.get('metric_rows',{});valuations=old.get('valuations',{})
from seed import apply
flow_history=apply(now,old,extra,metric_rows,valuations)
for k,alt in [('USD/TWD','台幣官方日線'),('USD/JPY','日圓官方日線'),('USD/KRW','韓元官方日線')]:
 if a[k].get('status')!='ok' and b[alt].get('status')=='ok':a[k]=dict(b[alt],source=b[alt]['source']+'（日線備援）')
def delta(d,k,n):
 x=d.get(k,{});p=x.get('series',[]);return p[-1][1]-p[-n-1][1] if x.get('status')=='ok' and len(p)>n else None
def fresh(x,days):
 try:return x.get('status')=='ok' and (now.date()-dt.date.fromisoformat(x['asof'][:10])).days<=days
 except Exception:return False
# Policy proxy: 2y yield vs effective overnight rate, not meeting probability.
r=b['有效聯邦基金利率']; y=b['美國2年公債殖利率']; rate=None
if fresh(r,10) and fresh(y,10):rate=signal(r['series'][-1][1]-y['series'][-1][1],.75)
# Balance sheet proxy: holdings change, not proof of QE or gross purchases.
t=change(b,'FED持有公債',4); m=change(b,'FED持有MBS',4); qe=signal((t+m)/2,1) if t is not None and m is not None else None
p=delta(b,'金融緊縮NFCI',4); fx=[change(a,k,20) for k in ['USD/TWD','USD/JPY','USD/KRW']]; fx=[x for x in fx if x is not None]
base=[rate,qe,signal(change(b,'M2',12),3),signal(-p,.15) if p is not None else None,signal(change(a,'WTI原油',20),-10),None,None,None,signal(-sum(fx)/len(fx),2) if len(fx)>=2 else None]
weights={'台股':[15,10,10,10,5,10,10,15,15],'美股':[20,15,10,15,5,10,10,10,5]}
manualkeys={0:'升降息機率',1:'購債與QE',5:'GDP預估',6:'企業獲利與估值',7:'實際資金流'}
scores={}; market_factors={}; factor_notes={}
for k,w in weights.items():
 f=base.copy(); notes=['2年殖利率與隔夜利率差（代理）','公債及MBS持有量4週變化（代理）','M2年增率','NFCI四週變化','WTI約一月變化','IMF全年GDP預測差','缺少估值','缺少實際資金流','三幣平均約一月變化']
 g=extra['台美全年GDP預測']; c='TWN' if k=='台股' else 'USA'
 official=extra.get('台灣GDP官方' if c=='TWN' else 'FED SEP',{}); ov=official.get('value',{}); ov=ov if c=='TWN' else ov.get('GDP',{}); current=ov.get(str(now.year)); nxt=ov.get(str(now.year+1)); official_ok=official.get('status') in ('ok','seed','manual') and current is not None and nxt is not None
 if official_ok or g.get('status')=='ok':
  if not official_ok: current=g['value'][c+' '+str(now.year)]; nxt=g['value'][c+' '+str(now.year+1)]
  baseline=3 if c=='TWN' else 2
  f[5]=signal(.6*(nxt-baseline)+.2*(current-baseline)+.2*(nxt-current),2);notes[5]=('主計總處' if c=='TWN' else 'FED SEP Q4/Q4')+' GDP（未回測）' if official_ok else 'IMF GDP 備援（未回測）'
 z=extra['台股外資淨買賣超']
 if k=='台股' and fresh(z,5):f[7]=signal(z['series'][-1][1]/1e9,20);notes[7]='TWSE單日外資淨買賣超（非全球基金流）'
 v=valuations.get('TW' if k=='台股' else 'US',{}); pct=v.get('stats',{}).get('10',{}).get('percentile')
 if v.get('status')=='ok' and pct is not None:f[6]=signal((50-pct)/25);notes[6]='歷史本益比分位（未回測）'
 for i,key in manualkeys.items():
  v=mv(key)
  if isinstance(v,(int,float)) and math.isfinite(v) and -2<=v<=2:f[i]=v;notes[i]='人工資料：'+key
 coverage=sum(x for x,v in zip(w,f) if v is not None);scores[k]={'coverage':coverage,'score':round(50+25*sum(x*v for x,v in zip(w,f) if v is not None)/coverage,1) if coverage>=50 else None};market_factors[k]=f;factor_notes[k]=notes
history=old.get('history',[]);history.append({'time':now.isoformat(),'model':'V3.3','coverage':{k:v['coverage'] for k,v in scores.items()},**{k:v['score'] for k,v in scores.items()}})
for group in [a,b,intr,extra]:
 for k,x in group.items():
  if x.get('status') not in ('ok','research'):diagnostics.setdefault(k,x.get('status','missing'))
result={**old,'flow_history':flow_history,'ai_budget':ai_budget,'metric_rows':metric_rows,'valuations':valuations,'updated':now.isoformat(),'market':a,'macro':b,'intraday':intr,'manual':manual,'extra':extra,'diagnostics':diagnostics,'factors':market_factors['台股'],'market_factors':market_factors,'factor_notes':factor_notes,'weights':weights,'scores':scores,'history':history[-1460:]}
tmp=P.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False));tmp.replace(P)
