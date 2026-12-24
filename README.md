# Cierre explicable

[Explorar tres cierres](https://erickhdez616.github.io/cierre-explicable/) · [Prueba de IA](https://erickhdez616.github.io/cierre-explicable/#laboratorio) · [Clase de 20 minutos](TALLER.md) · [English summary](#english-summary)

El saldo por cobrar **bajó $11,184.53**, mientras que el monto vencido **subió $1,500**. ¿Cómo explicarlo en una junta sin perder de vista los pagos que llegaron tarde?

Construí una conciliación con Python, SQL y una vista web que permite rastrear la fecha de cada aplicación. Separé la parte en la que un modelo interpreta una pregunta de la que calcula el importe. El caso de un distribuidor con tres sucursales es ficticio. Usé IA en el desarrollo del código y en los ensayos de interpretación.

![Cierre de noviembre con desglose por antigüedad de las cuentas por cobrar](preview.jpg)

## Qué probar

- Cambia del 30 de noviembre al 7 de diciembre. La factura F11 pasa a vencida. F09 queda cubierta por un pago del 29 de noviembre, capturado el 3 de diciembre. El corte anterior conserva lo que se conocía ese día.
- Despliega los dos pagos sin aplicar. Un registro carece de referencia y el otro apunta a una factura ausente. No se descuentan del saldo de ningún cliente. Los $350 a favor también se presentan por separado.
- En la [pregunta Q01](https://erickhdez616.github.io/cierre-explicable/?q=Q01#laboratorio) pulsa **Probar otra referencia**. El tablero recupera un importe exacto del día equivocado. La fecha también forma parte de la respuesta.
- En **B03** la pregunta pide la diferencia entre dos cierres. Elige **Sin selección** en fecha e indicador y pulsa **Comprobar**. El taller muestra la resta por separado. En **Q20** falta una fecha. Las dos preguntas quedan sin cifra por motivos distintos.

|Corte de 2026|Facturas|Abierto MXN|Vencido MXN|Abiertas con atraso|
|---|---:|---:|---:|---:|
|30 nov|15|62,490.01|34,365.01|7 de 12|
|7 dic|17|51,305.48|35,865.01|8 de 12|
|15 dic|18|44,365.01|30,365.01|7 de 10|

Del 30 de noviembre al 7 de diciembre entran en atraso F11, F12 y F13 por $11,500, $1,200 y $2,900. Suman $15,600. Los saldos vencidos de F01, F05 y F09 bajan $2,000, $7,500 y $4,600. Suman $14,100. La diferencia explica el aumento de $1,500. La comparación mide composición del saldo, no recuperación atribuible al sistema.

## Cómo funciona

1. [example.json](example.json) contiene facturas y eventos en centavos enteros. Se admite una moneda, una factura por aplicación y reversión total de un pago. Se supone captura de la factura en su emisión. Los importes son de práctica.
2. [close.py](close.py) comprueba tipos, fechas, campos y referencias. Corta por fecha de captura además de fecha de operación, cuenta una sola vez cada movimiento repetido de forma idéntica y rechaza identificadores de movimiento incompatibles. Una factura repetida se rechaza incluso si es idéntica. Un anticipo queda pendiente. Una nota sin factura o una reversión inválida detiene el proceso.
3. [age.sql](age.sql) agrega aplicaciones antes de unirlas a las facturas. Separa los saldos a favor y calcula el atraso desde el vencimiento. El día de vencimiento sigue en plazo. Pagar o anular un pago no vuelve a sumar la factura.
4. [docs/snapshots.json](docs/snapshots.json) contiene el desglose y los tres cortes. [docs/snapshots.csv](docs/snapshots.csv) tiene 50 filas, una por cada combinación de fecha y factura, sin pagos sin aplicar. Usa una fecha por contexto para evitar sumar varias veces el mismo saldo.
5. [TALLER.md](TALLER.md) incluye un ejercicio de hoja de cálculo con fórmulas y otro para crear medidas. La hoja fija de noviembre se recalculó en su motor de escritorio. Cambiar la fecha simula el paso del tiempo con los saldos del cierre congelados.

## Ensayo de interpretación bilingüe

Di al modelo [un diccionario de 12 campos y 40 preguntas](docs/tasks.json) sin importes ni clave. Conservé [su primera selección](docs/choices.json). Un agente diferente preparó otras 24 preguntas con su clave, sin leer las primeras. El mismo agente que contestó el primer lote respondió el segundo sin ver las soluciones. Las referencias esperadas están en [el primer conjunto](tests/expected.json) y [el segundo](tests/second-key.json). La segunda tanda y su respuesta se guardaron en [second.json](docs/second.json).

|Método y lote|Selección exacta|Abstención correcta|Dato equivocado|Respondió sin sustento|Omitió un dato|
|---|---:|---:|---:|---:|---:|
|Palabras clave, 40|8|10|11|3|8|
|IA, 40|27|13|0|0|0|
|Palabras clave, 24|0|6|9|3|6|
|IA, 24|15|9|0|0|0|

**Un número verdadero puede contestar otra pregunta.** En B03 la búsqueda literal reconoce el 30 de noviembre y devuelve $34,365.01. Para responder cuánto cambió el vencido también se necesita el 7 de diciembre. La selección guardada dejó ambos campos vacíos. Añadí [notas de revisión](docs/feedback.mjs) a las 22 abstenciones después de evaluar los dos lotes. En B03 la resta se calcula con los dos saldos del tablero al comprobar la respuesta y se presenta como ejercicio aparte.

La referencia literal es sencilla y tiene poca cobertura de fechas relativas. La prueba de IA es pequeña, sintética y preparada con agentes de una misma familia. Las preguntas no proceden de usuarios reales. La interfaz reproduce respuestas guardadas. No se envían consultas a un servicio externo.

En [router.py](router.py) solo se aceptan ID de pregunta, fecha y campo. El importe se lee siempre del corte. En pruebas, 384 alteraciones inválidas fueron rechazadas. También probé 1,470 combinaciones alternativas de fecha y campo que **pasaron** la validación de formato a pesar de diferir de la referencia esperada. Por eso muestro al revisor fecha, unidad y origen antes de usar una cifra. No hay envío automático de informes.

## Reproducción local

Para calcular y comprobar los cortes se requiere Python 3.11 o posterior con SQLite 3.37 o posterior. Basta con la biblioteca estándar. Ejecuta los comandos desde la raíz del proyecto. El primero usa el archivo sintético incluido e imprime el corte del 7 de diciembre sin modificar los datos.

```sh
python close.py --file example.json --as-of 2026-12-07
python -m unittest discover -s tests
python compare.py
python router.py
```

El comando `python close.py --as-of 2026-12-07` produce el mismo resultado. Para probar otro lote ficticio con el mismo esquema, cambia `example.json` por la ruta de su archivo. `python close.py --demo` es opcional y vuelve a escribir `docs/snapshots.json` y `docs/snapshots.csv` a partir de los datos incluidos. La hoja de práctica sigue siendo un ejercicio fijo.

Para comprobar solo las notas del taller, puedes usar Node.js 22.14.0 sin instalar paquetes.

```sh
node --test tests/feedback.test.mjs
```

La vista incluye los cortes ya calculados. Para abrirla, deja el siguiente proceso activo durante la consulta.

```sh
python -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Abre [la vista local](http://127.0.0.1:8080/) y detén el servidor al terminar con Ctrl+C. Mantén el ejemplo original y la carpeta pública fuera de cualquier proceso con datos reales.

A las 40 pruebas originales añadí cuatro de Python para el archivo de ejemplo, el desglose por factura, las 50 filas del CSV y la diferencia entre dos cortes. Otras cuatro pruebas de JavaScript verifican las notas de revisión y la resta del taller. En total son 48 pruebas. Una segunda comprobación recorre 191 días con aritmética decimal y contrasta 7,510 campos de 1,502 pares factura-fecha. Son pruebas de consistencia del ejemplo. Faltan reglas de moneda, conciliaciones manuales, trazabilidad de permisos y revisión profesional para un cierre real. No se generan comprobantes fiscales ni se determina la cobrabilidad de una cuenta.

## English summary

I built a reproducible accounts receivable aging report for a fictional distributor. The first two weekly snapshots show how open balances can decline while overdue balances increase. The project includes a SQL calculation with an independent decimal check, a spreadsheet workshop and a bilingual question-routing exercise with stored model responses. The model selects one metric and one date or leaves both blank. A separate teaching note explains when a question needs two snapshots. A reviewer can inspect every posted amount, including late entries and reversals.
