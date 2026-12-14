# Especificación de requerimientos — Sistema de Control de Asistencia

13/12/2026 · Sammy Gironda

> **Versión oficial.** Este archivo del repositorio es la especificación vigente del SCA.
> Cualquier copia anterior en otra herramienta queda sin efecto: lo que no esté aquí, no es
> requerimiento. Última actualización: 14/12/2026 (fase 6B, correcciones de la revisión).

## 1. Introducción

El Sistema de Control de Asistencia (SCA) registra estudiantes, registra su asistencia diaria y calcula el porcentaje de asistencia de cada uno. Es el proyecto final de QSA del Taller de Ingeniería de Software, desarrollado en Python.

**Alcance.** Una materia (un paralelo) que se dicta dos días por semana, con una sesión por día. Incluye registro de estudiantes, registro de asistencia, historial y porcentaje. Quedan fuera el inicio de sesión, el manejo de varias materias, los reportes impresos y las notificaciones.

**Actores**

| Actor | Descripción | Casos de uso |
| --- | --- | --- |
| Administrador | Personal académico que da de alta a los estudiantes | CU01, CU03 |
| Docente | Registra la asistencia y revisa el avance de cada estudiante | CU02, CU03 (y CU04 por extensión) |

**Convención de IDs.** RF = requerimiento funcional, RNF = no funcional, CU = caso de uso, CN = prueba de caja negra, CB = prueba de caja blanca. Cada sub-requerimiento (RF1.1, RF1.2…) se traza por separado.

## 2. Parámetros del sistema

Todos los valores están confirmados. En el código van en un archivo aparte, config.py, para cambiarlos sin tocar la lógica.

| Parámetro | Valor | Lo usa |
| --- | --- | --- |
| Horario académico (disponibilidad mínima) | Lunes a sábado, de 07:00 a 22:00. Fuera de este horario el sistema sigue funcionando | RNF2.1 |
| Días de clase | Dos días por semana, cualquiera de la semana (por defecto, lunes y miércoles) | RF2.5, RNF1.6 |
| Horario de la clase | De 08:00 a 10:00 (ambos extremos incluidos) | RF2.2, RF2.5, RNF1.6 |
| Tolerancia de tardanza | 10 minutos (desde 08:11 es tardanza) | RF2.2 |
| Peso de una tardanza | 0,5 de asistencia | RF4.1 |
| Peso de una falta justificada | 1 (cuenta como asistencia) | RF4.1 |
| Asistencia mínima | 70 % (70,00 % ya es Regular) | RF4.3 |
| Máximo de faltas | 3 (con la 4.ª falta, No alcanza el mínimo) | RF4.5 |
| Código de estudiante | Solo dígitos, de 6 a 10 caracteres | RF1.2 |
| Nombres y apellidos | Letras (con tildes y ñ) y espacios, de 2 a 50 caracteres | RF1.2 |

## 3. Requerimientos funcionales

Los 4 requerimientos del enunciado se dividen en 18 sub-requerimientos. Cada uno tiene un criterio de aceptación verificable, que después se convierte en prueba de caja negra.

| ID | Requerimiento | Criterio de aceptación |
| --- | --- | --- |
| **RF1** | **Registrar estudiantes** |  |
| RF1.1 | Registrar un estudiante con código, nombres y apellidos | El estudiante queda guardado y aparece en la lista |
| RF1.2 | Validar campos obligatorios y formato | Un código o nombre que no cumpla la sección 2 se rechaza con un mensaje que indica el campo, y no se guarda nada |
| RF1.3 | Impedir códigos duplicados | Un código ya registrado se rechaza con "El código ya está registrado" |
| RF1.4 | Listar los estudiantes registrados | La lista se muestra ordenada por apellido |
| **RF2** | **Registrar asistencia** |  |
| RF2.1 | Registrar la asistencia de un estudiante en una fecha | Se guardan estudiante, fecha, hora de llegada y estado (Presente, Ausente o Justificado) |
| RF2.2 | Clasificar la tardanza automáticamente | Si el estado es Presente y la hora de llegada es posterior a 08:10, se guarda como Tardanza |
| RF2.3 | Impedir el doble registro | Un segundo registro del mismo estudiante en la misma fecha se rechaza |
| RF2.4 | Verificar que el estudiante exista | Un código no registrado se rechaza |
| RF2.5 | Registrar asistencia solo durante la sesión de clase (protege RNF1) | En un día que no es de clase, o fuera de 08:00 a 10:00, el registro se rechaza. Las demás funciones no tienen restricción de horario |
| RF2.6 | Tomar la fecha y la hora del reloj al registrar, y no aceptar valores futuros | Por defecto, la fecha y la hora son las del momento en que se pulsa "Registrar asistencia" y se muestran como solo lectura. El interruptor "Modo corrección" (apagado por defecto) permite editarlas, pero una fecha futura, o una hora futura del día de hoy, se rechaza con un mensaje en pantalla |
| **RF3** | **Consultar historial** |  |
| RF3.1 | Mostrar el historial de un estudiante | Se listan fecha, hora y estado, del más reciente al más antiguo |
| RF3.2 | Filtrar por rango de fechas | El filtro es opcional; si la fecha "desde" es posterior a "hasta", se rechaza |
| RF3.3 | Informar cuando no hay registros | Se muestra "Sin registros en el período" |
| **RF4** | **Calcular porcentaje de asistencia** |  |
| RF4.1 | Calcular el porcentaje sobre los registros consultados | (Presentes + Justificados + 0,5 × Tardanzas) ÷ total de registros × 100, redondeado a 2 decimales |
| RF4.2 | Manejar un estudiante sin registros | Devuelve 0 % con condición "Sin registros", sin error ni división entre cero |
| RF4.3 | Clasificar la condición por porcentaje | 70 % o más: Regular, con el motivo "Cumple la asistencia mínima". Menos de 70 %: No alcanza el mínimo, con el motivo "Porcentaje bajo el mínimo" |
| RF4.4 | Mostrar el desglose por estado | Se muestran las cantidades de presentes, tardanzas, justificados y ausencias |
| RF4.5 | Marcar automáticamente el exceso de faltas | Con más de 3 ausencias, la condición es No alcanza el mínimo aunque el porcentaje sea de 70 % o más. Las tardanzas y las justificadas no cuentan como falta. Se muestra el motivo: exceso de faltas o porcentaje bajo el mínimo |

## 4. Requerimientos no funcionales

Cada RNF se divide en criterios medibles para que se pueda probar y trazar igual que un RF.

| ID | Criterio | Cómo se cumple | Cómo se verifica |
| --- | --- | --- | --- |
| **RNF1** | **Integridad de datos** |  |  |
| RNF1.1 | No existen dos estudiantes con el mismo código | Clave primaria en la tabla de estudiantes y verificación previa en el servicio | Insertar un código repetido debe fallar |
| RNF1.2 | Un estudiante tiene como máximo un registro por fecha | Restricción UNIQUE (estudiante, fecha) | Registrar dos veces el mismo día debe fallar |
| RNF1.3 | Toda asistencia pertenece a un estudiante existente | Clave foránea hacia la tabla de estudiantes (con `PRAGMA foreign_keys = ON` en cada conexión) | Registrar con un código inexistente debe fallar |
| RNF1.4 | Solo se guardan estados válidos | Enumeración en Python y restricción CHECK en la base | Un estado fuera de la lista debe fallar |
| RNF1.5 | Una escritura se guarda completa o no se guarda | Transacción con confirmación o reversión | Tras un error, la base queda igual que antes |
| RNF1.6 | No se registran asistencias fuera de la sesión de clase | Clase HorarioClase (RF2.5) | Valores límite: 07:59, 08:00, 10:00, 10:01 y un día sin clase |
| **RNF2** | **Disponibilidad durante horas académicas** |  |  |
| RNF2.1 | El sistema funciona como mínimo de lunes a sábado de 07:00 a 22:00, y ninguna función se bloquea fuera de ese horario | Solo el registro de asistencia valida la hora; el resto no tiene restricción | Prueba con la hora simulada a las 23:00: registrar un estudiante y consultar un historial funcionan |
| RNF2.2 | Funciona sin conexión a internet | Aplicación y base de datos SQLite locales | Demostración con el wifi apagado |
| RNF2.3 | Arranca aunque falte la base de datos | Si el archivo no existe, se crea con su esquema al iniciar | Borrar el archivo y abrir la aplicación |

## 5. Casos de uso

El sistema tiene 5 casos de uso: 4 salen directamente de los RF y CU05 es un caso incluido que concentra la regla de horario. El diagrama está en el archivo `casos_de_uso.puml`.

| CU | Nombre | Actor | Relación | Requerimientos |
| --- | --- | --- | --- | --- |
| CU01 | Registrar estudiante | Administrador | — | RF1.1–RF1.4, RNF1.1, RNF1.5, RNF2.1 |
| CU02 | Registrar asistencia | Docente | «include» CU05 | RF2.1–RF2.4, RF2.6, RNF1.2–RNF1.5 |
| CU03 | Consultar historial | Docente, Administrador | Punto de extensión "Ver porcentaje" | RF3.1–RF3.3, RNF2.1 |
| CU04 | Calcular porcentaje de asistencia | Docente | «extend» CU03 | RF4.1–RF4.5, RNF2.1 |
| CU05 | Validar horario de clase | (incluido) | Incluido por CU02 | RF2.5, RNF1.6 |

### CU01 — Registrar estudiante

- **Precondición:** el sistema está en ejecución.
- **Flujo principal:**
  1. El administrador abre la pantalla Estudiantes.
  2. Ingresa código, nombres y apellidos.
  3. El sistema valida el formato de los datos (RF1.2).
  4. El sistema verifica que el código no exista (RF1.3).
  5. El sistema guarda al estudiante, confirma y actualiza la lista (RF1.1, RF1.4).
- **Flujos alternativos:** 3a. Datos inválidos: muestra el campo con error y no guarda. 4a. Código duplicado: muestra "El código ya está registrado".
- **Postcondición:** el estudiante queda guardado.

### CU02 — Registrar asistencia

- **Precondición:** existe al menos un estudiante registrado.
- **Flujo principal:**
  1. El docente abre la pantalla Asistencia.
  2. Elige estudiante y estado. La fecha y la hora de llegada son las del momento en que pulsa el botón; solo las edita si enciende el modo corrección, y nunca pueden ser futuras (RF2.6).
  3. El sistema verifica que el estudiante exista (RF2.4).
  4. Se ejecuta CU05 para validar el horario de clase (RF2.5).
  5. El sistema verifica que no haya un registro de ese estudiante en esa fecha (RF2.3).
  6. Si el estado es Presente y la llegada es posterior a 08:10, lo cambia a Tardanza (RF2.2).
  7. El sistema guarda el registro y muestra el estado final (RF2.1).
- **Flujos alternativos:** 2a. En modo corrección, fecha u hora futuras (RF2.6). 3a. Estudiante inexistente. 4a. Fuera del horario de clase. 5a. Registro duplicado. En los cuatro casos muestra el error y no guarda.
- **Postcondición:** la asistencia queda guardada con su estado final.

### CU03 — Consultar historial

- **Precondición:** existe al menos un estudiante registrado.
- **Flujo principal:**
  1. El usuario elige un estudiante y, si quiere, un rango de fechas.
  2. El sistema valida el rango (RF3.2).
  3. El sistema muestra los registros, del más reciente al más antiguo (RF3.1).
  4. Punto de extensión "Ver porcentaje": si el docente lo pide, se ejecuta CU04.
- **Flujos alternativos:** 2a. Rango inválido: muestra el error. 3a. Sin registros: muestra "Sin registros en el período" (RF3.3).

### CU04 — Calcular porcentaje de asistencia

- **Condición de extensión:** el docente pulsa "Calcular porcentaje" en el historial.
- **Flujo principal:**
  1. El sistema toma los registros consultados en CU03.
  2. Cuenta los registros por estado (RF4.4).
  3. Aplica la fórmula de porcentaje (RF4.1).
  4. Clasifica la condición: con más de 3 faltas, o con menos de 70 %, No alcanza el mínimo; en otro caso, Regular (RF4.3, RF4.5).
  5. Muestra porcentaje, condición y desglose.
- **Flujo alternativo:** 1a. Sin registros: devuelve 0 % y "Sin registros" (RF4.2).

### CU05 — Validar horario de clase

- **Flujo principal:**
  1. Recibe la fecha y la hora del registro.
  2. Verifica que el día sea uno de los días de clase configurados.
  3. Verifica que la hora esté entre 08:00 y 10:00, ambas incluidas.
  4. Devuelve si el registro está permitido (RF2.5, RNF1.6).

## 6. Modelo de clases

El diseño tiene 15 clases más 6 subclases de error (21 en el diagrama): 14 repartidas en 4 capas (frontera, control, entidad y persistencia), la base de la jerarquía de errores (`ErrorSCA`) y sus 6 subclases, que en el diagrama se dibujan como cajas aparte. Los dos métodos marcados con ★ son los módulos de McCabe. El diagrama tiene dos versiones: `clases_capas.puml`, con estereotipos de capa, y `clases_simple.puml`, sin ellos. Los valores de HorarioClase, CalculadoraAsistencia y ValidadorEstudiante se leen de `config.py`.

| Clase | Capa | Responsabilidad | Métodos principales |
| --- | --- | --- | --- |
| InterfazUsuario | Frontera | Pantallas de Streamlit | pantalla\_estudiantes(), pantalla\_asistencia(), pantalla\_historial() |
| ServicioEstudiantes | Control | Ejecuta CU01 | registrar\_estudiante(), listar\_estudiantes(), buscar() |
| ServicioAsistencia | Control | Ejecuta CU02, CU03 y CU04 | registrar\_asistencia() ★, consultar\_historial(), obtener\_porcentaje() |
| CalculadoraAsistencia | Control | Fórmula del porcentaje y clasificación | calcular\_porcentaje() ★ |
| HorarioClase | Control | Horario de la sesión y regla de tardanza (CU05) | esta\_dentro(), es\_tardanza() |
| ValidadorEstudiante | Control | Formato de código y nombres | validar\_codigo(), validar\_nombre() |
| Estudiante | Entidad | Datos de un estudiante | nombre\_completo() |
| RegistroAsistencia | Entidad | Una asistencia de un estudiante en una fecha | \_\_post\_init\_\_() (valida el estado) |
| EstadoAsistencia | Entidad (enumeración) | PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO | — |
| ResultadoAsistencia | Entidad | Porcentaje, condición, motivo y desglose por estado | — |
| CondicionAsistencia | Entidad (enumeración) | REGULAR, NO\_ALCANZA\_MINIMO, SIN\_REGISTROS | — |
| BaseDatos | Persistencia | Conexión SQLite y esquema con restricciones | conectar(), crear\_esquema() |
| RepositorioEstudiantes | Persistencia | Lectura y escritura de estudiantes | guardar(), buscar\_por\_codigo(), existe(), listar() |
| RepositorioAsistencias | Persistencia | Lectura y escritura de asistencias | guardar(), existe(), listar\_por\_estudiante() |
| ErrorSCA | Excepciones | Base de los errores de negocio | Subclases: DatosInvalidos, EstudianteDuplicado, EstudianteNoEncontrado, FueraDeHorario, AsistenciaDuplicada, RangoFechasInvalido |

**Decisiones de los métodos ★** (cada `if` con una sola condición, para que el cálculo a mano coincida con radon):

- `registrar_asistencia()`: ¿el estudiante existe?, ¿está en horario de clase?, ¿ya tiene registro ese día?, ¿el estado es Presente?, ¿llegó tarde? Son 5 decisiones, así que V(G) = 6.
- `calcular_porcentaje()`: ¿hay registros?, el bucle sobre los registros, ¿es Presente?, ¿es Tardanza?, ¿es Justificado?, ¿supera el máximo de faltas?, ¿está bajo el umbral? Son 7 decisiones, así que V(G) = 8.

## 7. Matriz de trazabilidad

Los 18 sub-requerimientos funcionales y los 9 criterios no funcionales llegan cada uno a un caso de uso, una clase y un método. En la fase de pruebas se agrega una columna con los casos CN y CB.

`InterfazUsuario` aparece en toda fila cuya pantalla participa en el requerimiento, igual que en los
docstrings `Cubre:` de `app.py`: así la matriz se lee en los dos sentidos (del requerimiento a la
clase y de la clase al requerimiento) sin huecos.

| Requerimiento | CU | Clase | Método |
| --- | --- | --- | --- |
| RF1.1 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes, Estudiante | pantalla\_estudiantes(), registrar\_estudiante(), guardar() |
| RF1.2 | CU01 | InterfazUsuario, ValidadorEstudiante, BaseDatos, ServicioEstudiantes, RepositorioEstudiantes | pantalla\_estudiantes(), validar\_codigo(), validar\_nombre(), crear\_esquema() (CHECK de formato), registrar\_estudiante(), guardar() |
| RF1.3 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes | pantalla\_estudiantes(), registrar\_estudiante(), existe(), guardar() |
| RF1.4 | CU01 | InterfazUsuario, ServicioEstudiantes, RepositorioEstudiantes, Estudiante | pantalla\_estudiantes(), listar\_estudiantes(), listar(), nombre\_completo() |
| RF2.1 | CU02 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias, RegistroAsistencia, EstadoAsistencia | pantalla\_asistencia(), registrar\_asistencia() ★, guardar(), \_\_post\_init\_\_() |
| RF2.2 | CU02 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_tardanza(), registrar\_asistencia() ★ |
| RF2.3 | CU02 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_asistencia(), registrar\_asistencia() ★, existe(), guardar() |
| RF2.4 | CU02 | InterfazUsuario, ServicioAsistencia, ServicioEstudiantes, RepositorioEstudiantes, RepositorioAsistencias | pantalla\_asistencia(), registrar\_asistencia() ★, buscar(), buscar\_por\_codigo(), guardar() |
| RF2.5 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), esta\_dentro(), registrar\_asistencia() ★ |
| RF2.6 | CU02 | InterfazUsuario | pantalla\_asistencia() |
| RF3.1 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante() |
| RF3.2 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante() |
| RF3.3 | CU03 | InterfazUsuario | pantalla\_historial() |
| RF4.1 | CU04 | InterfazUsuario, CalculadoraAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje() |
| RF4.2 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje() |
| RF4.3 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje() |
| RF4.4 | CU04 | InterfazUsuario, CalculadoraAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() |
| RF4.5 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() |
| RNF1.1 | CU01 | BaseDatos, RepositorioEstudiantes, ServicioEstudiantes | crear\_esquema() (PRIMARY KEY NOT NULL + CHECK), existe(), guardar(), registrar\_estudiante() |
| RNF1.2 | CU02 | BaseDatos, RepositorioAsistencias | crear\_esquema() (UNIQUE), existe(), guardar() |
| RNF1.3 | CU02 | BaseDatos, RepositorioAsistencias | crear\_esquema() (FOREIGN KEY), guardar(), conectar() (PRAGMA foreign\_keys) |
| RNF1.4 | CU02 | EstadoAsistencia, RegistroAsistencia, BaseDatos, RepositorioAsistencias | crear\_esquema() (CHECK de estado, fecha y hora), \_\_post\_init\_\_(), guardar() |
| RNF1.5 | CU01, CU02 | BaseDatos, RepositorioEstudiantes, RepositorioAsistencias | conectar(), guardar() |
| RNF1.6 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), esta\_dentro(), registrar\_asistencia() ★ |
| RNF2.1 | CU01, CU03, CU04 | InterfazUsuario, ServicioEstudiantes, ServicioAsistencia | pantalla\_estudiantes(), pantalla\_historial(), registrar\_estudiante(), consultar\_historial(), obtener\_porcentaje() (sin restricción de horario) |
| RNF2.2 | Todos | BaseDatos | conectar() (SQLite local) |
| RNF2.3 | Todos | BaseDatos | crear\_esquema() |

**Errores de negocio:** DatosInvalidos → RF1.2 · EstudianteDuplicado → RF1.3 · AsistenciaDuplicada → RF2.3 · EstudianteNoEncontrado → RF2.4 · FueraDeHorario → RF2.5 · RangoFechasInvalido → RF3.2.

**Traza inversa:** las 15 clases más 6 subclases de error (21 en el diagrama) aparecen al menos una vez en la matriz, así que ninguna clase existe sin un requerimiento que la justifique.

## 8. Decisiones de diseño

Estas decisiones fijan los valores de la sección 2 y el alcance del sistema.

- Una sola materia, que se dicta dos días por semana con una sesión por día. Los días se eligen en config.py y pueden ser cualquiera de la semana.
- Una tardanza vale 0,5 de asistencia y una falta justificada cuenta como asistencia. El mínimo para quedar Regular es 70 %.
- Con más de 3 faltas (ausencias sin justificar), el estudiante queda como No alcanza el mínimo aunque su porcentaje sea de 70 % o más.
- La disponibilidad está separada del horario de clase. El sistema funciona en todo momento (RNF2) y solo el registro de asistencia se limita a los días de clase, de 08:00 a 10:00 (RF2.5, RNF1.6).
- Los parámetros van en un archivo aparte, config.py, para modificarlos sin buscar dentro del código.
- La fecha y la hora de la asistencia las pone el sistema con el reloj del momento del registro (RF2.6). El modo corrección existe para corregir un olvido y para la demostración, nunca para inventar un registro: por eso no se acepta nada futuro. Como la lógica nunca lee el reloj (solo app.py lo hace), esa regla vive en la interfaz y registrar\_asistencia() no cambia.
- El diagrama de clases se entrega en dos versiones, con y sin estereotipos de capa, porque el enunciado no fija la notación.

### Ambigüedades resueltas

La especificación no decía nada sobre estos cuatro puntos. Se resuelven aquí para que el sistema y la
documentación digan lo mismo:

- **Los segundos se ignoran.** El horario se compara al minuto: 08:10:59 sigue siendo Presente y
  10:00:59 todavía está dentro de la clase. La interfaz solo deja elegir horas con minutos, así que
  los segundos nunca llegan desde la pantalla. Se eligió el minuto porque los límites de la
  especificación (08:00, 08:10, 10:00) están dados en minutos.
- **Los ausentes y los justificados también se registran dentro de la ventana de clase.** RF2.5 vale
  para todo registro, no solo para los presentes: el docente marca al ausente durante la sesión,
  igual que pasa lista. Si se olvida, el modo corrección de RF2.6 permite cargarlo después con la
  hora real (nunca futura).
- **El reloj es el de la máquina donde corre la aplicación.** No se usa ninguna zona horaria
  explícita porque el sistema es local (RNF2.2). Si algún día se publicara en un servidor en otra
  zona, habría que fijar la de La Paz en `app.py`, que es el único archivo que lee el reloj.
- **Los roles no tienen inicio de sesión.** Administrador y Docente son los actores de los casos de
  uso, no cuentas de usuario: el inicio de sesión está fuera del alcance (sección 1), así que quien
  abre la aplicación puede usar las tres pantallas.
