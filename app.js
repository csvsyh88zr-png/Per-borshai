'use strict'
const el = id => document.getElementById(id)
const number = n => n.toLocaleString('nb-NO', {maximumFractionDigits: 3})
const kr = n => number(n) + ' kr'
const time = stamp => new Date(stamp).toLocaleString('nb-NO', {
  timeZone:'Europe/Oslo', dateStyle:'short', timeStyle:'short'
})
function line(parent, text, url) {
  const row = document.createElement('div')
  row.className = 'row'
  const node = document.createElement(url ? 'a' : 'span')
  if (url && (url.startsWith('https://') || url.startsWith('/') || url.startsWith('?rapport='))) node.href = url
  node.textContent = text
  row.append(node)
  parent.append(row)
}
function rows(parent, entries, empty) {
  parent.replaceChildren()
  if (!entries?.length) line(parent, empty)
  else entries.forEach(args => line(parent,...args))
}
function trades(parent, entries) {
  rows(parent, entries.slice().reverse().map(h => [
    time(h.tid)+' · '+h.type+' '+h.antall+' × '+company(p,h.ticker)+' à '+kr(h.kurs)+' · '+h.grunn+fee(h)
  ]), 'Ingen handler')
}
function graph(data) {
  const values = data.map(pair => pair[1])
  const min = Math.min(...values), max = Math.max(...values)
  const points = values.map((n,i) => [
    i*298/Math.max(1, values.length-1)+1, max===min ? 40 : 75-70*(n-min)/(max-min)
  ].join(','))
  document.querySelector('polyline').setAttribute('points',points.join(' '))
  el('range').textContent = data.length < 2 ? 'Venter på flere målinger' :
    time(data[0][0])+' – '+time(data.at(-1)[0])+' · Lav '+kr(min)+' · Høy '+kr(max)
}
function product(key) {
  if (/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(key)) return 'https://live.euronext.com/en/product/equities/'+key+'-XOSL'
}
function heading(box,text) {
  const title = document.createElement('h3')
  title.textContent = text
  box.append(title)
}
function result(s) {
  return s?.antall ? s.treff+' % positive · '+s.vunnet+' vunnet, '+s.tap+' tapt, '+
    (s.antall-s.vunnet-s.tap)+' uendret av '+s.antall+' avsluttede handler · Netto '+kr(s.netto) :
    'Ingen avsluttede handler å måle ennå.'
}
function impact(box,x) {
  line(box,x.tittel+' ↗',x.url)
  line(box,x.kilde+(x.hentet?' · hentet '+time(x.hentet):'')+' · '+time(x.tid)+' · '+x.mal+' · '+
    (x.treff.join(', ')||'Ingen entydig retning')+'. Betydning '+x.styrke+
    ' × kildevekt '+number(x.tillit)+' × aktualitet '+number(x.aktualitet)+
    (x.mal==='Marked'?' × markedsvekt 0,4':'')+' = '+number(x.poeng)+' poeng.')
}
function limits(items,key) {
  const points = items.filter(x=>x.mal==='Marked'||x.mal===key).reduce((sum,x)=>sum+x.poeng,0)
  const n = Math.min(3,Math.max(-3,points))
  return number(n)+' poeng · '+(n<=-1.5?'Kjøpsstopp og salg ved neste gyldige kontroll':
    'Kjøp fra +'+number(Math.max(.25,1-n))+' % til +5 % · salg ved '+number(Math.min(-.25,-2-n))+' %')
}
function table(box, headers, data) {
  const wrap=document.createElement('div'); wrap.style.cssText='overflow-x:auto;margin:12px 0';
  const t=document.createElement('table'); t.style.cssText='width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums';
  for(const [i,values] of [headers,...data].entries()){
    const tr=t.insertRow();
    for(const [j,v] of values.entries()){
      const td=document.createElement(i?'td':'th'); tr.append(td);
      td.style.cssText='padding:9px 5px;border-bottom:1px solid #34445a;text-align:'+(j?'right':'left')+';overflow-wrap:normal';
      td.textContent=v;
      if(!i)td.style.color='#e9bd59';
      else if(typeof v==='string'&&/^[+−-]/.test(v))td.style.color=v.startsWith('+')?'#38e89b':'#ff9292';
    }
  }
  wrap.append(t);box.append(wrap);
}
const company = (p,key) => {
  const x=p.navn?.[key]
  return x ? x.navn+' ('+x.ticker+')' : key
}
const fee = h => h.kurtasje==null?'':' · kurtasje '+kr(h.kurtasje)
function candidates(box,r,moves,items) {
  heading(box,'Aksjer å følge')
  line(box,'Vi krever verifisert navn, oppgang på 1–5 % og positiv selskapsnyhet med minst ett samlet poeng. Rangert etter prosentvis oppgang pluss poeng. Historiske observasjoner gir ingen garanti.')
  const picks=moves.map(x=>{
    const sources=items.filter(e=>e.mal===x.ticker)
    const points=Math.min(3,items.filter(e=>e.mal===x.ticker||e.mal==='Marked').reduce((s,e)=>s+e.poeng,0))
    return {...x,sources,points}
  }).filter(x=>r.navn?.[x.ticker] && x.change>=1 && x.change<=5 && x.points>=1 &&
    x.sources.some(e=>e.poeng>0) && !x.sources.some(e=>e.poeng<0) && x.n+29<=4000)
    .sort((a,b)=>b.change+b.points-a.change-a.points).slice(0,5)
  if(!picks.length) line(box,'Ingen kandidater oppfyller kravene med tilgjengelige data.')
  picks.forEach((x,i)=>{
    heading(box,(i+1)+'. '+company(r,x.ticker))
    line(box,kr(x.n)+' · +'+number(x.change)+' % · '+number(x.points)+' nyhetspoeng ↗',product(r.navn[x.ticker].isin))
    for(const e of x.sources.filter(e=>e.poeng>0)) line(box,'Mulig kurstrigger · '+e.treff.join(', ')+' ↗',e.url)
    line(box,'Risiko for reversering. Ved inngang på observert kurs ligger første stopp på '+kr(x.n*.97)+'. Kursgap kan gi større tap. Minst 58 kr i kurtasje tur-retur.')
  })
}
function search(p) {
  const form=el('search')
  form.onsubmit=e=>{
    e.preventDefault()
    const q=el('question').value.trim().toLowerCase().replace(/\?$/,'')
    const box=el('answer')
    box.replaceChildren()
    const facts=[
      [/^(hvor mye kontanter har jeg|hvor mye har jeg i kontanter|kontanter|saldo)$/,()=> 'Kontanter · '+kr(p.kontanter)],
      [/^(verdi|porteføljeverdi|hva er porteføljen verdt)$/,()=>kr(p.portefoljeverdi)],
      [/^(treff|treffsikkerhet|hva er treffsikkerheten)$/,()=>result(p.statistikk)],
      [/^(kurtasje|hva har jeg betalt i kurtasje)$/,()=> 'Registrert kurtasje · '+kr(p.handler.reduce((s,h)=>s+(h.kurtasje??0),0))],
      [/^(avkastning|hva er avkastningen)$/,()=>number(p.avkastning)+' %']
    ]
    const fact=facts.find(([pattern])=>pattern.test(q))
    const query=q.replace(/^(kurs( på)?|hva er kursen på|nyheter( om)?|handler( for)?) /,'')
    const keys=Object.keys(p.kurser||{}).filter(k=>[k,p.navn?.[k]?.ticker,p.navn?.[k]?.navn].some(v=>v?.toLowerCase()===query))
    if(fact) line(box,fact[1]())
    else if(keys.length===1) {
      const k=keys[0], price=p.kurser[k]
      if(q.startsWith('nyheter ')) rows(box,(p.hendelser||[]).filter(x=>x.mal===k).map(x=>[time(x.tid)+' · '+x.tittel,x.url]),'Ingen registrerte selskapsnyheter.')
      else if(q.startsWith('handler ')) trades(box,p.handler.filter(h=>h.ticker===k),p)
      else line(box,company(p,k)+' · '+kr(price.kurs)+' · '+time(price.tid),product(p.navn?.[k]?.isin||k))
    } else return line(box,'Jeg mangler et entydig, dokumentert svar. Prøv eksemplene over.')
    line(box,'Simulatorens data · '+p.sist_oppdatert+' ↗','portfolio.json')
  }
}
function report(box,p,name) {
  const morning = box.dataset.key==='morgen'
  const r = p[box.dataset.key]
  if (r && box.dataset.shown===r.tid) return
  box.dataset.shown = r?.tid||''
  box.replaceChildren()
  const nav = document.createElement('details')
  const summary = document.createElement('summary')
  summary.textContent = 'Rapportarkiv · velg dato'
  nav.append(summary)
  line(nav,'Nyeste rapport',location.pathname)
  for (const file of p.arkiv||[]) {
    if(file.endsWith('-'+box.dataset.key+'.json')) line(nav,file.slice(0,10),'?rapport='+file)
  }
  box.append(nav)
  if (!r) return line(box,name?'Kunne ikke åpne arkivfilen.':'Ingen rapport ennå. Neste rapport på en børsdag kl. '+(morning?'08.45':'17.30'))
  box.style.cssText='font-size:15px;line-height:1.55;overflow-wrap:anywhere';
  heading(box,morning?'☀️ Morgenanalyse':'🌙 Kveldsanalyse');
  line(box,'Generert '+r.tid+(r.forsinket?' · forsinket. Nyheter og portefølje gjelder genereringstidspunktet.':''));
  table(box,['Portefølje','Beløp'],[['Verdi',kr(r.verdi)],['Kontanter',kr(r.kontanter)],['Avkastning',r.avkastning==null?'–':number(r.avkastning)+' %']])
  if (r.feil?.length) line(box,'Databegrensninger · '+r.feil.join(', '))
  if (!morning) line(box,'Dagens resultat '+kr(r.resultat))
  if(r.avkastning!=null) line(box,'Samlet avkastning '+number(r.avkastning)+' %')
  const ranked = Object.entries(r.kurser).map(([ticker,n])=>{
    const base = r.referanse?.[ticker]
    return {ticker,n,change:base && (!morning||r.forrige) ? 100*(n/base-1) : null}
  }).sort((a,b)=>(b.change??-Infinity)-(a.change??-Infinity))
  const moves = ranked.filter(x=>x.change!=null)
  const up = moves.filter(x=>x.change>0).length
  const down = moves.filter(x=>x.change<0).length
  const describe = x => company(r,x.ticker)+' · '+kr(x.n)+' · '+(x.change==null?'Mangler sammenligning':number(x.change)+' %')
  heading(box,morning?'Før åpning · '+(r.forrige||'forrige børsdag'):'Etter stengetid')
  line(box,ranked.length+' observerte XOSL-papirer. '+(morning?
    'Fra første til siste observerte handel forrige børsdag. Dette er historikk før åpning.':
    'Siste observerte handel mot forrige børsdags siste handel.'))
  if(moves.length) {
    const mean = moves.reduce((s,x)=>s+x.change,0)/moves.length
    line(box,up+' steg, '+down+' falt og '+(moves.length-up-down)+' var uendret. Likvektet snitt '+
      number(mean)+' %. '+(up>down?'Flertallet med kursendring steg.':up<down?'Flertallet med kursendring falt.':'Like mange steg som falt.'))
    line(box,'Høyeste endring · '+describe(moves[0]))
    line(box,'Laveste endring · '+describe(moves.at(-1)))
  } else line(box,'Ingen sammenlignbare kurser.')
  candidates(box,r,moves,r.hendelser||[])
  heading(box,'📰 Nyheter og beslutningsgrunnlag')
  const items = r.hendelser||[]
  if (!items.length) {
    line(box,'Ingen vektede meldinger tilgjengelig.')
    for (const item of [...r.nyheter,...r.meldinger]) line(box,...item)
  }
  items.forEach(x=>impact(box,x))
  if(r.hendelser) {
    heading(box,morning?'Plan for neste kontroll':'Grenser ved rapporttidspunktet')
    line(box,'Alle papirer før selskapstillegg · '+limits(items,''))
    for(const key of new Set(items.map(x=>x.mal).filter(k=>k!=='Marked'))) line(box,key+' · '+limits(items,key))
    line(box,'Positive poeng senker kjøpsgrensen og gir større rom for fall. Negative poeng gjør det motsatte. Stop-loss og gevinstsikring har alltid prioritet. Kun ferske observasjoner i åpningstiden kan utløse handel.')
  }
  heading(box,'💰 Risiko og posisjoner')
  if (!r.beholdning?.length) line(box,r.beholdning?'Ingen åpne posisjoner.':'Ingen lagret posisjonsoversikt.')
  for(const a of r.beholdning||[]) line(box,company(r,a.ticker)+' · '+a.antall+' stk. · inngang '+kr(a.inngang)+' · siste '+kr(a.kurs)+' · urealisert '+kr((a.kurs-a.inngang)*a.antall)+' · stopp '+kr(a.stopp))
  if (!morning) {
    heading(box,'Dagens vurderinger')
    const counts = Object.entries(r.vurderinger||{})
    if(!counts.length) line(box,'Ingen nye, gyldige vurderinger ble logget i åpningstiden.')
    else line(box,'Samme papir kan være vurdert flere ganger. '+counts.map(([reason,n])=>reason+' · '+n).join(' / '))
    heading(box,'Dagens handler og begrunnelser')
    if(!r.handler.length) line(box,'Ingen simulerte handler registrert i dag.')
    for(const h of r.handler) {
      line(box,time(h.kontroll||h.tid)+' · '+h.type+' '+h.antall+' × '+company(r,h.ticker)+' à '+kr(h.kurs)+
        (h.endring!=null?' · endring '+number(h.endring)+' %':'')+' · '+h.grunn+fee(h)+(h.detalj||''))
      for (const x of h.kilder||[]) line(box,x.tittel+' · '+number(x.poeng)+' poeng ved handel ↗',x.url)
    }
  }
  heading(box,'📈 Strategiens resultater siden start')
  line(box,result(r.statistikk))
  line(box,'Kun avsluttede posisjoner. Registrert kurtasje er trukket fra. Eldre handler uten gebyr er uendret. Ingen justering for utbytte eller splitter. Små utvalg gir usikre tall.')
  heading(box,'Kilder og begrensninger')
  line(box,'Euronext · forsinkede XOSL-handler i NOK ↗',r.kilde||'https://marketdata.euronext.com/data-reporting-service/trades-file')
  line(box,'Norges Bank · overskrifter ↗','https://www.norges-bank.no/RSS/')
  line(box,'Nordnet Mini · Norden 0,15 %, minst 29 kr per handel ↗','https://www.nordnet.no/no/kundeservice/prisliste')
  line(box,'DNB Carnegie · selskapsnavn når bekreftet ↗','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')
  line(box,'SEC · 6-K for Equinor og Frontline ↗','https://data.sec.gov/')
  line(box,'Regelbasert tekstanalyse uten generativ KI. Kun utvalgte tekstutdrag og de siste sju dagene. Manglende treff sier ingenting om andre nyheter. Kildevekt er en antakelse. Hele NewsWeb inngår ikke.')
  line(box,'NewsWeb · les øvrige børsmeldinger ↗','https://newsweb.oslobors.no/')
  const raw=document.createElement('details');
  const label=document.createElement('summary');label.textContent='Alle observerte kurser ('+ranked.length+')';raw.append(label);
  ranked.forEach(x=>line(raw,describe(x),product(r.navn?.[x.ticker]?.isin||x.ticker)));box.append(raw)
}
function render(p) {
  if (el('rapport')) return report(el('rapport'),p)
  document.querySelector('.value').textContent = kr(p.portefoljeverdi)
  el('updated').textContent = 'Siste kontroll · '+p.sist_oppdatert
  el('status').textContent = p.feil?.length ? 'Mangler data · '+p.feil.join(', ') :
    'Euronext · minst 15 min forsinkelse'
  el('cash').textContent = 'Kontanter · '+kr(p.kontanter)
  el('stats').textContent = result(p.statistikk)
  el('coverage').textContent = Object.keys(p.kurser||{}).length+' observerte papirer · '+(p.signaler||[]).length+' nye vurderinger ved siste kontroll'
  el('day').textContent = kr(p.dagens_resultat)
  el('return').textContent = number(p.avkastning)+' %'
  search(p)
  graph(p.historikk)
  rows(el('positions'),p.beholdning.map(a=>[
    a.antall+' × '+company(p,a.ticker)+' · Kjøpt for '+kr(a.inngang)+' per aksje · Verdi '+kr(a.antall*a.kurs)
  ]),'Ingen aktive aksjer')
  rows(el('stop'),p.beholdning.map(a=>[company(p,a.ticker)+' · Stopp '+kr(a.stopp)+' · Topp '+kr(a.topp)]),'Ingen åpne posisjoner')
  rows(el('signals'),Object.entries(p.kurser||{}).sort().map(([key,q])=>{
    const s = p.signaler?.find(x=>x.ticker===key)
    const change = s?.endring != null ? ' · '+number(s.endring)+' %' : ''
    return [company(p,key)+' · '+kr(q.kurs)+change+' · '+(s?.signal||'Ingen ny vurdering')+' · '+time(q.tid),product(p.navn?.[key]?.isin||key)]
  }),'Venter på handelsdata')
  trades(el('history'),p.handler,p)
  rows(el('news'),p.nyheter,'Ingen nyheter hentet')
  rows(el('sec'),p.meldinger,'Ingen meldinger hentet')
}
async function refresh() {
  if (el('rapport')?.querySelector('details[open]')) return
  const url = location.hostname.endsWith('.github.io') ?
    'https://raw.githubusercontent.com/csvsyh88zr-png/Per-borshai/main/portfolio.json' : 'portfolio.json'
  try {
    const response = await fetch(url,{cache:'no-store'})
    if (!response.ok) throw Error(response.status)
    const p = await response.json()
    const box = el('rapport')
    const name = new URLSearchParams(location.search).get('rapport')
    if (box && name && /^\d{4}-\d{2}-\d{2}-(morgen|kveld)\.json$/.test(name) &&
        name.endsWith('-'+box.dataset.key+'.json') && p.arkiv?.includes(name)) {
      p[box.dataset.key] = null
      try {
        const archived = await fetch(url.replace('portfolio.json','rapporter/'+name))
        if(archived.ok) p[box.dataset.key] = await archived.json()
      } catch(err) { console.error(err) }
      return report(box,p,name)
    }
    render(p)
  } catch (err) {
    console.error(err)
    if (el('rapport')) el('rapport').dataset.shown = ''
    ;(el('status')||el('rapport')).textContent = 'Kunne ikke hente oppdaterte data. Prøver igjen om ett minutt.'
  }
}
refresh()
setInterval(refresh,60000)
