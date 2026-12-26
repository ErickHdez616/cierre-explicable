import {meter} from './arco.mjs'
import {checkAbstention,explainAbstention} from './feedback.mjs'

const $=id=>document.getElementById(id)
const paint=meter($('meter'))
let focusStatement=false
function openStatement(){
 $('ledgerTitle').focus({preventScroll:true})
 $('ledgerTitle').parentElement.scrollIntoView({block:'start'})
}
const text=(id,s)=>{$(id).textContent=s}
const el=(type,s='',style='')=>{
  const n=document.createElement(type)
  n.textContent=s
  if(style)n.className=style
  return n
}
const json=async path=>{
  const res=await fetch(path)
  if(!res.ok)throw new Error(path)
  return res.json()
}
const format=new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN'})
const money=n=>format.format(n/100)
const percentage=n=>new Intl.NumberFormat('es-MX',{style:'percent',maximumFractionDigits:1,minimumFractionDigits:1}).format(n)
const dayLabels={'2026-11-30':'30 nov','2026-12-07':'7 dic','2026-12-15':'15 dic'}
const longDate=date=>new Intl.DateTimeFormat('es-MX',{day:'numeric',month:'long',timeZone:'UTC'}).format(new Date(date+'T00:00:00Z'))
const bandNames={'current':'En plazo','1-30':'1–30 días','31-60':'31–60 días','61-90':'61–90 días','91+':'91+ días','excess':'A favor','settled':'Sin saldo'}
const events={payment:'Pago',credit:'Nota de crédito',reverse:'Reversión'}
const holdReasons={unknown:'Folio no localizado',advance:'Pago previo a la emisión',missing:'Sin referencia de factura'}
const labels={balance:'Saldo pendiente',overdue:'Monto vencido',current:'Monto en plazo',excess:'Saldo a favor',held:'Importe sin aplicar',
   credits:'Notas de crédito',cents:'Importe emitido',paid:'Pagos aplicados netos',open:'Facturas abiertas',past:'Facturas con atraso',
   documents:'Facturas emitidas',unapplied:'Pagos sin aplicar'}
const counts=new Set(['open','past','documents','unapplied'])
let info=[],i=0,active='F09',questions=[],choices=[]
const openOnly=row=>{const value=$('filter').value
 return value==='all'||(value==='overdue'?row.overdue>0:row.band===value)}
const labeled=(a,b)=>{
 const n=el('div')
 n.append(el('span',a),el('b',b))
 return n
}
function line(title,amount,detail){
 const row=el('div','','slip'),left=el('span',title)
 if(detail)left.append(el('small',detail))
 row.append(left,el('b',amount))
 return row
}
function detail(){
 const panel=$('trace')
 panel.replaceChildren()
 const r=info[i].rows.find(row=>row.id===active&&openOnly(row))
 for(const b of $('folios').children)b.setAttribute('aria-pressed',String(r?.id===b.dataset.id))
 if(!r){
   panel.append(el('h2','Sin documentos para este filtro'))
   return
 }
 const head=el('div','','flex')
 head.append(el('h2',r.id+' · '+r.store),el('span',bandNames[r.band],'tag'))
 const due=longDate(r.due)
 panel.append(head,el('p',`Vencimiento el ${due}. Corte del ${longDate(info[i].day)}.`.trim()),
  line('Emisión',money(r.cents),longDate(r.issued)))
 for(const e of r.items){
  const when=longDate(e.posted)+(e.recorded===e.posted?'':' · Captura del '+longDate(e.recorded))
  const debit=e.kind==='reverse'
  panel.append(line(`${e.id} · ${events[e.kind]}${debit?' de '+e.undo:''}`,(debit?'+':'−')+money(e.cents),when))
 }
 if(!r.items.length)panel.append(el('p','Sin aplicaciones registradas al corte.'))
 panel.append(line(r.excess?'A favor':'Saldo pendiente',money(r.excess||r.balance)))
 if(r.overdue>0)panel.append(el('p',r.days+(r.days===1?' día':' días')+' de atraso al corte.'))
 if(active==='F09')panel.append(el('p',i===0?'El pago de F09 se registró después de este cierre.':'El pago ya figura en este cierre. La fecha de captura lo dejó fuera de noviembre.'))
}
function folios(){
 const rows=info[i].rows.filter(openOnly)
 if(!rows.some(r=>r.id===active))active=rows[0]?.id
 const buttons=rows.map(r=>{
   const b=el('button')
   b.type='button'
   b.dataset.id=r.id
   b.append(el('b',r.id),el('span',money(r.excess||r.balance)),el('small',bandNames[r.band]))
   b.onclick=()=>{active=r.id;detail()}
   b.setAttribute('aria-controls','trace')
   return b
 })
 $('folios').replaceChildren(...buttons)
 text('visible',`${rows.length} de ${info[i].rows.length} folios visibles. El filtro solo afecta el detalle.`)
 detail()
}
function movement(){
 const last=Math.max(1,i)
 const before=info[last-1],after=info[last]
 text('fromDay',dayLabels[before.day])
 text('toDay',dayLabels[after.day])
 const rows=[['balance','Saldo pendiente'],['overdue','Vencido'],['current','En plazo']]
 $('changes').replaceChildren(...rows.map(([key,name])=>{
   const row=el('tr')
   const total=point=>key==='current'?point.bands.current:point.totals[key]
   const delta=total(after)-total(before)
   const difference=delta===0?'Sin cambio':(delta>0?'+':'−')+money(Math.abs(delta))
   const th=el('th',name)
   th.scope='row'
   const cells=[el('td',money(total(before))),el('td',money(total(after))),el('td',difference)]
   cells[0].dataset.date=dayLabels[before.day]
   cells[1].dataset.date=dayLabels[after.day]
   cells[2].dataset.date='Cambio'
   row.append(th,...cells)
   return row
 }))
}
function update(){
 movement()
 const {day,totals:t,bands,held}=info[i]
 for(const controls of ['cuts','ledgerCuts']){
  for(const [j,btn] of [...$(controls).children].entries())btn.setAttribute('aria-pressed',String(i===j))
 }
 text('asof',longDate(day)+' de 2026')
 text('total',money(t.balance))
 text('overdue',money(t.overdue))
 text('current',money(bands.current))
 const part=t.balance?t.overdue/t.balance:0
 const rate=percentage(part)
 $('debt').replaceChildren(document.createTextNode(rate.replace('%','')),el('span','%'))
 $('debtLine').replaceChildren(el('span',money(t.overdue)+' de '),el('span',money(t.balance)+' MXN'))
 paint(part)
 $('fraction').style.width=(100*part)+'%'
 text('ageCount',t.balance?percentage(part)+' vencido':'Sin saldo abierto')
 text('dueCount',`${t.past} de ${t.open} facturas abiertas tienen atraso.`)
 $('ages').replaceChildren(...Object.entries(bands).map(([k,n])=>{
   const wrap=el('div','','bar'),base=el('i'),fill=el('em')
   base.setAttribute('aria-hidden','true')
   fill.style.width=100*n/Math.max(1,...Object.values(bands))+'%'
   base.append(fill)
   wrap.append(el('span',bandNames[k]),base,el('b',money(n)))
   return wrap
 }))
 if(i){
   const prev=info[i-1]
   const compare=k=>{const d=t[k]-prev.totals[k]
    return d===0?'se mantiene':(d>0?'sube ':'baja ')+money(Math.abs(d))}
   text('change',`Frente al ${longDate(prev.day)}, el saldo pendiente ${compare('balance')} y el monto vencido ${compare('overdue')}.`)
 }else text('change',`Del 30 de noviembre al 7 de diciembre bajó el saldo, pero creció la parte vencida. Al primer corte quedaron ${money(t.held)} en pagos sin aplicar.`)
 const steps=[['Emitido',t.cents],['− Pagos netos',t.paid],['− Notas de crédito',t.credits],['+ Saldo a favor',t.excess],['= Pendiente',t.balance]]
 $('water').replaceChildren(...steps.map(([a,b])=>labeled(a,money(b))))
 text('pending',`Ver ${t.unapplied} pagos sin aplicar por ${money(t.held)}`)
 $('held').replaceChildren(...held.map(e=>el('p',`${e.id} · ${money(e.cents)} · ${longDate(e.posted)} · ${holdReasons[e.issue]}${e.invoice?' ('+e.invoice+')':''}`)),
  el('p',`${t.retries} repetición exacta omitida. ${t.posted} movimientos aplicados a ${t.documents} facturas.`))
 folios()
}

const opt=(sel,value,label)=>{const x=el('option',label);x.value=value;$(sel).append(x)}
const selected=()=>choices[$('question').selectedIndex]
function fact(day,key){
 if(!Object.hasOwn(labels,key))return null
 const s=info.find(x=>x.day===day)
 const group=key==='current'?'bands':'totals'
 const amount=s?.[group]?.[key]
 if(!Number.isSafeInteger(amount)||amount<0)return null
 return {label:labels[key],value:counts.has(key)?String(amount):money(amount),ref:day+' / '+group+'.'+key}
}
function lab(){
 const j=$('question').selectedIndex,x=selected(),f=fact(x.day,x.key)
 text('phrase',questions[j].question)
 text('batch',x.id+' / '+(j<40?'Primer lote':'Lote independiente'))
 text('savedTitle',f?f.label:'Elección guardada')
 text('savedAmount',f?f.value:'Sin cifra')
 text('meaning',f?'Corte del '+longDate(x.day)+' de 2026. Todas las sucursales.':''+explainAbstention(x.id))
 text('reference',f?f.ref:'Esta consulta requiere otra referencia.')
 $('source').hidden=!f
 $('proposedDay').value=''
 $('metric').value=''
 text('checkText','')
 text('other','')
}
function review(){
 const x=selected(),d=$('proposedDay').value,k=$('metric').value
 if(!d||!k){text('checkText','Completa las dos selecciones.');return}
 const skip=d==='none'&&k==='none'
 if(skip){text('checkText',checkAbstention(x,info,money));return}
 const f=fact(d,k)
 if(!f){text('checkText','Para abstenerte, marca «Sin selección» en los dos campos.');return}
 text('checkText',f.label+' · '+longDate(d)+' · '+f.value+'. '+(d===x.day&&k===x.key?'Coincide con la referencia esperada.':'El dato existe, pero la referencia difiere de la esperada. Revisa el periodo, la unidad y el alcance.'))
}
function example(){
 const x=selected()
 const wrongDay=info.find(c=>c.day!==x.day).day
 const alt=fact(wrongDay,x.key??'balance')
 text('other',`${alt.label} · ${longDate(wrongDay)} · ${alt.value}. El cálculo es correcto. ${x.day?'El corte no coincide con la pregunta.':'Esta pregunta no permite dar ese dato.'}`)
}
function swap(){
 const page=location.hash==='#laboratorio'?'laboratorio':location.hash==='#ejercicio'?'ejercicio':'saldos'
 $('balance').hidden=page!=='saldos'
 $('lab').hidden=page!=='laboratorio'
 $('lesson').hidden=page!=='ejercicio'
 document.querySelectorAll('nav a').forEach(a=>a.setAttribute('aria-current',a.hash==='#'+page?'page':'false'))
 if(page==='saldos')update()
 if(page==='laboratorio')lab()
 document.title='Cierre explicable · '+document.querySelector('main section:not([hidden]) h1').textContent
 if(focusStatement&&page==='saldos')openStatement()
 else window.scrollTo(0,0)
 focusStatement=false
}
async function start(){
 const [snap,a,b,c]=await Promise.all(['snapshots.json','tasks.json','choices.json','second.json'].map(json))
 info=snap
 questions=[...a.questions,...c.questions]
 choices=[...b,...c.choices]
 if(questions.length!==choices.length||questions.some((q,i)=>q.id!==choices[i].id))throw new Error('Reference mismatch')
 const initial=new URLSearchParams(location.search)
 i=Math.max(0,info.findIndex(s=>s.day===initial.get('day')))
 if(info[i].rows.some(r=>r.id===initial.get('folio')))active=initial.get('folio')
 for(const [j,d] of info.entries()){
  for(const controls of ['cuts','ledgerCuts']){
   const button=el('button',dayLabels[d.day])
   button.type='button'
   button.setAttribute('aria-label',longDate(d.day)+' de 2026')
   button.onclick=()=>{i=j;update()}
   $(controls).append(button)
  }
 }
 $('breakdown').onclick=openStatement
 $('filter').onchange=folios
 $('skip').onclick=()=>$('work').focus()
 $('question').onchange=lab
 for(const q of questions)opt('question',q.id,q.id+' · '+q.question.slice(0,54)+(q.question.length>54?'…':''))
 if(questions.some(q=>q.id===initial.get('q')))$('question').value=initial.get('q')
 for(const field of ['proposedDay','metric']){
  opt(field,'','Elegir')
  opt(field,'none','Sin selección')
  $(field).onchange=()=>text('checkText','')
 }
 for(const d of info)opt('proposedDay',d.day,dayLabels[d.day]+' 2026')
 for(const [key,name] of Object.entries(labels))opt('metric',key,name)
 for(const [btn,direction] of [['previous',-1],['next',1]]){
   $(btn).onclick=()=>{
    const x=$('question')
    x.selectedIndex=(x.selectedIndex+questions.length+direction)%questions.length
    lab()
   }
 }
 $('source').onclick=()=>{
  focusStatement=true
  i=Math.max(0,info.findIndex(s=>s.day===selected().day))
  $('filter').value='all'
 }
 $('check').onclick=review
 $('wrong').onclick=example
 $('load').hidden=true
 window.addEventListener('hashchange',swap)
 swap()
}
start().catch(()=>{
 $('load').hidden=false
 text('load','No se pudieron leer los cierres. Vuelve a cargar la página o consulta el archivo de saldos.')
})
