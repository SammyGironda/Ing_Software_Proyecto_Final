# Sistema de Control de Asistencia (SCA)

Aplicación para una materia que se dicta dos días por semana. Hace tres cosas:

- Registra estudiantes.
- Registra la asistencia de cada clase y marca sola la tardanza.
- Muestra el historial de cada estudiante con su porcentaje de asistencia y su condición: Regular, No alcanza
  el mínimo o Sin registros.

Es el proyecto final, individual, de QSA del Taller de Ingeniería de Software. Está hecho en Python, con
SQLite para los datos y Streamlit para la interfaz.

**Alcance.** Una materia y un paralelo. No incluye inicio de sesión, varias materias, reportes impresos ni
notificaciones. La especificación completa está en [`docs/requerimientos.md`](docs/requerimientos.md).

## Resultados

| Verificación | Resultado | Evidencia |
| --- | --- | --- |
| Pruebas | 87 ejecuciones en verde: 52 de caja negra, 14 de caja blanca, 19 de persistencia y 2 de configuración | [`docs/evidencias/pytest.txt`](docs/evidencias/pytest.txt) |
| Trazabilidad | Los 26 requerimientos (17 RF y 9 RNF) llegan a un caso de uso, una clase, un método y al menos una prueba | [`docs/matriz_trazabilidad.md`](docs/matriz_trazabilidad.md) |
| McCabe | `registrar_asistencia()`: V(G) = 6. `calcular_porcentaje()`: V(G) = 8. Radon da lo mismo que el cálculo a mano | [`docs/mccabe.md`](docs/mccabe.md), [`docs/evidencias/radon.txt`](docs/evidencias/radon.txt) |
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
Para empezar de cero, cierre la aplicación y borre ese archivo.

La aplicación tiene tres pestañas:

| Pestaña | Caso de uso | Qué hace |
| --- | --- | --- |
| Estudiantes | CU01 | Registra un estudiante (código, nombres y apellidos) y muestra la lista ordenada por apellido |
| Asistencia | CU02 (incluye CU05) | Registra la asistencia de un estudiante en una fecha. Solo se acepta un día de clase entre las 08:00 y las 10:00, y un Presente que llega después de las 08:10 se guarda como Tardanza |
| Historial | CU03 (extendido por CU04) | Muestra los registros, con un filtro opcional por fechas. El botón **Calcular porcentaje** muestra el porcentaje, la condición, el motivo y el desglose |

La fecha y la hora de llegada empiezan en el momento actual, pero se pueden cambiar. Así se puede mostrar
cualquier caso a cualquier hora: por ejemplo, el lunes 14/12/2026 a las 08:11 se guarda como Tardanza, y a
las 07:59 se rechaza por estar fuera de horario. Las demás funciones no tienen restricción de horario (RNF2.1).

Datos de demostración de `seed_demo.py` (15 clases de lunes y miércoles, desde el 05/10/2026):

| Código | Estudiante | Presentes | Tardanzas | Justificadas | Ausencias | % | Condición y motivo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026001 | María José Choque Quispe | 13 | 1 | 0 | 1 | 90,00 | Regular: cumple la asistencia mínima |
| 2026002 | Juan Carlos Mamani Pérez | 5 | 6 | 1 | 3 | 60,00 | No alcanza el mínimo: porcentaje bajo el mínimo (RF4.3) |
| 2026003 | Lucía Fernández Ñuflo | 10 | 0 | 1 | 4 | 73,33 | No alcanza el mínimo: supera el máximo de faltas (RF4.5) |
| 2026004 | Pedro Álvarez Rojas | 0 | 0 | 0 | 0 | 0,00 | Sin registros (RF4.2, RF3.3) |

## Pruebas y métricas

```
python -m pytest -v                                                  # todas las pruebas
python -m pytest --cov=sca --cov-branch --cov-report=term-missing    # cobertura de ramas
radon cc sca -s -a                                                   # complejidad ciclomática de McCabe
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

Cada prueba lleva en su nombre su ID y los requerimientos que verifica. Por ejemplo,
`test_CN21_RF2_2_presente_a_las_0811_es_tardanza` es la prueba de caja negra CN21 y verifica RF2.2.

## Configuración

Todos los parámetros están en [`config.py`](config.py), cada uno con un comentario, y no aparecen escritos
en ningún otro archivo del sistema:

- Días y horario de clase.
- Tolerancia de tardanza.
- Pesos de la tardanza y de la falta justificada.
- Asistencia mínima y máximo de faltas.
- Formato del código y de los nombres.
- Horario académico (solo informativo).
- Ruta de la base.

Para cambiar una regla basta con editar ese archivo. La sección 6 de la matriz de trazabilidad dice qué
requerimiento y qué pruebas corresponden a cada parámetro.

Las pruebas no leen `config.py`: usan los valores de la especificación, que les pasa `tests/conftest.py`.
`tests/test_config.py` avisa si `config.py` se aparta de esos valores.

## Estructura

Hay un archivo por capa del diagrama de clases:

```
config.py              parámetros configurables (único lugar con valores)
app.py                 InterfazUsuario: pantallas de Streamlit (frontera)
seed_demo.py           datos de demostración
sca/
  modelo.py            Estudiante, RegistroAsistencia, EstadoAsistencia, ResultadoAsistencia, CondicionAsistencia
  excepciones.py       ErrorSCA y sus 6 subclases
  validador.py         ValidadorEstudiante
  horario.py           HorarioClase (CU05)
  calculadora.py       CalculadoraAsistencia            ★ calcular_porcentaje(), V(G) = 8
  servicios.py         ServicioEstudiantes, ServicioAsistencia  ★ registrar_asistencia(), V(G) = 6
  persistencia.py      BaseDatos, RepositorioEstudiantes, RepositorioAsistencias
tests/
  conftest.py                   base en memoria y dependencias inyectadas
  test_caja_negra.py            CN01–CN50
  test_interfaz.py              CN51–CN52, sobre la pantalla real (sin navegador)
  test_caja_blanca_registro.py  CB_R1–CB_R6
  test_caja_blanca_calculo.py   CB_C1–CB_C8
  test_persistencia.py          restricciones de integridad de la base (RNF1, RNF2.3)
  test_config.py                config.py coincide con la especificación
docs/                  especificación, diagramas, pruebas, McCabe, matriz y evidencias
```

Cada clase y cada método público indica en su docstring los requerimientos que cubre (`Cubre: RF2.3, RNF1.2`).

## Entregables

Ordenados por criterio de evaluación:

| Criterio | Entregable | Ruta |
| --- | --- | --- |
| **Trazabilidad (40 %)** | Especificación: 17 RF, 9 RNF y 5 casos de uso con sus flujos | [`docs/requerimientos.md`](docs/requerimientos.md) |
| | Diagrama de casos de uso | [`docs/diagramas/casos_de_uso.puml`](docs/diagramas/casos_de_uso.puml) |
| | Diagrama de clases, con y sin estereotipos de capa | [`docs/diagramas/clases_capas.puml`](docs/diagramas/clases_capas.puml), [`docs/diagramas/clases_simple.puml`](docs/diagramas/clases_simple.puml) |
| | Matriz requerimiento → CU → clase → método → pruebas, con la traza inversa | [`docs/matriz_trazabilidad.md`](docs/matriz_trazabilidad.md) |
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
