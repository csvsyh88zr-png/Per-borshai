'use strict'

function element(parent,tag,text,style) {
  const node=document.createElement(tag)
  if(text!=null) node.textContent=text
  if(style) node.className=style
  parent.append(node)
  return node
}
const paragraph=(box,text)=>element(box,'p',text)
const norskDato=day=>day?.split('-').reverse().join('.')||'forrige børsdag'
const percent=value=>(value>0?'+':'')+number(value)+' %'
function source(box,title,url) {
  if(!url?.startsWith('https://')) return
  element(box,'a',title,'source').href=url
}
function section(box,title) {
  const part=element(box,'section')
  element(part,'h3',title)
  return part
}
function breadthText(r) {
  if(r.bredde) return r.bredde
  // Eldre arkivfiler inneholder bare prispar.
  const changes=Object.entries(r.kurser||{}).filter(([k])=>r.referanse?.[k]>0)
    .map(([k,v])=>100*(v/r.referanse[k]-1)).sort((a,b)=>a-b)
  const n=changes.length
  if(!n) return null
  return {antall:n,opp:changes.filter(v=>v>0).length,ned:changes.filter(v=>v<0).length,
    median:(changes[Math.floor(n/2)]+changes[Math.floor((n-1)/2)])/2}
}
function outlook(box,r,morning) {
  const part=section(box,morning?'Markedsutsikter':'Slik utviklet markedet seg')
  const b=breadthText(r)
  if(b) {
    const period=morning?'Fra første til siste observerte handel '+norskDato(r.forrige):'Sammenlignet med forrige børsdag'
    const tone=b.opp>b.antall/2?'Mer enn halvparten steg. Oppgangen var dermed bredere enn noen få enkeltaksjer.':
      b.ned>b.antall/2?'Flertallet falt. Enkeltaksjer med oppgang gikk dermed mot hovedretningen i utvalget.':
      'Ingen kursretning samlet et flertall. Det gir liten støtte til en felles konklusjon for hele markedet.'
    paragraph(part,period+' steg '+b.opp+' av '+b.antall+' papirer, mens '+b.ned+' falt. Medianendringen var '+percent(b.median)+'. '+tone)
    paragraph(part,morning?'Tallene beskriver forrige børsdag. Før en simulert handel må dagens omsetning bekrefte at oppgangen fortsetter fra siste observerte kurs.':
      'Hvert papir teller like mye. Store selskaper kan derfor ha påvirket børsindeksen annerledes enn det denne målingen viser.')
  } else paragraph(part,'Det mangler sammenlignbare kurser. Vi kan derfor ikke vurdere hvor bredt markedet steg eller falt.')
  const events=(r.hendelser||[]).filter(x=>x.mal==='Marked')
  const lead=events.find(x=>x.poeng!==0)
  if(lead) {
    paragraph(part,'«'+lead.tittel+'» er en av meldingene som påvirker vurderingen. '+(lead.poeng<0?
      'Modellen tolker dette som et argument for forsiktighet og krever isolert sett sterkere kursoppgang før kjøp.':
      'Modellen tolker dette som støtte for kjøp og senker isolert sett kravet til kursoppgang.')+' Effekten på det enkelte selskapet er usikker.')
    source(part,lead.kilde+' · '+time(lead.tid),lead.url)
  } else paragraph(part,'Ingen tilgjengelig markedsmelding ga et entydig signal i modellen.')
  for(const item of events.filter(e=>e!==lead).slice(0,2)) {
    paragraph(part,'«'+item.tittel+'»'+(item.poeng===0?' ga ingen entydig retning i modellen. Meldingen endrer derfor ikke handelsgrensene.':' påvirker også den samlede nyhetsvekten.'))
    source(part,item.kilde+' · '+time(item.tid),item.url)
  }
  if(r.valuta?.length) {
    element(part,'h4','Kronen mot utlandet')
    for(const fx of r.valuta) {
      const [[prev,a],[day,b]]=fx.verdier
      paragraph(part,'Én '+fx.valuta+' kostet '+b.toLocaleString('nb-NO',{maximumFractionDigits:6})+' kroner '+norskDato(day)+', mot '+a.toLocaleString('nb-NO',{maximumFractionDigits:6})+' kroner '+norskDato(prev)+'. '+(b===a?'Kursen var uendret.':'Kronen '+(b>a?'svekket':'styrket')+' seg mot '+fx.valuta+'.'))
      source(part,fx.kilde+' · referansekurser',fx.url)
    }
    paragraph(part,'En svakere krone kan øke kroneverdien av utenlandske inntekter, men også gjøre import dyrere. Valuta brukes som bakgrunn fordi vi mangler tall for selskapenes valutasikring.')
  }
  source(part,'Euronext · forsinkede handler på Oslo Børs',r.kilde)
}
function morningPicks(box,r) {
  const part=section(box,'Aksjer å følge i dag')
  if(!r.utvalg) return paragraph(part,'Ingen verifisert kandidatliste ble lagret før åpning. Vi velger ikke aksjer i ettertid.')
  if(!r.utvalg.length) return paragraph(part,'Ingen aksjer oppfylte alle kravene. Vi trenger bekreftet identitet, 1–5 % oppgang, en positiv selskapsmelding uten negative motmeldinger og minst ett samlet nyhetspoeng. Manglende dekning kan utelukke aksjer.')
  paragraph(part,'Rangeringen kombinerer gårsdagens prosentvise oppgang og nyhetsvekten. Vi undersøker om oppgangen fortsetter gjennom dagens handel.')
  r.utvalg.forEach((x,i)=>{
    const card=element(part,'article')
    element(card,'h4',(i+1)+'. '+x.navn+' ('+x.ticker+')')
    element(card,'strong',kr(x.kurs)+' · '+percent(x.endring),'price')
    paragraph(card,'Forventet '+(x.retning==='ned'?'nedgang':'oppgang')+' fra siste observerte handel '+time(x.tid)+' norsk tid.')
    element(card,'h5','Hvorfor denne aksjen?')
    paragraph(card,'Aksjen steg fra '+kr(x.fra)+' til '+kr(x.kurs)+' gjennom forrige børsdag. Nyhetene ga samlet '+number(x.poeng)+' poeng. '+(r.bredde && x.endring>r.bredde.median?'Oppgangen var sterkere enn medianen blant papirene med sammenlignbare kurser.':'Utvalget bygger på kombinasjonen av kursoppgang og positiv selskapsinformasjon.'))
    for(const e of x.nyheter) source(card,e.tittel+' · '+e.kilde+' · '+time(e.tid),e.url)
    element(card,'h5','Mulige kurstriggere')
    const triggers=[...new Set(x.nyheter.filter(e=>e.poeng>0).flatMap(e=>e.treff))]
    const context={
      'Kontrakt':'En kontrakt kan øke ordreboken. Inntektseffekten avhenger av kontraktsverdi, margin og leveringstid.',
      'Oppjustering':'Høyere forventninger fra ledelsen kan påvirke markedets anslag. Neste resultat må vise om selskapet er på rett vei.',
      'Utbytteøkning':'Økt utbytte kan gjøre aksjen mer attraktiv for utbytteinvestorer. På dagen aksjen går uten rett til utbytte kan kursen falle tilsvarende.',
      'Tilbakekjøp':'Faktiske tilbakekjøp kan støtte etterspørselen etter aksjen. Omfang og gjennomføring avgjør hvor stor effekten blir.'
    }
    for(const trigger of triggers) paragraph(card,context[trigger]||trigger)
    paragraph(card,'Hvis kjøperne følger opp, er '+kr(x.kurs*(1+Math.max(.25,1-x.poeng)/100))+' den nedre kjøpsgrensen ved uendret nyhetsvekt. Over '+kr(x.kurs*1.05)+' avstår modellen fra kjøp.')
    element(card,'h5',x.risiko+' signalrisiko','risk '+x.risiko)
    paragraph(card,x.grunner.join(' ')+' Dette er en vurdering av signalet. Likviditet og mulige kursgap er ikke målt.')
    element(card,'h5','Samlet vurdering · én børsdag')
    paragraph(card,(x.risiko==='Rød'?'Svakt grunnlag for å stole på videre oppgang alene. ':'Aksjen følges for mulig videre oppgang. ')+'Vi måler utfallet mot '+kr(x.kurs)+' ved dagens siste observerte handel. Et positivt utslag kan fortsatt være for lite til å dekke kurtasjen.')
    source(card,'Euronext · '+x.ticker,product(x.isin))
    source(card,'DNB Carnegie · selskapsidentitet','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')
  })
}
function review(box,r) {
  const part=section(box,'Traff morgenanalysen?')
  const f=r.oppfolging
  const total=r.samlet_morgentreff
  if(total) {
    element(part,'strong',total.antall?
      'Siden oppstart · '+number(total.prosent)+' % ('+total.treff+' av '+total.antall+')':
      'Siden oppstart · ingen målbare vurderinger')
  }
  if(!f) {
    if(r.uten_utvalg) return paragraph(part,'Morgenrapporten fra '+r.uten_utvalg+
      (r.uten_utvalg.slice(-5)>='09:00'?' ble laget etter åpning.':' manglet et verifisert utvalg.')+
      ' Dagen er ikke med i treffsikkerheten.')
    return paragraph(part,'Ingen lagret analyse fra før åpning samme dag. Dagens treffsikkerhet er ukjent.')
  }
  if(!f.resultater.length) return paragraph(part,'Morgenens utvalg var tomt. Det er ingen forventninger å måle i kveld.')
  element(part,'h4',f.antall?'I dag · '+number(f.prosent??100*f.treff/f.antall)+' % ('+f.treff+' av '+f.antall+')':'I dag · ingen målbare vurderinger')
  paragraph(part,'Vi sammenligner referansekursene fra '+f.tid+' med siste observerte handel samme dag. Uendret kurs gir bom. Manglende kurser holdes utenfor.')
  for(const [i,{aksje:x,siste,endring,treff}] of f.resultater.entries()) {
    const card=element(part,'article')
    element(card,'h4',(i+1)+'. '+x.navn+' ('+x.ticker+')')
    const down=x.retning==='ned'
    const hit=treff??(Number.isFinite(endring)?(down?endring<0:endring>0):null)
    element(card,'strong',hit==null?'Ikke målt':hit?'Treff':'Bom',hit==null?'':hit?'gain':'loss')
    const expected=x.retning??(r.samlet_morgentreff?null:'opp')
    paragraph(card,expected==='opp'||expected==='ned'?
      'Forventet '+(down?'nedgang':'oppgang')+' fra '+(x.kurs>0?kr(x.kurs):'ukjent referansekurs')+'.':
      'Mangler forventet retning.')
    if(siste?.forste_tid) paragraph(card,'Første handel i uttrekket · '+priceText(siste.forste)+' kl. '+time(siste.forste_tid))
    paragraph(card,siste?'Siste observerte handel '+time(siste.tid)+' var '+kr(siste.kurs)+' ('+percent(endring)+').':'Mangler sammenlignbare kurser.')
    for(const e of x.nyheter||[]) source(card,'Morgengrunnlag · '+e.tittel,e.url)
    source(card,'Euronext · '+x.ticker,product(x.isin))
  }
}
function metric(grid,title,value,variation) {
  const cell=element(grid,'div')
  element(cell,'small',title)
  element(cell,'strong',value,variation==null?'':tone(variation))
}
function headline(box,r,morning) {
  const [day,clock]=r.tid.split(' ')
  const date=new Date(day.split('.').reverse().join('-')+'T12:00:00')
  el('stamp').textContent=date.toLocaleDateString('nb-NO',{dateStyle:'full'})+' kl. '+clock
  const hero=element(box,'div',null,'hero')
  const left=element(hero,'div')
  element(left,'h2','Hovedstatus')
  element(left,'small','Total porteføljeverdi')
  element(left,'strong',cash(r.verdi),'total')
  const returns=element(left,'div','Avkastning siden start ')
  element(returns,'b',r.avkastning==null?'Ukjent':signed(r.avkastning)+' %',tone(r.avkastning))
  const pending=r.beholdning?.filter(a=>a.ordre).length
  if(r.beholdning) element(left,'span',r.beholdning.length+' åpne posisjoner'+(pending?' · '+pending+' ventende salg':''),'pill')
  const grid=element(hero,'div',null,'metrics')
  const rate=dailyRate(r.verdi,r.resultat,r.dagstart,r.dagsavkastning)
  metric(grid,'Dagens resultat',r.resultat==null?'Ukjent':signed(r.resultat)+' kr',r.resultat)
  metric(grid,'Dagens avkastning',rate==null?'Ukjent':signed(rate)+' %',rate)
  if(r.innskudd) metric(grid,'Innskutt kapital',cash(r.innskutt))
  metric(grid,'Startkapital',r.startkapital!=null?cash(r.startkapital):'Ukjent')
  metric(grid,'Disponible kontanter',cash(r.kontanter))
  metric(grid,'Realisert netto',r.statistikk?.netto==null?'Ukjent':cash(r.statistikk.netto),r.statistikk?.netto)
  const b=breadthText(r)
  const panel=section(box,morning?'Før dagens handel':'Dagens oppsummering')
  panel.className='brief'
  const buys=r.handler?.filter(h=>h.type==='Kjøp').length
  if(!morning && buys!=null) paragraph(panel,buys+' kjøp og '+(r.handler.length-buys)+' salg. '+(r.resultat==null?'Dagens resultat mangler.':r.resultat===0?'Porteføljen var uendret.':'Porteføljen '+(r.resultat>0?'steg':'falt')+' med '+cash(Math.abs(r.resultat))+'.'))
  if(morning) paragraph(panel,r.utvalg?.length?'Vi følger '+r.utvalg.length+' aksjer i dag.':r.tid.slice(-5)>='09:00'?'Rapporten ble laget etter åpning. Det finnes ingen forhåndsrangering.':'Ingen aksjer kvalifiserte med det tilgjengelige grunnlaget.')
  if(b) {
    const track=element(panel,'div',null,'breadth')
    for(const [n,cls] of [[b.opp,'up'],[b.antall-b.opp-b.ned,'even'],[b.ned,'down']])
      element(track,'i',null,cls).style.width=100*n/b.antall+'%'
    const labels=element(panel,'div',null,'legend')
    element(labels,'b',b.opp+' steg','gain')
    element(labels,'span',(b.antall-b.opp-b.ned)+' uendret'+(morning?' · '+norskDato(r.forrige):''))
    element(labels,'b',b.ned+' falt','loss')
  }
  if(r.siste_tid) element(panel,'small','Siste markedsobservasjon · '+time(r.siste_tid))
}

function performance(box,r,morning) {
  let rows,caption,title
  if(!morning && r.oppfolging?.resultater?.length) {
    title='Morgenutvalget · dagens utvikling'
    rows=r.oppfolging.resultater.map(({aksje,siste})=>({name:aksje.navn+' ('+aksje.ticker+')',
      value:siste?.forste_tid && siste.forste>0?100*(siste.kurs/siste.forste-1):null}))
    caption='Fra første observerte ordinære handel til siste kurs. Åpningsauksjonen er ikke bekreftet.'
  } else if(morning && r.utvalg?.length) {
    title='Dagens kandidater · forrige børsdag'
    rows=r.utvalg.map(x=>({name:x.navn+' ('+x.ticker+')',value:x.endring}))
    caption='Utvikling fra første til siste observerte handel forrige børsdag.'
  } else {
    title='Åpne posisjoner · siden kjøp'
    rows=(r.beholdning||[]).map(a=>({name:company(r,a.ticker),value:validPrice(a.kurs)&&validPrice(a.inngang)?100*(a.kurs/a.inngang-1):null}))
    caption='Kursendring før kurtasje. Ingen lagret kandidatliste for dagen.'
  }
  if(!rows.length) return
  const panel=section(box,title)
  panel.className='market'
  const chart=element(panel,'div',null,'chart')
  bars(chart,rows)
  element(panel,'small',caption)
}

function positionTable(box,r) {
  if(!r.beholdning?.length) return paragraph(box,r.beholdning?'Ingen åpne posisjoner.':'Posisjonsdata mangler.')
  const table=element(box,'table',null,'positions')
  const headers=['Aksje','Antall','Kjøpskurs','Siste kurs','Toppkurs','Stop-loss','Salgslimit','Gevinstsikring']
  const head=element(element(table,'thead'),'tr')
  for(const h of headers) element(head,'th',h).scope='col'
  const body=element(table,'tbody')
  for(const a of r.beholdning) {
    const row=element(body,'tr')
    const price=v=>validPrice(v)?priceText(v):'Mangler'
    const values=[company(r,a.ticker),number(a.antall),price(a.inngang),price(a.kurs),price(a.topp),price(a.stopp),
      price(a.ordre?.limit??a.salgslimit),a.ordre?'Salg venter':a.glidende==null?'Ikke lagret':a.glidende?'Aktiv':'Ikke aktiv']
    values.forEach((v,i)=>{
      const cell=element(row,i?'td':'th',v)
      cell.dataset.label=headers[i]
      if(i===0) cell.scope='row'
      if(i===3 && validPrice(a.kurs) && validPrice(a.inngang)) cell.className=tone(a.kurs-a.inngang)
      if(i===3) element(cell,'small',quotedAt(a.tid))
    })
  }
  const delayed=r.beholdning.filter(a=>a.ordre)
  for(const a of delayed) paragraph(box,company(r,a.ticker)+' · '+a.ordre.grunn+' · salgsordre opprettet '+time(a.ordre.opprettet)+'. '+(a.ordrestatus||''))
}
function bars(part,rows) {
  const max=Math.max(0.01,...rows.map(x=>Math.abs(x.value??0)))
  for(const {name,value} of rows) {
    const item=element(part,'div',null,'baritem')
    const label=element(item,'div',null,'legend')
    element(label,'b',name)
    element(label,'b',value==null?'Mangler kurs':signed(value)+' %',tone(value))
    if(value==null) continue
    const track=element(item,'div',null,'axis')
    const bar=element(track,'i',null,value<0?'down':'up')
    bar.style.width=50*Math.abs(value)/max+'%'
    bar.style[value<0?'right':'left']='50%'
  }
}
function accounts(box,r,morning) {
  const columns=element(box,'div',null,'columns')
  const part=section(columns,'Resultat og kostnader')
  const grid=element(part,'div',null,'metrics')
  const base=r.innskutt??r.startkapital
  const total=base!=null?r.verdi-base:null
  const floating=r.beholdning?.every(a=>validPrice(a.kurs)&&validPrice(a.inngang))?
    r.beholdning.reduce((s,a)=>s+(a.kurs-a.inngang)*a.antall,0):null
  const realized=r.statistikk?.netto
  for(const [title,value] of [['Resultat siden start',total],['Realisert netto',realized],['Urealisert før gebyr',floating]])
    metric(grid,title,value==null?'Ukjent':signed(value)+' kr',value)
  metric(grid,'Kurtasje i dag',r.handler?cash(r.handler.reduce((s,h)=>s+(h.kurtasje??0),0)):'Ukjent')
  if(r.kurtasje!=null) metric(grid,'Kurtasje siden start',cash(r.kurtasje))
  metric(grid,'Kontanter',cash(r.kontanter))
  paragraph(part,'Realisert resultat inkluderer registrert kurtasje ved salg og delsalg. Kjøpsgebyr for åpne posisjoner er trukket fra kontantene.')
  const index=r.osebx
  const side=element(columns,'div')
  const stats=section(side,'Statistikk')
  const counts=element(stats,'div',null,'metrics')
  const s=r.statistikk
  metric(counts,'Avsluttede posisjoner',s?.antall??'Ukjent')
  metric(counts,'Gevinst / tap',s?s.vunnet+' / '+s.tap:'Ukjent')
  metric(counts,'Treffsikkerhet',s?.treff==null?'Ingen utfall':number(s.treff)+' %')
  if(r.oppfolging?.antall) metric(counts,'Morgentreff',r.oppfolging.treff+' av '+r.oppfolging.antall)
  const compare=element(box,'section')
  showComparison(compare,index,r.tid.slice(0,10).split('.').reverse().join('-'),
    dailyRate(r.verdi,r.resultat,r.dagstart,r.dagsavkastning),r.avkastning,r.startkapital)
}
function planTomorrow(box,r) {
  const part=section(box,'Dagens vurdering')
  const b=breadthText(r)
  if(b && r.resultat!=null) paragraph(part,(r.resultat>0?'Porteføljen steg':r.resultat<0?'Porteføljen falt':'Porteføljen var uendret')+
    (b.opp>b.antall/2?' på en dag da flertallet av de observerte aksjene steg.':b.ned>b.antall/2?' på en dag da flertallet av de observerte aksjene falt.':' i et marked uten en entydig retning.')+
    (r.oppfolging?.antall?' Kursretningen var riktig for '+r.oppfolging.treff+' av '+r.oppfolging.antall+' målbare kandidater.':' Vi har ingen målbare morgentreff for dagen.'))
  element(part,'h4','Neste børsdag')
  const held=r.beholdning||[]
  const pending=held.filter(a=>a.ordre)
  if(pending.length) paragraph(part,'Følg opp '+pending.map(a=>company(r,a.ticker)).join(', ')+'. Ventende salgsordrer krever en ny gyldig handel på eller over limiten.')
  const near=held.filter(a=>!a.ordre && a.stopp && a.kurs).sort((a,b)=>a.kurs/a.stopp-b.kurs/b.stopp)[0]
  if(near) paragraph(part,company(r,near.ticker)+' ligger nærmest salgsgrensen blant posisjoner uten registrert ordre. Siste kurs er '+priceText(near.kurs)+' mot grensen på '+priceText(near.stopp)+'. Kontroller neste gyldige kurs før en beslutning.')
  paragraph(part,held.length===5?'Alle fem plasser er fylt. Et salg må være gjennomført før nye kjøp kan gjøres.':'Vurder nye kjøp først når dagens oppgang bekreftes av en fersk kurs. Kontroller nyhetsvekt og disponibel kapital før kjøp.')
}

function narrative(box,r,morning) {

  if(r.eksempel) element(box,'p',r.eksempel,'notice')

  headline(box,r,morning)
  performance(box,r,morning)
  if(morning) {
    outlook(box,r,morning)
    morningPicks(box,r)
    const plan=section(box,'Dagens simulerte strategi')
    const free=Math.max(0,5-(r.beholdning?.length||0))
    const weight=Math.max(-3,Math.min(3,(r.hendelser||[]).filter(x=>x.mal==='Marked').reduce((n,x)=>n+x.poeng,0)))
    paragraph(plan,free?'Det er plass til '+free+' nye posisjoner. Simulatoren vurderer alle tilgjengelige papirer, også utenfor listen. Hvert kjøp begrenses til 4 000 kr for å spre risikoen.':'Alle fem plassene er opptatt. En posisjon må selges før et nytt kjøp er mulig.')
    paragraph(plan,weight<=-1.5?'Markedsvekten alene tilsier kjøpsstopp og salgsordre. Selskapsspesifikke nyheter kan endre dette.':'Med dagens markedsvekt og uten egne selskapsnyheter kreves minst '+number(Math.max(.25,1-weight))+' % oppgang fra forrige børsdag. Over 5 % avstår vi for å unngå å kjøpe etter et stort hopp. Nye meldinger kan flytte grensene.')
    paragraph(plan,'Bare nye handler som er 15–35 minutter gamle kan utløse kjøp eller salg. Første salgsgrense ligger 3 % under inngang, med limit 4 % under inngang. Ved 2, 4 og 7 % oppgang følger grensen henholdsvis 4, 2,5 og 2 % under toppen. En uutført limit kan justeres ned ved ny observasjon. Salg krever en ny handel etter ordreopprettelsen på eller over limiten. Kjøp krever bekreftet trend, positiv forventet netto, minst 20 % kontanter og maks 20 % i aksjen. Ved 2 % dagstap stoppes kjøp resten av dagen.')
  } else {
    review(box,r)
    if(r.laering?.length) {
      const lessons=section(box,'Hva lærte Per-BørsHai i dag?')
      for(const line of r.laering) paragraph(lessons,line)
    }
  }
  const status=section(box,'Posisjoner og salgsgrenser')
  status.className='ledger'
  positionTable(status,r)
  if(r.fordringer) paragraph(status,'Opptjent, ikke disponibelt · '+cash(r.fordringer))
  for(const e of r.utdelinger||[]) {
    const detail=e.krav?cash(e.krav)+(e.betalt?' · bokført '+e.betalt:' · utbetales '+e.betaling):e.gamle+' → '+e.nye
    source(status,company(r,e.ticker)+' · '+e.type+' · '+detail,e.kilder[0])
  }
  for(const [k,reason] of Object.entries(r.sperret||{})) paragraph(status,company(r,k)+' · Handel sperret · '+reason)
  if(r.handler?.length || !morning) {
    const dealing=section(box,'Dagens simulerte handler')
    if(!r.handler?.length) paragraph(dealing,'Ingen registrerte handler i dag.')
    const deals=element(dealing,'div',null,'deals')
    for(const h of r.handler||[]) {
      const item=element(deals,'div',null,'trade')
      const top=element(item,'div',null,'legend')
      element(top,'strong',company(r,h.ticker))
      element(top,'b',h.type,'tag')
      element(item,'b',number(h.antall)+' × '+priceText(h.kurs)+' = '+cash(h.kurs*h.antall))
      const entry=h.type==='Kjøp' && h.endring!=null && h.poeng!=null
      const reason=h.bytte?readable(r,h.grunn):entry?'Oppgang på '+percent(h.endring)+' mot en kjøpsgrense på '+number(Math.max(.25,1-h.poeng))+' % etter nyhetsvekting.':
        h.grunn+(h.ordre?' · utløst ved '+priceText(h.ordre.kurs)+' med limit '+priceText(h.ordre.limit):'')
      element(item,'span',reason)
      element(item,'small',time(h.tid)+' · '+(h.kurtasje==null?'Ingen registrert kurtasje':'Kurtasje '+cash(h.kurtasje)))
      for(const e of h.kilder||[]) source(item,e.kilde+' · '+time(e.tid),e.url)
    }
  }
  accounts(box,r,morning)
  const stats=r.rotasjon
  if(stats) {
    const part=section(box,'Porteføljerotasjon')
    paragraph(part,'Ved full portefølje vurderer vi ett bytte per børsdag. Kandidaten må få minst 70 av 100 poeng og slå aksjen med 20 poeng, eller 15 etter to rolige børsdager. Begge kurtasjer teller med.')
    if(stats.dagens) paragraph(part,readable(r,stats.dagens.grunn)+' · '+(stats.dagens.forskjell==null?'Dagens effekt kan ikke måles ennå.':'Dagens forskjell mot å beholde aksjen var '+cash(stats.dagens.forskjell)+'.'))
    if(stats.avbrutt) paragraph(part,'Siste avbrutte bytte · '+time(stats.avbrutt.slutt)+' · '+stats.avbrutt.status)
    paragraph(part,stats.malt?stats.bedre+' av '+stats.malt+' målte bytter ga bedre resultat. Samlet forskjell etter kurtasje var '+cash(stats.netto)+'.':'Ingen målbare bytter ennå.')
    paragraph(part,'Vi sammenligner med å beholde den solgte posten til siste observerte handel samme dag. Dette måler kortsiktig effekt. '+(stats.antall-stats.malt)+' bytter mangler sammenligningsgrunnlag.')
  }
  if(!morning) {
    outlook(box,r,morning)
    planTomorrow(box,r)
  }
  const notes=section(box,'Kilder og datakvalitet')
  if(r.feil?.length) {
    const errors=r.feil.map(s=>readable(r,s).replace(/SEC (\w+) · sjekk kildedato/,'SEC-data for $1 kunne ikke oppdateres').replace('Eldre verdsetting ','Eldre kurs for '))
    element(notes,'p','Begrenset dekning. '+errors.join('. ')+'.','notice')
  }
  paragraph(notes,'Regelbasert analyse. Tidene er norske. Euronext-kursene er minst 15 minutter forsinket. Manglende meldinger kan påvirke utvalget.')
  source(notes,'Euronext · handelsdata',r.kilde)
  if(r.hendelser?.some(x=>['GOV.UK','Find a Tender'].includes(x.kilde))) source(notes,'Britiske myndighetsdata · Open Government Licence v3.0','https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/')
  if(r.hendelser?.some(x=>x.kilde==='SSB')) source(notes,'SSB · CC BY 4.0 · egen analyse','https://creativecommons.org/licenses/by/4.0/')
  if(r.hendelser?.some(x=>x.observert)) source(notes,'Brønnøysundregistrene · NLOD · egen analyse','https://data.norge.no/nlod/no/2.0')
  source(notes,'Nordnet · kurtasjeklasse Mini','https://www.nordnet.no/no/kundeservice/prisliste')
  const raw=element(box,'details')
  element(raw,'summary','Vis rådata og beregningsgrunnlag')
  for(const x of r.hendelser||[]) impact(raw,x)
  for(const [key,n] of Object.entries(r.kurser||{})) {
    const base=r.referanse?.[key]
    line(raw,company(r,key)+' · '+kr(n)+(base?' mot '+kr(base)+' · '+percent(100*(n/base-1)):' · uten referanse'),product(r.navn?.[key]?.isin||key))
  }
  const json=element(raw,'details')
  element(json,'summary','Full rapport som JSON')
  element(json,'pre',JSON.stringify(r,null,2))
}

function reportActions(box,r) {
  const toolbar=el('tools')
  const name=r.tid.slice(0,10).split('.').reverse().join('-')+'-'+box.dataset.key
  const base=location.hostname.endsWith('.github.io')?
    'https://raw.githubusercontent.com/csvsyh88zr-png/Per-borshai/main/':''
  const url=base+'rapporter/'+name+'.pdf'
  const title='Per-BørsHai · '+name
  const print=el('print')
  const share=el('share')
  const note=el('feedback')
  toolbar.hidden=false
  print.onclick=()=>window.print()
  let file
  share.onclick=async()=>{
    try {
      if(file && navigator.canShare?.({files:[file]})) await navigator.share({title,files:[file]})
      else {
        const link=location.origin+location.pathname+'?rapport='+name+'.json'
        if(navigator.share) await navigator.share({title,url:link})
        else { await navigator.clipboard.writeText(link); note.textContent='Lenke til rapporten er kopiert.' }
      }
    } catch(e) { if(e.name!=='AbortError') note.textContent='Deling er utilgjengelig. Velg Skriv ut og lagre som PDF.' }
  }
  const picture=el('picture')
  if(picture.href.startsWith('blob:')) URL.revokeObjectURL(picture.href)
  picture.hidden=true
  picture.download=name+'.jpg'
  picture.href=base+'rapporter/'+picture.download
  picture.onclick=async event=>{
    if(picture.href.startsWith('blob:')) return
    event.preventDefault()
    try {
      const response=await fetch(picture.href)
      if(!response.ok) throw Error()
      const blob=await response.blob()
      if(box.dataset.shown!==r.tid) return
      picture.href=URL.createObjectURL(blob)
      picture.click()
    } catch { note.textContent='Bildet er ikke tilgjengelig. Velg PDF i stedet.' }
  }
  const save=el('save')
  save.hidden=true
  fetch(url).then(async response=>{
    if(!response.ok) return
    const blob=await response.blob()
    if(await blob.slice(0,5).text()!=='%PDF-' || box.dataset.shown!==r.tid) return
    file=new File([blob],name+'.pdf',{type:'application/pdf'})
    if(save.href.startsWith('blob:')) URL.revokeObjectURL(save.href)
    save.href=URL.createObjectURL(file)
    save.download=file.name
    save.hidden=false
    picture.hidden=false
    share.textContent=navigator.canShare?.({files:[file]})?'Del PDF':'Del lenke'
  }).catch(()=>{})
}
