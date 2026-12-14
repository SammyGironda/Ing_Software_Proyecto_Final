# Pruebas de caja negra

Las pruebas de caja negra se diseñan **sin mirar el código**, solo a partir de los criterios de
aceptación de las secciones 3 (RF) y 4 (RNF) de `docs/requerimientos.md`. Están implementadas en
`tests/test_caja_negra.py`, una función por fila, con el ID en el nombre
(por ejemplo `test_CN21_RF2_2_presente_a_las_0811_es_tardanza`).

Son **89 casos (CN01–CN89)**. Los que verifican lo que **ve el usuario** se ejecutan sobre la pantalla
real (`app.py`) con `streamlit.testing.v1.AppTest`, sin navegador, y están en `tests/test_interfaz.py`:
CN51–CN56, CN62, CN63, CN65, CN77, CN78, CN86, CN87 y CN89. Los demás están en `tests/test_caja_negra.py`. CN53–CN56 son
las de RF2.6 y usan además un reloj simulado, así que no dependen de la hora a la que se corran las
pruebas. CN66–CN79 son las de RF2.7 (justificar una falta): no necesitan reloj simulado porque la fecha
de hoy entra al servicio como parámetro. CN80–CN89 son las de RF4.6 (la lista de clases pasadas, el
porcentaje calculado sobre ellas y la reparación de una base anterior a RF4.6).

## Técnicas

- **Partición de equivalencia (PE).** Los valores de entrada se dividen en clases que el sistema
  debería tratar igual: válidos e inválidos. Se prueba un representante de cada clase.
- **Valor límite (VL).** Los errores suelen aparecer en los bordes de una clase. Se prueban el
  límite y el valor de al lado: por ejemplo, 08:10 (último Presente) y 08:11 (primera Tardanza).

## Clases de equivalencia y límites

| Variable | Clases válidas | Clases inválidas | Límites probados |
| --- | --- | --- | --- |
| Código | Solo dígitos, de 6 a 10 | Menos de 6, más de 10, con letras, vacío | 5, 6, 10 y 11 dígitos |
| Nombres y apellidos | Letras (con tildes y ñ) y espacios, de 2 a 50 | Menos de 2, más de 50, con dígitos, vacío | 1, 2, 50 y 51 caracteres |
| Día del registro | Lunes, miércoles | Cualquier otro día | Martes (sin clase) |
| Hora del registro | 08:00 a 10:00 | Antes de 08:00, después de 10:00 | 07:59, 08:00, 10:00, 10:01 |
| Hora de un PRESENTE | Hasta 08:10 → Presente | Desde 08:11 → Tardanza | 08:10, 08:11 |
| Rango de fechas | Sin rango, desde ≤ hasta | desde > hasta | desde = hasta |
| Porcentaje | ≥ 70 % → Regular | < 70 % → No alcanza | 70,00 % y 69,99 % |
| Ausencias | ≤ 3 | > 3 → No alcanza | 3 y 4 faltas |
| Clases pasadas del período (RF4.1, RF4.2) | Una o más: el porcentaje se calcula sobre ellas | Ninguna → 0 %, "Sin registros" | 0 clases (CN39 y el rango sin clases de CN82) |
| Registro del estudiante en una clase (RF4.1) | Presente, Tardanza, Justificado o Ausente | Sin registro → cuenta como ausencia | — |
| Registro que anota una clase (RF4.6) | Asistencia aceptada (dentro del horario de clase) | Rechazada (duplicada, fuera de horario, estudiante inexistente) o una justificación: no anota | Mismo día con 3 estudiantes (una sola clase) |
| Fecha y hora del registro (RF2.6) | Hoy, o una fecha y hora ya pasadas | Fecha futura; hora futura del día de hoy | Hoy 08:00 (pasada) y hoy 09:00 (futura) siendo las 08:05 |
| Fecha a justificar (RF2.7) | Un día de clase de hoy o anterior | Fecha futura; día que no fue de clase | Hoy y mañana; martes (sin clase) |
| Registro a justificar (RF2.7) | Ausente, o ningún registro ese día | Presente, Tardanza o ya Justificado | — |
| Motivo (RF2.7) | De 3 a 200 caracteres | Vacío, solo espacios, menos de 3, más de 200 | 2, 3, 200 y 201 caracteres |

## Casos de prueba

Datos comunes: lunes 14/12/2026 y miércoles 16/12/2026 son días de clase; el martes 15/12/2026 no lo es.
El estudiante de prueba es "1234567" (Ana María Quispe Mamani). Hora por defecto del registro: 08:05.
P = Presente, T = Tardanza, J = Justificado, A = Ausente.
En CN36, CN37 y CN39–CN45, que prueban la fórmula y sus límites directamente sobre la calculadora, hay
una clase pasada por registro, así que ninguna clase queda sin registro. Las clases sin registro se
prueban en CN81 y CN82.

| ID | Requerimiento | Técnica | Entrada | Resultado esperado |
| --- | --- | --- | --- | --- |
| CN01 | RF1.1 | PE | Código "1234567", nombres "Ana María", apellidos "Quispe Mamani" | El estudiante se guarda y aparece en la lista |
| CN02 | RF1.2 | VL | Código "12345" (5 dígitos) | `DatosInvalidos` con un mensaje que empieza por "Código"; no se guarda nada |
| CN03 | RF1.2 | VL | Código "123456" (6 dígitos) | Se acepta |
| CN04 | RF1.2 | VL | Código "1234567890" (10 dígitos) | Se acepta |
| CN05 | RF1.2 | VL | Código "12345678901" (11 dígitos) | `DatosInvalidos` "Código…"; no se guarda nada |
| CN06 | RF1.2 | PE | Código "12A456" (con una letra) | `DatosInvalidos` "Código…"; no se guarda nada |
| CN07 | RF1.2 | PE | Código vacío | `DatosInvalidos` "Código: es obligatorio" |
| CN08 | RF1.2 | VL | Nombres "A" (1 carácter) | `DatosInvalidos` "Nombres…"; no se guarda nada |
| CN09 | RF1.2 | VL | Nombres "Al" (2 caracteres) | Se acepta |
| CN10 | RF1.2 | VL | Nombres de 50 caracteres | Se acepta |
| CN11 | RF1.2 | VL | Nombres de 51 caracteres | `DatosInvalidos` "Nombres…"; no se guarda nada |
| CN12 | RF1.2 | PE | Nombres "Ana3" (con un dígito) | `DatosInvalidos` "Nombres…"; no se guarda nada |
| CN13 | RF1.2 | PE | Nombres "José Ñuñez", apellidos "Peñaranda Ávila" | Se acepta con tildes y ñ |
| CN14 | RF1.2 | PE | Apellidos vacíos | `DatosInvalidos` "Apellidos…"; no se guarda nada |
| CN15 | RF1.3, RNF1.1 | PE | Registrar dos veces el código "1234567" | `EstudianteDuplicado` "El código ya está registrado"; queda solo el primero |
| CN16 | RF1.4 | PE | Registrar Zárate, Álvarez y Mendoza, en ese orden | Lista: Álvarez, Mendoza, Zárate |
| CN17 | RF2.1 | PE | Lunes 08:05, PRESENTE | Se guarda con código, fecha, hora 08:05 y estado PRESENTE |
| CN18 | RF2.1 | PE | Lunes 08:30, AUSENTE | Se guarda como AUSENTE (la tardanza solo aplica a PRESENTE) |
| CN19 | RF2.1 | PE | Lunes 09:00, JUSTIFICADO | Se guarda como JUSTIFICADO |
| CN20 | RF2.2 | VL | Lunes 08:10, PRESENTE | Se guarda como PRESENTE |
| CN21 | RF2.2 | VL | Lunes 08:11, PRESENTE | Se guarda como TARDANZA |
| CN22 | RF2.3, RNF1.2 | PE | Segundo registro del mismo estudiante el mismo lunes | `AsistenciaDuplicada`; queda solo el primer registro |
| CN23 | RF2.3 | PE | El mismo estudiante el lunes y el miércoles | Se aceptan los dos |
| CN24 | RF2.4, RNF1.3 | PE | Código "9999999" (no registrado) | `EstudianteNoEncontrado`; no se guarda nada |
| CN25 | RF2.5, RNF1.6 | VL | Lunes 07:59 | `FueraDeHorario`; no se guarda nada |
| CN26 | RF2.5, RNF1.6 | VL | Lunes 08:00 | Se acepta (PRESENTE) |
| CN27 | RF2.2, RF2.5, RNF1.6 | VL | Lunes 10:00, PRESENTE | Se acepta, como TARDANZA |
| CN28 | RF2.5, RNF1.6 | VL | Lunes 10:01 | `FueraDeHorario`; no se guarda nada |
| CN29 | RF2.5, RNF1.6 | PE | Martes 09:00 (día sin clase) | `FueraDeHorario`; no se guarda nada |
| CN30 | RF2.5 | PE | Miércoles 09:00 | Se acepta (segundo día de clase) |
| CN31 | RF3.1 | PE | Lunes 08:05 P y miércoles 08:30 P | Historial: miércoles (08:30, TARDANZA) y después lunes (08:05, PRESENTE) |
| CN32 | RF3.2 | PE | Registros el 7, 9, 14 y 16/12; rango del 9 al 14 | Solo el 14 y el 9 (extremos incluidos) |
| CN33 | RF3.2 | VL | Mismos registros; rango del 14 al 14 | Solo el 14 |
| CN34 | RF3.2 | PE | Rango del 16 al 14 (invertido) | `RangoFechasInvalido` |
| CN35 | RF3.3 | PE | Estudiante sin registros; rango del 21 al 31/12 sin registros | Lista vacía, sin error (*) |
| CN36 | RF4.1 | PE | 2 P + 1 T + 1 J (4 clases) | (2 + 1 + 0,5) ÷ 4 = 87,5 % |
| CN37 | RF4.1 | PE | 2 P + 1 A | 66,67 % (66,666… redondeado a 2 decimales) |
| CN38 | RF4.1 | PE | P el 7, A el 9, P el 14, T el 16/12 (registrados en clase); porcentaje con rango del 14 al 16 | Sin rango: 4 clases, 62,5 %. Con rango: 2 clases, 75 %, Regular |
| CN39 | RF4.2 | PE | Ninguna clase en el período (0 clases, ningún registro) | 0 %, "Sin registros", motivo "No hubo clases en el período", total 0, sin error |
| CN40 | RF4.3 | VL | 6 P + 2 T + 2 A | 70,00 %, Regular, "Cumple la asistencia mínima" |
| CN41 | RF4.3 | VL | 1999 P + 3001 T (5000 registros) | 69,99 %, No alcanza el mínimo, "Porcentaje bajo el mínimo" |
| CN42 | RF4.4 | PE | 3 P + 2 T + 1 J + 4 A (10 clases) | Desglose: 3 presentes, 2 tardanzas, 1 justificado, 4 ausencias, 10 clases pasadas, 0 sin registro |
| CN43 | RF4.5 | VL | 9 P + 3 A (3 faltas) | 75 %, Regular |
| CN44 | RF4.5 | VL | 12 P + 4 A (4 faltas y más de 70 %) | 75 %, No alcanza el mínimo, "Supera el máximo de faltas" |
| CN45 | RF4.5 | PE | 2 P + 4 T + 4 J | 0 ausencias, 80 %, Regular (tardanzas y justificadas no son falta) |
| CN46 | RNF1.4 | PE | Registrar asistencia con los estados "PRESENTE" (texto), "TARDE", `None` y `1` | `DatosInvalidos` en los cuatro casos, con los estados válidos en el mensaje; no se guarda nada (**) |
| CN47 | RNF1.5 | PE | Un registro hecho; luego un duplicado, uno en martes y un estudiante con código "12" | Los tres se rechazan; el historial y la lista de estudiantes quedan iguales |
| CN48 | RNF2.1 | PE | Domingo 20/12 a las 23:00 | Registrar un estudiante, consultar el historial y calcular el porcentaje funcionan; solo registrar asistencia da `FueraDeHorario` |
| CN49 | RNF2.2 | PE | Red bloqueada: cualquier conexión de red falla | Se crea la base, se registran estudiante y asistencia, y se calcula el porcentaje |
| CN50 | RNF2.3 | PE | Ruta `data/asistencia.db` que no existe (carpeta temporal) | Se crean la carpeta, el archivo y las tablas, y se puede registrar un estudiante |
| CN51 | RF3.3 | PE | Interfaz, pestaña Historial: estudiante "1234567" sin registros | Se muestra el aviso "Sin registros en el período" |
| CN52 | RF1.2 | VL | Interfaz, pestaña Estudiantes: código "12345" (5 dígitos), nombres y apellidos válidos | Se muestra un error que empieza por "Código", ninguna confirmación, y no se guarda nada |
| CN53 | RF2.6, RF2.2 | PE | Interfaz: la pestaña se abre a las 08:05 y se pulsa Registrar 25 minutos después, sin tocar nada | Se guarda la hora del momento de pulsar (08:30) y el estado final es TARDANZA, no Presente 08:05 |
| CN54 | RF2.6 | VL | Interfaz, modo corrección encendido: fecha del lunes siguiente (futura), hora válida | Error "La fecha no puede ser futura…"; no se guarda nada |
| CN55 | RF2.6 | VL | Interfaz, modo corrección: hoy a las 09:00 cuando son las 08:05 | Error "La hora no puede ser futura…"; no se guarda nada |
| CN56 | RF2.6 | PE | Interfaz, modo corrección: hoy a las 08:00, hora ya pasada (son las 08:05) | Se guarda con fecha de hoy, hora 08:00 y estado PRESENTE |
| CN57 | RNF1.1 | PE | Dos instancias a la vez: la verificación previa no encuentra el código y la base sí lo tiene | `EstudianteDuplicado` con su mensaje en español, no `sqlite3.IntegrityError` |
| CN58 | RNF1.2 | PE | Lo mismo con UNIQUE (estudiante, fecha): ya hay registro de ese lunes | `AsistenciaDuplicada`; sigue habiendo un solo registro |
| CN59 | RNF1.3 | PE | El estudiante se borra entre la consulta y el guardado (clave foránea) | `EstudianteNoEncontrado`, no `sqlite3.IntegrityError` |
| CN60 | RNF1.1, RF1.2 | PE, VL | SQL directo, saltándose los servicios: código `NULL`, vacío, "abc" y "12345" | La base rechaza los cuatro (`IntegrityError`) y la tabla queda vacía |
| CN61 | RNF1.4 | PE, VL | SQL directo: fecha "hoy", "14/12/2026" y "2026-02-31"; hora "25:99" y "08:00" (sin segundos) | El CHECK de formato ISO rechaza los cinco y la tabla queda vacía |
| CN62 | RF3.1, RNF1.4 | PE | Interfaz: una fila guardada con la fecha dañada y se abre la pestaña Historial | Error en español en pantalla ("registro dañado"), sin traceback |
| CN63 | RF4.4, RF4.5 | PE | Interfaz, pestaña Historial: 10 Presentes y 4 Ausencias registrados en clase, botón Calcular porcentaje | En pantalla: 71,43 %, el desglose por estado, 14 clases pasadas y el motivo "Supera el máximo de faltas" |
| CN64 | RF1.1, RF1.2 | PE | Código "  1234567  ", nombres "  José   María ", apellidos "De    la   Cruz" | Se guardan normalizados: "1234567", "José María", "De la Cruz" |
| CN65 | RF1.1 | PE | Interfaz: un registro correcto y se miran los campos del formulario | Los tres campos quedan vacíos, listos para el siguiente estudiante |
| CN66 | RF2.7 | PE | Ausente del lunes 07/12; se justifica con "Certificado médico" (hoy: lunes 14/12) | Pasa a Justificado, guarda el motivo y conserva su hora de llegada |
| CN67 | RF2.7 | PE | Sin ningún registro el lunes 07/12; se justifica | Se crea un registro Justificado con hora 08:00 (inicio de clase) y su motivo |
| CN68 | RF2.7 | VL | Fecha = hoy (lunes 14/12, día de clase) | Se acepta: el permiso puede llegar el mismo día |
| CN69 | RF2.7 | VL | Fecha = mañana (martes 15/12), hoy es lunes 14/12 | `FechaNoJustificable` "No se puede justificar una fecha futura"; no se guarda nada |
| CN70 | RF2.7, RF2.5, RNF1.6 | PE | Martes 15/12 ya pasado (día sin clase), hoy es miércoles 16/12 | `FechaNoJustificable` "Esa fecha no fue día de clase"; no se guarda nada |
| CN71 | RF2.7 | PE | Registro Presente (08:05), Tardanza (08:30) y ya Justificado | `FaltaNoJustificable` en los tres casos, con el estado en el mensaje; el motivo sigue vacío |
| CN72 | RF2.7 | PE | Código "9999999" (no registrado) | `EstudianteNoEncontrado`; no se guarda nada |
| CN73 | RF2.7 | PE | Motivo "" y motivo "   " (solo espacios) | `DatosInvalidos` "Motivo: es obligatorio"; no se guarda nada |
| CN74 | RF2.7 | VL | Motivo de 2, 3, 200 y 201 caracteres | 3 y 200 se aceptan; 2 y 201 dan `DatosInvalidos` "entre 3 y 200 caracteres" |
| CN75 | RF2.7, RNF2.1 | PE | Domingo 20/12 a las 23:00: registrar asistencia y justificar el lunes 14/12 | Registrar asistencia da `FueraDeHorario`, pero la justificación se guarda igual |
| CN76 | RF2.7, RF4.1, RF4.3, RF4.5 | PE | Punta a punta: 12 Presentes y 4 Ausencias registrados en clase (16 clases); se justifica una ausencia | Antes: 75 %, 4 ausencias, No alcanza el mínimo ("Supera el máximo de faltas"). Después: 81,25 %, 3 ausencias, 1 justificado, **Regular** |
| CN77 | RF2.7, RF3.1 | PE | Interfaz, pestaña Justificar: ausencia del lunes 07/12 y motivo "Certificado médico" | Confirmación en pantalla, el registro queda Justificado y el motivo aparece en la columna Motivo del historial |
| CN78 | RF2.7 | PE | Interfaz, pestaña Justificar: martes 08/12 (día sin clase) | Error en español "no fue día de clase", ninguna confirmación y no se guarda nada |
| CN79 | RF2.7, RF3.1 | PE | Motivo `'; DROP TABLE asistencias;--` | Se guarda como texto literal (consulta parametrizada), la tabla `asistencias` sigue intacta y el historial devuelve el motivo igual |
| CN80 | RF4.6 | PE, VL | Tres estudiantes registrados el lunes 14/12 y uno (Ausente) el miércoles 16/12 | Lista de clases: 14/12 y 16/12, una sola vez cada fecha, de la más antigua a la más reciente |
| CN81 | RF4.1, RF4.4 | PE | Ana registrada el 7, 9, 14 y 16/12; Luis solo el 7 y el 14 (P) | Luis: 4 clases pasadas, 2 presentes, 2 ausencias (las 2 sin registro), 50 %, "Porcentaje bajo el mínimo". Ana: 100 %, ninguna sin registro |
| CN82 | RF4.2, RF4.5 | PE | Luis sin ningún registro; hubo 4 clases (las de Ana). Después, rango del 01 al 06/12 | 0 %, 4 ausencias sin registro, No alcanza el mínimo, "Supera el máximo de faltas" (no "Sin registros"). En el rango sin clases: "Sin registros", "No hubo clases en el período" |
| CN83 | RF4.6, RF2.7 | PE | Se justifica el lunes 07/12 sin que nadie haya registrado asistencia ese día; después se registra a Luis ese lunes | Antes: la lista de clases está vacía y el porcentaje da "Sin registros" (el Justificado está en el historial pero no cuenta). Después: lista [07/12] y Ana tiene 100 %, 1 justificado, 1 clase |
| CN84 | RF4.6 | PE | Un registro aceptado el lunes 14/12; después un duplicado, un martes, un miércoles a las 07:59 y un código inexistente | Los cuatro se rechazan y la lista de clases sigue siendo solo [14/12] |
| CN85 | RF4.6, RF3.2 | PE, VL | Clases el 7, 9, 14 y 16/12; rangos del 9 al 14, del 14 al 14 y del 16 al 14 | [09/12, 14/12]; [14/12]; `RangoFechasInvalido` |
| CN86 | RF4.4, RF4.6 | PE | Interfaz, pestaña Historial: clases el 07, 09 y 14/12; Ana tiene P el 07 y el 14, el 09 solo se registró a Luis | 66,67 %, "Clases pasadas" 3, "Ausencias" 1, la leyenda "1 clase(s) pasada(s) sin registro" y la lista de clases con "Sin registro (cuenta como ausencia)" el 09/12 |
| CN87 | RF2.7, RF4.6 | PE | Interfaz, pestaña Justificar: el miércoles 09/12 (nadie registró asistencia) y después la ausencia del lunes 07/12 (clase de la lista) | El 09/12 se guarda con un aviso: "todavía no figura en la lista de clases". El 07/12 se justifica sin aviso |
| CN88 | RF4.1, RF4.6 | PE | Base de antes de RF4.6: Ana con 4 Ausentes (02, 04, 09 y 11/11) que no están en la lista de clases y una justificación con motivo el 16/11. Se reabre la base y se registra a Ana Presente el lunes 14/12 | Al abrirse, la base anota sus clases: las 4 fechas de las ausencias y el 14/12, pero no el 16/11 (justificar no crea clase). 1 de 5 = 20 %, 4 ausencias, "Supera el máximo de faltas" (antes de la reparación daba 100 %) |
| CN89 | RF4.6 | PE | Interfaz, pestaña Historial: Ana tiene una justificación con motivo el 09/12 (nadie registró asistencia ese día) y un Presente el 14/12 (clase de la lista) | El historial muestra los 2 registros. Calcular porcentaje: "Clases pasadas" 1, 100,00 % y el aviso "1 registro(s) del historial no entra(n) al porcentaje" con la fecha 09/12/2026 |

(*) RF3.3: el texto "Sin registros en el período" lo muestra la interfaz (`pantalla_historial()`).
CN35 verifica que el servicio devuelve una lista vacía sin error; CN51 verifica el texto en la pantalla.

Las pruebas de pantalla (CN51–CN56, CN62, CN63, CN65, CN77, CN78, CN86, CN87 y CN89) usan `streamlit.testing.v1.AppTest`, que ejecuta
`app.py` sin navegador, sobre una base temporal: la prueba reemplaza `config.RUTA_BD` solo mientras dura,
así nunca se toca `data/asistencia.db`. Las de RF2.6 reemplazan además `datetime.now()` por un reloj
simulado, sin tocar `app.py`.

(**) RNF1.4: CN46 prueba el **sistema**, no la enumeración de Python: pide al servicio registrar cuatro
estados que no son de la lista y espera un error de negocio (`DatosInvalidos`), que es lo que la interfaz
puede mostrar. El CHECK de la base, que rechaza un estado inválido insertado con SQL directo, se prueba
aparte en `tests/test_persistencia.py::test_RNF1_4_estado_invalido_falla`.

CN57–CN61 atacan la base por fuera de los servicios (SQL directo o la verificación previa simulada): son
las pruebas de que las reglas de RNF1 viven en la propia base y de que sus errores llegan traducidos al
español, no como un `sqlite3.IntegrityError` crudo.

## Cobertura de los criterios de aceptación

Esta tabla es la columna CN de la sección 2 de `docs/matriz_trazabilidad.md`: cada caso aparece en las
filas de los IDs que lleva su nombre, y en ninguna otra.

| Requerimiento | Casos |
| --- | --- |
| RF1.1 | CN01, CN64, CN65 |
| RF1.2 | CN02–CN14, CN52, CN60, CN64 |
| RF1.3 | CN15 |
| RF1.4 | CN16 |
| RF2.1 | CN17–CN19 |
| RF2.2 | CN20, CN21, CN27, CN53 |
| RF2.3 | CN22, CN23 |
| RF2.4 | CN24 |
| RF2.5 | CN25–CN30, CN70 |
| RF2.6 | CN53–CN56 |
| RF2.7 | CN66–CN79, CN83, CN87 |
| RF3.1 | CN31, CN62, CN77, CN79 |
| RF3.2 | CN32–CN34, CN85 |
| RF3.3 | **CN51** (pantalla), CN35 (servicio) |
| RF4.1 | CN36–CN38, CN76, CN81, CN88 |
| RF4.2 | CN39, CN82 |
| RF4.3 | CN40, CN41, CN76 |
| RF4.4 | CN42, CN63, CN81, CN86 |
| RF4.5 | CN43–CN45, CN63, CN76, CN82 |
| RF4.6 | CN80, CN83–CN89 (y `test_persistencia.py`) |
| RNF1.1 | CN15, CN57, CN60 (y `test_persistencia.py`) |
| RNF1.2 | CN22, CN58 (y `test_persistencia.py`) |
| RNF1.3 | CN24, CN59 (y `test_persistencia.py`) |
| RNF1.4 | CN46, CN61, CN62 (y `test_persistencia.py`) |
| RNF1.5 | CN47 (y `test_persistencia.py`) |
| RNF1.6 | CN25–CN29, CN70 |
| RNF2.1 | CN48, CN75 |
| RNF2.2 | CN49 (además, demostración con el wifi apagado) |
| RNF2.3 | CN50 (y `test_persistencia.py`) |

## Parámetros usados en las pruebas

Las pruebas escriben a mano los valores de la sección 2 de la especificación (08:10, 70 %, 3 faltas…), y
`HorarioClase` y `CalculadoraAsistencia` se crean en `tests/conftest.py` con esos mismos valores
(inyección de dependencias). Así, las pruebas siguen verificando la especificación aunque se cambie
`config.py`. La única que avisa de ese cambio es `tests/test_config.py::test_config_coincide_con_especificacion`.

**Excepción:** `ValidadorEstudiante` tiene métodos estáticos que leen `config.py` directamente, y la
validación del motivo (`_validar_motivo()` en `sca/servicios.py`) también, así que no se les puede
inyectar nada. Si se cambian `CODIGO_*` o `NOMBRE_*` en `config.py` pueden fallar algunas de CN02–CN14,
y si se cambian `MOTIVO_MIN` o `MOTIVO_MAX`, CN73 y CN74; además de la prueba de config.
