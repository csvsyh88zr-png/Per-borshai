'use strict'
async function updatePi(){
  const box=document.getElementById('pi-radar')
  if(!box)return
  const date=t=>new Date(t*1000).toLocaleString('nb-NO')
  try{
    const res=await fetch('radar.json',{cache:'no-store',signal:AbortSignal.timeout(10000)})
    if(!res.ok)throw Error()
    const r=await res.json()
    const age=Date.now()/1000-r.ts
    const content=document.createDocumentFragment()
    const line=(tag,text)=>{
      const item=document.createElement(tag)
      item.textContent=text
      content.append(item)
      return item
    }
    line('h2','Nyheter og serverstatus')
    line('p',(age>1300||age<0?'Utdatert · ':'')+date(r.ts)+' · CPU '+r.cpu+' °C · '+Math.floor(r.free/2**30)+' GiB ledig')
    line('p',r.paused?'Innhenting satt på pause':(r.hailo?'Hailo-10H svarte':'Hailo ikke bekreftet'))
    if(r.text?.n)line('p','Hailo · '+r.text.valid+' gyldige emneklassifiseringer av '+r.text.n+' forsøk · '+r.text.rate+' per sekund under inferens · sist '+date(r.text.last))
    else line('p','Ingen bekreftet inferens på kortet' )
    if(r.invested!=null)line('p',r.day+' · '+r.invested.toFixed(1)+' % investert · '+r.positions+' av 5 posisjoner')
    for(const [why,n] of r.blocked||[])line('p',why+' · '+n+' avviste kandidater')
    if(r.signals)line("p",r.signals.n ? "Positive nyheter · "+r.signals.wins+" av "+r.signals.n+" slo OSEBX etter anslåtte kostnader neste børsdag · snitt "+r.signals.mean.toFixed(2)+" pp" : "Positive nyheter · venter på sammenlignbare sluttkurser")
    if(r.risk){
      const m=r.risk
      line('h3','Risiko mot OSEBX · '+m.days+' dagsendringer')
      line('p','Bedre enn indeksen på '+m.wins+' av '+m.days+' dager')
      for(const [name,x] of [['Oslo',m.oslo],['OSEBX',m.osebx]])
        line('p',name+' · største fall '+x.fall.toFixed(2)+' % · daglig standardavvik '+(x.daglig?.toFixed(2)??'—')+' %')
    }
    for(const [name,count] of Object.entries(r.sources))line('p',name+' · '+count)
    for(const item of r.items||[]){
      if(!item.url.startsWith('https://'))continue
      const a=line('a',item.title)
      a.href=item.url
      a.rel='noopener noreferrer'
      a.target='_blank'
      line('p',item.source+(item.topic?' · KI-tema '+item.topic:'')+' · '+date(item.published)+' · Først sett '+date(item.seen))
    }
    box.replaceChildren(content)
  }catch{box.textContent='Servermåling og nyhetsarkiv utilgjengelig.'}
}
updatePi()
setInterval(updatePi,30000)
