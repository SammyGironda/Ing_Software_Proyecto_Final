# Informe de revisión — Proyecto final QSA: Sistema de Control de Asistencia (SCA)

> **Documento histórico de la fase 6A. No es el estado actual del proyecto.**
>
> Esta revisión se hizo **antes** de las correcciones y **antes de RF2.7**. Se conserva como
> constancia de lo que encontró el revisor y de lo que se corrigió después, pero sus cifras y
> varios de sus hallazgos **ya no aplican**. Comprobado el 14/12/2026 (fase 7.2) sobre un clon
> limpio del repositorio.
>
> **Cifras: lo que dice este informe → lo que mide el proyecto hoy**
>
> | Este informe (fase 6A) | Hoy, verificado el 14/12/2026 |
> | --- | --- |
> | 26 requerimientos | **28** (19 RF + 9 RNF): RF2.7 se agregó en la fase 7.1 |
> | 87 pruebas, 52 casos CN | **140 ejecuciones / 119 funciones**, 79 casos CN (CN01–CN79) |
> | 2 pruebas por la interfaz | **11** (`tests/test_interfaz.py`) |
> | 52 bloques en radon, promedio A (2.17) | **64 bloques, promedio A (2.2969)** |
> | `registrar_asistencia` en la línea 100 | línea **136** de `sca/servicios.py`; el método no cambió, arriba entraron los imports y la validación del motivo |
> | Nota estimada 84/100 | es la estimación del revisor sobre el estado de la fase 6A, no sobre esta entrega |
>
> V(G) = 6 y V(G) = 8 de los dos módulos ★ y el 100 % de cobertura de ramas de `sca/` siguen
> siendo los mismos: eso no cambió.
>
> **Hallazgos ya corregidos.** H01, H02, H03, H04, H05, H06, H08 y H09 en el commit `62ad926`
> («Correcciones de la revisión: RF2.6, robustez de la base e interfaz»); H12, H13, H14, H15 y
> H16 con la documentación y las pruebas de pantalla de `16133b6`; H23 al pasar `CLAUDE.md` y
> `docs/prompts_por_fase.md` a `.gitignore`, así que ya no viajan en la entrega.
>
> **Hallazgos que siguen abiertos a propósito,** como decisiones de diseño o límites
> documentados en `docs/requerimientos.md`: H07 (una sola conexión SQLite compartida, hoy con
> `PRAGMA busy_timeout` y espera configurable), H10 (el orden por apellido ignora las tildes, así
> que la Ñ ordena como N), H11 (el redondeo de Python es al par) y las observaciones H17–H22.
>
> **Lo que este informe no cubre:** RF2.7 y CU06 (justificar faltas, la cuarta pestaña de la
> aplicación), que son posteriores. Nada de lo que se lee más abajo se refiere a eso.
>
> Las rutas `/home/claude/...` son del entorno del revisor; no existen en este repositorio.

Revisor: licenciado de Taller de Ingeniería de Software (simulación de la defensa).
Proyecto revisado (solo lectura): `/home/claude/sammygironda/ing_software_proyecto_final`.
Entorno de revisión: Python 3.13.18 en Linux, `/home/claude/revision/venv`. Se instalaron **exactamente** las versiones de `requirements.txt` (streamlit 1.68.0, pytest 9.2.0, pytest-cov 7.1.0, radon 6.0.1): todas existen para este Python, no hubo que sustituir ninguna.
Scripts de ataque y salidas: `/home/claude/revision/scripts/` y `/home/claude/revision/scripts/salidas/`.

---

## 1. Resumen ejecutivo

| Criterio | Peso | Nota estimada | Motivo principal |
| --- | --- | --- | --- |
| Trazabilidad | 40 | **36 / 40** | La cadena RF/RNF → CU → clase → método → prueba es completa y verificable por script (26/26 requerimientos, 0 discrepancias entre matriz, nombres de test y docstrings `Cubre:`). Se restan puntos por inconsistencias menores entre documentos y diagramas (H12–H15). |
| Presentación del software | 30 | **22 / 30** | La interfaz funciona y es clara, pero la fecha/hora "actual" por defecto queda congelada (H01), la interfaz deja registrar asistencia en cualquier fecha/hora (H02) y hay excepciones sin controlar que llegan a pantalla como traceback (H03, H04). |
| Pruebas caja negra + caja blanca (McCabe) | 30 | **26 / 30** | La caja blanca está muy bien: V(G)=6 y 8 confirmados con radon y con las tres fórmulas, los caminos son independientes y cada test recorre realmente su camino (comprobado con traza de líneas). Los puntos que faltan: pocas pruebas por la interfaz, un test trivial (CN46) y huecos que mis ataques sí encontraron. |
| **Total estimado** | 100 | **84 / 100** | |

**Veredicto.** Proyecto sólido y muy bien documentado: 87 pruebas en verde, 100 % de cobertura de ramas, radon 6 y 8 exactos, y la documentación de McCabe coincide con el código línea por línea. Los errores reales están en la **frontera con el usuario** (interfaz) y en la **robustez ante fallos de la base**, no en la lógica de negocio: no encontré ningún error en los dos módulos ★ ni en las reglas 08:10/08:11, 70,00/69,99, 3/4 faltas. Si la estudiante corrige H01–H04 y aclara H02 en la defensa, queda en el rango 90+.

Los 3 hallazgos que más probablemente aparezcan en la defensa: **H01** (hora por defecto congelada), **H02** (se puede registrar cualquier fecha futura/pasada y cualquier hora) y **H03** (traceback si la base está bloqueada o hay dos instancias).

---

## 2. Verificación de lo que dicen README y `docs/evidencias/`

| Afirmación | Resultado al reproducirla | ¿Coincide? |
| --- | --- | --- |
| 87 pruebas en verde (52 CN, 14 CB, 19 persistencia, 2 config) | `pytest`: 87 passed. `--collect-only`: 50 en `test_caja_negra.py` + 2 en `test_interfaz.py` = 52 CN; 14 CB; 19; 2 | Sí |
| Cobertura de ramas 100 % en `sca/` | `--cov=sca --cov-branch`: TOTAL 271 stmts, 54 ramas, 0 fallas, 100 % | Sí |
| Con solo CB, los métodos ★ llegan al 100 % | Cobertura por función (JSON): `registrar_asistencia` 12/12 líneas y 10/10 ramas; `calcular_porcentaje` 26/26 líneas y 14/14 ramas. Total del paquete con solo CB: 81 % (igual que `cobertura_caja_blanca.txt`) | Sí |
| radon: V(G)=6 y 8 | `M 100:4 ServicioAsistencia.registrar_asistencia - B (6)`; `M 45:4 CalculadoraAsistencia.calcular_porcentaje - B (8)`; promedio A (2.17), 52 bloques. Salida idéntica a `radon.txt` (solo cambia el orden de archivos por el sistema operativo) | Sí |
| Tabla de `seed_demo.py` del README (90,00 / 60,00 / 73,33 / 0,00 %) | `python seed_demo.py` en copia: coincide exactamente; segunda corrida idempotente | Sí |
| `streamlit run app.py` arranca | Arrancó en modo headless y `/_stcore/health` respondió `ok` (HTTP 200) | Sí |
| Evidencias hechas en Windows / Python 3.12 | Resultados idénticos en Linux / Python 3.13 | Sí |

Con `-X dev` aparecen `ResourceWarning: unclosed database` (H19).

---

## 3. Tabla de hallazgos (ordenada por gravedad)

Leyenda "¿Resta en defensa?": **Sí** = el licenciado puede mostrarlo en vivo o es una contradicción verificable; **Quizá** = depende de que lo busque; **No** = observación / opinión.

| ID | Gravedad | Área | Descripción | ¿Resta? |
| --- | --- | --- | --- | --- |
| H01 | **Mayor** | Interfaz | La fecha y hora "actuales" por defecto se congelan al abrir la sesión | Sí |
| H02 | **Mayor** | Interfaz / caja negra | La interfaz acepta cualquier fecha (futura o pasada) y cualquier hora: RF2.5/RNF1.6 se burla escribiendo 08:30 | Sí |
| H03 | **Mayor** | Caja negra / RNF1 | `sqlite3.IntegrityError` y `OperationalError` no se traducen: traceback en pantalla (dos instancias, base bloqueada) | Sí |
| H04 | **Mayor** | Caja negra / RNF1 | Una fila con fecha corrupta rompe toda la pestaña Historial con traceback | Quizá |
| H05 | **Mayor** | Caja negra / RNF1 | El esquema no garantiza lo que dice: `PRIMARY KEY` admite NULL, sin CHECK de formato en código, fecha y hora | Quizá |
| H06 | Menor | Caja negra | El servicio acepta estado `TARDANZA` elegido a mano y revienta con `AttributeError` si el estado no es del enum | Quizá |
| H07 | Menor | Caja negra | Una única conexión SQLite compartida entre hilos: con concurrencia aparecen `InterfaceError`/`SystemError` | Quizá |
| H08 | Menor | Interfaz | El formulario de estudiantes no se limpia tras registrar | Quizá |
| H09 | Menor | Caja negra | Espacios internos múltiples se guardan sin normalizar (`"De    la   Cruz"`) | Quizá |
| H10 | Menor | Caja negra | Orden por apellido: la Ñ se ordena como N (`Ñandú` antes que `Navarro`) | Quizá |
| H11 | Menor | Caja negra | `round()` de Python redondea 3,125 a 3,12 (no 3,13) | Quizá |
| H12 | Menor | Trazabilidad | La matriz principal (sec. 2) no lista `InterfazUsuario` para RF1.x, RF2.x ni RF4.x, pero la traza inversa (sec. 4) y el código sí | Sí |
| H13 | Menor | Trazabilidad | RF3.3 está trazado a CN35, que **no** verifica el mensaje (solo lista vacía); RF4.4/RF4.5 (lo que ve el usuario) no tienen prueba de pantalla | Sí |
| H14 | Menor | Documentación | "15 clases" vs. diagrama con 21 clases; diagrama vs. código en detalles | Quizá |
| H15 | Menor | Documentación | README: "un archivo por capa" es falso para Control (4 archivos); `CLAUDE.md` con árbol de tests desactualizado; encabezado con "Dec 13, 2026 · @Sammy" | Quizá |
| H16 | Menor | Pruebas | Solo 2 de 87 pruebas pasan por la interfaz; CN46 prueba el `Enum` de Python, no el sistema | Quizá |
| H17 | Observación | Caja negra | Los segundos se ignoran: 10:00:59 se acepta y 08:10:59 es Presente | No |
| H18 | Observación | Caja negra | Nombres: se rechazan guion, apóstrofe, ç, ï, ö, À…; el mensaje "solo letras" confunde | No |
| H19 | Observación | Calidad | Conexiones SQLite sin cerrar (`ResourceWarning`), `buscar()` sin uso en la app, import sin uso en un test | No |
| H20 | Observación | Calidad | Configuración enlazada en momentos distintos (import vs. llamada); sin validación de "dos días" | No |
| H21 | Observación | Especificación | Ambigüedades de la especificación (ausentes, hora de llegada, reloj del servidor, roles) | No |
| H22 | Observación | Caja blanca | Los tests CB verifican resultados, no el camino (yo sí verifiqué que coinciden) | No |
| H23 | Observación | Documentación | `CLAUDE.md` y `docs/prompts_por_fase.md` en la entrega: preguntas de autoría | No |

---

## 4. Detalle de hallazgos

### H01 — Mayor — Interfaz — Fecha y hora por defecto congeladas
- **Descripción.** CU02 paso 2 dice: "hora de llegada (por defecto, la actual)". El código guarda la hora una sola vez en `st.session_state` cuando se abre la sesión y no la vuelve a actualizar. Si la página queda abierta, el docente pulsa **Registrar asistencia** sin tocar nada y se guarda la hora/fecha de cuando se abrió la página, no la actual. Efecto grave: un estudiante que llega a las 08:30 se guarda como **Presente 08:05** en lugar de Tardanza; el mismo problema ocurre con la fecha (sesión abierta el lunes, uso el miércoles). El filtro del historial (`hist_desde`/`hist_hasta`, últimos 30 días) tiene el mismo defecto.
- **Reproducción.** `scripts/ataque_ui.py` (secciones U3 y U3b): copia de `app.py` con el reloj simulado. Se abre la app a las 08:05 del lunes 14/12/2026, luego "pasan" 25 minutos (08:30) y se pulsa Registrar sin tocar los campos.
  - Obtenido: `Asistencia registrada: 14/12/2026 a las 08:05 — estado final: **Presente**`.
  - Esperado según CU02: hora actual 08:30 → estado final **Tardanza**.
  - Variante U3b: abierta el lunes 14/12 08:05, se usa el miércoles 16/12 08:12 → registra `14/12/2026 08:05`. El botón "Usar fecha y hora actual" sí corrige (U3c), pero nada obliga a pulsarlo.
- **Archivo:línea.** `app.py:176-177` (solo inicializa si no existe la clave), `app.py:309-313` (`_poner_fecha_hora_actual`), `app.py:233-235` (filtro del historial).
- **Corrección sugerida.** Dentro del submit del formulario, si el usuario no cambió el campo, usar `_ahora()`; o quitar el valor por defecto de sesión y usar `st.date_input("Fecha", value=_ahora().date())` / `st.time_input(..., value=_ahora().time())` (sin `key` fija), y mostrar siempre en pantalla la hora del sistema. Mínimo aceptable: mostrar un aviso "Hora cargada a las HH:MM" y pedir confirmar.

### H02 — Mayor — Interfaz / caja negra — Se puede registrar cualquier fecha y hora
- **Descripción.** RNF1.6: "No se registran asistencias fuera de la sesión de clase". La regla compara solo día de la semana y hora **tipeada**; nunca contra "hoy". Como la interfaz permite editar fecha y hora (README: "se puede mostrar cualquier caso a cualquier hora"), el control es decorativo: un domingo a las 23:00 se registra la asistencia del lunes siguiente; un lunes a las 15:00 (clase ya terminada) se registra "08:30" y sale Tardanza; se pueden crear registros dentro de 10 años.
- **Reproducción.** `ataque_ui.py` U4, U4b, U4c y `ataque_servicios.py` sección 3 (servicio): reloj simulado lunes 14/12/2026 08:12.
  - Fecha 21/12/2026 08:30 → éxito, estado Tardanza (fecha futura).
  - 14/06/2027 09:00 → éxito. 16/12/2030 08:00 → éxito.
  - Domingo 20/12 23:00, registrar 28/12 08:30 Ausente → éxito.
  - Lunes 14/12 15:00, registrar 14/12 08:30 → éxito (Tardanza).
  - Servicio directo: `2099-12-14` y `0001-01-01` (ambos lunes) 08:30 → guardados.
  - Esperado por el espíritu de RF2.5/RNF1.6: rechazo (la sesión de clase es hoy, ahora). Ambigüedad: la especificación no dice "la fecha debe ser hoy"; ver H21.
- **Archivo:línea.** `app.py:184-190` (campos editables), `sca/horario.py:71-79` (`esta_dentro` no conoce el reloj; es decisión de diseño de `CLAUDE.md` regla 1), `sca/servicios.py:119`.
- **Corrección sugerida.** (a) Decisión explícita en la especificación: "la fecha no puede ser futura" y/o "solo hoy salvo modo corrección". (b) Implementarlo **en `app.py`** (único lugar que lee el reloj): `st.date_input(..., max_value=_ahora().date())` y rechazar fecha futura con `st.error`, o un interruptor "Modo demostración" desactivado por defecto que habilita editar fecha/hora. Así no se toca la estructura de los módulos ★ (V(G) sigue en 6). Si lo deja como está, preparar la defensa (pregunta 12 de la sección 6). Nota: `seed_demo.py` carga fechas pasadas por el servicio, no sería afectado si la regla vive en la interfaz.

### H03 — Mayor — RNF1 / robustez — Excepciones de SQLite sin controlar (traceback en pantalla)
- **Descripción.** Los servicios hacen "verificar y luego insertar" (`existe()` y luego `guardar()`). Si otra instancia inserta entre las dos operaciones, la restricción de la base falla con `sqlite3.IntegrityError`, que **no** es `ErrorSCA`, y la interfaz solo atrapa `ErrorSCA`: Streamlit muestra el traceback. Igual con la base bloqueada por otro proceso (por ejemplo, `seed_demo.py` o un visor de SQLite con una transacción abierta): tras 5 s de espera, `sqlite3.OperationalError: database is locked`, incluso en lecturas.
- **Reproducción.** `scripts/ataque_integridad.py` I5 y I6; `scripts/ataque_ui2.py` UI-B.
  - I5 (dos instancias, la B inserta justo después del `existe()` de la A): `IntegrityError UNIQUE constraint failed: estudiantes.codigo` y `IntegrityError UNIQUE constraint failed: asistencias.codigo_estudiante, asistencias.fecha`. Esperado: `EstudianteDuplicado` / `AsistenciaDuplicada` con su mensaje en español.
  - UI-B: con otra conexión en `BEGIN EXCLUSIVE`, pulsar Registrar en pantalla → `a.exception = ['database is locked']`, traceback desde `app.py:128` → `persistencia.py:127`.
- **Archivo:línea.** `sca/persistencia.py:108-118` y `168-186` (`guardar`), `sca/servicios.py:57-62`, `app.py:127-132`, `app.py:200-206` y `app.py:267` (esta última llamada ni siquiera está dentro de `try`).
- **Corrección sugerida.** En `guardar()` de cada repositorio capturar `sqlite3.IntegrityError` y relanzar `EstudianteDuplicado` / `AsistenciaDuplicada` / `EstudianteNoEncontrado` según el mensaje (la base es la última defensa de RNF1.1–RNF1.3). Añadir en la interfaz un `except sqlite3.Error` (o `except Exception`) que muestre `st.error("No se pudo guardar: intente de nuevo")`. Aumentar `timeout` y/o activar `PRAGMA busy_timeout`.

### H04 — Mayor — Caja negra / RNF1 — Fila corrupta rompe la pestaña Historial
- **Descripción.** `listar_por_estudiante` convierte con `date.fromisoformat` / `time.fromisoformat` sin proteger. Una sola fila con fecha o hora inválida (la base no lo impide, ver H05) lanza `ValueError` y toda la pestaña Historial queda con traceback para ese estudiante, y también el botón de porcentaje.
- **Reproducción.** `ataque_ui2.py` UI-A: `INSERT INTO asistencias ... fecha 'hoy'` desde otra conexión; abrir la app → `ValueError: Invalid isoformat string: 'hoy'` en `persistencia.py:228` (`a.exception`).
- **Archivo:línea.** `sca/persistencia.py:226-232`.
- **Corrección sugerida.** Prevenir en la base (H05) y, al leer, capturar `ValueError` y lanzar un `ErrorSCA` ("Datos de asistencia dañados en la base") que la interfaz muestre con `st.error`.

### H05 — Mayor — Caja negra / RNF1 — El esquema no garantiza lo que declara
- **Descripción.** El docstring del módulo dice: "Las reglas de integridad (RNF1) viven en la propia base, así se cumplen aunque alguien se salte la lógica de los servicios". Probado con otra conexión: la base **acepta** (a) `codigo` NULL (en SQLite una `PRIMARY KEY` de tipo `TEXT` sin `NOT NULL` permite NULL, y hasta dos veces), (b) `codigo` vacío, (c) código `'abc'`, (d) `fecha = 'hoy'`, `hora_llegada = '25:99'`. Solo el CHECK del estado rechazó el dato inválido. RNF1.1 dice "clave primaria": la implementación cumple la letra, pero no garantiza código no nulo.
- **Reproducción.** `ataque_integridad.py` I3: `ACEPTADO por la base` para NULL (x2), `''`, `'abc'`, `'hoy'`, `'25:99'`. En I4 `listar_estudiantes` devuelve `[('', ''), ('abc','1'), (None,'X'), (None,'X2')]`. (La FK sí funciona en la conexión de la app: `test_RNF1_3_claves_foraneas_activas`; en I3 se vio que la conexión externa no la activa, por eso no se cuenta como error del sistema.)
- **Archivo:línea.** `sca/persistencia.py:72` (`codigo TEXT PRIMARY KEY`), `:83-84` (fecha/hora solo `NOT NULL`), docstring `:1-11`.
- **Corrección sugerida.** `codigo TEXT PRIMARY KEY NOT NULL CHECK (length(codigo) BETWEEN 6 AND 10 AND codigo NOT GLOB '*[^0-9]*')`; `CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')`, `CHECK (hora_llegada GLOB '[0-9][0-9]:[0-9][0-9]*')`, `CHECK (length(trim(nombres)) > 0)`. O bien suavizar el docstring y la defensa: "la base garantiza unicidad, FK y estados; el formato lo garantiza el validador".

### H06 — Menor — Caja negra — Estados no permitidos llegan al servicio
- **Descripción.** RF2.1 limita el estado a Presente, Ausente o Justificado; TARDANZA solo la asigna el sistema (comentario en `modelo.py`). La interfaz respeta eso, pero `registrar_asistencia` acepta `TARDANZA` elegido a mano (`2026-12-16 08:00 TARDANZA` → guardado como TARDANZA a las 08:00, sin tolerancia) y, con un valor que no es del enum, lanza `AttributeError` en vez de un error de negocio.
- **Reproducción.** `ataque_servicios.py` sección 3: `estado TARDANZA manual 08:00: OK TARDANZA guardado`; `estado str 'PRESENTE': !!! AttributeError: 'str' object has no attribute 'value'`; `estado None` igual. Hora tipo `datetime`: `TypeError`.
- **Archivo:línea.** `sca/servicios.py:127` (D4 solo mira PRESENTE), `sca/persistencia.py:185` (`registro.estado.value`).
- **Corrección sugerida.** Sin tocar la estructura de los ★ (V(G) debe seguir en 6): validar en un método previo (p. ej. `ValidadorAsistencia`) o en `RepositorioAsistencias.guardar`; o en la defensa justificar que el servicio es de uso interno. Es un hueco que hay que poder explicar.

### H07 — Menor — RNF1.5 — Conexión única compartida entre hilos
- **Descripción.** `_crear_servicios` está en `@st.cache_resource`, o sea **una** `BaseDatos` (una `sqlite3.Connection`, `check_same_thread=False`) para todas las sesiones del navegador; cada sesión de Streamlit corre en su propio hilo. Sin candado, escrituras concurrentes se entrelazan en la misma transacción (el `with conexion` de un hilo confirma o revierte lo del otro).
- **Reproducción.** `ataque_integridad.py` I7: 8 hilos × 40 altas → solo 60 de 320 se completaron; errores `InterfaceError: bad parameter or other API misuse`, `SystemError: error return without exception set` y `TypeError: Estudiante.__init__() missing 3 required positional arguments`. Probabilidad real en la defensa: baja (hacen falta clics casi simultáneos), pero es una debilidad técnica documentable.
- **Archivo:línea.** `sca/persistencia.py:44-58`, `app.py:316-318`.
- **Corrección sugerida.** Una conexión por llamada (`sqlite3.connect` dentro de cada método, es barato en SQLite) o un `threading.Lock` alrededor de cada transacción.

### H08 — Menor — Interfaz — El formulario no se limpia
- **Descripción.** Tras un registro correcto los campos conservan lo escrito; pulsar Registrar otra vez muestra "El código ya está registrado", lo que confunde.
- **Reproducción.** `ataque_ui.py`: tras registrar `7654321`, el campo código sigue valiendo `'7654321'`.
- **Archivo:línea.** `app.py:105` (`st.form("form_estudiante")` sin `clear_on_submit=True`).
- **Corrección sugerida.** `st.form("form_estudiante", clear_on_submit=True)` (los campos solo se limpian al enviar; si hay error, se pierden: alternativa, limpiar vía `session_state` solo en el `else:` del éxito).

### H09 — Menor — Caja negra — Espacios internos sin normalizar
- **Descripción.** Solo se hace `strip()` de los extremos. `"  José   Ñuñez "` + `"De    la   Cruz"` se guardan con los espacios internos múltiples y se muestran así en la tabla. Dos grafías del mismo nombre quedan distintas, y el límite de 50 caracteres cuenta esos espacios (`"A   B"` vale 5).
- **Reproducción.** `ataque_ui.py` U2: `Estudiante registrado: 0001234 — José   Ñuñez De    la   Cruz`; tabla `Apellidos: 'De    la   Cruz'`.
- **Archivo:línea.** `sca/servicios.py:49-51`.
- **Corrección sugerida.** `" ".join(texto.split())` antes de validar. Ambigüedad: la especificación no habla de espacios internos.

### H10 — Menor — Caja negra — Orden de la Ñ
- **Descripción.** `_clave_orden` quita todas las marcas combinantes, incluida la tilde de la Ñ (NFD), así que Ñ se ordena como N. En español la Ñ va después de la N.
- **Reproducción.** `sorted([...], key=_clave_orden)` → `['Mamani','Ñandú','Navarro','Nolasco','Núñez','Ortiz']`; esperado: `Mamani, Navarro, Nolasco, Núñez, Ñandú, Ortiz`. (RF1.4 solo dice "ordenada por apellido"; la tilde sí se ignora bien: `Álvarez` antes de `Báez`.)
- **Archivo:línea.** `sca/persistencia.py:92-96`.
- **Corrección sugerida.** Reemplazar temporalmente `ñ` por un carácter que quede entre `n` y `o` antes de la descomposición (p. ej. `texto.replace("ñ", "n~").replace("Ñ", "N~")`) o usar `locale`/`icu`.

### H11 — Menor — Caja negra — Redondeo "half-even"
- **Descripción.** RF4.1: "redondeado a 2 decimales". `round()` usa redondeo bancario sobre flotantes: 1/32 = 3,125 % → **3,12**, mientras que la calculadora de papel da 3,13. (3/32 = 9,375 → 9,38 sí coincide.) No afecta a la clasificación: no existe un caso con menos de 70 que redondee a 70 con hasta 2000 registros (buscado por fuerza bruta). Es observable en pantalla.
- **Reproducción.** 1 Presente + 31 Ausentes → `porcentaje = 3.12`.
- **Archivo:línea.** `sca/calculadora.py:91`.
- **Corrección sugerida.** `Decimal(...).quantize(Decimal("0.01"), ROUND_HALF_UP)` (mantiene V(G)). O fijar en la especificación "redondeo de Python".

### H12 — Menor — Trazabilidad — Matriz principal incompleta respecto a la traza inversa
- **Descripción.** La matriz principal (sec. 2 de `matriz_trazabilidad.md` y sec. 7 de `requerimientos.md`) solo menciona `InterfazUsuario` en RF3.3. Pero la traza inversa (sec. 4) dice que `pantalla_estudiantes()` cubre RF1.1–RF1.4, `pantalla_asistencia()` RF2.1–RF2.5 y `pantalla_historial()` RF4.1–RF4.5, y los docstrings de `app.py` también. Lo mismo con `Estudiante.nombre_completo()` (RF1.4) y `ServicioEstudiantes.buscar()` (RF2.4), que están en la inversa y en el código pero no en la fila del requerimiento. El licenciado puede preguntar "¿de qué clase depende RF4.4 (el desglose que se ve)?" y la fila responde solo `CalculadoraAsistencia`.
- **Reproducción.** Comparar `docs/matriz_trazabilidad.md` sec. 2 (filas RF1.1–RF1.4, RF2.1–RF2.5, RF4.1–RF4.5) con sec. 4 (fila InterfazUsuario). Mi script `cubre_check.py` confirmó 0 discrepancias en el sentido matriz → docstring, pero el sentido inverso (docstring → matriz) sí tiene los vacíos descritos.
- **Archivo:línea.** `docs/matriz_trazabilidad.md` sec. 2 y sec. 4; `docs/requerimientos.md` sec. 7.
- **Corrección sugerida.** Añadir `InterfazUsuario` (y `_mostrar_resultado` para RF4.4/RF4.5) a las filas RF1.x, RF2.x, RF4.x de ambas matrices, o declarar que la matriz solo traza la lógica y que la traza de la frontera está en la sec. 4.

### H13 — Menor — Trazabilidad / pruebas — RF3.3, RF4.4 y RF4.5 sin prueba de lo que ve el usuario
- **Descripción.** RF3.3 se traza a CN35 y CN51. CN35 solo verifica que el servicio devuelve `[]` (lo reconoce el propio documento). CN51 sí prueba la pantalla. RF4.4 (desglose) y RF4.5 (motivo mostrado) están trazados solo a pruebas de la calculadora; ninguna prueba abre la pantalla y pulsa "Calcular porcentaje" (yo sí lo hice: métricas `66,67 %`, `Presentes 2`, condición roja con motivo, ver U5). Tampoco hay prueba de la pantalla para el aviso de Tardanza (RF2.2) ni del mensaje de rango inválido.
- **Reproducción.** `grep AppTest tests/` → solo `test_interfaz.py` (2 tests).
- **Corrección sugerida.** Añadir 3–4 pruebas `AppTest`: calcular porcentaje (desglose y motivo), rango invertido muestra el error, Presente 08:30 muestra el aviso de tardanza, y CN para RNF2.1 con la interfaz.

### H14 — Menor — Documentación — Conteos y diagramas
- **Descripción.**
  1. La especificación y la matriz dicen "15 clases" (14 + `ErrorSCA`), pero `clases_capas.puml` y `clases_simple.puml` dibujan **21** clases: las 6 subclases de error también son cajas. Defendible ("la jerarquía cuenta como una") pero hay que decirlo.
  2. `ErrorSCA` en el diagrama no muestra `mensaje` ni `mensaje_por_defecto`, que existen en el código y son la base del manejo de errores.
  3. `RepositorioAsistencias.listar_por_estudiante(codigo, desde: date, hasta: date)` en el diagrama no marca los parámetros opcionales (`Optional[date] = None` en el código y en `ServicioAsistencia`, donde sí lo marca).
  4. La nota del diagrama dice que `HorarioClase` lee de config "el formato del código", pero ese valor lo lee `ValidadorEstudiante`.
  5. El diagrama de casos de uso no enlaza CU04 con ningún actor; es coherente con "Docente (por extensión)" de la especificación, pero conviene decirlo.
- **Verificado correcto.** Nombres de clases, métodos, parámetros y atributos del diagrama coinciden con el código (las 14 clases, todos los métodos públicos); `«include»` CU02→CU05 y `«extend»` CU04→CU03 con punto de extensión "Ver porcentaje" están en la dirección correcta; los actores y las asociaciones coinciden con la tabla de actores de la sec. 1.
- **Corrección sugerida.** Corregir 2–4 en el `.puml`; decir "15 clases + 6 subclases de error" en la especificación.

### H15 — Menor — Documentación — Contradicciones pequeñas entre documentos
- **Descripción.**
  1. README: "Hay un archivo por capa del diagrama de clases" y `sca/__init__.py` (docstring "Un archivo por capa"): la capa Control está repartida en 4 archivos (`validador`, `horario`, `calculadora`, `servicios`) y hay un quinto para `excepciones`.
  2. `CLAUDE.md` (sección Estructura) lista `tests/` con 4 archivos; hay 7 (faltan `test_interfaz.py`, `test_persistencia.py`, `test_config.py`).
  3. `docs/requerimientos.md` línea 3: `Dec 13, 2026 · @Sammy` (fecha en inglés y mención `@`, residuo de otra herramienta).
  4. README dice que la configuración no aparece "escrita en ningún otro archivo": hay valores a mano en `app.py:235` (`timedelta(days=30)`, rango por defecto del filtro) y `app.py:190` (`step=timedelta(minutes=1)`). Son de interfaz, no de la especificación; solo precisar la frase.
- **Corrección sugerida.** Ajustar las frases; es trabajo de 10 minutos.

### H16 — Menor — Pruebas — Alcance de las pruebas de caja negra
- **Descripción.** (a) CN46 ("RNF1.4: estado fuera de la lista falla") solo comprueba que `EstadoAsistencia("TARDE")` lanza `ValueError`, que es comportamiento de `Enum` de Python, no del sistema; el CHECK real está en `test_persistencia`. No hay prueba de que el servicio rechace un estado inválido (por eso H06 pasa inadvertido). (b) CN48 usa domingo 23:00: el rechazo de asistencia se debe también al día, así que no aísla "la hora"; mejor un lunes 23:00. (c) Ninguna prueba cubre H01–H05 ni la concurrencia. (d) Los 50 CN de servicio no pasan por validación de caracteres Unicode, inyección SQL ni espacios (yo sí: `ataque_servicios.py`).
- **Corrección sugerida.** Ver H13; agregar CN para "solo espacios", "dígitos Unicode (`١٢٣`, `１２３`, `²`)" (el código los rechaza bien, falta que la prueba lo diga) y payloads SQL (también rechazados bien).

### H17 — Observación — Caja negra — Segundos
- **Descripción.** `HorarioClase` trunca a minutos: 07:59:59 se rechaza, pero `10:00:59` se acepta como "dentro" y `08:10:59` queda **Presente** (la especificación dice "posterior a 08:10"). Se guarda con segundos (`hora=10:00:59`) aunque la pantalla muestra `10:00`. La interfaz solo entrega minutos (`step=1 min`), por eso no se puede provocar desde la pantalla. Documentado en el docstring ("se ignoran los segundos"). Ambiguo, no error.
- **Reproducción.** `ataque_servicios.py` sección 3.
- **Archivo:línea.** `sca/horario.py:31-33`, `:71-90`.

### H18 — Observación — Caja negra — Alcance de caracteres en nombres
- **Descripción.** La especificación pide "letras (con tildes y ñ) y espacios". Se cumple al pie de la letra: acepta `Á É Í Ó Ú Ü Ñ` y minúsculas; rechaza guion (`María-José`), apóstrofe (`O'Brien`, `O’Brien`), punto (`Jr.`), `ç`, `ï`, `ö`, `ê`, `À`, `ª`. Críticas: (1) el mensaje "solo puede contener letras y espacios" es engañoso para `François`/`Garçon` (son letras); (2) apellidos compuestos con guion existen en Bolivia. Verificado correcto: emoji, control (`\x07`, `\x00`, tab), NBSP, cirílico, dígitos árabes/fullwidth/superíndice en código, `+`, `-`, `1e6`, saltos de línea: todo rechazado con `DatosInvalidos` y mensaje que indica el campo. Código con ceros a la izquierda `0000123` se guarda como texto sin perder los ceros (correcto).
- **Archivo:línea.** `sca/validador.py:16`.
- **Sugerencia.** Si se desea, `[^\W\d_]` + `-'` y cambiar el texto del mensaje; o aclararlo en la especificación.

### H19 — Observación — Calidad — Recursos y código muerto
- Con `python -X dev -m pytest` aparecen `ResourceWarning: unclosed database` (la app y `test_interfaz.py` no cierran la conexión cacheada). En Windows podría bloquear el borrado del archivo temporal.
- `ServicioEstudiantes.buscar()` no la usa ninguna pantalla (vulture 60 %); está en el diagrama y la usa CN01, defendible.
- `tests/test_persistencia.py:13`: import `RepositorioAsistencias` sin uso (pyflakes).

### H20 — Observación — Calidad — Configuración
- `HorarioClase.__init__` y `CalculadoraAsistencia.__init__` toman `config.*` como valor por defecto **al importar** (`sca/horario.py:46-49`, `sca/calculadora.py:30-33`), mientras que `ValidadorEstudiante` lee `config.*` **al llamar** (`sca/validador.py:36,53`). Si algo cambiara `config` en caliente, el comportamiento sería mixto. `config.DIAS_CLASE` es una lista mutable usada como valor por defecto (no se muta). No se valida que `DIAS_CLASE` tenga exactamente 2 días ni que `HORA_INICIO < HORA_FIN` (la especificación dice "dos días por semana").

### H21 — Observación — Especificación — Ambigüedades (no son errores)
1. **¿Fecha = hoy?** RF2.5 solo habla de día de clase y 08:00–10:00 (ver H02).
2. **Ausentes.** Un estudiante Ausente/Justificado solo puede registrarse dentro de la ventana (RF2.5 se aplica a todo registro) y se le pide "hora de llegada". Si el docente se olvida, no hay forma de corregir después de las 10:00. Probado: `AUSENTE 18:00 → FueraDeHorario`.
3. **Segundos** (H17).
4. **Reloj.** `_ahora()` usa la hora del servidor; en una nube en UTC sería 4 h distinta de La Paz.
5. **Roles.** No hay inicio de sesión (fuera de alcance), así que "Docente / Administrador" son solo etiquetas: cualquiera usa todo.
6. **Mensajes de error genéricos:** `FueraDeHorario` no distingue día/hora ni muestra el horario; solo se informa el primer error de validación (si código y nombre fallan, se ve solo "Código…").
7. **Historial/porcentaje de un código inexistente** devuelve vacío / "Sin registros" sin error (a nivel de servicio; la interfaz usa un selector y no lo permite).

### H22 — Observación — Caja blanca — Los tests CB comprueban resultado, no camino
Un test como `CB_R4` pasa si el resultado es AUSENTE, aunque el camino interno fuera otro. **Lo verifiqué yo** con una traza de líneas (`scripts/trazar_caminos.py`, salida en `salidas/trazar_caminos.txt`): los 14 tests recorren exactamente los nodos que `docs/mccabe.md` les asigna (ejemplo: CB_R6 → 1,3,5,7,8,9,10; CB_C8 → 1,3,4,(5,6,4)×10,(5,7,9,11,4)×4,12,13,14,18). No es error; es una mejora (comentar o instrumentar el camino).

### H23 — Observación — Documentación — Archivos de proceso
`CLAUDE.md` y `docs/prompts_por_fase.md` (con textos como "Explícame… tengo que defenderlo") están en la entrega, y `.gitignore` los deja comentados (`#CLAUDE.md`). Un docente puede preguntar por el proceso de desarrollo y por qué decisiones son suyas. Recomendación honesta: estar en condiciones de explicar cada línea y cada decisión de diseño (la sección 6 ayuda); decidir si esos dos archivos forman parte de lo que se desea entregar.

---

## 5. Lo que está bien hecho (solo lo verificado)

- **Trazabilidad completa y consistente.** Los 26 requerimientos de la especificación están en la matriz; `scripts/matriz_check.py` cruzó los IDs de los 84 nombres de test contra las columnas CN/CB/Otras: **0 discrepancias** en ambos sentidos. `scripts/cubre_check.py`: todo método de la columna "Método" tiene en su docstring el `Cubre:` del requerimiento (0 discrepancias).
- **McCabe correcto y exacto.** Los bloques de código de `docs/mccabe.md` coinciden **línea por línea** con `servicios.py` y `calculadora.py` (0 diferencias en 2 archivos). N=11/E=15/P=5 y N=19/E=25/P=7 correctos; V(G)=6 y 8 por las tres fórmulas; mi cálculo del rango sobre las 15 y 25 aristas da 6 y 8 (`mccabe_rank.py`); el determinante 8×8 de la sec. 2.8 es realmente **3** como dice el documento; el "camino imposible" de la sec. 2.6 es realmente imposible (lista no vacía ⇒ ≥1 vuelta) y su reemplazo (2 vueltas) aporta el rango que faltaba (sin él el rango baja a 7). Los 14 caminos son posibles y cada test recorre el suyo (traza de líneas).
- **Estructura de los módulos ★** cumple `CLAUDE.md`: cada `if` con una condición, sin `and`/`or`, sin comprensiones, comentarios `# D1…# D7`.
- **Reglas de negocio.** Límites 07:59/08:00/08:10/08:11/10:00/10:01, lunes/miércoles/martes, 66,67/69,99/70,00, 3 vs 4 faltas, tardanza y justificada que no son falta: todos correctos por servicio y por interfaz. Rango invertido, `desde = hasta`, solo "desde", solo "hasta", sin registros: correcto. El porcentaje usa exactamente los registros consultados (62,50 % sin filtro vs 66,67 % con rango, verificado en pantalla).
- **Inyección SQL.** Todas las consultas están parametrizadas (`?`), incluida la que construye el filtro dinámico del historial (solo concatena `AND fecha >= ?`, nunca valores). Payloads `' OR '1'='1`, `"; DROP TABLE estudiantes; --`, `' UNION SELECT …`, `x'); DELETE …` en código, nombres, apellidos y código de asistencia/historial: rechazados por el validador o tratados como texto sin efecto; las tablas siguieron intactas. La inyección por fechas no es posible porque son objetos `date`.
- **Validación de formato.** Dígitos Unicode (árabes, fullwidth, `²`), signos, `1e6`, saltos de línea, NUL, emojis, control: todo rechazado con mensaje que indica el campo. 50/51 caracteres, 2/1, 6/10/11 dígitos: correctos. Espacios solos: "es obligatorio".
- **Integridad (RNF1) con la conexión de la app.** UNIQUE, FK (con `PRAGMA foreign_keys = ON`), CHECK del estado, transacciones con `with conexion`; persistencia tras reiniciar y creación automática de la base y de la carpeta `data/` (RNF2.3: la app arrancó sin base y la creó sin excepciones).
- **Disponibilidad.** Domingo 23:00 simulado en la interfaz: registrar estudiante funciona; la pantalla no restringe nada salvo el registro de asistencia.
- **Demostración.** `seed_demo.py` reproduce la tabla del README, es idempotente, pasa por los servicios. La interfaz es clara, con mensajes en español, colores por condición y aviso de Tardanza.
- **Sin errores graves en el camino feliz.** Con base normal y un solo usuario, ningún ataque de entrada produjo excepción no controlada desde la interfaz.

---

## 6. Preguntas del licenciado (caja blanca y arquitectura) con respuesta modelo

**P1. ¿Qué es la complejidad ciclomática y cómo la calculó para `registrar_asistencia()`?**
Es una medida del número de caminos linealmente independientes del grafo de flujo. Con las tres fórmulas: E − N + 2 = 15 − 11 + 2 = 6; P + 1 = 5 + 1 = 6 (decisiones D1…D5: estudiante existe, dentro de horario, duplicado, es PRESENTE, es tardanza); regiones: 5 cerradas + 1 exterior = 6. Radon da `B (6)`. En `calcular_porcentaje()` son 25 − 19 + 2 = 8, 7 + 1 = 8 y 7 + 1 regiones.

**P2. ¿Por qué cuenta el `for` y los `elif` como decisiones?**
Porque cada uno bifurca el flujo: el `for` decide "¿queda otro registro?" (D2) y cada `elif` es una decisión nueva (D4, D5). Por eso el método tiene 7 nodos predicado. Y por eso se escribió cada `if` con una sola condición: un `and`/`or` sumaría decisiones ocultas y el cálculo a mano no coincidiría con radon.

**P3. ¿Cómo sabe que los 6 (u 8) caminos son *independientes*?**
Cada camino agrega al menos una arista que los demás no tenían (registro: 1→2, 3→4, 5→6, 7→10, 7→8 con 8→10, 8→9). En el módulo 2 los caminos 3 y 7 no traen aristas nuevas, solo repiten ciclos; por eso armé la matriz con las aristas que distinguen las salidas, y su determinante es 3 ≠ 0, lo que prueba rango 8 = V(G). Sin el camino 3 el rango baja a 7.

**P4. ¿Por qué descartó el camino 1-3-4-12-13-…? ¿No es un camino del grafo?**
Es un camino del grafo pero no es ejecutable: para llegar al nodo 3, D1 tiene que ser falsa (lista con ≥ 1 registro), y entonces el `for` da al menos una vuelta, así que D2 es verdadera en su primera evaluación. Lo reemplacé por un camino con **dos** vueltas (`[P, P]`, test CB_C3), que sí es posible y aporta la independencia que faltaba.

**P5. ¿Cómo garantiza que cada test recorre su camino?**
Cada test escoge datos cuyo resultado solo puede salir por ese camino (p. ej. AUSENTE a las 08:30 ⇒ D4 falsa ⇒ CB_R4) y la cobertura de ramas de los dos métodos es 100 % usando solo los 14 tests CB (`cobertura_caja_blanca.txt`: ninguna línea de los ★ en "Missing"). *(Modelo para ser honesta:)* los tests miden resultado; el camino lo comprobé además con una traza de líneas.

**P6. ¿Cuál es la diferencia entre cobertura de sentencias, de ramas y de caminos? ¿Cuál obtuvo?**
Sentencias: cada línea se ejecuta; ramas: cada salida V y F de cada decisión; caminos: toda combinación (con bucles es infinito). Obtuve 100 % de **ramas** en `sca/` (54 ramas) con `--cov-branch`. Los caminos independientes (V(G)) son el mínimo que garantiza cubrir ramas y sentencias.

**P7. `esta_dentro()` tiene un `and`. ¿Por qué no sube la complejidad de `registrar_asistencia()`?**
Porque V(G) se calcula por método y la llamada a `esta_dentro()` es una sentencia dentro del nodo D2. `esta_dentro()` tiene su propia complejidad (radon: A 2). Está bien aislar esa decisión en la clase `HorarioClase` (CU05), y así `registrar_asistencia` conserva V(G) = 6.

**P8. Explique la arquitectura en capas.**
Frontera (`InterfazUsuario`, `app.py`, Streamlit) → Control (`ServicioEstudiantes`, `ServicioAsistencia`, `CalculadoraAsistencia`, `HorarioClase`, `ValidadorEstudiante`) → Persistencia (`BaseDatos`, `RepositorioEstudiantes`, `RepositorioAsistencias`), con las Entidades (`Estudiante`, `RegistroAsistencia`, enumeraciones, `ResultadoAsistencia`) compartidas y la jerarquía `ErrorSCA`. Cada capa solo conoce a la de abajo; la lógica nunca lee el reloj (solo `app.py` usa `datetime.now()`), y los servicios reciben sus dependencias por el constructor (inyección de dependencias), de modo que las pruebas usan `BaseDatos(":memory:")` y horas simuladas.

**P9. ¿Qué actores hay y qué casos de uso ejecuta cada uno?**
Administrador: CU01 Registrar estudiante y CU03 Consultar historial. Docente: CU02 Registrar asistencia, CU03, y CU04 Calcular porcentaje por extensión de CU03. CU05 Validar horario no tiene actor: lo incluye CU02.

**P10. ¿Qué diferencia hay entre `«include»` y `«extend»` y dónde los usa?**
`«include»` es obligatorio y siempre ocurre: CU02 siempre ejecuta CU05 (no se puede registrar sin validar el horario). `«extend»` es opcional y condicional: CU04 extiende a CU03 solo si el docente pulsa "Calcular porcentaje" (punto de extensión "Ver porcentaje"). La flecha del extend va de la extensión (CU04) al caso base (CU03); la del include va del base (CU02) al incluido (CU05).

**P11. ¿Para qué usa pytest, pytest-cov, radon, Streamlit y SQLite?**
pytest: ejecuta las 87 pruebas (nombres con ID: `test_CN21_RF2_2_…`). pytest-cov con `--cov-branch`: mide cobertura de ramas. radon (`radon cc sca -s -a`): calcula V(G) para contrastar con mi cálculo a mano. Streamlit: interfaz web en Python, probada sin navegador con `streamlit.testing.v1.AppTest`. SQLite: base local en archivo (sin servidor ni internet, RNF2.2), con PRIMARY KEY, UNIQUE, FOREIGN KEY y CHECK.

**P12. ¿Por qué la interfaz deja editar fecha y hora? ¿No rompe RNF1.6?** *(pregunta de H02)*
Respuesta honesta: es una decisión de demostración, documentada en el README, para poder mostrar cualquier caso (08:11, 07:59) sin esperar a la clase. La regla RF2.5 sigue aplicada en el servicio, que es lo que prueban CN25–CN29. Reconozco que en un uso real hay que impedir fechas futuras y fijar la hora a la del reloj: lo implementaría en `app.py` (`max_value=hoy`, hora de solo lectura salvo "modo demostración"), sin tocar `registrar_asistencia`.

**P13. ¿Qué hace la base si dos personas registran el mismo código a la vez?**
La PRIMARY KEY lo impide (`IntegrityError`), nada queda guardado a medias porque cada escritura va en `with conexion` (commit o rollback, RNF1.5). Hoy ese error no se traduce a un mensaje en español en la interfaz; mejoraría `guardar()` para convertirlo en `EstudianteDuplicado` (H03).

**P14. ¿Por qué `PRAGMA foreign_keys = ON` y por qué en `conectar()`?**
SQLite trae las claves foráneas apagadas y es por conexión; si no se activa, `REFERENCES estudiantes(codigo)` se ignora (RNF1.3). Se activa al abrir la única conexión; lo prueba `test_RNF1_3_claves_foraneas_activas`.

**P15. ¿Qué pruebas de caja negra usó y por qué? ¿Qué es partición de equivalencia y valor límite?**
Partición de equivalencia: dividir las entradas en clases que el sistema trata igual y probar un representante (código solo dígitos / con letras / vacío). Valor límite: probar el borde y su vecino: 5/6/10/11 dígitos, 1/2/50/51 caracteres, 07:59/08:00/10:00/10:01, 08:10/08:11, 69,99/70,00, 3/4 faltas. Las pruebas se diseñan desde los criterios de aceptación de la especificación, sin mirar el código.

**P16. 69,99 % vs 70,00 %: ¿cómo evita errores de coma flotante?**
Calcula `asistencia * 100 / total` (multiplica antes de dividir) y redondea a 2 decimales; con 7 de 10 da exactamente 70,0. CN41 usa 5000 registros (1999 P + 3001 T) para obtener 69,99 sin ambigüedad. Limitación conocida: `round()` es "half-even" (1/32 = 3,125 → 3,12), aunque no cambia ninguna clasificación (H11).

**P17. ¿Cómo se traza un requerimiento hasta su prueba? Ejemplo con RF2.2.**
RF2.2 (tardanza) → CU02 → clases `HorarioClase` y `ServicioAsistencia` → métodos `es_tardanza()` y `registrar_asistencia()` ★ (decisión D5) → pruebas CN20 (08:10 Presente), CN21 (08:11 Tardanza), CN27 (10:00 Tardanza) y CB_R6 (camino 6). Y en el código, el docstring `Cubre: RF2.2` de ambos métodos.

**P18. ¿Qué pasa si se borra la base o se abre la aplicación sin internet?**
RNF2.3: `BaseDatos` crea la carpeta `data/`, el archivo y las tablas si no existen (probado: CN50 y mi arranque en una copia sin base: sin excepciones). RNF2.2: todo es local; CN49 bloquea los sockets y el flujo completo funciona.

**P19. ¿Qué limitaciones reconoce?** *(la mejor respuesta es adelantarse)*
Fecha/hora editables y por defecto congeladas (H01/H02), errores de SQLite no traducidos (H03), una conexión compartida entre hilos (H07), restricciones de formato solo en el validador y no en la base (H05), y que los segundos se ignoran (H17). Conoce y propone la corrección de cada uno.

---

## 7. Anexo — comandos y salidas (recortadas)

Entorno: `python3 -m venv /home/claude/revision/venv` + `pip install -r requirements.txt`: instaló streamlit 1.68.0, pytest 9.2.0, pytest-cov 7.1.0, radon 6.0.1 sin sustituciones. Las pruebas se ejecutaron sobre una copia (`/home/claude/revision/work`); el proyecto original no se modificó (se borraron los `__pycache__`/`.pytest_cache` que mis comandos generaron en él).

**A1. Pruebas y cobertura**
```
$ python -m pytest -q                -> 87 passed
$ python -m pytest --cov=sca --cov-branch --cov-report=term-missing -q
TOTAL  271  0  54  0  100%        87 passed
$ python -m pytest tests/test_caja_blanca_registro.py tests/test_caja_blanca_calculo.py --cov=sca --cov-branch ...
TOTAL  271  44  54  5  81%        14 passed
(JSON por función) registrar_asistencia: 12/12 líneas, 10/10 ramas; calcular_porcentaje: 26/26 líneas, 14/14 ramas
$ radon cc sca -s -a
M 100:4 ServicioAsistencia.registrar_asistencia - B (6)
M 45:4 CalculadoraAsistencia.calcular_porcentaje - B (8)
Average complexity: A (2.173076923076923)
```

**A2. McCabe — `scripts/mccabe_rank.py`**
```
M1 E 15 N 11 V=E-N+2 6 rango 6
M2 E 25 N 19 V= 8 rango 25-dim 8
det 8x8 = 3
rango sin camino 3: 7
```

**A3. Camino real de cada test CB — `scripts/trazar_caminos.py`**
```
CB_R1 [1, 2]                      CB_R4 [1, 3, 5, 7, 10]
CB_R2 [1, 3, 4]                   CB_R5 [1, 3, 5, 7, 8, 10]
CB_R3 [... 1, 3, 5, 6]            CB_R6 [1, 3, 5, 7, 8, 9, 10]
CB_C1 [1, 2]   CB_C2 [1,3,4,5,6,4,12,13,15,17,18]   CB_C3 (2 vueltas P)   CB_C4 [..5,7,8,4,12,13,15,16,18]
CB_C5 [..5,7,9,10,4,..17,18]   CB_C6 [..5,7,9,11,4,..16,18]   CB_C7 (7P+3A, ..15,17)   CB_C8 (10P+4A, ..13,14,18)
```

**A4. H01 — hora congelada (`ataque_ui.py` U3)**
```
defecto: 2026-12-14 08:05:00     (abierta 08:05; se ejecuta a las 08:30 reales)
-> Asistencia registrada: 14/12/2026 a las 08:05 — estado final: **Presente**   (esperado: 08:30, Tardanza)
```

**A5. H02 — fechas y horas arbitrarias (`ataque_ui.py` U4/U4b/U4c)**
```
21/12/2026 08:30 (hoy 14/12 08:12) -> éxito, Tardanza
14/06/2027 09:00 -> éxito          16/12/2030 08:00 -> éxito
Domingo 23:00, registrar 28/12 08:30 Ausente -> éxito
Lunes 15:00, registrar 14/12 08:30 -> éxito (Tardanza)
```

**A6. H03/H04/H05 (`ataque_integridad.py`, `ataque_ui2.py`)**
```
codigo NULL (x2) / '' / 'abc' / fecha 'hoy' / hora '25:99': ACEPTADO por la base
estado 'TARDE': rechazado: IntegrityError CHECK constraint failed
historial 'hoy' -> ValueError Invalid isoformat string: 'hoy'
TOCTOU: IntegrityError UNIQUE constraint failed: estudiantes.codigo / asistencias.codigo_estudiante, asistencias.fecha
BD bloqueada: OperationalError database is locked (tras 5.0 s)   -> UI: a.exception = ['database is locked']
8 hilos x 40 altas: 60/320 OK; InterfaceError, SystemError, TypeError
```

**A7. Entradas del formulario (`ataque_servicios.py` / `ataque_ui.py`)**
```
vacío / solo espacios      -> Código: es obligatorio
'123 456', '+123456', '-123456', '1e66666', '١٢٣٤٥٦٧', '１２３４５６７', '12345²7' -> Código: solo puede contener dígitos (0-9)
'0000123' -> guardado '0000123'    '1234567\n' / '  1234567  ' -> guardado '1234567'
nombres: guion, ', ’, Jr., \x07, \t, 😀, NBSP, ç, ª, cirílico -> Nombres/Apellidos: solo puede contener letras y espacios
'A'*50 ok; 'A'*51 -> Nombres: debe tener entre 2 y 50 caracteres
'  José   Ñuñez ' -> guardado 'José   Ñuñez' (espacios internos intactos)
SQL: ' OR '1'='1 | "; DROP TABLE estudiantes; -- | ' UNION SELECT ... | x'); DELETE ... -> sin efecto; tablas intactas
```

**A8. Límites de horario (servicio, lunes 14/12/2026)**
```
07:59:00 FueraDeHorario | 07:59:59 FueraDeHorario | 08:00 PRESENTE | 08:10 PRESENTE | 08:10:59 PRESENTE
08:11 TARDANZA | 10:00 TARDANZA | 10:00:59 TARDANZA (guardado) | 10:01 FueraDeHorario | martes 09:00 FueraDeHorario
duplicado -> AsistenciaDuplicada | código inexistente -> EstudianteNoEncontrado
```

**A9. Historial/porcentaje (servicio e interfaz)**
```
rango invertido -> RangoFechasInvalido (UI: error rojo, sin botón de porcentaje)
desde=hasta -> 1 registro | sin registros -> 'Sin registros en el período'
P2 A1 -> 66,67 % No alcanza | P7 A3 -> 70,00 % Regular | P6 T2 A2 -> 70,00 % Regular
P1999 T3001 -> 69,99 % No alcanza | P10 A4 -> 71,43 % Supera el máximo de faltas | P9 A3 -> 75 % Regular
UI sin filtro: 62,50 % (4 reg.); con rango 1/12–14/12: 66,67 % (3 reg.)
```

**A10. Trazabilidad — `matriz_check.py`, `cubre_check.py`**
```
problemas: 0     (26 requerimientos en spec; 26 en matriz)
total discrepancias: 0
```

**A11. Otros**
```
$ vulture app.py sca seed_demo.py     -> sca/servicios.py:71 unused method 'buscar' (60%)
$ pyflakes ...                        -> tests/test_persistencia.py:13 import sin uso
$ python seed_demo.py                 -> tabla idéntica al README; 2.ª corrida idempotente
$ streamlit run app.py --server.headless true  -> /_stcore/health = ok
$ python -X dev -m pytest             -> ResourceWarning: unclosed database
```

Scripts (todos en `/home/claude/revision/scripts/`): `ataque_servicios.py`, `ataque_ui.py`, `ataque_ui2.py`, `ataque_integridad.py`, `mccabe_rank.py`, `trazar_caminos.py`, `matriz_check.py`, `cubre_check.py`; salidas completas en `scripts/salidas/`.
