(() => {
  const windows=['短期','中期','長期'], spans=['1 個月','3 個月','6–12 個月']
  const fmt=(v,n=2)=>Number.isFinite(v)?v.toLocaleString('zh-TW',{minimumFractionDigits:n,maximumFractionDigits:n}):'—'
  const pct=v=>(v>0?'+':'')+fmt(v*100)+'%'
  const tone=v=>v<40?'down':v<60?'neutral':'up'
  let active=1
  function plot(series,i) {
    const n=[20,60,252][i], period=[20,60,200][i], start=series.length-n-1
    const rows=series.slice(start), price=rows.map(r=>r[1])
    const avg=rows.map((_,j)=>start+j+1<period?null:series.slice(start+j-period+1,start+j+1).reduce((a,b)=>a+b[1],0)/period)
    const lo=Math.min(...price,...avg.filter(Number.isFinite)), hi=Math.max(...price,...avg.filter(Number.isFinite))
    const x=j=>6+472*j/n,y=v=>10+103*(hi-v)/(hi-lo||1)
    const path=values=>values.map((v,j)=>v==null?'':x(j)+','+y(v)).join(' ')
    return `<div class="plot"><div class="legend"><span style="color:#8bbcff">━ 收盤價</span>
      <span style="color:#efb65d">┄ ${period} 日均線</span><span>${n} 日報酬 <b class="${price[n]<price[0]?'down':'up'}">${pct(price[n]/price[0]-1)}</b></span></div>
      <svg viewBox="0 0 568 143" role="img" aria-label="${n} 個交易日的指數走勢與 ${period} 日均線">
      ${[0,.5,1].map(t=>`<path d="M6 ${10+t*103} H478" stroke="#2c3f56"/><text x="561" y="${15+t*103}" text-anchor="end" font-size="14" fill="#a6b6cb">${fmt(hi-t*(hi-lo),0)}</text>`).join('')}
      <polyline points="${path(avg)}" fill="none" stroke="#efb65d" stroke-width="1.8" stroke-dasharray="5 3"/>
      <polyline points="${path(price)}" fill="none" stroke="#8bbcff" stroke-linejoin="round" stroke-width="2.3"/>
      <circle cx="478" cy="${y(price[n])}" r="4" fill="#8bbcff"/>
      ${rows.map(([day,v],j)=>`<rect x="${x(j)-236/n}" width="${472/n}" height="120" fill="transparent"><title>${esc(day)}　收盤 ${fmt(v)}　均線 ${fmt(avg[j])}</title></rect>`).join('')}
      <text x="6" y="137" fill="#a6b6cb" font-size="14">${esc(rows[0][0])}</text><text x="478" y="137" text-anchor="end" fill="#a6b6cb" font-size="14">${esc(rows[n][0])}</text>
      </svg></div>`
  }
  function board(m,d) {
    const t=d.trends?.[m], title=m==='台股'?'台股 · 加權指數':'美股 · S&P 500'
    if(!t?.horizons)return `<article class="card">${title}<div data-feed="${m}"></div><p>完整日線不足，暫不評分。請等待資料更新。</p></article>`
    const h=t.horizons[windows[active]], year=t.horizons['長期']
    const row=(a,b)=>`<tr><td>${a}</td><td>${b}</td></tr>`
    return `<article class="board"><div class="head">
      <div><b>${title}</b><small>${esc(t.asof)} 收盤 ${t.status!=='ok'?'<span class="neutral">｜舊資料</span>':''}</small></div>
      <div style="text-align:right"><strong>收盤 ${fmt(t.close)}</strong><small>總經評分　${fmt(d.scores?.[m]?.score,1)} / 100</small></div></div>
      <div data-feed="${m}"></div>
      <div class="scores">${windows.map((w,i)=>{const a=t.horizons[w];return `<div class="cell ${i===active?'selected':''}"><small>${w} · ${spans[i]}</small><div class="${tone(a.score)}"><b>${fmt(a.score,1)}</b>${esc(a.label)}</div></div>`}).join('')}</div>
      <div class="readout"><span>距 252 日高點 <b class="down">${pct(year.drawdown)}</b></span><span>回撤風險 <b class="${year.drawdown<=-.1?'down':year.drawdown<=-.05?'neutral':'up'}">${esc(t.risk)}</b></span></div>
      ${plot(t.series,active)}
      <details><summary>${windows[active]}指標與計分明細</summary>
      <table>${Object.entries(h.components).map(([k,v])=>row(esc(k),fmt(v,1)+' 分')).join('')}</table>
      <p>均線變化與 ${h.lag} 個交易日前比較</p>
      <table>${Object.entries(h.slopes).map(([n,v])=>row(n+' 日均線',fmt(t.ma[n])+' / '+pct(v))).join('')}
      ${Object.entries(h.returns).map(([n,v])=>row(n+' 日動能',pct(v))).join('')}
      ${row('RSI 14'+(active===2?'（不計分）':''),fmt(t.rsi))}
      ${row('MACD / 訊號線',fmt(t.macd)+' / '+fmt(t.signal))}
      ${row('MACD 柱值',fmt(t.histogram))}
      ${row(h.window+' 日高點',fmt(h.peak)+' · '+esc(h.peak_date))}
      ${row('自高點回撤',pct(h.drawdown))}</table><small>來源　${esc(t.source)} · 當地收盤</small></details></article>`
  }
  window.renderTrends=(data)=>{
    const panel=document.getElementById('trendPanel')
    panel.innerHTML=`<div class="strip"><div class="switch">${windows.map((w,i)=>`<button type="button" aria-pressed="${active===i}">${w} ${spans[i]}</button>`).join('')}</div>
      <span class="sub">切換收盤走勢與明細 · 盤中報價不計入技術分數</span></div>
      <div class="pair"></div>
      <details class="rules"><summary>如何解讀分數與風險？</summary>
      <p>0–100 分描述已發生的價格趨勢，分數不代表上漲機率。低於 20 為強勢空頭，20 至未滿 40 偏空，40 至未滿 60 震盪中性，60 至未滿 80 偏多，80 以上強勢多頭。規則尚未經績效回測。</p>
      <p>各項等權平均。收盤高於均線、均線上升、動能為正、MACD 柱值為正各得 100 分，反向 0 分，持平 50 分。同項有多條均線或多個期間時先取平均。RSI ≥ 55 得 100 分，≤ 45 得 0 分，其餘 50 分。長期不計 RSI，合併 120 與 252 日動能。</p>
      <p>短、中、長期各以 20、60、252 日最高收盤價計算回撤。跌幅分界為 3%／7%、5%／10%、10%／20%，每達一道分界，該項由 100 分降到 50 或 0 分。回撤風險另按 252 日跌幅分級，未滿 5% 低，5% 起中，10% 起高，20% 起極高。</p>
      <p>採交易所當地日期。台北 13:45、紐約 16:15 後才納入當日行情，避免混用盤中價。總經分數沿用原有資料更新時間。</p></details>`
    const pair=panel.querySelector('.pair'), buttons=panel.querySelectorAll('button')
    function select(i){
      active=i
      buttons.forEach((button,j)=>button.setAttribute('aria-pressed',String(i===j)))
      pair.innerHTML=['台股','美股'].map(m=>board(m,data)).join('')
      window.quoteFeed?.paint()
    }
    buttons.forEach((button,i)=>button.onclick=()=>select(i))
    select(active)
  }
})()
