// Teaching notes written after scoring. The saved choices contain only id, day and key.
const notes=Object.freeze({
  Q04:'Para contar las facturas liquidadas sin saldo a favor hay que filtrar los folios del corte.',
  Q08:'La pregunta pide una sucursal. El indicador disponible reúne las tres.',
  Q14:'La antigüedad media requiere calcular un promedio a partir de las facturas.',
  Q18:'El ejercicio no registra el impuesto por factura.',
  Q19:'Falta el corte del 14 de diciembre. No se sustituye por el del día 15.',
  Q20:'Hace falta saber a qué fecha se refieren los pagos.',
  Q27:'Identificar la sucursal con más saldo vencido exige agrupar por sucursal y comparar.',
  Q28:'El cobro de una semana requiere acotar los movimientos. Los indicadores son acumulados.',
  Q31:'La mejora solicitada carece de respaldo en los cortes disponibles.',
  Q33:'Para localizar los saldos que vencen al día siguiente hay que filtrar las fechas de cada factura.',
  Q35:'Aplicar un porcentaje de provisión exige otro cálculo y definir su base.',
  Q36:'Se piden dos indicadores, saldo pendiente y pagos aplicados. Revísalos por separado.',
  Q37:'Hay dos cortes de diciembre. Hace falta precisar si se refiere al día 7 o al 15.',
  B03:'Se conocen las dos fechas. El cambio del vencido requiere restar dos cortes y el selector solo devuelve una cifra de un corte.',
  B05:'Se solicita únicamente la zona norte. El indicador reúne todas las sucursales.',
  B08:'El indicador de notas de crédito es un importe. Contar cuántas notas hubo exige otra consulta.',
  B11:'Para interpretar «ayer» hace falta la fecha del mensaje original.',
  B14:'El 8 de diciembre no es un corte disponible. No se puede inventar el importe.',
  B16:'Para comparar el vencido con la mitad del saldo abierto se necesitan ambos importes y otro cálculo.',
  B19:'El número de pagos sin aplicar y su importe son dos indicadores. Hay que consultarlos por separado.',
  B20:'Los pagos se presentan netos de reversiones. El importe bruto exige volver a los movimientos.',
  B22:'El detalle no identifica personas. Tampoco hay un indicador que elija la factura de mayor atraso.'
})

export function explainAbstention(id){
  return Object.hasOwn(notes,id)?notes[id]:
    'Revisa si falta una fecha, se pide un alcance distinto o hace falta otro cálculo.'
}

export function checkAbstention(choice,cuts,money){
  if(choice.day!==null||choice.key!==null)
    return 'Revisa la pregunta. En este ejercicio hay un indicador y un corte disponibles.'
  const explanation='Coincide con la clave. '+explainAbstention(choice.id)
  if(choice.id!=='B03')return explanation

  // Separate arithmetic demonstration. The operation is outside the one-reference exercise.
  const values=['2026-11-30','2026-12-07'].map(day=>{
    const records=cuts.filter(c=>c.day===day)
    return records.length===1?records[0].totals?.overdue:null
  })
  if(!values.every(n=>Number.isSafeInteger(n)&&n>=0))return explanation
  const [nov,dec]=values
  return explanation+' Cálculo aparte del taller. '+money(dec)+' (7 dic) − '+money(nov)+' (30 nov) = '+money(dec-nov)+'.'
}
