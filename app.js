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
  if (url && url.startsWith('https://')) node.href = url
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
    time(h.tid)+' · '+h.type+' '+h.antall+' × '+h.ticker+' à '+kr(h.kurs)+' · '+h.grunn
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
function report(box,p) {
  const morning = box.dataset.key==='morgen'
  const r = p[box.dataset.key]
  box.replaceChildren()
  if (!r) return line(box,'Ingen rapport ennå. Neste rapport på en børsdag kl. '+(morning?'08.45':'17.30'))
  line(box,r.tid+' · '+kr(r.verdi)+' · Kontanter '+kr(r.kontanter))
  if (r.feil.length) line(box,'Mangler data · '+r.feil.join(', '))
  if (!morning) {
    line(box,'Dagens resultat '+kr(r.resultat))
    const log = document.createElement('div')
    box.append(log)
    trades(log,r.handler)
  }
  line(box,morning?'Siste handler forrige børsdag':'Siste handler i dag')
  const ranked = Object.entries(r.kurser).map(([ticker,n]) => {
    const base = r.referanse?.[ticker]
    return {ticker,n,change:base && !morning ? 100*(n/base-1) : null}
  }).sort((a,b) => b.change-a.change)
  for (const {ticker,n,change} of ranked) {
    line(box,ticker+' · '+kr(n)+(change==null ? '' : ' · '+number(change)+' %'))
  }
  line(box,'Norges Bank og Equinor / SEC')
  for (const item of [...r.nyheter,...r.meldinger]) line(box,...item)
}
function render(p) {
  if (el('rapport')) return report(el('rapport'),p)
  document.querySelector('.value').textContent = kr(p.portefoljeverdi)
  el('updated').textContent = 'Siste kontroll · '+p.sist_oppdatert
  el('status').textContent = p.feil?.length ? 'Mangler data · '+p.feil.join(', ') :
    'Euronext · minst 15 min forsinkelse'
  el('cash').textContent = 'Kontanter · '+kr(p.kontanter)
  el('day').textContent = kr(p.dagens_resultat)
  el('return').textContent = number(p.avkastning)+' %'
  graph(p.historikk)
  rows(el('positions'),p.beholdning.map(a=>[
    a.antall+' × '+a.ticker+' · Kjøpt for '+kr(a.inngang)+' per aksje · Verdi '+kr(a.antall*a.kurs)
  ]),'Ingen aktive aksjer')
  rows(el('stop'),p.beholdning.map(a=>[a.ticker+' · Stopp '+kr(a.stopp)+' · Topp '+kr(a.topp)]),'Ingen åpne posisjoner')
  rows(el('signals'),Object.entries(p.kurser||{}).sort().map(([key,q])=>{
    const s = p.signaler?.find(x=>x.ticker===key)
    const change = s?.endring != null ? ' · '+number(s.endring)+' %' : ''
    return [key+' · '+kr(q.kurs)+change+' · '+(s?.signal||'Ingen ny vurdering')+' · '+time(q.tid)]
  }),'Venter på handelsdata')
  trades(el('history'),p.handler)
  rows(el('news'),p.nyheter,'Ingen nyheter hentet')
  rows(el('sec'),p.meldinger,'Ingen meldinger hentet')
}
async function refresh() {
  const url = location.hostname.endsWith('.github.io') ?
    'https://raw.githubusercontent.com/csvsyh88zr-png/Per-borshai/main/portfolio.json' : 'portfolio.json'
  try {
    const response = await fetch(url,{cache:'no-store'})
    if (!response.ok) throw Error(response.status)
    render(await response.json())
  } catch (err) {
    console.error(err)
    ;(el('status')||el('rapport')).textContent = 'Kunne ikke hente oppdaterte data. Prøver igjen om ett minutt.'
  }
}
refresh()
setInterval(refresh,60000)
