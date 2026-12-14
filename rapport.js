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
  element(box,'a',title+' ↗','source').href=url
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
    paragraph(card,'Siste observerte handel '+time(x.tid)+' norsk tid.')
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
  if(!f) return paragraph(part,'Det finnes ingen lagret analyse fra før åpning samme dag som kan vurderes. Treffsikkerheten er ukjent.')
  if(!f.resultater.length) return paragraph(part,'Morgenens utvalg var tomt. Det er ingen forventninger å måle i kveld.')
  paragraph(part,'Utvalget fra '+f.tid+' er låst. Vi teller oppgang fra morgenens referansekurs til siste observerte handel som treff. Uendret kurs teller ikke som treff. Manglende kurser holdes utenfor.')
  paragraph(part,f.antall?f.treff+' av '+f.antall+' målbare aksjer steg ('+number(100*f.treff/f.antall)+' %). '+(f.resultater.length-f.antall)+' manglet kurs. Én dag er for lite til å bedømme strategien.':'Ingen av aksjene har en bekreftet kurs fra dagens handel.')
  for(const [i,{aksje:x,siste,endring}] of f.resultater.entries()) {
    const card=element(part,'article')
    element(card,'h4',(i+1)+'. '+x.navn+' ('+x.ticker+')')
    paragraph(card,'Morgenens referanse var '+kr(x.kurs)+'. '+(siste?'Siste observerte handel '+time(siste.tid)+' var '+kr(siste.kurs)+' ('+percent(endring)+'). '+(endring>0?'Oppgangen fortsatte som forventet.':'Forventningen om videre oppgang slo ikke til.'):'Dagens kurs mangler. Utfallet er uavklart.'))
    for(const e of x.nyheter) source(card,'Morgengrunnlag · '+e.tittel,e.url)
    source(card,'Euronext · '+x.ticker,product(x.isin))
  }
}
function narrative(box,r,morning) {
  element(box,'time',r.tid+' · norsk tid')
  if(r.eksempel) element(box,'p',r.eksempel,'notice')
  if(morning && r.tid.slice(-5)>='09:00') element(box,'p','Rapporten kom etter åpning. Portefølje og nyheter gjelder tidspunktet over.','notice')
  const b=breadthText(r)
  if(b) {
    const direction=b.opp>b.antall/2?'Flertallet steg':b.ned>b.antall/2?'Flertallet falt':'Markedet var delt'
    const focus=morning?(r.utvalg?.length?'Vi følger '+r.utvalg.length+' aksjer gjennom dagen.':'Ingen aksjer er rangert for dagen.'):
      'Porteføljen '+(r.resultat<0?'falt med ':r.resultat>0?'steg med ':'var uendret på ')+kr(r.resultat===0?r.verdi:Math.abs(r.resultat))+'.'
    element(box,'p',direction+(morning?' forrige børsdag. ':' i dagens måling. ')+focus,'lead')
  }
  if(r.feil?.length) {
    const errors=r.feil.map(s=>s.replace(/SEC (\w+) · sjekk kildedato/,'SEC-data for $1 kunne ikke oppdateres').replace('Eldre verdsetting ','Eldre kurs for '))
    element(box,'p','Begrenset dekning. '+errors.join('. ')+'.','notice')
  }
  outlook(box,r,morning)
  if(morning) {
    morningPicks(box,r)
    const plan=section(box,'Dagens simulerte strategi')
    const free=Math.max(0,5-(r.beholdning?.length||0))
    const weight=Math.max(-3,Math.min(3,(r.hendelser||[]).filter(x=>x.mal==='Marked').reduce((n,x)=>n+x.poeng,0)))
    paragraph(plan,free?'Det er plass til '+free+' nye posisjoner. Simulatoren vurderer alle tilgjengelige papirer, også utenfor listen. Hvert kjøp begrenses til 4 000 kr for å spre risikoen.':'Alle fem plassene er opptatt. En posisjon må selges før et nytt kjøp er mulig.')
    paragraph(plan,weight<=-1.5?'Markedsvekten alene tilsier kjøpsstopp og salg. Selskapsspesifikke nyheter kan endre dette.':'Med dagens markedsvekt og uten egne selskapsnyheter kreves minst '+number(Math.max(.25,1-weight))+' % oppgang fra forrige børsdag. Over 5 % avstår vi for å unngå å kjøpe etter et stort hopp. Nye meldinger kan flytte grensene.')
    paragraph(plan,'Bare nye handler som er 15–35 minutter gamle kan utløse kjøp eller salg. Første stopp ligger 3 % under inngang. Etter 4 % oppgang følger den 2 % under toppen for å beskytte gevinsten. Forsinkede data kan gi større tap.')
  } else review(box,r)
  const status=section(box,'Porteføljen')
  element(status,'strong',kr(r.verdi),'price')
  paragraph(status,(r.avkastning!=null?'Avkastningen fra start er '+percent(r.avkastning)+'. ':'')+'Av verdien er '+kr(r.kontanter)+' kontanter.'+(!morning?' Dagens verdiendring er '+kr(r.resultat)+'.':''))
  if(r.verdi>0 && r.beholdning?.length) paragraph(status,'Omtrent '+Math.round(100*(1-r.kontanter/r.verdi))+' % av verdien er plassert i aksjer. '+(r.beholdning.length?'Ved én prosent lik kursendring i alle posisjonene vil verdien endre seg med omtrent '+kr(Math.abs(r.verdi-r.kontanter)*.01)+' før kostnader.':'Hele beløpet står i kontanter.'))
  if(r.beholdning?.length) for(const a of r.beholdning) {
    paragraph(status,company(r,a.ticker)+' · '+a.antall+' aksjer. Siste kurs '+kr(a.kurs)+' gir '+kr((a.kurs-a.inngang)*a.antall)+' i urealisert resultat før kostnader. Stoppgrensen er '+kr(a.stopp)+'.')
  } else paragraph(status,r.beholdning?'Ingen åpne posisjoner.':'Posisjonsdata mangler.')
  if(!morning) {
    element(status,'h4','Simulerte handler')
    if(!r.handler?.length) paragraph(status,'Ingen registrerte handler i perioden.')
    for(const h of r.handler||[]) paragraph(status,h.type+' av '+h.antall+' aksjer i '+company(r,h.ticker)+' til '+kr(h.kurs)+fee(h)+'. Begrunnelse fra simulatoren – '+h.grunn+'.')
  }
  element(status,'h4','Avsluttede posisjoner siden start')
  paragraph(status,result(r.statistikk)+' Dette måler gjennomførte simuleringer med registrerte gebyrer, uavhengig av morgenutvalget.')
  paragraph(status,'Analysen er regelbasert. Kursene er forsinkede observasjoner, ikke offisielle sluttkurser. Nyhetsdekningen er ufullstendig.')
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
