import json, pathlib, datetime as dt
P=pathlib.Path(__file__).parent/'site'/'seed.json'
def load():return json.loads(P.read_text())
def apply(now,old,extra,rows,vals):
 s=load()
 for k,v in s['extra'].items():
  x=extra.get(k,{})
  if not x.get('value') or not x.get('asof') or x['asof']<=v['asof']:extra[k]=dict(v,status='seed' if (now.date()-dt.date.fromisoformat(v['asof'])).days<=120 else 'stale')
 for c,seed in s['valuations'].items():
  v=vals.setdefault(c,{})
  if not v.get('pe') or (v.get('asof') or '')<seed['asof']:
   v.update({k:seed[k] for k in ('pe','asof','source')});v['status']='seed';v['earnings_yield']=100/v['pe'];v['spread']=v['earnings_yield']-v['bond'] if v.get('bond') is not None else None
   # Different providers: do not rank current snapshot against unrelated series.
   v['stats']={k:dict(x,percentile=None) for k,x in v.get('stats',{}).items()}
  for k in ('forward','pb'):
   if k in seed and (not v.get(k,{}).get('value') or (v[k].get('asof') or '')<seed[k]['asof']):v[k]=seed[k]
  if not v.get('series'):v['series']=seed.get('series',[]);v['history_source']=seed.get('history_source')
  if 'forward_stats' in seed:v['forward_stats']=seed['forward_stats']
 hist={ (x['asof'],x['name']):x for x in s['flows'] }
 for x in old.get('flow_history',[]):hist[(x['asof'],x['name'])]=x
 # Keep AI observations separate from published Lipper history.
 return sorted(hist.values(),key=lambda x:(x['asof'],x['name']))
