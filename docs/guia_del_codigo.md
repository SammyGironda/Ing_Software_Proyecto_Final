# Guía del código — Sistema de Control de Asistencia

Guía de estudio para defender el proyecto. Se completa por partes.

- [Parte 1 — Mapa general](#parte-1--mapa-general)

---

## Parte 1 — Mapa general

### La idea en una frase

El programa está dividido en capas y cada una solo habla con la siguiente:

| Capa | Pregunta que responde | Archivos |
|---|---|---|
| Frontera | ¿Qué ve el usuario? | `app.py` |
| Control | ¿Qué reglas hay que cumplir? | `sca/servicios.py`, `validador.py`, `horario.py`, `calculadora.py` |
| Entidad | ¿Qué datos manejamos? | `sca/modelo.py` |
| Persistencia | ¿Cómo se guardan? | `sca/persistencia.py` |

Aparte están `config.py` (los valores de las reglas) y `sca/excepciones.py` (los errores).

### Raíz del proyecto

| Archivo | Qué hace |
|---|---|
| `app.py` | La interfaz en Streamlit (clase `InterfazUsuario`). Único que lee el reloj en la aplicación. |
| `config.py` | Todos los parámetros: días, horas, tolerancia, pesos, umbral, ruta de la base. |
| `seed_demo.py` | Carga 4 estudiantes de ejemplo usando los servicios (pasan por todas las reglas). |
| `requirements.txt` | Librerías con versión fija: streamlit, pytest, pytest-cov, radon. |
| `pytest.ini` | Le dice a pytest que las pruebas están en `tests/` y que puede importar desde la raíz. |
| `README.md` | Instalación, ejecución, guion de la demostración. |
| `CLAUDE.md` | Instrucciones de trabajo con el asistente. No es parte de la entrega (está en `.gitignore`). |
| `.gitignore` | Lo que git no sube: `.venv/`, cachés, `data/*.db`, `CLAUDE.md`, los prompts. |

### Carpeta `sca/` (la lógica)

| Archivo | Qué hace |
|---|---|
| `__init__.py` | Marca la carpeta como paquete de Python. Solo tiene un comentario. |
| `modelo.py` | Los datos: `Estudiante`, `RegistroAsistencia`, `ResultadoAsistencia` y las dos enumeraciones de estado y condición. |
| `excepciones.py` | `ErrorSCA` y sus 8 subclases, cada una con un mensaje en español. |
| `validador.py` | `ValidadorEstudiante`: formato del código y de los nombres. |
| `horario.py` | `HorarioClase`: ¿es día de clase?, ¿está dentro del horario?, ¿es tardanza? |
| `calculadora.py` | `CalculadoraAsistencia`: porcentaje sobre las clases pasadas y condición. ★ McCabe, V(G) = 8. |
| `servicios.py` | `ServicioEstudiantes` y `ServicioAsistencia`: ejecutan los casos de uso. `registrar_asistencia()` es ★ McCabe, V(G) = 6. |
| `persistencia.py` | `BaseDatos` y los dos repositorios: aquí vive el SQL de la aplicación, incluida la tabla `clases` (la lista de clases pasadas). |

### Carpeta `tests/`

| Archivo | Qué prueba |
|---|---|
| `conftest.py` | Prepara una base en memoria y los objetos para cada prueba. |
| `test_caja_negra.py` | Casos CN de la lógica (equivalencia y valores límite). |
| `test_interfaz.py` | Casos CN de la interfaz, sin navegador (AppTest). |
| `test_caja_blanca_registro.py` | CB_R1–CB_R6, un camino por prueba. |
| `test_caja_blanca_calculo.py` | CB_C1–CB_C8. |
| `test_persistencia.py` | Que la base rechace datos malos por sí sola. |
| `test_config.py` | Que `config.py` coincida con la especificación. |

### Carpetas `tools/`, `docs/` y `data/`

| Ruta | Qué es |
|---|---|
| `tools/verificar_trazabilidad.py` | Cruza los nombres de las pruebas con la matriz. Debe dar 0 discrepancias. |
| `docs/requerimientos.md` | La especificación: requerimientos, casos de uso, clases. |
| `docs/matriz_trazabilidad.md` | Requerimiento → caso de uso → clase → prueba. |
| `docs/pruebas_caja_negra.md` | Los casos CN documentados. |
| `docs/mccabe.md` | Grafos y caminos de los dos módulos ★. |
| `docs/diagramas/` | Casos de uso y clases (PlantUML). |
| `docs/evidencias/` | Salidas guardadas de pytest, cobertura, radon y trazabilidad. |
| `docs/Revisión/` | Informe de revisión del sistema. |
| `data/asistencia.db` | La base SQLite. La crea el programa; git no la sube. |

En `data/` hay además un `asistencia_respaldo.db`: ningún archivo del proyecto lo menciona.

### El viaje de "Registrar asistencia"

El camino **no es una línea recta**. El servicio es el director: pregunta a la base, pregunta al
horario, vuelve a la base y al final guarda.

```mermaid
sequenceDiagram
    actor U as Docente
    participant A as app.py (InterfazUsuario)
    participant S as ServicioAsistencia
    participant H as HorarioClase
    participant RE as RepositorioEstudiantes
    participant RA as RepositorioAsistencias
    participant DB as SQLite

    U->>A: clic en Registrar asistencia
    Note over A: lee el reloj (o usa lo editado en Modo correccion)
    A->>S: registrar_asistencia(codigo, fecha, hora, estado)

    S->>RE: buscar_por_codigo(codigo)
    RE->>DB: SELECT en estudiantes
    DB-->>RE: fila o nada
    RE-->>S: Estudiante o None
    Note over S: D1 no existe = EstudianteNoEncontrado

    S->>H: esta_dentro(fecha, hora)
    H-->>S: True o False
    Note over S: D2 fuera = FueraDeHorario

    S->>RA: existe(codigo, fecha)
    RA->>DB: SELECT en asistencias
    DB-->>RA: fila o nada
    RA-->>S: True o False
    Note over S: D3 ya existe = AsistenciaDuplicada

    opt el estado es PRESENTE (D4)
        S->>H: es_tardanza(hora)
        H-->>S: True o False
        Note over S: D5 tarde = el estado pasa a TARDANZA
    end

    S->>RA: guardar(registro, anotar_clase=True)
    RA->>DB: INSERT en asistencias y en clases, en una sola transaccion
    DB-->>RA: id de la fila nueva
    RA-->>S: registro con su id
    S-->>A: RegistroAsistencia
    A-->>U: mensaje verde con el estado final
```

#### Paso a paso

1. **Clic.** Streamlit vuelve a ejecutar `app.py` de arriba abajo (así funciona: cada interacción
   re-ejecuta el script). Esta vez el botón vale `True`.
2. **`main()`** obtiene los servicios. `_crear_servicios` tiene `@st.cache_resource`, así que los
   objetos y la conexión se crean una sola vez y luego se reutilizan.
3. **`pantalla_asistencia()`** lee el reloj con `_ahora()` **en el momento del clic** (RF2.6). En
   Modo corrección usa la fecha y hora editadas y rechaza las futuras.
4. **Llama a `registrar_asistencia()`.** Ahí están las decisiones D1 a D5.
5. **`RepositorioAsistencias.guardar()`** convierte fecha, hora y estado a texto y hace el `INSERT`
   dentro de `with conexion:` (si algo falla, no queda nada a medias). Como el servicio le pasa
   `anotar_clase=True`, en esa misma transacción anota la fecha en la tabla `clases`, la lista de clases
   pasadas (RF4.6). Si la fecha ya estaba, no la repite.
6. **Vuelta.** `app.py` muestra `st.success`. Si en el camino hubo un error de negocio, lo atrapa con
   `except ErrorSCA` y muestra su mensaje con `st.error`.

#### Para defenderlo

- **El validador no participa aquí.** `ValidadorEstudiante` solo se usa al registrar estudiantes.
- **Hay doble protección contra duplicados:** el servicio pregunta antes (D3) y además la base tiene
  `UNIQUE(codigo_estudiante, fecha)`.
- **La lógica nunca lee el reloj:** recibe fecha y hora, por eso las pruebas pueden simular
  cualquier momento.
- **Registrar asistencia también crea la clase.** Una clase pasada es una fecha en la que se registró
  a alguien; con eso, el porcentaje se calcula sobre las clases pasadas y una clase sin registro del
  estudiante cuenta como ausencia (RF4.6). Justificar una falta no crea una clase.
- **Una base anterior se repara sola.** Al abrir la base, `crear_esquema()` anota como clase
  cada fecha que tenga una asistencia sin motivo (las tomadas en clase). Así una base creada
  antes de RF4.6, cuyas fechas no estaban en la lista, no da 100 % a quien tiene ausencias.

#### Pregunta posible

**¿Por qué `app.py` no guarda directamente en la base?**
Porque mezclaría la pantalla con las reglas. Separado en capas, puedo probar las reglas sin abrir la
interfaz y cambiar la interfaz sin tocar las reglas.
