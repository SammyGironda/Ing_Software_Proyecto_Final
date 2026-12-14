# Sistema de Control de Asistencia (SCA)

Proyecto final del Taller de Ingeniería de Software (práctica de QSA). Trabajo individual.
Se califica así: 40 % trazabilidad (requerimientos → casos de uso → clases), 30 % presentación
del software, 30 % pruebas de caja negra y de caja blanca con complejidad ciclomática de McCabe.

La especificación completa está en `docs/requerimientos.md` y los diagramas en `docs/diagramas/`.
Léelos antes de planificar una fase. Si algo del código contradice esos documentos, avísame
en vez de decidir por tu cuenta.

## Stack

- Python 3.10 o superior, con entorno virtual en `.venv`
- SQLite (`sqlite3` de la biblioteca estándar) para la persistencia
- Streamlit para la interfaz (`app.py`)
- pytest, pytest-cov (cobertura de ramas) y radon (complejidad ciclomática)

## Comandos

- Pruebas: `python -m pytest -v`
- Cobertura: `python -m pytest --cov=sca --cov-branch --cov-report=term-missing`
- McCabe: `radon cc sca -s -a`
- Aplicación: `streamlit run app.py`

## Estructura (una capa del diagrama de clases por archivo)

```
config.py            TODOS los parámetros configurables (único lugar con valores)
app.py               InterfazUsuario (frontera, Streamlit)
sca/modelo.py        Estudiante, RegistroAsistencia, EstadoAsistencia, ResultadoAsistencia, CondicionAsistencia
sca/excepciones.py   ErrorSCA y subclases
sca/validador.py     ValidadorEstudiante
sca/horario.py       HorarioClase
sca/calculadora.py   CalculadoraAsistencia      ★ McCabe
sca/servicios.py     ServicioEstudiantes, ServicioAsistencia  ★ McCabe
sca/persistencia.py  BaseDatos, RepositorioEstudiantes, RepositorioAsistencias
tests/               conftest.py, test_caja_negra.py, test_caja_blanca_registro.py, test_caja_blanca_calculo.py
docs/                requerimientos, diagramas, McCabe y evidencias
```

Los nombres de clases, métodos y atributos son los de `docs/diagramas/clases_capas.puml`.
No agregues ni renombres clases o métodos públicos sin preguntarme: rompería la trazabilidad.

## config.py (debe ser fácil de encontrar y modificar)

Constantes con un comentario que explique cada una:

- `DIAS_CLASE = ["lunes", "miercoles"]` — nombres de días en minúscula y sin tilde; cualquier día de la semana
- `HORA_INICIO_CLASE = time(8, 0)`, `HORA_FIN_CLASE = time(10, 0)` — ambos extremos incluidos
- `TOLERANCIA_MINUTOS = 10` — desde 08:11 es tardanza
- `PESO_TARDANZA = 0.5`, `PESO_JUSTIFICADA = 1.0`
- `UMBRAL_MINIMO = 70.0` — 70,00 % ya es Regular
- `MAX_FALTAS = 3` — con la 4.ª ausencia sin justificar, No alcanza el mínimo
- `CODIGO_MIN_DIGITOS = 6`, `CODIGO_MAX_DIGITOS = 10`
- `NOMBRE_MIN = 2`, `NOMBRE_MAX = 50` — letras (con tildes y ñ) y espacios
- `HORARIO_ACADEMICO` — solo informativo (lunes a sábado, 07:00–22:00, RNF2.1); NO bloquea nada
- `RUTA_BD = "data/asistencia.db"`

Ningún otro archivo puede tener estos valores escritos a mano.

## Decisiones tomadas

Ya están reflejadas en los dos diagramas de clases.

1. `CalculadoraAsistencia.umbral_minimo` (no `umbral_riesgo`), igual que `UMBRAL_MINIMO`.
2. `CalculadoraAsistencia` tiene el atributo `peso_justificada` (de `PESO_JUSTIFICADA`), igual que `peso_tardanza`.
3. `HorarioClase` convierte en su constructor los nombres de `DIAS_CLASE` a números (0 = lunes … 6 = domingo),
   así que `dias_clase` es `list[int]`. Un nombre inválido lanza `ValueError` con un mensaje claro.

## Reglas de diseño

1. **La lógica nunca lee el reloj.** Fecha y hora entran como parámetros; solo `app.py` usa `datetime.now()`.
   Así las pruebas simulan cualquier hora (07:59, 10:01, 23:00).
2. **Inyección de dependencias.** Los servicios reciben repositorios, horario y calculadora en el constructor.
   Las pruebas usan `BaseDatos(":memory:")` con una sola conexión compartida.
3. **Integridad en la base (RNF1):** PRIMARY KEY en el código del estudiante, UNIQUE(codigo_estudiante, fecha),
   FOREIGN KEY hacia estudiantes (activar `PRAGMA foreign_keys = ON` en cada conexión), CHECK del estado,
   y cada escritura dentro de una transacción. Si el archivo de la base no existe, se crea con su esquema (RNF2.3).
4. **Solo el registro de asistencia valida el horario** (RF2.5). Registrar estudiantes, consultar historial
   y calcular porcentaje funcionan a cualquier hora (RNF2.1).
5. **Trazabilidad en el código.** Cada clase y método público lleva en su docstring los IDs que cubre
   (por ejemplo: `Cubre: RF2.3, RNF1.2`). Docstrings y comentarios en español.
6. Errores de negocio = subclases de `ErrorSCA` con mensajes en español para mostrar en la interfaz.

## Los dos módulos de McCabe (★) — estructura obligatoria

En estos dos métodos: cada `if`/`elif` con UNA sola condición, sin `and`/`or`, sin operador ternario,
sin comprensiones y sin decisiones escondidas en funciones auxiliares nuevas. Radon debe dar exactamente
el V(G) indicado. Encima de cada decisión, un comentario con su número (`# D1`, `# D2`, ...).

`ServicioAsistencia.registrar_asistencia(codigo, fecha, hora_llegada, estado)` → V(G) = 6
- D1 estudiante no existe → `EstudianteNoEncontrado` (RF2.4)
- D2 no está dentro del horario de clase → `FueraDeHorario` (RF2.5)
- D3 ya existe registro ese día → `AsistenciaDuplicada` (RF2.3)
- D4 el estado es PRESENTE → D5 si es tardanza, el estado pasa a TARDANZA (RF2.2)
- guarda y devuelve el registro (RF2.1)

`CalculadoraAsistencia.calcular_porcentaje(registros)` → V(G) = 8
- D1 sin registros → 0 %, SIN_REGISTROS (RF4.2)
- D2 bucle `for` sobre los registros; dentro: D3 PRESENTE, D4 TARDANZA (`elif`), D5 JUSTIFICADO (`elif`),
  `else` cuenta una ausencia (RF4.4)
- porcentaje = (presentes + PESO_JUSTIFICADA × justificados + PESO_TARDANZA × tardanzas) / total × 100,
  redondeado a 2 decimales (RF4.1)
- D6 ausencias > MAX_FALTAS → NO_ALCANZA_MINIMO, motivo "Supera el máximo de faltas" (RF4.5)
- D7 (`elif`) porcentaje < UMBRAL_MINIMO → NO_ALCANZA_MINIMO, motivo "Porcentaje bajo el mínimo" (RF4.3)
- `else` → REGULAR

## Pruebas

- Nombres con ID y requerimiento: `test_CN07_RF2_3_registro_duplicado_se_rechaza`, `test_CB_R3_...`, `test_CB_C5_...`
- Caja negra (CN): partición de equivalencia y valores límite, a partir de los criterios de aceptación.
- Caja blanca (CB): un test por camino independiente de cada módulo ★ (6 para registro, 8 para cálculo).
- Meta: todas las pruebas en verde y 100 % de cobertura de ramas en los dos métodos ★.

## Forma de trabajo

- Trabajamos por fases (ver `docs/prompts_por_fase.md`). Haz solo la fase pedida y detente.
- Al terminar una fase: corre las pruebas, muéstrame el resultado y propón el mensaje de commit.
- Explícame en español, con palabras simples, lo que hiciste: tengo que defenderlo en la presentación.
