// Quotes are a separate view. Never insert intraday prices into daily indicators.
(() => {
  const config = {
    台股: ['TWS:TSE01:INDEX','Asia/Taipei',540,810,'https://invest.cnyes.com/index/TWS/TSE01'],
    美股: ['GI:INX:INDEX','America/New_York',570,960,'https://invest.cnyes.com/index/GI/INX']
  }
  const url='https://ws.api.cnyes.com/ws/api/v1/quote/quotes/'+Object.values(config).map(c=>c[0]).join(',')
  const markets=Object.keys(config), latest={}, ok={}
  let busy=false, lastAttempt=0, timer
  const number=n=>n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
  function local(ms,zone){
    const parts=new Intl.DateTimeFormat('en-US',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',
      weekday:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(ms)
    const d=Object.fromEntries(parts.map(x=>[x.type,x.value]))
    return {date:d.year+'-'+d.month+'-'+d.day,time:d.hour+':'+d.minute+':'+d.second,
      weekday:!['Sat','Sun'].includes(d.weekday),minutes:Number(d.hour)*60+Number(d.minute)}
  }
  function read(rows,m,now){
    const r=rows.find(x=>x?.['0']===config[m][0])
    const price=r?.['6'], prev=r?.['21'], epoch=r?.['200007']
    if(!Number.isFinite(price)||price<=0||!Number.isInteger(epoch)||epoch<1600000000||
       epoch*1000>now+120000||epoch*1000<(latest[m]?.ms||0))return null
    return {price,ms:epoch*1000,prev:Number.isFinite(prev)&&prev>0?prev:null}
  }
  function paint(){
    const now=Date.now()
    for(const m of markets){
      const [,zone,start,end,link]=config[m]
      const q=latest[m], t=local(now,zone)
      const regular=t.weekday&&t.minutes>=start&&t.minutes<end
      const asof=q&&local(q.ms,zone), age=q?Math.floor((now-q.ms)/60000):null
      const close=typeof D==='object'?D.trends?.[m]:null
      const older=close?.asof && asof && (close.asof>asof.date ||
        (close.asof===asof.date && asof.minutes<end))
      const show=q&&!older
      let message=busy?'查詢中…':'連線未成功'
      let warn=false
      if(older){message='來源早於收盤資料，未採用';warn=true}
      else if(show){
        warn=!ok[m]||age>4320||(regular&&age>=20)||
          (t.weekday&&t.minutes>=end+15&&(asof.date<t.date||asof.minutes<end))
        message=!ok[m]?'更新失敗 · 保留上次報價':warn?'報價可能過期':
          regular&&asof.date===t.date?'盤中報價':'最近報價'
      }else if(!busy)warn=true
      const delta=show&&q.prev!=null?q.price-q.prev:null
      const change=delta==null?'':(delta>0?'+':'')+number(delta)+' ('+(delta>0?'+':'')+number(100*delta/q.prev)+'%)'
      const price=show?number(q.price):'—'
      document.querySelectorAll('[data-feed="'+m+'"]').forEach(el=>{
        el.innerHTML='<div class="qLine"><a href="'+link+'" target="_blank" rel="noopener noreferrer">鉅亨網 ↗</a>'+
          '<span class="'+(warn?'qWarn':'sub')+'">'+message+'</span></div>'+
          (show?'<div class="qLine"><strong>'+price+'</strong><b class="'+(delta>0?'up':delta<0?'down':'')+'">'+change+'</b></div>'+
          '<small>報價時間　'+asof.date+' '+asof.time+' '+(m==='台股'?'台北':'紐約')+'</small>':
          '<small>盤中價暫缺，請參考下方附日期的快照。</small>')
      })
    }
    const stamp=document.getElementById('quoteStatus')
    if(stamp)stamp.textContent=(busy?'查詢中':lastAttempt?'上次查詢 '+local(lastAttempt,'Asia/Taipei').time+' 台北':'等待查詢')+' · 每 60 秒查詢，來源可能延遲'
  }
  async function poll(){
    if(busy||document.hidden)return
    clearTimeout(timer)
    busy=true
    paint()
    const control=new AbortController(),timeout=setTimeout(()=>control.abort(),10000)
    try{
      const res=await fetch(url,{cache:'no-store',credentials:'omit',signal:control.signal,referrerPolicy:'no-referrer'})
      if(!res.ok)throw Error('HTTP '+res.status)
      const body=await res.json()
      if(body.statusCode!==200||!Array.isArray(body.data))throw Error('invalid quotes')
      for(const m of markets){
        const q=read(body.data,m,Date.now())
        ok[m]=Boolean(q)
        if(q)latest[m]=q
      }
    }catch(e){
      for(const m of markets)ok[m]=false
    }finally{
      clearTimeout(timeout)
      busy=false
      lastAttempt=Date.now()
      paint()
      timer=setTimeout(poll,60000)
    }
  }
  window.quoteFeed={paint,poll}
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll()})
  window.addEventListener('online',poll)
  window.addEventListener('DOMContentLoaded',poll)
})()
