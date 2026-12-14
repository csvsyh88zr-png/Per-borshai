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
function trades(parent, entries, p) {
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
const company = (p,key) => {
  const x=p.navn?.[key]
  return x ? x.navn+' ('+x.ticker+')' : key
}
const fee = h => h.kurtasje==null?'':' · kurtasje '+kr(h.kurtasje)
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
  narrative(box,r,morning)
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
