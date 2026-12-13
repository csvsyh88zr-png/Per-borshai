'use strict'
const BorsSok = (() => {
  const aliases = {
    equinor:'EQNR', 'vår energi':'VAR', 'aker bp':'AKRBP', 'dnb bank':'DNB',
    norwegian:'NAS', 'norsk hydro':'NHY', hydro:'NHY', kitron:'KIT',
    storebrand:'STB', orkla:'ORK', frontline:'FRO'
  }
  const examples = [
    ['Portefølje','porteføljeverdi','hva er porteføljen verdt','hvor mye penger har jeg','kontanter','avkastning','hvordan går det med porteføljen'],
    ['Treffsikkerhet','hvordan har strategien fungert','hvor ofte treffer strategien','hvor mange handler har gått i pluss'],
    ['Nyheter','finansnyheter','vis nyheter','hva sier norges bank','nyheter fra norges bank'],
    ['Børsmeldinger','selskapsmeldinger','vis børsmeldinger'],
    ['Handelshistorikk','siste handler','hva har du handlet','vis handler'],
    ['Beholdning','hvilke aksjer eier vi','åpne posisjoner','hvilke aksjer har jeg'],
    ['Morgenrapport','vis morgenrapporten'], ['Kveldsrapport','vis kveldsrapporten'],
    ['Kurs @','hva er kursen på @','hva er kurs på @','hva er kursen til @','hva koster @','kursen til @','analyser @','@'],
    ['Hvorfor kjøpte du @','hvorfor kjøpte vi @','kjøp av @'],
    ['Hvorfor solgte du @','hvorfor solgte vi @','salg av @'],
    ['Nyheter om @','børsmeldinger om @','nyheter for @'],
    ['Stop-loss @','hva er stop-loss for @','stoppgrense for @']
  ]
  const clean = s => s.toLowerCase().trim().replace(/[?.!]+$/,'').trim().replace(/\s+/g,' ')
  // Nearest-neighbour retrieval proposes a supported question, never a fact.
  const grams = s => new Set(Array.from(' '+s,(_,i)=>(' '+s+' ').slice(i,i+3)))
  const corpus = examples.flatMap(group=>group.map(text=>({
    label:group[0], text:clean(text), features:grams(clean(text))
  })))
  function suggest(input,key) {
    const a = grams(input)
    const best = new Map()
    for(const row of corpus) {
      if(row.label.includes('@')!==Boolean(key)) continue
      const common = [...a].filter(x=>row.features.has(x)).length
      const similarity = common / Math.sqrt(a.size*row.features.size)
      if(similarity>=.38 && similarity>(best.get(row.label)||0)) best.set(row.label,similarity)
    }
    return [...best].sort((a,b)=>b[1]-a[1]).slice(0,2).map(([s])=>s.replace('@',key))
  }
  const valid = s => typeof s==='string' && /T.*(Z|[+-]\d\d:\d\d)$/.test(s) &&
    Number.isFinite(Date.parse(s)) && Date.parse(s)<=Date.now()
  const time = s => new Date(s).toLocaleString('nb-NO',{timeZone:'Europe/Oslo'})
  const num = n => n.toLocaleString('nb-NO',{maximumFractionDigits:7})
  const kr = n => num(n)+' kr'
  const refusal = 'Jeg har ikke tilstrekkelig datagrunnlag til å svare.'
  const unknown = (suggestions=[])=>({lines:[[refusal]],suggestions})
  const allowed = u => typeof u==='string' && /^https:\/\/www\.(norges-bank\.no\/|sec\.gov\/Archives\/)/.test(u)
  function recorded(stamp) {
    const parts = /^(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2})$/.exec(stamp)
    if(!parts) return false
    const [,day,month,year,hour,minute]=parts
    const date = year+'-'+month+'-'+day+'T'+hour+':'+minute
    const oslo = new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Oslo',dateStyle:'short',timeStyle:'short'})
    return ['+01:00','+02:00'].some(offset=>{
      const at=Date.parse(date+offset)
      return Number.isFinite(at)&&at<=Date.now()&&oslo.format(at).replace(' ','T')===date
    })
  }
  function answer(question,p) {
    const input=clean(question)
    if(!p || !recorded(p.sist_oppdatert) ||
       !input || input.length>180 || /\b(i morgen|imorgen|vil|bør|burde|skal|kommer|garantert|prognose|anbefal|sanntid|nå)\b/.test(input)) return unknown()
    const known = new Set([...Object.values(aliases),'DNB','MOWI'])
    for (const code of Object.keys(p.kurser||{})) if(/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(code)) known.add(code)
    let key='', pattern=input
    if(!corpus.some(row=>row.text===input)) {
      for(const name of [...Object.keys(aliases),...[...known].map(k=>k.toLowerCase())].sort((a,b)=>b.length-a.length)) {
        if(input===name||input.endsWith(' '+name)) {
          key=aliases[name]||name.toUpperCase()
          pattern=input.slice(0,-name.length)+'@'
          break
        }
      }
    }
    const label=corpus.find(row=>row.text===pattern)?.label
    if(!label || (label.includes('@') && !key)) return unknown(suggest(pattern,key))
    const lines=[]
    const add=(s,url)=>lines.push([s,url])
    const trades=p.handler
    if(label==='Portefølje') {
      if(![p.portefoljeverdi,p.kontanter,p.startkapital,p.avkastning].every(Number.isFinite) ||
        p.startkapital<=0 || Math.abs((p.portefoljeverdi/p.startkapital-1)*100-p.avkastning)>.001) return unknown()
      if(!Array.isArray(p.beholdning)||p.beholdning.some(a=>!Number.isInteger(a.antall)||!Number.isFinite(a.kurs))||
        Math.abs(p.kontanter+p.beholdning.reduce((sum,a)=>sum+a.antall*a.kurs,0)-p.portefoljeverdi)>.03) return unknown()
      add('Simulert verdi '+kr(p.portefoljeverdi)+' · kontanter '+kr(p.kontanter)+' · avkastning '+num(p.avkastning)+' %')
    } else if(label==='Treffsikkerhet') {
      const s=p.statistikk
      if(!s||!Number.isInteger(s.antall)||s.antall<1||!Number.isInteger(s.vunnet)||
         s.vunnet<0||s.vunnet>s.antall||!Number.isFinite(s.treff)||Math.abs(100*s.vunnet/s.antall-s.treff)>.051) return unknown()
      add('Beregning · '+s.vunnet+' av '+s.antall+' avsluttede posisjoner ga gevinst ('+num(s.treff)+' %).')
    } else if(label.endsWith('rapport')) {
      const kind=label==='Morgenrapport'?'morgen':'kveld'
      if(!recorded(p[kind]?.tid)) return unknown()
      add('Åpne '+label.toLowerCase()+' · '+p[kind].tid,label.toLowerCase()+'.html')
    } else if(label==='Kurs @') {
      const q=p.kurser?.[key]
      if(!q||!valid(q.tid)||!Number.isFinite(q.kurs)||q.kurs<=0||Date.now()-Date.parse(q.tid)<900000) return unknown()
      add(key+' · siste lagrede handel '+kr(q.kurs)+' · '+time(q.tid))
      add('Euronext · minst 15 minutter forsinket','https://marketdata.euronext.com/data-reporting-service/trades-file')
      const signal=p.signaler?.find(x=>x.ticker===key && x.tid===q.tid)
      if(signal?.signal) add('Simulatorens vurdering · '+signal.signal)
    } else if(label==='Beholdning'||label==='Stop-loss @') {
      if(!Array.isArray(p.beholdning)) return unknown()
      for(const a of p.beholdning.filter(a=>!key||key===a.ticker)) {
        if(!valid(a.tid)||!Number.isInteger(a.antall)||!Number.isFinite(a.stopp)) return unknown()
        add(a.ticker+' · '+a.antall+' aksjer · stopp '+kr(a.stopp)+' · kurstid '+time(a.tid))
      }
      if(!key && !p.beholdning.length) add('Ingen åpne posisjoner i den lagrede simuleringen.')
    } else if(label.startsWith('Hvorfor')||label==='Handelshistorikk') {
      if(!Array.isArray(trades)) return unknown()
      const type=label.includes('kjøpte')?'Kjøp':'Salg'
      const selected=trades.filter(h=>!key||(h.ticker===key && h.type===type)).slice(key?-1:-5).reverse()
      for(const h of selected) {
        if(!valid(h.tid)||!h.grunn||!Number.isFinite(h.kurs)||!Number.isInteger(h.antall)) return unknown()
        add('Simulert '+h.type.toLowerCase()+' · '+h.ticker+' · '+h.antall+' × '+kr(h.kurs)+' · kurstid '+time(h.tid))
        add('Loggført grunn · '+h.grunn+(h.detalj||''))
        for(const x of h.kilder||[]) if(allowed(x.url)&&valid(x.tid)) add(x.tittel+' · '+time(x.tid),x.url)
      }
      if(!key && !trades.length) add('Ingen handler i den lagrede simuleringen.')
    } else {
      for(const x of p.hendelser||[]) {
        if(key ? x.mal!==key : (label==='Nyheter')!==(x.mal==='Marked')) continue
        if(!allowed(x.url)||!valid(x.tid)||!x.tittel) continue
        add(x.tittel+' · '+time(x.tid),x.url)
        if(Number.isFinite(x.poeng)) add('Modellens vekt · '+num(x.poeng)+' poeng')
      }
      if(lines.length) add('Utvalg fra Norges Bank og SEC. Dekker ikke alle børsmeldinger.')
    }
    if(!lines.length) return unknown()
    if(p.feil?.length) add('Databegrensninger · '+p.feil.join(', '))
    return {lines,stamp:p.sist_oppdatert}
  }
  return {answer}
})()
if(typeof module!=='undefined') module.exports=BorsSok

if(typeof document!=='undefined') {
  const form=document.getElementById('ask')
  const input=form.elements.question
  const output=document.getElementById('answer')
  let state,source,asked=''
  function button(text) {
    const b=document.createElement('button')
    b.type='button'
    b.textContent=text
    b.onclick=()=>{ input.value=text; form.requestSubmit() }
    return b
  }
  function show() {
    output.replaceChildren()
    if(!asked) return
    if(!state) {
      output.textContent='Jeg kan ikke kontrollere dataene nå. Prøv igjen senere.'
      return
    }
    try {
      const result=BorsSok.answer(asked,state)
      function row(text,url) {
        const node=document.createElement(url?'a':'div')
        node.textContent=text
        if(url) {node.href=url; node.rel='noopener noreferrer'}
        output.append(node)
      }
      result.lines.forEach(([s,u])=>row(s,u))
      if(result.stamp) row('Kilde · porteføljefil kontrollert av simulatoren '+result.stamp+' norsk tid ↗',source)
      if(result.suggestions?.length) {
        row('Mente du dette?')
        result.suggestions.forEach(s=>output.append(button(s)))
      }
    } catch {
      output.textContent='Jeg kan ikke bekrefte svaret med dataene som er tilgjengelige.'
    }
  }
  form.onsubmit=e=>{e.preventDefault();asked=input.value.trim();show()}
  input.oninput=()=>{asked='';show()}
  for(const s of ['Portefølje','Kurs Equinor','Nyheter','Treffsikkerhet']) {
    document.getElementById('quick').append(button(s))
  }
  window.updateBorsSok=(p,url)=>{state=p;source=url;show()}
}
