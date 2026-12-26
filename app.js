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
// XOSL, DNB Carnegie 14.12.2026, GitHub Actions 49320378916.
// Older snapshots predate the daily name lookup. Never change portfolio keys.
const verified = {
  NO0010159684: ['Medistim','MEDI'],
  NO0013461350: ['Integrated Wind Solutions ASA','IWS'],
  NO0003679102: ['NRC Group','NRC'],
  NO0010000045: ['Photocure','PHO'],
  NO0013683821: ['Appear ASA','APR']
}
function identity(p,key) {
  const x=p.navn?.[key]
  const fallback=verified[key]
  if(x?.navn && x.ticker && (x.isin===key || (!product(key) && x.ticker===key))) {
    if(!fallback || fallback[1]!==x.ticker || fallback[0].toUpperCase()!==x.navn.toUpperCase()) return x
  }
  if(fallback) return {navn:fallback[0],ticker:fallback[1],isin:key}
}
function company(p,key) {
  const x=identity(p,key)
  return x ? x.navn+' ('+x.ticker+')' : product(key)?'Ubekreftet selskap':key
}
function readable(p,text) {
  return text.replace(/\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b/g,key=>company(p,key))
}
function add(parent,tag,text,style) {
  const node=document.createElement(tag)
  if(style) node.className=style
  if(text!=null) node.textContent=text
  parent.append(node)
  return node
}
function tone(value) {
  return value>0?'gain':value<0?'loss':'flat'
}
function signed(value) {
  return value.toLocaleString('nb-NO',{signDisplay:'exceptZero',minimumFractionDigits:2,maximumFractionDigits:2})
}
function profit(box,amount,cost,label) {
  if(!Number.isFinite(amount)||!(cost>0)) return
  add(box,'strong',label+' '+signed(amount)+' kr · '+signed(amount*100/cost)+' %','profit '+tone(amount))
}
const validPrice=n=>Number.isFinite(n)&&n>0
const quotedAt=stamp=>stamp && Number.isFinite(Date.parse(stamp))?time(stamp):'Tid mangler'
const priceText=n=>n.toLocaleString('nb-NO',{minimumFractionDigits:2,maximumFractionDigits:6})+' kr'
const cash=n=>n.toLocaleString('nb-NO',{minimumFractionDigits:2,maximumFractionDigits:2})+' kr'
function protection(box,a) {
  const order=a.ordre
  const limits=add(box,'div',null,'limits')
  const amount=n=>validPrice(n)?priceText(n):'Ikke registrert'
  add(limits,'strong',order?'Ventende salgsordre':a.salgslimit?
    (a.glidende?'Glidende gevinstsikring aktiv':'Stop-loss aktiv'):'Venter på regeloppdatering')
  add(limits,'small','Toppkurs '+amount(a.topp))
  add(limits,'small','Salgsgrense '+amount(a.stopp)+' · Salgslimit '+amount(order?.limit??a.salgslimit))
  if(order) add(limits,'small',a.ordrestatus || number(a.antall)+' aksjer igjen · delsalg mulig ved fersk handel')
  if(order) add(limits,'small',order.grunn+' · opprettet '+quotedAt(order.opprettet)+
    '. Venter på ny gyldig kurs på eller over limiten.')
}
function holding(box,a,p) {
  const card=add(box,'div',null,'holding')
  const title=add(card,'div',null,'holding-title')
  const x=identity(p,a.ticker)
  add(title,'strong',x?.navn||company(p,a.ticker))
  if(x) add(title,'span',x.ticker,'symbol')
  const current=validPrice(a.kurs)
  const entry=validPrice(a.inngang)
  const value=current?a.antall*a.kurs:null
  const grid=add(card,'dl')
  for(const [label,text] of [['Antall',number(a.antall)],['Markedsverdi',current?cash(value):'Mangler'],
      ['Kjøpskurs',entry?priceText(a.inngang):'Mangler'],['Siste kurs',current?priceText(a.kurs):'Mangler']]) {
    const cell=add(grid,'div')
    add(cell,'dt',label)
    add(cell,'dd',text)
  }
  if(a.utdelt) add(card,'small','Opptjent utdeling '+cash(a.utdelt))
  if(current && entry) profit(card,value-a.antall*a.inngang,a.antall*a.inngang,'Urealisert')
  else add(card,'small','Gevinst og tap kan ikke beregnes.')
  add(card,'small',current?'Kurs per '+quotedAt(a.tid)+' · norsk tid':'Kursoppdatering mangler')
  if(p.verdi!=null) protection(card,a)
}
function holdings(box,p) {
  box.replaceChildren()
  if(!p.beholdning?.length) return line(box,p.beholdning?'Ingen åpne posisjoner.':'Posisjonsdata mangler.')
  const swap=p.rotasjon?.ordre
  if(swap) add(box,'small','Bytte venter · '+readable(p,swap.grunn)+' · limit '+priceText(swap.limit)+' · fra '+quotedAt(swap.opprettet),'basis')
  for(const a of p.beholdning) holding(box,a,p)
  add(box,'small','Urealisert resultat er beregnet før kurtasje. Kursene er minst 15 minutter forsinket.','basis')
}
function trades(parent,entries,p) {
  parent.replaceChildren()
  if(!entries?.length) return line(parent,'Ingen handler')
  const opened=new Map()
  for(const h of entries) {
    const row=document.createElement('div')
    row.className='row trade'
    parent.prepend(row)
    add(row,'strong',company(p,h.ticker))
    add(row,'span',h.type+' · '+number(h.antall)+' × '+(validPrice(h.kurs)?priceText(h.kurs)+' = '+cash(h.kurs*h.antall):'Kurs mangler')+fee(h))
    if(h.type==='Kjøp') opened.set(h.ticker,{h,row})
    if(h.type==='Salg') {
      if(h.ordre) add(row,'small','Utført · ordre fra '+quotedAt(h.ordre.opprettet)+' · limit '+priceText(h.ordre.limit))
      const buy=opened.get(h.ticker)?.h
      if(h.rest) add(row,'small','Delsalg · '+number(h.rest)+' aksjer igjen')
      else opened.delete(h.ticker)
      const entry=h.inngang??(buy?.antall===h.antall?buy.kurs:null)
      if(validPrice(entry)&&validPrice(h.kurs)) {
        add(row,'span','Kjøpskurs '+priceText(entry))
        profit(row,(h.kurs-entry)*h.antall+(h.utdelt||0),entry*h.antall,h.utdelt?'Med utdeling, før kurtasje':'Før kurtasje')
      }
    }
    if(p.verdi!=null) {
      const why=h.type==='Kjøp' && h.endring!=null && h.poeng!=null?
        'Oppgang på '+percent(h.endring)+' mot kjøpsgrensen på '+number(Math.max(.25,1-h.poeng))+' % med nyhetsvekt '+number(h.poeng)+'.':
        h.ordre?'Ordren ble utløst ved '+priceText(h.ordre.kurs)+' og gjennomført etter at kursen nådde minst '+priceText(h.ordre.limit)+'.':h.detalj
      if(why) add(row,'span',why)
      for(const x of h.kilder||[]) source(row,x.tittel,x.url)
    }
    add(row,'small','Handelskurs per '+quotedAt(h.tid)+' · '+readable(p,h.grunn||''))
  }
  for(const a of p.beholdning||[]) {
    const buy=opened.get(a.ticker)
    if(!buy || !validPrice(a.kurs) || !validPrice(a.inngang)) continue
    if(buy.h.antall!==a.antall || buy.h.kurs!==a.inngang) {
      if(a.sikringsgrunnlag==null && a.kostpris==null) continue
      add(buy.row,'small','Etter endring i aksjeantall · '+number(a.antall)+' aksjer · justert inngang '+priceText(a.inngang))
    }
    add(buy.row,'span','Siste kurs '+priceText(a.kurs)+' · Verdi '+cash(a.kurs*a.antall))
    profit(buy.row,(a.kurs-a.inngang)*a.antall,a.inngang*a.antall,'Urealisert før kurtasje')
    add(buy.row,'small','Kurs per '+quotedAt(a.tid))
  }
}
function graph(data) {
  const values = data.map(pair => pair[1])
  const min = Math.min(...values), max = Math.max(...values)
  const points = values.map((n,i) => [
    i*298/Math.max(1, values.length-1)+1, max===min ? 40 : 75-70*(n-min)/(max-min)
  ].join(','))
  document.querySelector('svg[aria-label="Porteføljeverdi over tid"] polyline').setAttribute('points',points.join(' '))
  el('range').textContent = data.length < 2 ? 'Venter på flere målinger' :
    time(data[0][0])+' – '+time(data.at(-1)[0])+' · Lav '+kr(min)+' · Høy '+kr(max)
}
function product(key) {
  if (/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(key)) return 'https://live.euronext.com/en/product/equities/'+key+'-XOSL'
}
function result(s) {
  return s?.antall ? s.treff+' % positive · '+s.vunnet+' vunnet, '+s.tap+' tapt, '+
    (s.antall-s.vunnet-s.tap)+' uendret av '+s.antall+' avsluttede handler · Netto '+kr(s.netto) :
    s?.netto?'Realisert ved delsalg · '+kr(s.netto):'Ingen avsluttede handler å måle ennå.'
}
function impact(box,x) {
  line(box,x.tittel+' ↗',x.url)
  if(x.kun_radar && !x.datofelt) return line(box,x.kilde+' · '+time(x.tid)+' · '+x.mal+' · '+x.vurdering+' · kun informasjon')
  if(x.datofelt) return line(box,x.kilde+' · kildedato '+x.datofelt+' · hentet '+time(x.hentet)+' · '+x.mal+' · '+x.vurdering+' · kun informasjon')
  line(box,x.kilde+(x.hentet?' · hentet '+time(x.hentet):'')+' · '+time(x.tid)+' · '+x.mal+' · '+
    (x.treff.join(', ')||'Ingen entydig retning')+'. Betydning '+x.styrke+
    ' × kildevekt '+number(x.tillit)+' × aktualitet '+number(x.aktualitet)+
    (x.mal==='Marked'?' × markedsvekt 0,4':'')+' = '+number(x.poeng)+' poeng.')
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
    const keys=Object.keys(p.kurser||{}).filter(k=>[k,identity(p,k)?.ticker,identity(p,k)?.navn].some(v=>v?.toLowerCase()===query))
    if(fact) line(box,fact[1]())
    else if(keys.length===1) {
      const k=keys[0], price=p.kurser[k]
      if(q.startsWith('nyheter ')) rows(box,(p.hendelser||[]).filter(x=>x.mal===k).map(x=>[(x.datofelt||time(x.tid))+' · '+x.tittel,x.url]),'Ingen registrerte selskapsnyheter.')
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
  narrative(box,{startkapital:p.startkapital,...r,navn:{...p.navn,...r.navn}},morning)
  reportActions(box,r)
}
function reportLinks(p) {
  for(const kind of ['morgen','kveld']) {
    const stamp=p[kind]?.tid
    el(kind+'-tid').textContent=stamp?stamp.replace(' ',' · '):'Ingen rapport ennå'
  }
  const list=el('archive-list')
  const files=[...new Set(p.arkiv||[])].sort().reverse()
  const version=JSON.stringify(files)
  if(list.dataset.version===version) return
  list.dataset.version=version
  list.replaceChildren()
  for(const file of files) {
    const match=/^(\d{4})-(\d{2})-(\d{2})-(morgen|kveld)\.json$/.exec(file)
    if(!match) continue
    const [,year,month,day,kind]=match
    const morning=kind==='morgen'
    const link=add(list,'a',morning?'Morgenrapport':'Kveldsrapport')
    link.href=(morning?'morgenrapport.html':'kveldsrapport.html')+'?rapport='+file
    add(link,'span',day+'.'+month+'.'+year)
  }
  if(!list.childElementCount) line(list,'Ingen arkiverte rapporter ennå.')
}
// Gamle rapporter har resultat og verdi, men mangler et eget prosentfelt.
function dailyRate(value,change,base,saved) {
  if(Number.isFinite(saved)) return saved
  if(!Number.isFinite(change) || !Number.isFinite(value)) return null
  const start=base===undefined ? Math.round((value-change)*100)/100 : base
  return start>0 ? 100*change/start : null
}
function dailyIndex(index,day) {
  return index?.dato===day && Number.isFinite(index.dag) ? index.dag : null
}
function showMetric(node,value,unit) {
  node.className=tone(value)
  node.textContent=Number.isFinite(value)?signed(value)+' '+unit:'Mangler grunnlag'
}
function strategyTest(index) {
  const box=el('trial'), list=el('variants'), test=window.strategitest
  if(!box || !list) return
  box.replaceChildren()
  list.replaceChildren()
  if(!test) return add(box,'p','Testdata er utilgjengelige.')
  const results=test.resultater
  const levels=[test.fra,test.dager.at(-1)].map(day=>index?.serie?.find(x=>x.dato===day))
  const [a,b]=levels.map(x=>x?.slutt??x?.lokaltNiva)
  const benchmark=validPrice(a)&&validPrice(b)?100*(b/a-1):null
  add(box,'small','15.–16. desember 2026 · Start '+cash(test.start)+' ved børsslutt 14. desember')
  for(const label of ['Gjeldende','Dynamisk']) {
    const x=results[label]
    const row=add(box,'div',null,'row')
    add(row,'strong',label==='Dynamisk'?'Testkandidat':label)
    add(row,'span',cash(x.netto)+' · '+signed(x.prosent)+' %',tone(x.netto))
  }
  add(box,'p','Gjeldende strategi beholdes. To børsdager er for lite til å fastslå en forbedring. Den dynamiske reserven ble værende på 20 %.')
  add(box,'small',benchmark==null?'OSEBX mangler sluttverdier for sammenligningen. Bruk 14. og 16. desember i indeksfeltet ovenfor.':
    'OSEBX GR · '+signed(benchmark)+' %'+(levels.some(x=>x.manuell)?' · manuelle verdier':''))
  for(const [label,x] of Object.entries(results)) {
    const group=add(list,'article')
    add(group,'strong',label+' · '+signed(x.prosent)+' %')
    add(group,'div','Netto '+cash(x.netto)+' · største fall '+number(x.fall)+' %')
    add(group,'div',x.handler+' handler · '+x.vinnere+' av '+x.salg+' lønnsomme salg'+(x.treff==null?'':' ('+number(x.treff)+' %)'))
    add(group,'div','Kurtasje '+cash(x.kurtasje)+' · anslått spreadkostnad '+cash(x.spread))
    if(benchmark!=null) add(group,'div','Mot OSEBX · '+signed(x.prosent-benchmark)+' prosentpoeng')
  }
  add(list,'small','Samme forsinkede handler og kjente nyheter ved start. Netto inkluderer kurtasje og en halv anslått spread per handel. Åpne posisjoner måles fra startverdien. Største verdifall måles ved kontrollene.')
}
function overview(p) {
  el('portfolio-total').textContent=cash(p.portefoljeverdi)
  const rate=dailyRate(p.portefoljeverdi,p.dagens_resultat,p.dagstart,p.dagsavkastning)
  showMetric(el('day'),p.dagens_resultat,'kr')
  showMetric(el('daily-rate'),rate,'%')
  showMetric(el('return'),p.avkastning,'%')
  const panel=el('comparison-view') || el('comparison')
  const index=window.osebxEditor?.connect(p) ?? p.osebx
  strategyTest(index)
  const version=JSON.stringify([index,p.dato,rate,p.avkastning,p.startkapital])
  if(panel.chartVersion===version) return
  panel.replaceChildren()
  showComparison(panel,index,p.dato,rate,p.avkastning,p.startkapital)
  panel.chartVersion=version
}
// Indeksprosent kommer fra validerte sluttverdier, før avrunding til kroner.
function sharedReturns(index,capital) {
  const points=index?.serie
  if(!(index?.manuell || index?.kilde?.startsWith('https://')) || !(capital>0) || !points?.length ||
     points[0].dato!=='2026-12-11' || points[0].verdi!==capital) return null
  const returns=points.map(p=>({
    dato:p.dato,
    verdi:Number.isFinite(p.verdi)?100*(p.verdi/capital-1):null,
    indeks:(p.tid || p.eod || p.manuell) && Number.isFinite(p.indeksprosent)?p.indeksprosent:null
  }))
  const pair=p=>Number.isFinite(p.verdi) && Number.isFinite(p.indeks)
  if(returns[0].indeks!==0 || !returns.some((p,i)=>i>0 && pair(p) && pair(returns[i-1]))) return null
  return returns
}

function comparisonChart(parent,points,shared=false) {
  if(!points?.length) return
  if(!shared) points=points.map(p=>({...p,indeks:null}))
  const values=points.flatMap(x=>[x.verdi,x.indeks]).filter(Number.isFinite)
  if(!values.length) return
  let low=Math.min(...values),high=Math.max(...values)
  let ticks=[high,(high+low)/2,low]
  if(shared) {
    // Ta med null også når begge kurvene ligger på samme side av startnivået.
    const step=Math.max(.01,Math.ceil((high-low)*100/3)/100)
    const top=high===low?1:Math.ceil(high/step)
    const bottom=high===low?-1:Math.floor(low/step)
    ticks=Array.from({length:top-bottom+1},(_,i)=>(top-i)*step)
    high=ticks[0]
    low=ticks.at(-1)
  }
  const span=shared?high-low:Math.max(high-low,1)
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
  svg.setAttribute('viewBox','0 0 340 155')
  svg.setAttribute('role','img')
  svg.setAttribute('aria-label',shared?'Felles prosentakse fra '+points[0].dato+'. Grønn viser Per-BørsHai og gul viser OSEBX.':'Utvikling i kroner ved børsslutt. Hull viser manglende observasjoner.')
  function draw(tag,attrs) {
    const node=document.createElementNS(svg.namespaceURI,tag)
    for(const [k,v] of Object.entries(attrs)) node.setAttribute(k,v)
    svg.append(node)
    return node
  }
  const y=v=>high===low?68:12+112*(high-v)/span
  const x=i=>68+262*i/Math.max(1,points.length-1)
  for(const n of new Set(ticks)) {
    draw('path',{d:'M65 '+y(n)+'H334',stroke:shared && n===0?'#728aa1':'#324b65'})
    draw('text',{x:60,y:y(n)+4,'text-anchor':'end'}).textContent=shared?number(n)+' %':number(Math.round(n))
  }
  for(const [key,color] of [['verdi','#44e5a0'],['indeks','#ffce56']]) {
    let path='',pen=false
    points.forEach((p,i)=>{
      if(!Number.isFinite(p[key])) {pen=false;return}
      path+=(pen?'L':'M')+x(i)+' '+y(p[key])
      pen=true
      if((!shared && points.length<32) || !Number.isFinite(points[i-1]?.[key]) || !Number.isFinite(points[i+1]?.[key]))
        draw('circle',{cx:x(i),cy:y(p[key]),r:key==='verdi'?3.5:2.4,fill:color})
    })
    if(path) draw('path',{d:path,stroke:color,'stroke-width':2.2,fill:'none','stroke-linejoin':'round'})
  }
  const format=d=>d.split('-').reverse().join('.')
  draw('text',{x:65,y:149}).textContent=format(points[0].dato)
  if(points.length>1) draw('text',{x:332,y:149,'text-anchor':'end'}).textContent=format(points.at(-1).dato)
  const chart=add(parent,'div',null,'compare-chart')
  const legend=add(chart,'div')
  if(shared) {
    const last=points.filter(p=>Number.isFinite(p.verdi) && Number.isFinite(p.indeks)).at(-1)
    legend.className='return-legend'
    add(legend,'b','Per-BørsHai '+signed(last.verdi)+' %')
    add(legend,'b','OSEBX '+signed(last.indeks)+' %')
    chart.append(svg)
    add(chart,'div','Differanse '+format(last.dato)+' · '+signed(last.verdi-last.indeks)+' pp')
    return
  }
  const portfolio=add(legend,'button','Per-BørsHai')
  const index=add(legend,'button','OSEBX')
  chart.append(svg)
  add(chart,'div','Start '+cash(points[0].verdi)+' · innskuddsjusterte sluttverdier i NOK')

  const quote=el('osebx-quote')
  if(!quote) {
    index.onclick=()=>window.open('osebx.html','_blank','noopener')
    return
  }
  index.setAttribute('aria-controls',quote.id)
  function sync() {
    portfolio.setAttribute('aria-pressed','true')
    index.setAttribute('aria-pressed',String(quote.open))
  }
  if(quote.sync) quote.removeEventListener('toggle',quote.sync)
  quote.sync=sync
  quote.addEventListener('toggle',sync)
  portfolio.onclick=()=>{quote.open=false}
  index.onclick=()=>{quote.open=!quote.open}
  sync()
}
function showComparison(parent,index,day,rate,total,capital) {
  const panel=add(parent,'div',null,'benchmark-panel')
  add(panel,'h3','Per-BørsHai mot OSEBX')
  const points=index?.serie
  const shared=sharedReturns(index,capital)
  const end=points?.at(-1)
  const sameDay=index?.dato===day
  const paired=index?.sammenlignbar && Number.isFinite(end?.verdi)
  const grid=add(panel,'table')
  const header=add(add(grid,'thead'),'tr')
  for(const label of ['Avkastning','I dag','Siden start']) add(header,'th',label).scope='col'
  const body=add(grid,'tbody')
  function row(label,daily,period,unit) {
    const tr=add(body,'tr')
    add(tr,'th',label).scope='row'
    for(const n of [daily,period]) add(tr,'td',Number.isFinite(n)?signed(n)+' '+unit:'—',tone(n))
  }
  const today=points?dailyIndex(index,day):null
  const full=points && sameDay?index.total:null
  row('Per-BørsHai',rate,total,'%')
  row('OSEBX',today,full,'%')
  const diff=(a,b)=>paired && Number.isFinite(a)&&Number.isFinite(b)?a-b:null
  const closed=shared?.at(-1)
  const spread=closed && sameDay?diff(closed.verdi,closed.indeks):diff(total,full)
  row('Meravkastning',diff(rate,today),spread,'pp')
  add(panel,'small','pp = prosentpoeng. En strek betyr at sammenlignbare data mangler.')
  if(!shared && !sameDay && paired && Number.isFinite(index.total) && capital>0) {
    const then=100*(end.verdi/capital-1)
    add(panel,'p','Ved siste børsslutt '+end.dato+' var samlet avkastning '+signed(then)+' % mot '+signed(index.total)+' % for OSEBX. Forskjell '+signed(then-index.total)+' pp.')
  }
  if(shared) {
    const controls=add(panel,'div')
    controls.style.cssText='display:flex;flex-wrap:wrap;gap:6px;margin-top:12px'
    const area=add(panel,'div')
    const paired=p=>Number.isFinite(p.verdi)&&Number.isFinite(p.indeks)
    const last=shared.findLastIndex(paired)
    function select(label,first) {
      if(first<0 || first>=last || !paired(shared[first]))return
      const button=add(controls,'button',label)
      button.style.cssText='width:auto;padding:8px 12px;min-height:44px'
      button.onclick=()=>{
        for(const item of controls.children){
          item.setAttribute('aria-pressed',String(item===button))
          item.style.outline=item===button?'2px solid #44e5a0':'none'
        }
        const change=(v,b)=>Number.isFinite(v)&&b>-100?100*(v-b)/(100+b):null
        const start=shared[first]
        const range=shared.slice(first,last+1).map(p=>({dato:p.dato,
          verdi:change(p.verdi,start.verdi),indeks:change(p.indeks,start.indeks)}))
        area.replaceChildren()
        comparisonChart(area,range,true)
      }
    }
    select('Siden start',0)
    select('Dag',last-1)
    for(const [label,days] of [['Uke',7],['Måned',30],['År',365]]) {
      const cutoff=Date.parse(shared[last].dato)-days*86400000
      select(label,shared.findLastIndex(p=>Date.parse(p.dato)<=cutoff))
    }
    controls.firstChild?.click()
  } else comparisonChart(panel,points,false)
  if(points?.length && !shared && !index.manuell) {
    add(panel,'p','Velg OSEBX for å se forsinkede kurser fra TradingView. Sammenligningen mangler verifiserte sluttverdier.')
  }
  if(index?.status || !points) add(panel,'small',index?.status||'Verifiserte OSEBX-data mangler for denne målingen.')
  if(index?.manuell && !shared) add(panel,'small','For felles graf trenger du sluttverdien 11.12.2026 og to påfølgende børsdager med verdier for begge kurvene.')
  if(index?.manuell) add(panel,'small',index.lokal?'Inkluderer egne OSEBX-verdier fra denne nettleseren.':'Inkluderer manuelt registrerte OSEBX-verdier.')
  if(!index?.kilde) {
    const link=add(panel,'a','Euronext · OSEBX GR (indeksinformasjon)')
    link.href='https://live.euronext.com/en/product/indices/NO0007035327-XOSL'
  }
  if(points && !shared) add(panel,'small','Felles utgangspunkt er børsslutt '+index.fra+' før første kjøp. Manglende sluttverdier gir hull i grafen.')
  if(index?.kilde?.startsWith('https://')) {
    const link=add(panel,'a','OSEBX GR · '+new URL(index.kilde).hostname)
    link.href=index.kilde
    if(points?.[0]?.tid) add(panel,'small','Indeks ved start · '+time(points[0].tid)+' norsk tid')
    if(index.tid) add(panel,'small','Indeks per '+time(index.tid)+' · norsk tid')
    if(index.hentet) add(panel,'small','Hentet '+time(index.hentet))
  }
}
function newsRadar(p) {
  const box=el('radar')
  if(!box) return
  box.replaceChildren()
  const r=p.radar
  if(!r) return add(box,'p','Venter på første kildekontroll. Tidligere meldinger ligger lenger ned.')
  const sources=Object.entries(r.kilder)
  const names=p.radarnavn||{}
  const ids=new Map(Object.values(names).map(a=>[a.isin,a]))
  const label=a=>a?.navn?a.navn+' ('+a.ticker+')':a?.isin||'Ukjent'
  const all=Object.entries(r.selskap||{}).map(([isin,data])=>({isin,...data,name:label(ids.get(isin)||{isin})}))
  all.sort((a,b)=>Number(Boolean(b.antall))-Number(Boolean(a.antall))||a.name.localeCompare(b.name,'nb'))
  if(all.length) {
    const active=all.filter(x=>x.antall).length
    add(box,'strong',active+' av '+all.length+' papirer med selskapsmeldinger siste 7 døgn · '+number(100*active/all.length)+' %')
    add(box,'small','Registerovervåking vises separat · '+r.register+' papirer')
    if(r.forsinkelse!=null) add(box,'small','Gjennomsnittlig tid fra publisering til første kontroll med treff · '+number(r.forsinkelse)+' min')
    const panel=add(box,'details')
    add(panel,'summary','Nyhetsdekning og forsinkelse per selskap')
    const search=add(panel,'input')
    search.type='search'
    search.placeholder='Selskap, ticker, ISIN eller marked'
    search.setAttribute('aria-label','Filtrer nyhetsdekning')
    const results=add(panel,'div',null,'radar-results')
    const markets={XOSL:'Oslo Børs',XOAS:'Euronext Expand',MERK:'Euronext Growth Oslo'}
    function show() {
      const q=search.value.trim().toLocaleLowerCase('nb')
      results.replaceChildren()
      for(const x of all) {
        const market=markets[x.marked]||x.marked
        if(![x.name,x.isin,market,x.marked].join(' ').toLocaleLowerCase('nb').includes(q)) continue
        const entry=add(results,'div',null,'radar-company')
        add(entry,'strong',x.name)
        add(entry,'small',market+' · '+x.isin)
        if(x.antall) {
          add(entry,'div',x.antall+(x.antall===1?' melding':' meldinger')+(x.forsinkelse==null?' · forsinkelse ikke målbar':' · siste forsinkelse '+number(x.forsinkelse)+' min'))
          add(entry,'small',(x.datofelt?'Kildedato '+x.datofelt:'Publisert '+time(x.siste))+' · registrert '+time(x.hentet))
          if(x.url?.startsWith('https://')) add(entry,'a',x.kilde+' ↗').href=x.url
        } else add(entry,'div',(x.kilder.length?'Ingen ferske treff':'Ingen selskapsmeldinger mottatt')+' · forsinkelse ikke målbar')
        if(x.kilder.length) add(entry,'small','Svar fra '+x.kilder.join(', '))
        if(x.feil.length) add(entry,'small','Kildeproblem · '+x.feil.join(', '),'loss')
        if(x.register) add(entry,'small','Egen registerkontroll aktiv')
      }
      if(!results.childElementCount) add(results,'p','Ingen treff i utvalget.')
    }
    search.oninput=show
    panel.ontoggle=()=>{if(panel.open) show()}
  } else add(box,'small','Venter på første kontroll av selskapsmeldinger.')
  add(box,'small',r.fungerer+' av '+sources.length+' kildekontroller OK, inkludert makro og register · '+time(r.tid))
  const details=add(box,'details')
  add(details,'summary','Kildestatus')
  for(const [name,s] of sources) add(details,'p',name+' · '+(s.ok?'OK':'Feil '+(s.feil||''))+(s.keys.length?' · '+s.keys.length+' papirer':''),s.ok?'':'loss')
  const c=r.kontroll
  if(c) {
    const comparison=add(box,'details')
    add(comparison,'summary','Resultat mot tidligere strategi')
    add(comparison,'p','Parallell simulering fra '+time(c.start)+'. Etter kurtasje og beregnet halv spread per handel.')
    add(comparison,'p',c.differanse==null?'Venter på sammenlignbare kurser.':'Radar '+kr(c.radar)+' · Tidligere '+kr(c.tidligere)+' · Forskjell '+kr(c.differanse))
    for(const h of ['1t','1d','5d','20d']) {
      const samples=Object.values(p.radarlogg||{}).filter(x=>x.resultat[h])
      const hits=samples.filter(x=>x.resultat[h].prosent*x.poeng>0).length
      add(comparison,'small',h+' · '+(samples.length?hits+' av '+samples.length+' i forventet retning':'Ingen målinger ennå'))
    }
  }
  add(box,'p','Regelbaserte anslag. En positiv vurdering alene utløser ikke kjøp.')
  const events=p.hendelser||[]
  if(!events.length) add(box,'p','Ingen ferske meldinger i tilgjengelige kilder.')
  let list=box
  events.forEach((x,i)=>{
    if(i===4) {
      list=add(box,'details')
      add(list,'summary','Vis '+(events.length-4)+' flere meldinger')
    }
    const item=add(list,'article')
    item.dataset.direction=x.retning
    add(item,'strong',(x.prioritet?'Prioritert · ':'')+x.retning+' · '+x.betydning+'/100 · '+(x.mal==='Marked'?'Marked':label(names[x.mal])))
    const link=add(item,'a',x.tittel+' ↗')
    if(x.url.startsWith('https://')) link.href=x.url
    add(item,'small',x.kilde+' · '+(x.datofelt?'Kildedato '+x.datofelt:(x.observert?'Status observert ':'Publisert ')+time(x.tid)))
    add(item,'small','Registrert '+time(x.hentet))
    if(x.oppdatert) add(item,'small','Kilden ble oppdatert '+time(x.oppdatert)+' · opprinnelig publisering ukjent')
    if(x.oppgitt || x.belop) add(item,'small','Oppgitt beløp · '+(x.oppgitt||kr(x.belop))+' · Inntekt og margin er usikre.')
    add(item,'p','Vurdering · '+x.vurdering+' · '+x.beslutning)
    const more=add(item,'details')
    add(more,'summary','Grunnlag · handelsvekt '+signed(x.poeng))
    if(x.kun_radar) add(more,'small','Analysevekt '+signed(x.analysevekt)+' · Følges uten å påvirke ordrer.')
    if((x.oppgitt||x.belop) && !Object.keys(x.relativ||{}).length) add(more,'small','Mangler sammenlignbare, verifiserte regnskapstall i samme valuta.')
    add(more,'p','Kildetillit '+number(100*x.tillit)+' % · Aktualitet '+number(100*x.aktualitet)+' % · Usikkerhet '+x.usikkerhet+' · Risiko '+x.risiko)
    add(more,'p','Innpriset? '+x.innpriset+(x.datofelt?' · Nøyaktig publiseringstid er ukjent':x.reaksjon==null?' · Mangler kurser rundt meldingen':' · Kursendring i målevinduet '+signed(x.reaksjon)+' %'))
    for(const [k,v] of Object.entries(x.relativ||{})) add(more,'small','Beløp mot '+k+' · '+number(v)+' %')
    if(x.tallkilde?.startsWith('https://')) add(more,'a','Tallgrunnlag '+(x.regnskapsdato||'')+' ↗').href=x.tallkilde
  })
}

function render(p) {
  if (el('rapport')) return report(el('rapport'),p)
  reportLinks(p)
  overview(p)
  el('updated').textContent = 'Siste kontroll · '+p.sist_oppdatert
  el('status').textContent = p.feil?.length ? 'Mangler data · '+readable(p,p.feil.join(', ')) :
    'Euronext · minst 15 min forsinkelse'
  el('cash').textContent = 'Kontanter · '+kr(p.kontanter)
  const corporate=el('corporate')
  if(corporate) {
    corporate.replaceChildren()
    if(p.fordringer) line(corporate,'Opptjent, ikke disponibelt · '+cash(p.fordringer))
    for(const [key,reason] of Object.entries(p.sperret||{})) line(corporate,company(p,key)+' · Handel sperret · '+reason)
    const entries=Object.values(p.hendelsesbok||{}).filter(e=>e.antall)
    if(entries.length) {
      const list=add(corporate,'details')
      add(list,'summary','Selskapsbegivenheter')
      for(const e of entries.reverse()) {
        const detail=e.krav?cash(e.krav)+(e.betalt?' · bokført '+e.betalt:' · utbetales '+e.betaling):e.gamle+' → '+e.nye
        line(list,e.ex+' · '+company(p,e.ticker)+' · '+e.type+' · '+detail,e.kilder[0])
        if(e.kansellert || e.bytte) add(list,'small','Ordre med gammelt kursgrunnlag annullert.')
      }
    }
  }
  el('stats').textContent = result(p.statistikk)
  el('coverage').textContent = Object.keys(p.kurser||{}).length+' observerte papirer · '+(p.signaler||[]).length+' nye vurderinger ved siste kontroll'
  search(p)
  const flow=p.innskudd
  el('capital').textContent='Innskutt kapital '+cash(p.innskutt??p.startkapital)+
    (flow?' · '+cash(flow.belop)+' satt inn '+time(flow.tid):'')
  graph(p.historikk.map(([t,v])=>[t,flow && t>=flow.tid?v*flow.verdi_for/(flow.verdi_for+flow.belop):v]))
  if(flow) el('range').textContent+=' · Justert for innskudd på '+cash(flow.belop)
  holdings(el('positions'),p)
  const orders=el('stop')
  orders.replaceChildren()
  if(!p.beholdning.length) line(orders,'Ingen åpne posisjoner')
  for(const a of p.beholdning) {
    const row=add(orders,'div',null,'row')
    add(row,'strong',company(p,a.ticker))
    protection(row,a)
  }
  rows(el('signals'),Object.entries(p.kurser||{}).sort().map(([key,q])=>{
    const s = p.signaler?.find(x=>x.ticker===key)
    const change = s?.endring != null ? ' · '+number(s.endring)+' %' : ''
    return [(!identity(p,key)&&product(key)?'Ubekreftet · '+key:company(p,key))+' · '+kr(q.kurs)+change+' · '+(s?.rangering?number(s.rangering.sum)+' / 100 · ':'')+readable(p,s?.signal||'Ingen ny vurdering')+' · '+time(q.tid),product(p.navn?.[key]?.isin||key)]
  }),'Venter på handelsdata')
  trades(el('history'),p.handler,p)
  newsRadar(p)
  rows(el('news'),p.nyheter,'Ingen nyheter hentet')
  rows(el('sec'),p.meldinger,'Ingen meldinger hentet')
}
const refreshButton=el('refresh')
const message=el('refresh-message')
let refreshing=false

// Compare the loaded shell with files actually published on Pages, not the tip of main.
const shell=[location.href.split('#')[0],'app.js','strategitest.js','osebx-input.js','mobile.css','manifest.webmanifest']
async function readShell(cache,signal) {
  return Promise.all(shell.map(async file=>{
    const response=await fetch(file,{cache,signal})
    if(!response.ok) throw Error(file+' '+response.status)
    return response.text()
  }))
}
const loadedShell=refreshButton && readShell('force-cache',AbortSignal.timeout?.(15000)).catch(()=>null)

async function updateWorker() {
  if(!navigator.serviceWorker) return
  const registration=await navigator.serviceWorker.register('sw.js',{updateViaCache:'none'})
  await registration.update()
  const worker=registration.installing || registration.waiting || registration.active
  if(worker && worker.state!=='activated') {
    await new Promise((resolve,reject)=>{
      function check() {
        if(worker.state==='activated') resolve()
        else if(worker.state==='redundant') reject(Error('Service worker kunne ikke aktiveres'))
        else return
        worker.removeEventListener('statechange',check)
      }
      worker.addEventListener('statechange',check)
      check()
    })
  }
}

async function updateApp(signal) {
  const [loaded,published]=await Promise.all([
    loadedShell,readShell('reload',signal),updateWorker(),
    fetch(document.querySelector('main > .logo').src,{cache:'no-cache',signal}).then(response=>{
      if(!response.ok) throw Error('Logo '+response.status)
      return response.blob()
    }),
    ...['morgenrapport.html','kveldsrapport.html','rapport.js','osebx.html','app-icon.svg','morgen.svg','kveld.svg'].map(async file=>{
      const response=await fetch(file,{cache:'reload',signal})
      if(!response.ok) throw Error(file+' '+response.status)
      await response.arrayBuffer()
    })
  ])
  return !loaded || published.some((text,i)=>text!==loaded[i])
}

async function refresh(manual=false) {
  if (refreshing || el('rapport')?.querySelector('details[open]')) return
  refreshing=true
  const controller=new AbortController()
  const signal=controller.signal
  let timer
  if(refreshButton) {
    refreshButton.disabled=true
    refreshButton.setAttribute('aria-busy','true')
    message.className=''
    message.textContent=manual?'Oppdaterer data og app …':'Henter data …'
  }
  const url = location.hostname.endsWith('.github.io') ?
    'https://raw.githubusercontent.com/csvsyh88zr-png/Per-borshai/main/portfolio.json' : 'portfolio.json'
  try {
    const timeout=new Promise((_,reject)=>{
      timer=setTimeout(()=>reject(Error('Tidsavbrudd')),20000)
    })
    const [p,changed]=await Promise.race([timeout,Promise.all([
      fetch(url,{cache:'no-store',signal}).then(response=>{
        if(!response.ok) throw Error(response.status)
        return response.json()
      }),
      manual && updateApp(signal)
    ])])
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
    if(refreshButton && (!Number.isFinite(p.portefoljeverdi) || !p.kurser ||
        !Array.isArray(p.handler) || !Array.isArray(p.historikk))) throw Error('Ugyldige porteføljedata')
    const previousFrame=manual && el('comparison')?.querySelector('iframe')
    render(p)
    if(refreshButton) {
      const now=new Date()
      const stamp=el('refresh-time')
      stamp.dateTime=now.toISOString()
      stamp.textContent='Sist hentet kl. '+now.toLocaleTimeString('nb-NO')
      message.textContent=changed?'Ny versjon funnet. Laster inn …':''
      if(changed) location.reload()
      else if(previousFrame?.isConnected) previousFrame.src=previousFrame.src
    }
  } catch (err) {
    console.error(err)
    if(refreshButton) {
      message.className='error'
      message.textContent='Oppdatering mislyktes. Prøv igjen.'
      if(el('refresh-time').dateTime) return
    }
    if (el('rapport')) el('rapport').dataset.shown = ''
    else if(!el('archive-list').dataset.version) {
      for(const kind of ['morgen','kveld']) el(kind+'-tid').textContent='Tidspunkt mangler'
      el('archive-list').textContent='Kunne ikke hente arkivet.'
    }
    ;(el('status')||el('rapport')).textContent = 'Kunne ikke hente oppdaterte data. Prøver igjen om ett minutt.'
  } finally {
    clearTimeout(timer)
    controller.abort()
    refreshing=false
    if(refreshButton) {
      refreshButton.disabled=false
      refreshButton.setAttribute('aria-busy','false')
    }
  }
}
refreshButton?.addEventListener('click',()=>refresh(true))
refresh()
setInterval(refresh,60000)
