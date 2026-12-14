# Pruebas de caja negra

Las pruebas de caja negra se diseñan **sin mirar el código**, solo a partir de los criterios de
aceptación de las secciones 3 (RF) y 4 (RNF) de `docs/requerimientos.md`. Están implementadas en
`tests/test_caja_negra.py`, una función por fila, con el ID en el nombre
(por ejemplo `test_CN21_RF2_2_presente_a_las_0811_es_tardanza`). CN51 y CN52 se ejecutan sobre la
pantalla real (`app.py`) y están en `tests/test_interfaz.py`.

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

## Casos de prueba

Datos comunes: lunes 14/12/2026 y miércoles 16/12/2026 son días de clase; el martes 15/12/2026 no lo es.
El estudiante de prueba es "1234567" (Ana María Quispe Mamani). Hora por defecto del registro: 08:05.
P = Presente, T = Tardanza, J = Justificado, A = Ausente.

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
| CN36 | RF4.1 | PE | 2 P + 1 T + 1 J | (2 + 1 + 0,5) ÷ 4 = 87,5 % |
| CN37 | RF4.1 | PE | 2 P + 1 A | 66,67 % (66,666… redondeado a 2 decimales) |
| CN38 | RF4.1 | PE | P el 7, A el 9, P el 14, T el 16/12; porcentaje con rango del 14 al 16 | Sin rango: 4 registros, 62,5 %. Con rango: 2 registros, 75 %, Regular |
| CN39 | RF4.2 | PE | Sin registros | 0 %, "Sin registros", total 0, sin error |
| CN40 | RF4.3 | VL | 6 P + 2 T + 2 A | 70,00 %, Regular, "Cumple la asistencia mínima" |
| CN41 | RF4.3 | VL | 1999 P + 3001 T (5000 registros) | 69,99 %, No alcanza el mínimo, "Porcentaje bajo el mínimo" |
| CN42 | RF4.4 | PE | 3 P + 2 T + 1 J + 4 A | Desglose: 3 presentes, 2 tardanzas, 1 justificado, 4 ausencias, total 10 |
| CN43 | RF4.5 | VL | 9 P + 3 A (3 faltas) | 75 %, Regular |
| CN44 | RF4.5 | VL | 12 P + 4 A (4 faltas y más de 70 %) | 75 %, No alcanza el mínimo, "Supera el máximo de faltas" |
| CN45 | RF4.5 | PE | 2 P + 4 T + 4 J | 0 ausencias, 80 %, Regular (tardanzas y justificadas no son falta) |
| CN46 | RNF1.4 | PE | Estado "TARDE" | `ValueError`; solo existen PRESENTE, TARDANZA, AUSENTE y JUSTIFICADO (**) |
| CN47 | RNF1.5 | PE | Un registro hecho; luego un duplicado, uno en martes y un estudiante con código "12" | Los tres se rechazan; el historial y la lista de estudiantes quedan iguales |
| CN48 | RNF2.1 | PE | Domingo 20/12 a las 23:00 | Registrar un estudiante, consultar el historial y calcular el porcentaje funcionan; solo registrar asistencia da `FueraDeHorario` |
| CN49 | RNF2.2 | PE | Red bloqueada: cualquier conexión de red falla | Se crea la base, se registran estudiante y asistencia, y se calcula el porcentaje |
| CN50 | RNF2.3 | PE | Ruta `data/asistencia.db` que no existe (carpeta temporal) | Se crean la carpeta, el archivo y las tablas, y se puede registrar un estudiante |
| CN51 | RF3.3 | PE | Interfaz, pestaña Historial: estudiante "1234567" sin registros | Se muestra el aviso "Sin registros en el período" |
| CN52 | RF1.2 | VL | Interfaz, pestaña Estudiantes: código "12345" (5 dígitos), nombres y apellidos válidos | Se muestra un error que empieza por "Código", ninguna confirmación, y no se guarda nada |

(*) RF3.3: el texto "Sin registros en el período" lo muestra la interfaz (`pantalla_historial()`).
CN35 verifica que el servicio devuelve una lista vacía sin error; CN51 verifica el texto en la pantalla.

CN51 y CN52 usan `streamlit.testing.v1.AppTest`, que ejecuta `app.py` sin navegador, sobre una base
temporal: la prueba reemplaza `config.RUTA_BD` solo mientras dura, así nunca se toca `data/asistencia.db`.

(**) RNF1.4: el CHECK de la base, que rechaza un estado inválido insertado con SQL directo, ya se prueba en
`tests/test_persistencia.py::test_RNF1_4_estado_invalido_falla`.

## Cobertura de los criterios de aceptación

| Requerimiento | Casos |
| --- | --- |
| RF1.1 | CN01 |
| RF1.2 | CN02–CN14, CN52 |
| RF1.3 | CN15 |
| RF1.4 | CN16 |
| RF2.1 | CN17–CN19 |
| RF2.2 | CN20, CN21, CN27 |
| RF2.3 | CN22, CN23 |
| RF2.4 | CN24 |
| RF2.5 | CN25–CN30 |
| RF3.1 | CN31 |
| RF3.2 | CN32–CN34 |
| RF3.3 | CN35, CN51 |
| RF4.1 | CN36–CN38 |
| RF4.2 | CN39 |
| RF4.3 | CN40, CN41 |
| RF4.4 | CN42 |
| RF4.5 | CN43–CN45 |
| RNF1.1 | CN15 (y `test_persistencia.py`) |
| RNF1.2 | CN22 (y `test_persistencia.py`) |
| RNF1.3 | CN24 (y `test_persistencia.py`) |
| RNF1.4 | CN46 (y `test_persistencia.py`) |
| RNF1.5 | CN47 (y `test_persistencia.py`) |
| RNF1.6 | CN25–CN29 |
| RNF2.1 | CN48 |
| RNF2.2 | CN49 (además, demostración con el wifi apagado) |
| RNF2.3 | CN50 (y `test_persistencia.py`) |

## Parámetros usados en las pruebas

Las pruebas escriben a mano los valores de la sección 2 de la especificación (08:10, 70 %, 3 faltas…), y
`HorarioClase` y `CalculadoraAsistencia` se crean en `tests/conftest.py` con esos mismos valores
(inyección de dependencias). Así, las pruebas siguen verificando la especificación aunque se cambie
`config.py`. La única que avisa de ese cambio es `tests/test_config.py::test_config_coincide_con_especificacion`.

**Excepción:** `ValidadorEstudiante` tiene métodos estáticos que leen `config.py` directamente, así que no
se les puede inyectar nada. Si se cambian `CODIGO_*` o `NOMBRE_*` en `config.py`, además de la prueba de
config pueden fallar algunas de CN02–CN14.
