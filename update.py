import json, datetime as dt, pathlib, io, os
import pandas as pd
import requests
import yfinance as yf
P=pathlib.Path('site/data.json'); now=dt.datetime.now(dt.timezone.utc)
old=json.loads(P.read_text()) if P.exists() else {}
markets={'台股':'^TWII','美股':'^GSPC','Nasdaq':'^IXIC','科技七巨頭':'MAGS','美國半導體':'SOXX','美國金融':'XLF','美國能源':'XLE','美國公用事業':'XLU','台灣晶圓代工':'2330.TW','台灣伺服器':'2382.TW','台灣散熱':'3017.TW','台灣PCB':'2368.TW','台灣電源':'2308.TW','台灣記憶體':'2408.TW','台灣金融':'2881.TW','大宗商品':'DBC','WTI原油':'CL=F','Brent原油':'BZ=F','天然氣':'NG=F','黃金':'GC=F','白銀':'SI=F','銅':'HG=F','短期美國公債':'SHY','中期美國公債':'IEF','長期美國公債':'TLT','短期投資級公司債':'VCSH','長期投資級公司債':'VCLT','短期高收益公司債':'SJNK','高收益公司債':'HYG','短期國庫券':'BIL','USD/TWD':'TWD=X','USD/JPY':'JPY=X','USD/KRW':'KRW=X','美元指數':'DX-Y.NYB'}
fred={'M2':'M2SL','FED總資產':'WALCL','財政部TGA':'WTREGEN','逆回購':'RRPONTSYD','金融緊縮NFCI':'NFCI','高收益信用利差':'BAMLH0A0HYM2','有效聯邦基金利率':'DFF','美國10年公債殖利率':'DGS10'}
def points(s):
 return [[str(i.isoformat()),round(float(v),6)] for i,v in s.dropna().items()]
def entry(s,source):
 p=points(s); assert p
 return {'series':p,'source':source,'asof':p[-1][0],'status':'ok'}
def fallback(group,k,e):
 print(k,str(e)); return dict(old.get(group,{}).get(k,{}),status='stale' if old.get(group,{}).get(k,{}).get('series') else 'missing')
a={}; b={}; intr={}
for k,t in markets.items():
 try:
  h=yf.Ticker(t).history(period='3mo',interval='1d',auto_adjust=True,timeout=15); a[k]=entry(h.Close,'Yahoo Finance '+t)
 except Exception as e:a[k]=fallback('market',k,e)
 if k.startswith('USD/'):
  try:intr[k]=entry(yf.Ticker(t).history(period='1d',interval='5m',timeout=15).Close,'Yahoo Finance '+t)
  except Exception as e:intr[k]=fallback('intraday',k,e)
for k,t in fred.items():
 try:
  r=requests.get('https://fred.stlouisfed.org/graph/fredgraph.csv',params={'id':t,'cosd':str((now-dt.timedelta(days=800)).date())},timeout=25);r.raise_for_status(); f=pd.read_csv(io.StringIO(r.text)); s=pd.Series(pd.to_numeric(f.iloc[:,1],errors='coerce').values,index=pd.to_datetime(f.iloc[:,0]));b[k]=entry(s,'https://fred.stlouisfed.org/series/'+t)
 except Exception as e:b[k]=fallback('macro',k,e)
def change(d,k,n):
 x=d.get(k,{});p=x.get('series',[]);return (p[-1][1]/p[-n-1][1]-1)*100 if x.get('status')=='ok' and len(p)>n and p[-n-1][1]!=0 else None
def signal(v,scale=1):return None if v is None else max(-2,min(2,v/scale))
manual=json.loads(pathlib.Path('manual.json').read_text());
# Manual data requires explicit expiration and provenance; never invent observations.
for k,v in manual.items():
 if not v.get('source') or not v.get('expires') or v['expires']<now.date().isoformat():v['status']='missing'
 else:v['status']='ok'
def mv(k):
 v=manual.get(k,{});return v.get('signal') if v.get('status')=='ok' else None
factors=[mv('升降息機率'),mv('購債與QE'),signal(change(b,'M2',12),3),None,signal(change(a,'WTI原油',20),-10),mv('GDP預估'),mv('企業獲利與估值'),mv('實際資金流'),signal(change(a,'USD/TWD',20),-2)]
p=b.get('金融緊縮NFCI',{});s=p.get('series',[])
if p.get('status')=='ok' and len(s)>4:factors[3]=signal(s[-5][1]-s[-1][1],.15)
weights={'台股':[15,10,10,10,5,10,10,15,15],'美股':[20,15,10,15,5,10,10,10,5]}
scores={}
for k,w in weights.items():
 coverage=sum(x for x,v in zip(w,factors) if v is not None);scores[k]={'coverage':coverage,'score':round(50+25*sum(x*v for x,v in zip(w,factors) if v is not None)/coverage,1) if coverage>=50 else None}
history=old.get('history',[]);history.append({'time':now.isoformat(),**{k:v['score'] for k,v in scores.items()}})
P.write_text(json.dumps({'updated':now.isoformat(),'market':a,'macro':b,'intraday':intr,'manual':manual,'factors':factors,'weights':weights,'scores':scores,'history':history[-1460:]},ensure_ascii=False,allow_nan=False))
