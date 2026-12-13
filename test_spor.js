const test=require('node:test')
const assert=require('node:assert/strict')
const {answer}=require('./spor.js')
const p={sist_oppdatert:'13.12.2026 14:40',startkapital:20000,portefoljeverdi:20000,
  kontanter:20000,beholdning:[],avkastning:0,handler:[]}
function reject(q,data=p) {
  const r=answer(q,data)
  assert.equal(r.stamp,undefined)
  assert.match(r.lines[0][0],/ikke tilstrekkelig/)
}
test('Avstår fra prognoser, kjøpsråd og ukjente spørsmål',()=>{
  for(const q of ['Vil DNB stige i morgen?','Bør jeg kjøpe Equinor?','Hvem vinner?',
    'Hvorfor kjøpte du Equinor?','Kurs Equinor nå','Treffsikkerhet','Kurs DNB og Equinor',
    'Nyheter om DNB','Morgenrapport','<script>alert(1)</script>']) reject(q)
})
test('Kontrollerer verdi, kontanter, tidspunkt og avkastning',()=>{
  assert.equal(answer('Hva er porteføljen verdt?',p).stamp,p.sist_oppdatert)
  for(const bad of [{avkastning:NaN},{kontanter:null},{kontanter:0},{avkastning:10},
    {sist_oppdatert:'30.02.2026 13:15'},{sist_oppdatert:'01.01.2999 12:00'}]) reject('portefølje',{...p,...bad})
})
test('Bruker bare datert Euronext-observasjon fra 11. desember 2026',()=>{
  const q={kurs:366.2,tid:'2026-12-11T16:29:32.364111+01:00'}
  const data={...p,kurser:{EQNR:q}}
  const r=answer('Kurs Equinor',data)
  assert.match(r.lines[0][0],/366,2 kr/)
  assert.match(r.lines[1][1],/^https:\/\/marketdata.euronext.com\//)
  reject('Kurs DNB',data)
  reject('Kurs EQNR',{...p,kurser:{EQNR:{kurs:q.kurs}}})
})
test('Tekstlikhet gir bare forslag',()=>{
  reject('porteføljeverdi feil',p)
  assert.ok(answer('porteføljeverdi feil',p).suggestions.includes('Portefølje'))
})
test('Skiller selskap, marked og manglende kildelenke',()=>{
  const x={mal:'EQNR',tid:'2026-12-08T11:05:06Z',tittel:'EQNR · 6-K · 2026-12-08',
    url:'https://www.sec.gov/Archives/edgar/data/1140625/000117184326007949/0001171843-26-007949-index.htm'}
  const data={...p,hendelser:[x]}
  assert.equal(answer('Nyheter om Equinor',data).lines[0][1],x.url)
  reject('Nyheter om Frontline',data)
  reject('Nyheter om Equinor',{...p,hendelser:[{...x,url:'javascript:void(0)'}]})
})
