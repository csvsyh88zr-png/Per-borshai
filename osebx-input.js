'use strict'

// Private verdier blandes inn i en kopi av grafserien, aldri i porteføljen.
window.osebxEditor=(()=>{
  const byId=name=>document.getElementById('osebx-'+name)
  const key='Per-BorsHai.OSEBX.GR.2026-12-11'
  const date=byId('date'), level=byId('level'), file=byId('file')
  const note=byId('note'), list=byId('list')
  let state, days, shown

  function tell(text,error=false) {
    note.className=error?'loss':'gain'
    note.textContent=text
  }
  function read() {
    const saved=JSON.parse(localStorage.getItem(key) ?? '{}')
    if(!saved || typeof saved!=='object' || Array.isArray(saved) ||
       Object.entries(saved).some(([day,n])=>!/^\d{4}-\d\d-\d\d$/.test(day) || !Number.isFinite(n) || n<=0))
      throw Error('Lagrede verdier kan ikke leses.')
    return saved
  }
  function entry(day,value) {
    day=day.replace(/^(\d\d)\.(\d\d)\.(\d{4})$/,'$3-$2-$1')
    if(!days.has(day)) throw Error('Velg en avsluttet børsdag i perioden.')
    if(!/^\d+([.,]\d+)?$/.test(value)) throw Error('Skriv sluttverdien i indekspoeng uten tusenskilletegn.')
    const n=Number(value.replace(',','.'))
    if(!(n>0 && Number.isFinite(n))) throw Error('Sluttverdien må være positiv.')
    return [day,n]
  }
  function parse(text) {
    const lines=text.trim().split(/\r?\n/)
    const separator=lines[0].includes(';')?';':','
    const values={}
    lines.forEach((line,i)=>{
      if(!line.trim()) return
      try {
        const cells=line.split(separator).map(x=>x.trim().replace(/^"([^"]*)"$/,'$1').trim())
        if(cells.length!==2) throw Error('Forventet to kolonner.')
        if(i===0 && /^(dato|date)$/i.test(cells[0]) && /^(sluttverdi|sluttkurs|close|osebx)$/i.test(cells[1])) return
        const [day,n]=entry(...cells)
        if(day in values && values[day]!==n) throw Error('Ulike verdier for samme dato.')
        values[day]=n
      } catch(e) { throw Error('Rad '+(i+1)+' · '+e.message) }
    })
    if(!Object.keys(values).length) throw Error('Filen mangler sluttverdier.')
    return values
  }
  function save(values) {
    const saved=read()
    const conflicts=Object.keys(values).filter(d=>d in saved && saved[d]!==values[d])
    if(conflicts.length && !confirm('Erstatt lokale verdier for '+conflicts.length+' datoer?')) return
    const merged={...saved,...values}
    localStorage.setItem(key,JSON.stringify(merged))
    overview(state)
    const overlap=state.osebx.serie.some(x=>x.slutt && x.dato in values)
    tell('Lagret lokalt · '+Object.keys(values).length+' datoer.'+
      (overlap?' Publiserte verdier brukes der datoene overlapper.':''))
    navigator.storage?.persist?.().catch(()=>{})
  }

  byId('entry').onsubmit=e=>{
    e.preventDefault()
    try {
      const [day,n]=entry(date.value,level.value.trim())
      save({[day]:n})
    } catch(err) { tell(err.message,true) }
  }
  file.onchange=async()=>{
    const csv=file.files[0]
    if(!csv) return
    try {
      if(csv.size>1000000) throw Error('CSV-filen må være under 1 MB.')
      save(parse(await csv.text()))
    } catch(err) { tell('Import avbrutt. '+err.message,true) }
    finally { file.value='' }
  }
  byId('export').onclick=()=>{
    try {
      const rows=Object.entries(read()).sort().map(([d,n])=>d+';'+String(n).replace('.',','))
      const link=document.createElement('a')
      link.href=URL.createObjectURL(new Blob(['\uFEFFdato;sluttverdi\r\n'+rows.join('\r\n')],{type:'text/csv;charset=utf-8'}))
      link.download='osebx-manuell.csv'
      link.click()
      setTimeout(()=>URL.revokeObjectURL(link.href),10000)
    } catch(err) { tell(err.message,true) }
  }
  function display(saved) {
    const version=JSON.stringify(saved)
    if(shown===version) return
    shown=version
    const dates=Object.keys(saved).sort().reverse()
    byId('count').textContent='Lokale sluttverdier ('+dates.length+')'
    byId('export').disabled=!dates.length
    list.replaceChildren()
    for(const day of dates) {
      const row=add(list,'div',day+' · '+String(saved[day]).replace('.',','))
      const remove=add(row,'button','Fjern')
      remove.setAttribute('aria-label','Fjern lokal verdi for '+day)
      remove.onclick=()=>{
        if(!confirm('Fjern lokal sluttverdi for '+day+'?')) return
        try {
          const current=read()
          delete current[day]
          localStorage.setItem(key,JSON.stringify(current))
          overview(state)
          tell('Lokal verdi fjernet.')
        } catch(err) { tell(err.message,true) }
      }
    }
  }
  function connect(p) {
    state=p
    const index=p.osebx
    const points=index?.serie
    if(!points?.length) return index
    days=new Set(points.map(x=>x.dato))
    byId('editor').hidden=false
    date.min=points[0].dato
    date.max=points.at(-1).dato
    byId('range').textContent='Børsdager fra '+date.min+' til '+date.max+'.'
    let saved
    try { saved=read() }
    catch { tell('Lokal lagring er utilgjengelig. Ingen lagrede verdier er endret.',true); return index }
    display(saved)
    if(!date.value) date.value=points.find(x=>!saved[x.dato] && !x.slutt)?.dato || date.max
    // Publiserte sluttverdier har prioritet. Ingen manglende datoer fylles ut.
    const levels=points.map(x=>x.slutt ?? saved[x.dato])
    if(!points.some(x=>!x.slutt && saved[x.dato])) return index
    const change=(end,base)=>end && base?100*(end/base-1):null
    const serie=points.map((x,i)=>({...x,lokaltNiva:levels[i],manuell:x.manuell || (!x.slutt && !!saved[x.dato]),
      indeksprosent:change(levels[i],levels[0])}))
    const status=!levels[0]?'Mangler sluttverdi for 11.12.2026.':
      !levels.at(-1)?'Mangler sluttverdi for '+date.max+'.':''
    return {...index,serie,manuell:true,lokal:true,status,
      dag:change(levels.at(-1),levels.at(-2)),total:serie.at(-1).indeksprosent}
  }
  window.addEventListener('storage',e=>{if(e.key===key && state) overview(state)})
  return {connect}
})()
