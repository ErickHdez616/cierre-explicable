# Taller de corte y saldo

**Duración** de 20 minutos con un grupo que conoce porcentajes básicos. Para personas sin experiencia en tableros, dedicar una segunda sesión al modelo de datos. El material es sintético. No requiere subir registros a ningún servicio.

## 0–4 min. Pregunta inicial

Una factura vence el 30 de noviembre y sigue abierta esa noche. ¿La clasificarías como vencida al cierre? Pide que el grupo anote una respuesta antes de ver el tablero.

En [la vista de detalle](https://erickhdez616.github.io/cierre-explicable/?folio=F11), F11 tiene un importe de $14,800 y un pago por $3,300. Quedan $11,500 dentro de plazo. Vencida significa que terminó el día de vencimiento y aún queda un saldo positivo.

## 4–11 min. Fórmulas y datos vacíos

1. Abre [la hoja de práctica](docs/practica.xlsx). Es un ejercicio fijo de 15 facturas con montos en pesos. Las celdas de color ámbar permiten ensayar correcciones sin cambiar los datos del tablero.
2. Predice el cambio si pasan 24 horas sin movimientos. En E5 escribe el 1 de diciembre de 2026 como fecha. El saldo abierto sigue en $62,490.01. El vencido sube en $11,500 a $45,865.01. F12 vence ese día y sigue en plazo.
3. Vuelve al 30 de noviembre. En E19 simula que ya se hubiera conocido el pago de F09 por $4,600. El vencido queda en $29,765.01. Retira la simulación escribiendo el valor numérico 0.
4. Borra F11, la celda de notas de crédito de la primera factura. Comprueba la alerta de dato faltante. Restituye el valor de $1,000. La diferencia de C29 debe regresar a 0.00. Esta igualdad solo detecta una falta de conciliación aritmética, no garantiza que el importe de origen sea correcto.

La columna G controla folio, fechas e importes. H separa el neto y las columnas I y J muestran por separado los dos sentidos del saldo. K solo toma el pendiente de J si se venció el plazo. K6 cuenta filas con incidencias. Las fechas de emisión y los movimientos posteriores no se actualizan al cambiar E5. Para ver otro cierre completo, utiliza la aplicación.

## 11–17 min. Una cifra por corte en el tablero

Importa [los saldos](docs/snapshots.csv) en una tabla `Saldos`, con fechas `cutoff`, `issued` y `due`, claves de texto `id`, `store` y `band` e importes en centavos enteros. `days` son días desde el vencimiento, con signo. Los 50 renglones corresponden a 15, 17 y 18 documentos. La pareja `cutoff` y `id` debe ser única.

Crea una tabla `Cortes` con los valores distintos de `cutoff`. Relaciona `Cortes[cutoff]` en el lado uno con `Saldos[cutoff]` en el lado muchos. Usa filtro unidireccional hacia los hechos. En el selector y en los ejes de fecha utiliza la tabla de cortes. Evita agregar automáticamente la columna de saldo entre fechas.

Medidas para practicar en un motor DAX. Crear una por vez y adaptar los separadores a la configuración local.

```dax
Abierto MXN =
IF (
    HASONEVALUE ( Cortes[cutoff] ),
    DIVIDE ( SUM ( Saldos[balance] ), 100 )
)
```

```dax
Vencido MXN =
IF (
    HASONEVALUE ( Cortes[cutoff] ),
    DIVIDE ( SUM ( Saldos[overdue] ), 100 )
)
```

```dax
Porcentaje vencido =
DIVIDE ( [Vencido MXN], [Abierto MXN] )
```

Formatea las dos primeras como MXN y la tercera como porcentaje. Coloca `store` en las filas y `Cortes[cutoff]` en las columnas de una matriz. Con una fecha visible, las tarjetas muestran su saldo. Si el contexto incluye varios cortes, las medidas dejan esa celda vacía. La proporción total usa totales de pesos.

Verifiqué los importes de referencia del CSV con SQL, Python y la primera fecha en la hoja de cálculo. Las medidas DAX son material de clase pendiente de ejecutar en un modelo de escritorio. El conjunto de ejemplo no incluye un archivo nativo de tablero.

## 17–20 min. Comprobación sin ayuda

- Explica la diferencia entre montos pendientes y montos vencidos. Para el 7 de diciembre se esperan $51,305.48 y $35,865.01 respectivamente.
- Localiza F09 y describe por qué un pago del 29 de noviembre no figuraba en el primer corte. La captura fue el 3 de diciembre.
- Escoge la pregunta B03 del [ejercicio de interpretación](https://erickhdez616.github.io/cierre-explicable/?q=B03#laboratorio). Están claras las fechas y el indicador. El selector solo admite una cifra de un corte. Elige **Sin selección** en los dos campos y pulsa **Comprobar**. El ejercicio aparte resta $34,365.01 del 30 de noviembre a $35,865.01 del 7 de diciembre. El vencido subió $1,500. La respuesta guardada conserva ambos campos vacíos.
- Contrasta B03 con Q20. En Q20 sí hace falta preguntar por la fecha. En B03 corresponde calcular la diferencia sin pedir que repitan la solicitud.
