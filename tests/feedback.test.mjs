import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {checkAbstention,explainAbstention} from '../docs/feedback.mjs'

const load=name=>JSON.parse(readFileSync(new URL('../docs/'+name+'.json',import.meta.url),'utf8'))
const choices=[...load('choices'),...load('second').choices]
const cuts=load('snapshots')
const b03=choices.find(item=>item.id==='B03')
const fixed=n=>(n/100).toFixed(2)

test('each of the 22 saved abstentions has a teaching note separate from the answer',()=>{
  const skipped=choices.filter(c=>c.day===null&&c.key===null)
  assert.equal(skipped.length,22)
  const fallback=explainAbstention('Z99')
  for(const row of skipped){
    assert.deepEqual(Object.keys(row).sort(),['day','id','key'])
    assert.notEqual(explainAbstention(row.id),fallback)
    assert.match(checkAbstention(row,cuts,fixed),/^Coincide con la clave/)
  }
  assert.match(explainAbstention('Q20'),/fecha/)
  assert.match(explainAbstention('Q08'),/sucursal/)
  assert.match(explainAbstention('B08'),/Contar/)
  assert.match(explainAbstention('B19'),/dos indicadores/)
})

test('none of the 42 single-reference questions accepts a blank',()=>{
  const selected=choices.filter(row=>row.key!==null)
  assert.equal(selected.length,42)
  for(const row of selected)assert.match(checkAbstention(row,cuts,fixed),/^Revisa la pregunta/)
})

test('B03 keeps the saved response blank and demonstrates subtraction after review',()=>{
  const original=structuredClone(b03)
  const note=checkAbstention(b03,[...cuts].reverse(),fixed)
  assert.match(note,/Se conocen las dos fechas/)
  assert.match(note,/35865\.01 \(7 dic\) − 34365\.01 \(30 nov\) = 1500\.00/)
  assert.doesNotMatch(note,/precisar el alcance/)
  assert.deepEqual(b03,original)
  assert.equal(b03.day,null)
  assert.equal(b03.key,null)
})

test('the subtraction uses actual dated totals and needs exactly one valid value per cut',()=>{
  const other=structuredClone(cuts)
  other[1].totals.overdue=other[0].totals.overdue-1
  assert.match(checkAbstention(b03,other,fixed),/= -0\.01/)
  other[1].totals.overdue='10'
  for(const invalid of [other,cuts.slice(1),[...cuts,cuts[0]]]){
    assert.doesNotMatch(checkAbstention(b03,invalid,fixed),/Cálculo aparte/)
  }
  const one=choices.find(row=>row.id==='Q20')
  assert.doesNotMatch(checkAbstention(one,cuts,fixed),/Cálculo aparte/)
})
