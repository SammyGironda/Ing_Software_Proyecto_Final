# Sistema de Control de Asistencia (SCA)

Aplicación para una materia que se dicta dos días por semana. Hace tres cosas:

- Registra estudiantes.
- Registra la asistencia de cada clase y marca sola la tardanza.
- Justifica faltas (certificado médico, permiso) en cualquier momento, también fuera del horario de clase.
- Lleva la lista de clases pasadas: cada fecha en la que se registró la asistencia de al menos un estudiante.
- Muestra el historial de cada estudiante con su porcentaje de asistencia calculado sobre las clases pasadas
  (una clase sin registro del estudiante cuenta como ausencia) y su condición: Regular, No alcanza el mínimo o
  Sin registros (cuando todavía no hubo clases).

Es el proyecto final, individual, de QSA del Taller de Ingeniería de Software. Está hecho en Python, con
SQLite para los datos y Streamlit para la interfaz.

**Alcance.** Una materia y un paralelo. No incluye inicio de sesión, varias materias, reportes impresos ni
notificaciones. La especificación completa está en [`docs/requerimientos.md`](docs/requerimientos.md).

## Resultados

| Verificación | Resultado | Evidencia |
| --- | --- | --- |
| Pruebas | 161 ejecuciones en verde (137 funciones): 102 de caja negra (89 casos, CN01–CN89), 14 de caja blanca, 43 de persistencia y 2 de configuración | [`docs/evidencias/pytest.txt`](docs/evidencias/pytest.txt) |
| Trazabilidad | Los 29 requerimientos (20 RF y 9 RNF) llegan a un caso de uso, una clase, un método y al menos una prueba. El cruce documentos ↔ nombres de las pruebas se verifica solo: **0 discrepancias** | [`docs/matriz_trazabilidad.md`](docs/matriz_trazabilidad.md), [`docs/evidencias/trazabilidad.txt`](docs/evidencias/trazabilidad.txt) |
| McCabe | `registrar_asistencia()`: V(G) = 6. `calcular_porcentaje()`: V(G) = 8. Radon da lo mismo que el cálculo a mano; el paquete `sca/` tiene 66 bloques con promedio A (2,44) y `justificar_falta()` da 6 sin ser módulo ★ | [`docs/mccabe.md`](docs/mccabe.md), [`docs/evidencias/radon.txt`](docs/evidencias/radon.txt) |
| Cobertura de ramas | 100 % en `sca/`. Los dos métodos ★ llegan al 100 % solo con las pruebas de caja blanca | [`docs/evidencias/cobertura.txt`](docs/evidencias/cobertura.txt), [`docs/evidencias/cobertura_caja_blanca.txt`](docs/evidencias/cobertura_caja_blanca.txt) |

## Requisitos

- Python 3.10 o superior.
- Internet solo para instalar las dependencias. Después, la aplicación funciona sin conexión (RNF2.2).

## Instalación

Desde la carpeta del proyecto.

En Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell no deja ejecutar `Activate.ps1`, hay dos opciones:

- Ejecutar antes `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Usar `.venv\Scripts\activate.bat` desde `cmd`.

En Linux o macOS:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Las versiones están fijadas en [`requirements.txt`](requirements.txt): streamlit, pytest, pytest-cov y radon.

## Ejecutar la aplicación

```
python seed_demo.py      # opcional: carga los datos de demostración
streamlit run app.py     # abre la aplicación en http://localhost:8501
```

La base de datos es `data/asistencia.db`. Si no existe, se crea sola con su esquema al iniciar (RNF2.3).
Para empezar de cero, cierre la aplicación, borre ese archivo y vuelva a ejecutar `seed_demo.py`:

```
streamlit run app.py          # Ctrl+C para cerrarla antes de borrar la base
del data\asistencia.db        # en Linux o macOS: rm data/asistencia.db
python seed_demo.py           # vuelve a cargar los 4 estudiantes de ejemplo
```

> **Base creada antes de RF2.7 o de RF4.6.** La tabla de asistencias tiene ahora la columna `motivo`, y la
> base tiene una tabla nueva, `clases` (la lista de clases pasadas). Una base anterior a RF2.7 no tiene la
> columna y el historial fallaría al abrirse: hay que borrarla y volver a sembrarla con los tres comandos
> de arriba (el archivo no está en el repositorio: se crea solo). Una base anterior a RF4.6, en cambio, se
> repara sola: al abrirla, el sistema anota en `clases` las fechas de las asistencias tomadas en clase.
> Después de actualizar el código hay que **reiniciar Streamlit**, que mantiene la base abierta. Para la
> demostración conviene igual volver a sembrarla, así los números son los de la tabla de abajo.

La aplicación tiene cuatro pestañas:

| Pestaña | Caso de uso | Qué hace |
| --- | --- | --- |
| Estudiantes | CU01 | Registra un estudiante (código, nombres y apellidos) y muestra la lista ordenada por apellido |
| Asistencia | CU02 (incluye CU05) | Registra la asistencia de un estudiante en una fecha. Solo se acepta un día de clase entre las 08:00 y las 10:00, y un Presente que llega después de las 08:10 se guarda como Tardanza |
| Justificar | CU06 | Justifica una falta de un día de clase pasado o de hoy, con su motivo. Funciona a cualquier hora y cualquier día |
| Historial | CU03 (extendido por CU04) | Muestra los registros (con la columna Motivo), con un filtro opcional por fechas. El botón **Calcular porcentaje** muestra el porcentaje sobre las clases pasadas, la condición, el motivo, el desglose y la lista de clases del período, con lo que tiene el estudiante en cada una |

La fecha y la hora de llegada **las pone el sistema** con el reloj del momento en que se pulsa
**Registrar asistencia**, y se muestran como solo lectura (RF2.6). Para corregir un olvido —o para mostrar
cualquier caso en la demostración— está el interruptor **Modo corrección**, apagado por defecto: al
encenderlo se pueden editar los dos campos, pero nunca se acepta una fecha futura ni una hora futura del día
de hoy. Las demás funciones no tienen restricción de horario (RNF2.1).

### Justificar una falta (RF2.7)

El certificado médico o el permiso casi nunca llegan durante la clase: llegan al día siguiente, el sábado o
de noche. Por eso la pestaña **Justificar** no tiene restricción de horario (RF2.5 no se le aplica: no es
tomar asistencia, es un trámite administrativo). Se elige el estudiante, la fecha de la falta y se escribe
el motivo, que es obligatorio (de 3 a 200 caracteres, configurables en `config.py`):

- Si ese día el estudiante figura como **Ausente**, pasa a **Justificado** y se guarda el motivo.
- Si ese día no tiene ningún registro y fue día de clase, se **crea** uno Justificado con la hora de inicio
  de la clase (08:00), porque la justificación cubre la sesión completa.
- Se rechaza, con un mensaje en español: una fecha futura, una fecha que no fue día de clase, un registro
  que no es una falta (Presente, Tardanza o ya Justificado), un estudiante inexistente y un motivo vacío.

Una falta justificada cuenta como asistencia (peso 1,0) y deja de contar para el máximo de faltas, así que
el porcentaje y la condición cambian enseguida. El motivo se ve en la columna **Motivo** del historial.

### Porcentaje sobre las clases pasadas (RF4.6)

Una **clase pasada** es cada fecha en la que se registró la asistencia de al menos un estudiante, dentro de
los días y del horario de clase. Al registrar la asistencia, el sistema anota esa fecha en la **lista de
clases** (una sola vez, aunque se registren muchos estudiantes). El porcentaje de cada estudiante se
calcula sobre esa lista:

- Porcentaje = (Presentes + Justificados + 0,5 × Tardanzas) ÷ **clases pasadas** × 100.
- Una clase en la que el estudiante no tiene ningún registro cuenta como **ausencia** (y suma al máximo de
  faltas).
- Si en el período todavía no hubo ninguna clase, el resultado es 0 % "Sin registros".
- Justificar una falta **no** crea una clase: si nadie registró asistencia ese día, la justificación queda
  guardada, pero entra al porcentaje cuando se registre la asistencia de esa fecha (la pantalla lo avisa).
- Si el historial tiene registros de fechas que no están en la lista (como esa justificación),
  **Calcular porcentaje** avisa cuántos no entran al porcentaje y de qué fechas.

Así se evita que un estudiante con un solo registro Presente aparezca con 100 % aunque hayan pasado 15
clases. En el historial, **Calcular porcentaje** muestra las clases pasadas del período y la lista de esas
clases con lo que tiene el estudiante en cada una ("Sin registro (cuenta como ausencia)" cuando falta).

### Guion de la demostración

El orden importa: registrar una asistencia en una fecha nueva crea una clase para **todos** (RF4.6). Por eso
el historial y la justificación se muestran antes del registro de asistencia.

1. Cierre la aplicación, borre `data/asistencia.db` y ejecute `python seed_demo.py` (deja los 4 estudiantes
   de la tabla de abajo y 15 clases en la lista). Después, `streamlit run app.py`.
2. **Estudiantes:** registre uno nuevo; pruebe un código de 5 dígitos para ver el mensaje de error (RF1.2) y
   observe que el formulario se limpia tras un registro correcto.
3. **Historial:** elija `2026003`, pulse **Calcular porcentaje** y muestre el 73,33 % con la condición en rojo,
   el motivo "Supera el máximo de faltas" y el desglose, que suma las **15 clases pasadas** (RF4.4, RF4.5).
   Debajo está la lista de las 15 clases con lo que tiene en cada una (RF4.6).
4. **Clases sin registro:** elija `2026004` (Pedro). Su historial dice "Sin registros en el período" (RF3.3),
   pero **Calcular porcentaje** da 0 % con 15 ausencias: hubo 15 clases y no estuvo en ninguna (RF4.1,
   RF4.6). Con el filtro de fechas antes del 05/10/2026 no hay ninguna clase y el resultado es "Sin
   registros", "No hubo clases en el período" (RF4.2).
5. **Justificar:** en el Historial de `2026003`, mire la fecha de una de sus ausencias y cópiela. Vaya a la
   pestaña **Justificar**, elija ese estudiante y esa fecha, escriba "Certificado médico" y pulse
   **Justificar falta** (RF2.7). Vuelva al Historial: esa fila ahora dice **Justificado** con su motivo y,
   al pulsar **Calcular porcentaje**, pasa de 73,33 % "No alcanza el mínimo" a **80,00 % Regular**, porque
   le quedan 3 ausencias y la justificada cuenta como asistencia (RF4.1, RF4.5). Muestre también que una
   fecha que no fue día de clase se rechaza, y que justificar funciona aunque sea de noche o fin de semana.
6. **Asistencia:** elija un estudiante y pulse Registrar sin tocar nada. La fecha y la hora son las del
   sistema y están bloqueadas (RF2.6). Si está fuera del horario de clase, el sistema lo rechaza (RF2.5).
   Si está dentro, el registro se acepta y el día de hoy pasa a la lista de clases: en el paso 8 habrá
   una clase más que las que se indican ahí.
7. **Modo corrección:** enciéndalo y, sobre un día de clase **ya pasado** (por ejemplo el lunes 14/12/2026),
   muestre los tres casos con `2026001`: 08:11 se guarda como **Tardanza** (RF2.2), 07:59 se rechaza por
   **fuera de horario** (RF2.5) y una fecha del próximo lunes se rechaza por **futura** (RF2.6). Un segundo
   registro del mismo día también se rechaza (RF2.3).
8. **La clase nueva cuenta para todos (RF4.6):** vuelva al Historial de `2026003` y pulse **Calcular
   porcentaje**: ahora hay **16 clases pasadas** y el 14/12 figura como "Sin registro (cuenta como
   ausencia)", así que baja a 75,00 % con 4 ausencias (No alcanza el mínimo). Regístrela como Presente
   ese mismo 14/12 con el modo corrección y vuelva a calcular: 81,25 %, Regular.

Datos de demostración de `seed_demo.py` (15 clases de lunes y miércoles, desde el 05/10/2026; las 15
fechas quedan en la lista de clases porque se registra asistencia en ellas):

| Código | Estudiante | Presentes | Tardanzas | Justificadas | Ausencias | % | Condición y motivo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026001 | María José Choque Quispe | 13 | 1 | 0 | 1 | 90,00 | Regular: cumple la asistencia mínima |
| 2026002 | Juan Carlos Mamani Pérez | 5 | 6 | 1 | 3 | 60,00 | No alcanza el mínimo: porcentaje bajo el mínimo (RF4.3) |
| 2026003 | Lucía Fernández Ñuflo | 10 | 0 | 1 | 4 | 73,33 | No alcanza el mínimo: supera el máximo de faltas (RF4.5) |
| 2026004 | Pedro Álvarez Rojas | 0 | 0 | 0 | 15 (las 15 sin registro) | 0,00 | No alcanza el mínimo: supera el máximo de faltas (RF4.1, RF4.6). Su historial: "Sin registros en el período" (RF3.3) |

## Pruebas y métricas

```
python -m pytest -v                                                  # todas las pruebas
python -m pytest --cov=sca --cov-branch --cov-report=term-missing    # cobertura de ramas
radon cc sca -s -a                                                   # complejidad ciclomática de McCabe
python tools/verificar_trazabilidad.py                               # matriz y pruebas, 0 discrepancias
```

Cobertura con solo las pruebas de caja blanca (demuestra el 100 % de los métodos ★):

```
python -m pytest tests/test_caja_blanca_registro.py tests/test_caja_blanca_calculo.py --cov=sca --cov-branch --cov-report=term-missing
```

Las salidas de estos cuatro comandos están guardadas en [`docs/evidencias/`](docs/evidencias/):

| Archivo | Comando |
| --- | --- |
| `pytest.txt` | `python -m pytest -v` |
| `cobertura.txt` | `python -m pytest --cov=sca --cov-branch --cov-report=term-missing` |
| `cobertura_caja_blanca.txt` | la cobertura con solo las pruebas de caja blanca |
| `radon.txt` | `radon cc sca -s -a` |
| `trazabilidad.txt` | `python tools/verificar_trazabilidad.py` |

Cada prueba lleva en su nombre su ID y **todos** los requerimientos que verifica. Por ejemplo,
`test_CN21_RF2_2_presente_a_las_0811_es_tardanza` es la prueba de caja negra CN21 y verifica RF2.2, y
`test_CN70_RF2_7_RF2_5_RNF1_6_dia_sin_clase_no_se_puede_justificar` es CN70 y verifica tres requerimientos.
Esa regla es la que permite comprobar la matriz de trazabilidad contra los nombres de las 137 funciones de
prueba, y `tools/verificar_trazabilidad.py` lo hace solo, en los dos sentidos: lo que dicen los documentos
tiene que estar en los nombres y al revés.

## Configuración

Todos los parámetros de la especificación están en [`config.py`](config.py), cada uno con un comentario, y
ningún otro archivo del sistema los escribe a mano:

- Días y horario de clase.
- Tolerancia de tardanza.
- Pesos de la tardanza y de la falta justificada.
- Asistencia mínima y máximo de faltas.
- Formato del código y de los nombres.
- Horario académico (solo informativo).
- Ruta de la base y tiempo de espera si otro proceso la tiene ocupada.
- Días hacia atrás que propone el filtro del historial.
- Largo mínimo y máximo del motivo de una justificación.

En `app.py` quedan solo detalles de presentación que no son requerimientos (por ejemplo, que el campo de
hora avance de minuto en minuto).

Para cambiar una regla basta con editar ese archivo. La sección 6 de la matriz de trazabilidad dice qué
requerimiento y qué pruebas corresponden a cada parámetro.

Las pruebas no leen `config.py`: usan los valores de la especificación, que les pasa `tests/conftest.py`.
`tests/test_config.py` avisa si `config.py` se aparta de esos valores.

## Estructura

Cada archivo tiene una responsabilidad del diagrama de clases. Las capas de frontera, entidad y
persistencia ocupan un archivo cada una; la de **control** está repartida en cuatro (`validador`, `horario`,
`calculadora` y `servicios`), y los errores de negocio tienen el suyo, para que cada archivo se lea solo:

```
config.py              parámetros configurables (único lugar con valores)
app.py                 InterfazUsuario: pantallas de Streamlit (frontera)
seed_demo.py           datos de demostración
tools/
  verificar_trazabilidad.py   cruza los nombres de las pruebas con la matriz y las tablas de los documentos
sca/
  modelo.py            Estudiante, RegistroAsistencia, EstadoAsistencia, ResultadoAsistencia, CondicionAsistencia
  excepciones.py       ErrorSCA y sus 8 subclases
  validador.py         ValidadorEstudiante
  horario.py           HorarioClase (CU05)
  calculadora.py       CalculadoraAsistencia            ★ calcular_porcentaje(), V(G) = 8
  servicios.py         ServicioEstudiantes, ServicioAsistencia  ★ registrar_asistencia(), V(G) = 6
                       y justificar_falta() (CU06, RF2.7), que no es módulo ★
  persistencia.py      BaseDatos, RepositorioEstudiantes, RepositorioAsistencias
tests/
  conftest.py                   base en memoria y dependencias inyectadas
  test_caja_negra.py            CN01–CN50, CN57–CN61, CN64, CN66–CN76, CN79–CN85, CN88 (servicios y base)
  test_interfaz.py              CN51–CN56, CN62, CN63, CN65, CN77, CN78, CN86, CN87 y CN89, sobre la pantalla real (sin navegador)
  test_caja_blanca_registro.py  CB_R1–CB_R6 (un test por camino de registrar_asistencia)
  test_caja_blanca_calculo.py   CB_C1–CB_C8 (un test por camino de calcular_porcentaje)
  test_persistencia.py          restricciones de integridad de la base y lista de clases (RNF1, RNF2.3, RF4.6)
  test_config.py                config.py coincide con la especificación
docs/                  especificación, diagramas, pruebas, McCabe, matriz y evidencias
```

Cada clase y cada método público indica en su docstring los requerimientos que cubre (`Cubre: RF2.3, RNF1.2`).

## Entregables

Ordenados por criterio de evaluación:

| Criterio | Entregable | Ruta |
| --- | --- | --- |
| **Trazabilidad (40 %)** | Especificación: 20 RF, 9 RNF y 6 casos de uso con sus flujos (versión oficial) | [`docs/requerimientos.md`](docs/requerimientos.md) |
| | Diagrama de casos de uso | [`docs/diagramas/casos_de_uso.puml`](docs/diagramas/casos_de_uso.puml) |
| | Diagrama de clases, con y sin estereotipos de capa | [`docs/diagramas/clases_capas.puml`](docs/diagramas/clases_capas.puml), [`docs/diagramas/clases_simple.puml`](docs/diagramas/clases_simple.puml) |
| | Matriz requerimiento → CU → clase → método → pruebas, con la traza inversa | [`docs/matriz_trazabilidad.md`](docs/matriz_trazabilidad.md) |
| | Verificación automática de la matriz contra los nombres de las pruebas | [`tools/verificar_trazabilidad.py`](tools/verificar_trazabilidad.py), [`docs/evidencias/trazabilidad.txt`](docs/evidencias/trazabilidad.txt) |
| | Requerimientos en el código (docstrings `Cubre:`) | [`sca/`](sca/), [`app.py`](app.py) |
| **Software (30 %)** | Aplicación | [`app.py`](app.py), [`sca/`](sca/), [`config.py`](config.py) |
| | Datos de demostración | [`seed_demo.py`](seed_demo.py) |
| **Pruebas (30 %)** | Caja negra: partición de equivalencia y valores límite | [`docs/pruebas_caja_negra.md`](docs/pruebas_caja_negra.md), [`tests/test_caja_negra.py`](tests/test_caja_negra.py), [`tests/test_interfaz.py`](tests/test_interfaz.py) |
| | Caja blanca: grafos, V(G) con 3 fórmulas, caminos independientes | [`docs/mccabe.md`](docs/mccabe.md), [`tests/test_caja_blanca_registro.py`](tests/test_caja_blanca_registro.py), [`tests/test_caja_blanca_calculo.py`](tests/test_caja_blanca_calculo.py) |
| | Evidencias: pytest, cobertura y radon | [`docs/evidencias/`](docs/evidencias/) |

## Ver los diagramas

Los diagramas están en PlantUML (`.puml`). Hay dos formas de verlos:

- En VS Code, con la extensión **PlantUML**: abra el archivo y pulse `Alt+D`. Necesita Java instalado.
- Pegando el contenido en el editor de [plantuml.com](https://www.plantuml.com/plantuml).

Los grafos de flujo de McCabe están en Mermaid dentro de `docs/mccabe.md`. Se ven en GitHub, o en VS Code
con la extensión **Markdown Preview Mermaid Support**.
