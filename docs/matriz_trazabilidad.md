# Matriz de trazabilidad — Sistema de Control de Asistencia

Esta matriz une cada requerimiento con su caso de uso, la clase y el método que lo implementan y las
pruebas que lo verifican. Sigue la cadena **requerimiento → CU → clase → método → pruebas**.

**Fuentes.**

- Requerimientos y casos de uso: `docs/requerimientos.md`, secciones 3 a 5.
- Clase y método: la sección 7 de `docs/requerimientos.md`, que coincide con `docs/diagramas/clases_capas.puml`.
- Pruebas: los **nombres** de los tests.

**Regla de las pruebas.** Cada test lleva en su nombre su ID y los requerimientos que verifica. Por ejemplo,
`test_CN27_RF2_2_RF2_5_RNF1_6_a_las_1000_se_acepta_como_tardanza` es la prueba CN27 y verifica RF2.2, RF2.5
y RNF1.6. Cada prueba aparece en la matriz en las filas de los IDs de su nombre, y en ninguna otra.
La columna CN es la misma tabla "Cobertura de los criterios de aceptación" de `docs/pruebas_caja_negra.md`.

**Leyenda.**

- **CN**: caja negra (`tests/test_caja_negra.py` y `tests/test_interfaz.py`; el detalle está en `docs/pruebas_caja_negra.md`).
- **CB**: caja blanca (`tests/test_caja_blanca_registro.py` y `tests/test_caja_blanca_calculo.py`; el detalle está en `docs/mccabe.md`).
- **Otras**: pruebas directas sobre la base (`tests/test_persistencia.py`).
- **★**: módulo analizado con la complejidad ciclomática de McCabe.

## 1. Resumen

| Elemento | Cantidad |
| --- | --- |
| Requerimientos | 29 (20 funcionales + 9 no funcionales) |
| Casos de uso | 6 (CU01–CU06) |
| Clases del diagrama | 15 clases más 8 subclases de error (23 en el diagrama) |
| Pruebas de caja negra | 89 (CN01–CN89), en 102 ejecuciones (algunas parametrizadas) |
| Pruebas de caja blanca | 14 (CB_R1–CB_R6 y CB_C1–CB_C8: un test por camino independiente) |
| Pruebas de persistencia | 32 funciones (43 ejecuciones: varias parametrizadas) |
| Pruebas de configuración | 2 (`tests/test_config.py`) |
| **Total** | **137 funciones, 161 ejecuciones, todas en verde** (`docs/evidencias/pytest.txt`) |
| Requerimientos con al menos una prueba | **29 de 29** |
| Verificación automática de esta matriz | `python tools/verificar_trazabilidad.py` → **0 discrepancias** (`docs/evidencias/trazabilidad.txt`) |

## 2. Matriz principal

`InterfazUsuario` aparece en toda fila cuya pantalla participa en el requerimiento, con el mismo
alcance que los docstrings `Cubre:` de `app.py`. Así la matriz se lee en los dos sentidos sin huecos:
del requerimiento a la clase (esta sección) y de la clase al requerimiento (sección 4).

| Req. | CU | Clase | Método | Caja negra (CN) | Caja blanca (CB) | Otras |
| --- | --- | --- | --- | --- | --- | --- |
| RF1.1 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes, Estudiante | pantalla\_estudiantes(), registrar\_estudiante(), guardar() | CN01, CN64, CN65 | — | `test_RF1_1_guardar_y_buscar_estudiante` |
| RF1.2 | CU01 | InterfazUsuario, ValidadorEstudiante, BaseDatos, ServicioEstudiantes, RepositorioEstudiantes | pantalla\_estudiantes(), validar\_codigo(), validar\_nombre(), crear\_esquema() (CHECK de formato), registrar\_estudiante(), guardar() | CN02–CN14, CN52, CN60, CN64 | — | `test_RNF1_1_codigo_invalido_al_guardar_da_datos_invalidos` |
| RF1.3 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes | pantalla\_estudiantes(), registrar\_estudiante(), existe(), guardar() | CN15 | — | — |
| RF1.4 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes, Estudiante | pantalla\_estudiantes(), listar\_estudiantes(), listar(), nombre\_completo() | CN16 | — | `test_RF1_4_listar_ordenado_por_apellido` |
| RF2.1 | CU02 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias, RegistroAsistencia, EstadoAsistencia | pantalla\_asistencia(), registrar\_asistencia() ★, guardar(), \_\_post\_init\_\_() | CN17–CN19 | CB_R4, CB_R5 | — |
| RF2.2 | CU02 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_tardanza(), registrar\_asistencia() ★ | CN20, CN21, CN27, CN53 | CB_R6 | — |
| RF2.3 | CU02 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_asistencia(), registrar\_asistencia() ★, existe(), guardar() | CN22, CN23 | CB_R3 | — |
| RF2.4 | CU02 | InterfazUsuario, ServicioAsistencia, ServicioEstudiantes, RepositorioEstudiantes, RepositorioAsistencias | pantalla\_asistencia(), registrar\_asistencia() ★, buscar(), buscar\_por\_codigo(), guardar() | CN24 | CB_R1 | — |
| RF2.5 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_dia\_de\_clase(), esta\_dentro(), registrar\_asistencia() ★ | CN25–CN30, CN70 | CB_R2 | — |
| RF2.6 | CU02 | InterfazUsuario | pantalla\_asistencia() | CN53–CN56 | — | — |
| RF2.7 | CU06 | InterfazUsuario, ServicioAsistencia, HorarioClase, RepositorioAsistencias, RepositorioEstudiantes, RegistroAsistencia, BaseDatos | pantalla\_justificacion(), pantalla\_historial() (columna Motivo), justificar\_falta(), es\_dia\_de\_clase(), buscar\_por\_fecha(), actualizar\_estado(), guardar() (sin anotar clase), buscar\_por\_codigo(), crear\_esquema() (CHECK del motivo) | CN66–CN79, CN83, CN87 | — | `test_RF2_7_RNF1_5_actualizar_estado_sin_filas_avisa`<br>`test_RF2_7_buscar_por_fecha_devuelve_none_si_no_hay_registro`<br>`test_RF2_7_RNF1_4_buscar_por_fecha_con_fila_danada_da_datos_invalidos`<br>`test_RF2_7_RNF1_4_actualizar_estado_con_motivo_invalido_da_datos_invalidos` |
| RF3.1 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante() | CN31, CN62, CN77, CN79 | — | `test_RF3_1_historial_mas_reciente_primero` |
| RF3.2 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante(), listar\_clases() (mismo rango) | CN32–CN34, CN85 | — | `test_RF3_2_filtro_por_rango` |
| RF3.3 | CU03 | InterfazUsuario | pantalla\_historial() | **CN51** (pantalla), CN35 (servicio) | — | — |
| RF4.1 | CU04 | InterfazUsuario, CalculadoraAsistencia, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje(), listar\_clases() | CN36–CN38, CN76, CN81, CN88 | CB_C3, CB_C5 | — |
| RF4.2 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje(), listar\_clases() | CN39, CN82 | CB_C1 | — |
| RF4.3 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje() | CN40, CN41, CN76 | CB_C2, CB_C4, CB_C7 | — |
| RF4.4 | CU04 | InterfazUsuario, CalculadoraAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() | CN42, CN63, CN81, CN86 | CB_C6 | — |
| RF4.5 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() | CN43–CN45, CN63, CN76, CN82 | CB_C8 | — |
| RF4.6 | CU02, CU04, CU06 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias, BaseDatos, CalculadoraAsistencia, ResultadoAsistencia | registrar\_asistencia() ★ (anota la clase), guardar(registro, anotar\_clase), crear\_esquema() (tabla `clases`; al abrir, anota las clases que falten), listar\_clases() (servicio y repositorio), obtener\_porcentaje(), calcular\_porcentaje() ★, pantalla\_historial(), \_mostrar\_clases() (aviso de los registros que no cuentan), pantalla\_justificacion() (aviso) | CN80, CN83–CN89 | — | `test_RF4_6_guardar_anota_la_clase_una_sola_vez`<br>`test_RF4_6_guardar_sin_anotar_no_crea_clase`<br>`test_RF4_6_RNF1_5_guardar_rechazado_no_anota_la_clase`<br>`test_RF4_6_clase_repetida_falla_por_clave_primaria`<br>`test_RF4_6_RNF1_4_clase_con_fecha_mal_formada_falla` (×4)<br>`test_RF4_6_listar_clases_en_orden_y_con_rango`<br>`test_RF4_6_RNF1_4_listar_clases_con_fila_danada_da_datos_invalidos`<br>`test_RF4_6_RNF2_3_al_abrir_una_base_anterior_se_anotan_sus_clases` |
| RNF1.1 | CU01 | BaseDatos, RepositorioEstudiantes, ServicioEstudiantes | crear\_esquema() (PRIMARY KEY NOT NULL + CHECK), existe(), guardar(), registrar\_estudiante() | CN15, CN57, CN60 | — | `test_RNF1_1_codigo_repetido_falla`<br>`test_RNF1_1_codigo_invalido_al_guardar_da_datos_invalidos`<br>`test_RNF1_1_existe_detecta_codigo` |
| RNF1.2 | CU02, CU06 | BaseDatos, RepositorioAsistencias | crear\_esquema() (UNIQUE), existe(), buscar\_por\_fecha(), guardar() | CN22, CN58 | — | `test_RNF1_2_dos_registros_misma_fecha_falla`<br>`test_RNF1_2_otra_fecha_se_permite` |
| RNF1.3 | CU02 | BaseDatos, RepositorioAsistencias | crear\_esquema() (FOREIGN KEY), guardar(), conectar() (PRAGMA foreign\_keys) | CN24, CN59 | — | `test_RNF1_3_asistencia_de_estudiante_inexistente_falla`<br>`test_RNF1_3_claves_foraneas_activas` |
| RNF1.4 | CU02, CU06 | EstadoAsistencia, RegistroAsistencia, BaseDatos, RepositorioAsistencias | crear\_esquema() (CHECK de estado, fecha, hora y motivo, y de la fecha de cada clase), \_\_post\_init\_\_(), guardar(), actualizar\_estado(), listar\_clases() | CN46, CN61, CN62 | — | `test_RNF1_4_estado_invalido_falla`<br>`test_RNF1_4_fecha_no_iso_al_guardar_da_datos_invalidos`<br>`test_RNF1_4_estados_validos_se_guardan` (×4)<br>`test_RNF1_4_motivo_solo_en_justificado_falla` (×3)<br>`test_RNF1_4_motivo_fuera_de_los_limites_falla` (×4)<br>`test_RF2_7_RNF1_4_buscar_por_fecha_con_fila_danada_da_datos_invalidos`<br>`test_RF2_7_RNF1_4_actualizar_estado_con_motivo_invalido_da_datos_invalidos`<br>`test_RF4_6_RNF1_4_clase_con_fecha_mal_formada_falla` (×4)<br>`test_RF4_6_RNF1_4_listar_clases_con_fila_danada_da_datos_invalidos` |
| RNF1.5 | CU01, CU02, CU06 | BaseDatos, RepositorioEstudiantes, RepositorioAsistencias | conectar(), guardar() (el registro y su clase, en una sola transacción), actualizar\_estado() | CN47 | — | `test_RNF1_5_transaccion_fallida_no_deja_cambios`<br>`test_RNF1_5_guardar_fallido_no_modifica_la_base`<br>`test_RF2_7_RNF1_5_actualizar_estado_sin_filas_avisa`<br>`test_RF4_6_RNF1_5_guardar_rechazado_no_anota_la_clase` |
| RNF1.6 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_dia\_de\_clase(), esta\_dentro(), registrar\_asistencia() ★ | CN25–CN29, CN70 | CB_R2 | — |
| RNF2.1 | CU01, CU03, CU04, CU06 | InterfazUsuario, ServicioEstudiantes, ServicioAsistencia | pantalla\_estudiantes(), pantalla\_historial(), pantalla\_justificacion(), registrar\_estudiante(), consultar\_historial(), obtener\_porcentaje(), listar\_clases(), justificar\_falta() | CN48, CN75 | — | — |
| RNF2.2 | Todos | BaseDatos | conectar() (SQLite local) | CN49 | — | — |
| RNF2.3 | Todos | BaseDatos | crear\_esquema() (también repara la lista de clases de una base anterior) | CN50 | — | `test_RNF2_3_crea_base_si_no_existe`<br>`test_RNF2_3_reabrir_conserva_datos`<br>`test_RF4_6_RNF2_3_al_abrir_una_base_anterior_se_anotan_sus_clases` |

## 3. Requerimientos sin prueba

**Ninguno.** Cada uno de los 29 requerimientos tiene al menos una prueba con su ID en el nombre.
Hay dos casos que conviene explicar en la presentación:

- **RF3.3** (mensaje "Sin registros en el período"). La prueba del requerimiento es **CN51**: abre
  `app.py` sin navegador, con `streamlit.testing`, y verifica que el texto aparece en la pestaña
  Historial, que es lo que pide el criterio de aceptación. CN35 queda como apoyo: solo comprueba que
  el servicio devuelve una lista vacía sin error, no el mensaje. Las dos siguen en la fila porque sus
  nombres llevan `RF3_3`.
- **RNF2.2** (funciona sin internet). CN49 bloquea la red dentro de la prueba y ejecuta el flujo completo.
  Además se puede demostrar en vivo con el wifi apagado.

## 4. Traza inversa: clase → requerimientos

Cada clase del diagrama cubre al menos un requerimiento, así que ninguna existe sin justificación. Los IDs
salen de las docstrings (`Cubre: ...`) del código. Son 15 clases más 8 subclases de error
(23 en el diagrama); las subclases se agrupan en la última fila y se detallan en la sección 5.

| Clase | Capa | Archivo | Métodos públicos → requerimientos |
| --- | --- | --- | --- |
| InterfazUsuario | Frontera | `app.py` | pantalla\_estudiantes() → RF1.1–RF1.4, RNF2.1 · pantalla\_asistencia() → RF2.1–RF2.6, RNF1.6 · pantalla\_justificacion() → RF2.7, RF4.6, RNF2.1 · pantalla\_historial() → RF2.7, RF3.1–RF3.3, RF4.1–RF4.6, RNF2.1 · \_mostrar\_resultado() → RF4.4, RF4.5 · \_mostrar\_clases() → RF4.6 |
| ServicioEstudiantes | Control | `sca/servicios.py` | registrar\_estudiante() → RF1.1–RF1.3, RNF1.1, RNF2.1 · listar\_estudiantes() → RF1.4 · buscar() → RF2.4 |
| ServicioAsistencia | Control | `sca/servicios.py` | registrar\_asistencia() ★ → RF2.1–RF2.5, RF4.6, RNF1.6 · justificar\_falta() → RF2.7, RF4.6 · consultar\_historial() → RF3.1, RF3.2, RNF2.1 · obtener\_porcentaje() → RF4.1–RF4.6, RNF2.1 · listar\_clases() → RF4.6, RNF2.1 |
| CalculadoraAsistencia | Control | `sca/calculadora.py` | calcular\_porcentaje() ★ → RF4.1–RF4.6 |
| HorarioClase | Control | `sca/horario.py` | es\_dia\_de\_clase() → RF2.5, RF2.7, RNF1.6 · esta\_dentro() → RF2.5, RNF1.6 · es\_tardanza() → RF2.2 |
| ValidadorEstudiante | Control | `sca/validador.py` | validar\_codigo(), validar\_nombre() → RF1.2 |
| Estudiante | Entidad | `sca/modelo.py` | (datos) → RF1.1 · nombre\_completo() → RF1.4 |
| RegistroAsistencia | Entidad | `sca/modelo.py` | (datos, incluido el motivo) → RF2.1, RF2.7 · \_\_post\_init\_\_() → RF2.1, RF2.7, RNF1.4 |
| EstadoAsistencia | Entidad | `sca/modelo.py` | (enumeración) → RF2.1, RF2.2, RNF1.4 |
| ResultadoAsistencia | Entidad | `sca/modelo.py` | (datos, incluidos el total de clases y las clases sin registro) → RF4.1–RF4.6 |
| CondicionAsistencia | Entidad | `sca/modelo.py` | (enumeración) → RF4.2, RF4.3, RF4.5 |
| BaseDatos | Persistencia | `sca/persistencia.py` | conectar() → RNF1.3, RNF1.5, RNF2.2 · crear\_esquema() → RF1.2, RF2.7, RF4.6, RNF1.1–RNF1.4, RNF2.3 |
| RepositorioEstudiantes | Persistencia | `sca/persistencia.py` | guardar() → RF1.1, RF1.2, RF1.3, RNF1.1, RNF1.5 · buscar\_por\_codigo() → RF2.4 · existe() → RF1.3, RNF1.1 · listar() → RF1.4 |
| RepositorioAsistencias | Persistencia | `sca/persistencia.py` | guardar() → RF2.1, RF2.3, RF2.4, RF2.7, RF4.6, RNF1.2–RNF1.5 · existe() → RF2.3, RNF1.2 · buscar\_por\_fecha() → RF2.7 · actualizar\_estado() → RF2.7, RNF1.4, RNF1.5 · listar\_por\_estudiante() → RF3.1, RF3.2 · listar\_clases() → RF4.6 |
| ErrorSCA (y 8 subclases) | Excepciones | `sca/excepciones.py` | ver la sección 5 |

## 5. Errores de negocio → requerimiento → pruebas

Todos heredan de `ErrorSCA` y llevan un mensaje en español que la interfaz muestra con `st.error`.

| Error | Requerimiento | Dónde se lanza | Pruebas que lo esperan |
| --- | --- | --- | --- |
| DatosInvalidos | RF1.2, RF2.1, RF2.7, RNF1.4 | ValidadorEstudiante.validar\_codigo(), validar\_nombre() · \_validar\_motivo() (motivo de la justificación) · RegistroAsistencia.\_\_post\_init\_\_() · guardar(), actualizar\_estado(), listar\_por\_estudiante() y listar\_clases() cuando la base rechaza o devuelve un dato dañado | CN02, CN05–CN08, CN11, CN12, CN14, CN46, CN47, CN64, CN73, CN74; en pantalla, CN52 y CN62 |
| EstudianteDuplicado | RF1.3, RNF1.1 | ServicioEstudiantes.registrar\_estudiante() · RepositorioEstudiantes.guardar() (PRIMARY KEY) | CN15, CN57 |
| EstudianteNoEncontrado | RF2.4, RF2.7, RNF1.3 | ServicioAsistencia.registrar\_asistencia() ★, decisión D1 · ServicioAsistencia.justificar\_falta() · RepositorioAsistencias.guardar() (FOREIGN KEY) | CN24, CN59, CN72, CN84, CB_R1 |
| FueraDeHorario | RF2.5, RNF1.6 | ServicioAsistencia.registrar\_asistencia() ★, decisión D2 | CN25, CN28, CN29, CN47, CN48, CN84, CB_R2 |
| AsistenciaDuplicada | RF2.3, RNF1.2 | ServicioAsistencia.registrar\_asistencia() ★, decisión D3 · RepositorioAsistencias.guardar() (UNIQUE) | CN22, CN47, CN58, CN84, CB_R3 |
| RangoFechasInvalido | RF3.2, RF4.6 | ServicioAsistencia.consultar\_historial() · ServicioAsistencia.listar\_clases() | CN34, CN85 |
| FechaNoJustificable | RF2.7 | ServicioAsistencia.justificar\_falta(): fecha futura o fecha que no fue día de clase | CN69, CN70, CN78 |
| FaltaNoJustificable | RF2.7 | ServicioAsistencia.justificar\_falta(): el registro es Presente, Tardanza o ya Justificado | CN71 |

## 6. Parámetros de config.py → requerimiento → pruebas

`config.py` es el único archivo con estos valores. Las pruebas no leen `config.py`: `tests/conftest.py` les
pasa los valores de la especificación (inyección de dependencias). Por eso
`test_config_coincide_con_especificacion` verifica que `config.py` tenga esos mismos valores.

| Parámetro | Valor | Requerimiento | Lo usa | Pruebas de sus límites |
| --- | --- | --- | --- | --- |
| `DIAS_CLASE` | lunes y miércoles | RF2.5, RNF1.6 | HorarioClase | CN29 (martes), CN30 (miércoles), `test_config_dia_de_clase_invalido_lanza_value_error` |
| `HORA_INICIO_CLASE` | 08:00 | RF2.5, RNF1.6 | HorarioClase | CN25 (07:59), CN26 (08:00) |
| `HORA_FIN_CLASE` | 10:00 | RF2.5, RNF1.6 | HorarioClase | CN27 (10:00), CN28 (10:01) |
| `TOLERANCIA_MINUTOS` | 10 | RF2.2 | HorarioClase | CN20 (08:10), CN21 (08:11) |
| `PESO_TARDANZA` | 0,5 | RF4.1 | CalculadoraAsistencia | CN36, CB_C4 |
| `PESO_JUSTIFICADA` | 1,0 | RF4.1 | CalculadoraAsistencia | CN36, CB_C5 |
| `UMBRAL_MINIMO` | 70,0 | RF4.3 | CalculadoraAsistencia | CN40 (70,00 %), CN41 (69,99 %), CB_C7 |
| `MAX_FALTAS` | 3 | RF4.5 | CalculadoraAsistencia | CN43 (3 faltas), CN44 (4 faltas), CB_C7, CB_C8 |
| `CODIGO_MIN_DIGITOS` | 6 | RF1.2 | ValidadorEstudiante, BaseDatos (CHECK) | CN02 (5), CN03 (6), CN60 |
| `CODIGO_MAX_DIGITOS` | 10 | RF1.2 | ValidadorEstudiante, BaseDatos (CHECK) | CN04 (10), CN05 (11) |
| `NOMBRE_MIN` | 2 | RF1.2 | ValidadorEstudiante | CN08 (1), CN09 (2) |
| `NOMBRE_MAX` | 50 | RF1.2 | ValidadorEstudiante | CN10 (50), CN11 (51) |
| `MOTIVO_MIN` | 3 | RF2.7 | \_validar\_motivo(), BaseDatos (CHECK) | CN73 (vacío), CN74 (2 y 3), `test_RNF1_4_motivo_fuera_de_los_limites_falla` |
| `MOTIVO_MAX` | 200 | RF2.7 | \_validar\_motivo(), BaseDatos (CHECK) | CN74 (200 y 201), `test_RNF1_4_motivo_fuera_de_los_limites_falla` |
| `HORARIO_ACADEMICO` | lunes a sábado, 07:00–22:00 (solo informativo) | RNF2.1 | barra lateral de `app.py` | CN48 (domingo 23:00) |
| `RUTA_BD` | `data/asistencia.db` | RNF2.2, RNF2.3 | BaseDatos, `app.py` | CN50, `test_RNF2_3_crea_base_si_no_existe` |
| `DIAS_FILTRO_HISTORIAL` | 30 | RF3.2, RF2.6 | `app.py` (filtro del historial) | `test_config_coincide_con_especificacion` |
| `TIMEOUT_BD_SEGUNDOS` | 10,0 | RNF1.5 | BaseDatos.conectar() (timeout y `PRAGMA busy_timeout`) | `test_config_coincide_con_especificacion` |

## 7. Cómo comprobar esta matriz

```
python tools/verificar_trazabilidad.py   # cruza los nombres de las pruebas con esta matriz
python -m pytest --collect-only -q       # lista los nombres de todas las pruebas, con sus IDs
python -m pytest -v                      # 161 pasadas (docs/evidencias/pytest.txt)
radon cc sca -s -a                       # registrar_asistencia = 6, calcular_porcentaje = 8
python -m pytest --cov=sca --cov-branch --cov-report=term-missing   # cobertura de ramas
```

`tools/verificar_trazabilidad.py` es la comprobación automática: lee los nombres de las pruebas y los
cruza, en los dos sentidos, con la columna CN y la columna CB de la sección 2 y con la tabla de
cobertura de `docs/pruebas_caja_negra.md`; además verifica que los nombres citados en la columna
"Otras" existan de verdad. Su salida está en `docs/evidencias/trazabilidad.txt` y hoy da
**0 discrepancias**.
