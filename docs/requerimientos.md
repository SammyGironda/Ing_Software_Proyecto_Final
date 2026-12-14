# Especificación de requerimientos — Sistema de Control de Asistencia

13/12/2026 · Sammy Gironda

> **Versión oficial.** Este archivo del repositorio es la especificación vigente del SCA.
> Cualquier copia anterior en otra herramienta queda sin efecto: lo que no esté aquí, no es
> requerimiento. Última actualización: 14/12/2026 (RF4.6: porcentaje sobre las clases pasadas; una base
> anterior a RF4.6 se repara sola al abrirse).

## 1. Introducción

El Sistema de Control de Asistencia (SCA) registra estudiantes, registra su asistencia diaria, permite justificar faltas, lleva la lista de clases pasadas y calcula el porcentaje de asistencia de cada uno sobre esas clases. Es el proyecto final de QSA del Taller de Ingeniería de Software, desarrollado en Python.

**Alcance.** Una materia (un paralelo) que se dicta dos días por semana, con una sesión por día. Incluye registro de estudiantes, registro de asistencia, justificación de faltas, historial y porcentaje. Quedan fuera el inicio de sesión, el manejo de varias materias, los reportes impresos y las notificaciones.

**Actores**

| Actor | Descripción | Casos de uso |
| --- | --- | --- |
| Administrador | Personal académico que da de alta a los estudiantes | CU01, CU03 |
| Docente | Registra la asistencia, justifica faltas y revisa el avance de cada estudiante | CU02, CU03, CU06 (y CU04 por extensión) |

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
| Motivo de la justificación | Texto obligatorio, de 3 a 200 caracteres | RF2.7 |

## 3. Requerimientos funcionales

Los 4 requerimientos del enunciado se dividen en 20 sub-requerimientos. Cada uno tiene un criterio de aceptación verificable, que después se convierte en prueba de caja negra.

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
| RF2.7 | Justificar una falta en cualquier momento | Si el estudiante tiene un registro Ausente en esa fecha, pasa a Justificado y se guarda el motivo; si no tiene ningún registro y esa fecha fue día de clase, se crea uno Justificado con la hora de inicio de la clase. Se puede hacer cualquier día y a cualquier hora (no aplica RF2.5). Se rechaza, con un mensaje en español: una fecha futura, una fecha que no fue día de clase, un registro que no es falta (Presente, Tardanza o ya Justificado), un estudiante inexistente y un motivo vacío o fuera del largo permitido |
| **RF3** | **Consultar historial** |  |
| RF3.1 | Mostrar el historial de un estudiante | Se listan fecha, hora y estado, del más reciente al más antiguo |
| RF3.2 | Filtrar por rango de fechas | El filtro es opcional; si la fecha "desde" es posterior a "hasta", se rechaza |
| RF3.3 | Informar cuando no hay registros | Se muestra "Sin registros en el período" |
| **RF4** | **Calcular porcentaje de asistencia** |  |
| RF4.1 | Calcular el porcentaje sobre las clases pasadas del período consultado | (Presentes + Justificados + 0,5 × Tardanzas) ÷ total de clases pasadas × 100, redondeado a 2 decimales. Una clase pasada en la que el estudiante no tiene ningún registro cuenta como ausencia |
| RF4.2 | Manejar un período sin clases | Si en el período no hubo ninguna clase, devuelve 0 % con condición "Sin registros" y el motivo "No hubo clases en el período", sin error ni división entre cero. Un estudiante sin registros en un período **con** clases no es "Sin registros": tiene 0 % y todas esas clases como ausencias |
| RF4.3 | Clasificar la condición por porcentaje | 70 % o más: Regular, con el motivo "Cumple la asistencia mínima". Menos de 70 %: No alcanza el mínimo, con el motivo "Porcentaje bajo el mínimo" |
| RF4.4 | Mostrar el desglose por estado | Se muestran las cantidades de presentes, tardanzas, justificados y ausencias, y el total de clases pasadas; se indica cuántas de las ausencias son clases sin registro del estudiante |
| RF4.5 | Marcar automáticamente el exceso de faltas | Con más de 3 ausencias, la condición es No alcanza el mínimo aunque el porcentaje sea de 70 % o más. Las tardanzas y las justificadas no cuentan como falta; una clase pasada sin registro del estudiante sí. Se muestra el motivo: exceso de faltas o porcentaje bajo el mínimo |
| RF4.6 | Llevar la lista de clases pasadas | Cada vez que se registra la asistencia de al menos un estudiante (dentro de los días y del horario de clase, RF2.5), esa fecha se anota en la lista de clases, una sola vez aunque se registren muchos estudiantes. Justificar una falta (RF2.7) no anota una clase, y un registro de una fecha que no está en la lista no entra al cálculo. La lista se muestra en el historial, con lo que tiene el estudiante en cada clase, y el historial avisa qué registros no entran al porcentaje porque su fecha no está en la lista. Al abrir una base cuyas asistencias tomadas en clase no estén en la lista (una base creada antes de RF4.6), sus fechas se anotan solas |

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
| RNF1.6 | No se registran asistencias fuera de la sesión de clase. Se refiere al **registro de asistencia durante la sesión** (CU02): justificar una falta (RF2.7, CU06) es un trámite administrativo y no pasa por esta regla | Clase HorarioClase (RF2.5); CU06 solo le pide el día de clase, no la hora | Valores límite: 07:59, 08:00, 10:00, 10:01 y un día sin clase; justificar una falta funciona cualquier día y a cualquier hora |
| **RNF2** | **Disponibilidad durante horas académicas** |  |  |
| RNF2.1 | El sistema funciona como mínimo de lunes a sábado de 07:00 a 22:00, y ninguna función se bloquea fuera de ese horario | Solo el registro de asistencia valida la hora; el resto no tiene restricción | Prueba con la hora simulada a las 23:00: registrar un estudiante, consultar un historial y justificar una falta funcionan |
| RNF2.2 | Funciona sin conexión a internet | Aplicación y base de datos SQLite locales | Demostración con el wifi apagado |
| RNF2.3 | Arranca aunque falte la base de datos | Si el archivo no existe, se crea con su esquema al iniciar | Borrar el archivo y abrir la aplicación |

## 5. Casos de uso

El sistema tiene 6 casos de uso: 4 salen directamente de los RF, CU05 es un caso incluido que concentra la regla de horario y CU06 es el trámite de justificar una falta. El diagrama está en el archivo `casos_de_uso.puml`.

| CU | Nombre | Actor | Relación | Requerimientos |
| --- | --- | --- | --- | --- |
| CU01 | Registrar estudiante | Administrador | — | RF1.1–RF1.4, RNF1.1, RNF1.5, RNF2.1 |
| CU02 | Registrar asistencia | Docente | «include» CU05 | RF2.1–RF2.4, RF2.6, RF4.6, RNF1.2–RNF1.5 |
| CU03 | Consultar historial | Docente, Administrador | Punto de extensión "Ver porcentaje" | RF3.1–RF3.3, RNF2.1 |
| CU04 | Calcular porcentaje de asistencia | Docente | «extend» CU03 | RF4.1–RF4.6, RNF2.1 |
| CU05 | Validar horario de clase | (incluido) | Incluido por CU02 | RF2.5, RNF1.6 |
| CU06 | Justificar falta | Docente | — (NO incluye CU05) | RF2.7, RF4.6, RNF1.2, RNF1.4, RNF1.5, RNF2.1 |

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
  7. El sistema guarda el registro y, en la misma transacción, anota la fecha en la lista de clases si todavía no estaba (RF2.1, RF4.6). Muestra el estado final.
- **Flujos alternativos:** 2a. En modo corrección, fecha u hora futuras (RF2.6). 3a. Estudiante inexistente. 4a. Fuera del horario de clase. 5a. Registro duplicado. En los cuatro casos muestra el error y no guarda.
- **Postcondición:** la asistencia queda guardada con su estado final y su fecha figura en la lista de clases pasadas.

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
  1. El sistema toma la lista de clases pasadas del período (RF4.6) y los registros del estudiante en esas clases.
  2. Cuenta los registros por estado; cada clase sin registro del estudiante cuenta como ausencia (RF4.1, RF4.4).
  3. Aplica la fórmula de porcentaje sobre el total de clases pasadas (RF4.1).
  4. Clasifica la condición: con más de 3 faltas, o con menos de 70 %, No alcanza el mínimo; en otro caso, Regular (RF4.3, RF4.5).
  5. Muestra porcentaje, condición, desglose y la lista de clases con lo que tiene el estudiante en cada una (RF4.4, RF4.6). Si algún registro del historial es de una fecha que no está en la lista, avisa que no entra al porcentaje (RF4.6).
- **Flujo alternativo:** 1a. No hubo ninguna clase en el período: devuelve 0 % y "Sin registros" (RF4.2).

### CU05 — Validar horario de clase

- **Flujo principal:**
  1. Recibe la fecha y la hora del registro.
  2. Verifica que el día sea uno de los días de clase configurados.
  3. Verifica que la hora esté entre 08:00 y 10:00, ambas incluidas.
  4. Devuelve si el registro está permitido (RF2.5, RNF1.6).

### CU06 — Justificar falta

- **Precondición:** el estudiante está registrado.
- **Flujo principal:**
  1. El docente abre la pantalla Justificar (a cualquier hora y cualquier día).
  2. Elige el estudiante, la fecha de la falta y escribe el motivo.
  3. El sistema valida el motivo: obligatorio y de 3 a 200 caracteres (RF2.7).
  4. El sistema verifica que el estudiante exista.
  5. El sistema verifica que la fecha no sea futura y que haya sido día de clase. **No se ejecuta CU05:** justificar es un trámite administrativo, no tomar asistencia, así que la hora no se valida (RF2.7).
  6. Busca el registro de esa fecha: si es Ausente, lo pasa a Justificado con su motivo; si no hay ninguno, crea uno Justificado con la hora de inicio de la clase.
  7. Muestra el estado final y el motivo guardado.
- **Flujos alternativos:** 3a. Motivo vacío o fuera del largo permitido. 4a. Estudiante inexistente. 5a. Fecha futura. 5b. Fecha que no fue día de clase. 6a. El registro es Presente, Tardanza o ya está justificado: no es una falta. En los cinco casos muestra el error y no guarda nada.
- **Postcondición:** la falta queda como justificada con su motivo; el porcentaje la cuenta como asistencia (RF4.1) y deja de contarla como falta (RF4.5). Justificar no anota una clase: si esa fecha todavía no está en la lista de clases, la justificación entra al porcentaje cuando se registre la asistencia de ese día, y la pantalla lo avisa (RF4.6).

## 6. Modelo de clases

El diseño tiene 15 clases más 8 subclases de error (23 en el diagrama): 14 repartidas en 4 capas (frontera, control, entidad y persistencia), la base de la jerarquía de errores (`ErrorSCA`) y sus 8 subclases, que en el diagrama se dibujan como cajas aparte. Los dos métodos marcados con ★ son los módulos de McCabe. El diagrama tiene dos versiones: `clases_capas.puml`, con estereotipos de capa, y `clases_simple.puml`, sin ellos. Los valores de HorarioClase, CalculadoraAsistencia y ValidadorEstudiante se leen de `config.py`.

| Clase | Capa | Responsabilidad | Métodos principales |
| --- | --- | --- | --- |
| InterfazUsuario | Frontera | Pantallas de Streamlit | pantalla\_estudiantes(), pantalla\_asistencia(), pantalla\_justificacion(), pantalla\_historial(); privados \_mostrar\_resultado() y \_mostrar\_clases() |
| ServicioEstudiantes | Control | Ejecuta CU01 | registrar\_estudiante(), listar\_estudiantes(), buscar() |
| ServicioAsistencia | Control | Ejecuta CU02, CU03, CU04 y CU06 | registrar\_asistencia() ★, justificar\_falta(), consultar\_historial(), obtener\_porcentaje(), listar\_clases() |
| CalculadoraAsistencia | Control | Fórmula del porcentaje sobre las clases pasadas y clasificación | calcular\_porcentaje(registros, total\_clases) ★ |
| HorarioClase | Control | Horario de la sesión y regla de tardanza (CU05) | es\_dia\_de\_clase(), esta\_dentro(), es\_tardanza() |
| ValidadorEstudiante | Control | Formato de código y nombres | validar\_codigo(), validar\_nombre() |
| Estudiante | Entidad | Datos de un estudiante | nombre\_completo() |
| RegistroAsistencia | Entidad | Una asistencia de un estudiante en una fecha, con el motivo si es una falta justificada | \_\_post\_init\_\_() (valida el estado) |
| EstadoAsistencia | Entidad (enumeración) | PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO | — |
| ResultadoAsistencia | Entidad | Porcentaje, condición, motivo, desglose por estado, total de clases pasadas y cuántas de ellas no tienen registro | — |
| CondicionAsistencia | Entidad (enumeración) | REGULAR, NO\_ALCANZA\_MINIMO, SIN\_REGISTROS | — |
| BaseDatos | Persistencia | Conexión SQLite y esquema con restricciones (incluida la tabla `clases`, la lista de clases pasadas) | conectar(), crear\_esquema() |
| RepositorioEstudiantes | Persistencia | Lectura y escritura de estudiantes | guardar(), buscar\_por\_codigo(), existe(), listar() |
| RepositorioAsistencias | Persistencia | Lectura y escritura de asistencias y de la lista de clases | guardar(registro, anotar\_clase), existe(), buscar\_por\_fecha(), actualizar\_estado(), listar\_por\_estudiante(), listar\_clases() |
| ErrorSCA | Excepciones | Base de los errores de negocio | Subclases: DatosInvalidos, EstudianteDuplicado, EstudianteNoEncontrado, FueraDeHorario, AsistenciaDuplicada, RangoFechasInvalido, FechaNoJustificable, FaltaNoJustificable |

**Decisiones de los métodos ★** (cada `if` con una sola condición, para que el cálculo a mano coincida con radon):

- `registrar_asistencia()`: ¿el estudiante existe?, ¿está en horario de clase?, ¿ya tiene registro ese día?, ¿el estado es Presente?, ¿llegó tarde? Son 5 decisiones, así que V(G) = 6.
- `calcular_porcentaje()`: ¿hubo clases en el período?, el bucle sobre los registros, ¿es Presente?, ¿es Tardanza?, ¿es Justificado?, ¿supera el máximo de faltas?, ¿está bajo el umbral? Son 7 decisiones, así que V(G) = 8. Las clases sin registro se suman a las ausencias con una resta (total de clases − registros), sin ninguna decisión nueva.

RF4.6 no cambió la complejidad de ninguno de los dos: `registrar_asistencia()` solo le pide a `guardar()`
que anote la clase (sigue en 6) y `calcular_porcentaje()` recibe el total de clases como parámetro
(sigue en 8). La lista de clases se arma en la persistencia y el filtro de los registros, en
`obtener_porcentaje()`.

`justificar_falta()` (RF2.7) también da V(G) = 6, pero **no** es un módulo ★: los dos módulos
analizados con McCabe son los de arriba, los que fija el plan de trabajo. Su complejidad aparece
igual en `docs/evidencias/radon.txt`.

## 7. Matriz de trazabilidad

Los 20 sub-requerimientos funcionales y los 9 criterios no funcionales llegan cada uno a un caso de uso, una clase y un método. En la fase de pruebas se agrega una columna con los casos CN y CB.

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
| RF2.5 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_dia\_de\_clase(), esta\_dentro(), registrar\_asistencia() ★ |
| RF2.6 | CU02 | InterfazUsuario | pantalla\_asistencia() |
| RF2.7 | CU06 | InterfazUsuario, ServicioAsistencia, HorarioClase, RepositorioAsistencias, RepositorioEstudiantes, RegistroAsistencia, BaseDatos | pantalla\_justificacion(), pantalla\_historial() (columna Motivo), justificar\_falta(), es\_dia\_de\_clase(), buscar\_por\_fecha(), actualizar\_estado(), guardar() (sin anotar clase), buscar\_por\_codigo(), crear\_esquema() (CHECK del motivo) |
| RF3.1 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante() |
| RF3.2 | CU03 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), consultar\_historial(), listar\_por\_estudiante() |
| RF3.3 | CU03 | InterfazUsuario | pantalla\_historial() |
| RF4.1 | CU04 | InterfazUsuario, CalculadoraAsistencia, ServicioAsistencia, RepositorioAsistencias | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje(), listar\_clases() |
| RF4.2 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje(), listar\_clases() |
| RF4.3 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ServicioAsistencia | pantalla\_historial(), calcular\_porcentaje() ★, obtener\_porcentaje() |
| RF4.4 | CU04 | InterfazUsuario, CalculadoraAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() |
| RF4.6 | CU02, CU04, CU06 | InterfazUsuario, ServicioAsistencia, RepositorioAsistencias, BaseDatos, CalculadoraAsistencia, ResultadoAsistencia | registrar\_asistencia() ★ (anota la clase), guardar(registro, anotar\_clase), crear\_esquema() (tabla `clases`; al abrir, anota las clases que falten), listar\_clases() (servicio y repositorio), obtener\_porcentaje(), calcular\_porcentaje() ★, pantalla\_historial(), \_mostrar\_clases() (aviso de los registros que no cuentan), pantalla\_justificacion() (aviso) |
| RF4.5 | CU04 | InterfazUsuario, CalculadoraAsistencia, CondicionAsistencia, ResultadoAsistencia, ServicioAsistencia | \_mostrar\_resultado(), calcular\_porcentaje() ★, pantalla\_historial(), obtener\_porcentaje() |
| RNF1.1 | CU01 | BaseDatos, RepositorioEstudiantes, ServicioEstudiantes | crear\_esquema() (PRIMARY KEY NOT NULL + CHECK), existe(), guardar(), registrar\_estudiante() |
| RNF1.2 | CU02, CU06 | BaseDatos, RepositorioAsistencias | crear\_esquema() (UNIQUE), existe(), buscar\_por\_fecha(), guardar() |
| RNF1.3 | CU02 | BaseDatos, RepositorioAsistencias | crear\_esquema() (FOREIGN KEY), guardar(), conectar() (PRAGMA foreign\_keys) |
| RNF1.4 | CU02, CU06 | EstadoAsistencia, RegistroAsistencia, BaseDatos, RepositorioAsistencias | crear\_esquema() (CHECK de estado, fecha, hora y motivo, y de la fecha de cada clase), \_\_post\_init\_\_(), guardar(), actualizar\_estado(), listar\_clases() |
| RNF1.5 | CU01, CU02, CU06 | BaseDatos, RepositorioEstudiantes, RepositorioAsistencias | conectar(), guardar() (el registro y su clase, en una sola transacción), actualizar\_estado() |
| RNF1.6 | CU02, CU05 | InterfazUsuario, HorarioClase, ServicioAsistencia | pantalla\_asistencia(), es\_dia\_de\_clase(), esta\_dentro(), registrar\_asistencia() ★ |
| RNF2.1 | CU01, CU03, CU04, CU06 | InterfazUsuario, ServicioEstudiantes, ServicioAsistencia | pantalla\_estudiantes(), pantalla\_historial(), pantalla\_justificacion(), registrar\_estudiante(), consultar\_historial(), obtener\_porcentaje(), listar\_clases(), justificar\_falta() (sin restricción de horario) |
| RNF2.2 | Todos | BaseDatos | conectar() (SQLite local) |
| RNF2.3 | Todos | BaseDatos | crear\_esquema() |

**Errores de negocio:** DatosInvalidos → RF1.2, RF2.7 (motivo) · EstudianteDuplicado → RF1.3 · AsistenciaDuplicada → RF2.3 · EstudianteNoEncontrado → RF2.4, RF2.7 · FueraDeHorario → RF2.5 · RangoFechasInvalido → RF3.2, RF4.6 · FechaNoJustificable → RF2.7 · FaltaNoJustificable → RF2.7.

**Traza inversa:** las 15 clases más 8 subclases de error (23 en el diagrama) aparecen al menos una vez en la matriz, así que ninguna clase existe sin un requerimiento que la justifique.

## 8. Decisiones de diseño

Estas decisiones fijan los valores de la sección 2 y el alcance del sistema.

- Una sola materia, que se dicta dos días por semana con una sesión por día. Los días se eligen en config.py y pueden ser cualquiera de la semana.
- Una tardanza vale 0,5 de asistencia y una falta justificada cuenta como asistencia. El mínimo para quedar Regular es 70 %.
- Con más de 3 faltas (ausencias sin justificar), el estudiante queda como No alcanza el mínimo aunque su porcentaje sea de 70 % o más.
- **El porcentaje se calcula sobre las clases pasadas, no sobre los registros del estudiante (RF4.1,
  RF4.6).** Antes, un estudiante con un solo registro Presente tenía 100 % aunque hubieran pasado 15
  clases: los días en que no se lo registró no contaban. Ahora una **clase pasada** es cada fecha en
  la que se registró la asistencia de al menos un estudiante, dentro de los días y del horario de
  clase; esa fecha se anota en la lista de clases (tabla `clases` de la base) en la misma transacción
  que el registro. El total del porcentaje es la cantidad de clases de esa lista en el período, y una
  clase en la que el estudiante no tiene registro cuenta como ausencia. Se eligió "fecha con lista" y
  no "todos los lunes y miércoles del calendario" porque así un feriado o un día sin clase no cuenta
  como falta de todos, no hace falta configurar una fecha de inicio del semestre y la lógica sigue sin
  leer el reloj.
- **Justificar no anota una clase (RF4.6).** Solo tomar asistencia (CU02) crea una clase. Si se
  justifica una fecha en la que nadie registró asistencia, el registro Justificado queda guardado y
  aparece en el historial, pero no entra al porcentaje hasta que esa fecha esté en la lista. Es el caso
  del permiso anticipado: a las 07:00 se justifica la falta de hoy y, cuando a las 08:05 se registra a
  los demás, la fecha pasa a ser una clase y la justificación cuenta.
- La disponibilidad está separada del horario de clase. El sistema funciona en todo momento (RNF2) y solo el registro de asistencia se limita a los días de clase, de 08:00 a 10:00 (RF2.5, RNF1.6).
- **Justificar una falta no está sujeto al horario de clase (RF2.7).** Tomar asistencia y justificar
  una falta son dos cosas distintas. Tomar asistencia pasa durante la sesión: por eso RF2.5 exige que
  sea un día de clase, entre las 08:00 y las 10:00. La justificación, en cambio, llega **después**: el
  certificado médico o el permiso se entregan al día siguiente, el sábado o de noche. Si se le aplicara
  RF2.5, el docente no podría registrar nunca un certificado que llega fuera de la hora de clase y un
  estudiante con 4 faltas quedaría como "No alcanza el mínimo" aunque todas estuvieran justificadas.
  Por eso CU06 **no** incluye CU05: es un trámite administrativo, no la toma de asistencia. De la fecha
  solo se exige que no sea futura (no se justifica algo que todavía no pasó) y que haya sido día de
  clase (si no hubo clase, no hay falta). **RNF1.6 se refiere al registro de asistencia durante la
  sesión**, que es lo que protege: la justificación nunca inventa una hora de llegada, guarda la hora
  de inicio de la clase cuando no había registro.
- El motivo de la justificación es obligatorio y queda guardado (de 3 a 200 caracteres, configurables en
  config.py). Se muestra en la columna Motivo del historial, así queda constancia de por qué se
  justificó la falta. Un Justificado marcado durante la clase (CU02) no lleva motivo: la base solo
  acepta motivo en un registro Justificado, nunca en un Presente, una Tardanza o una Ausencia.
- Los parámetros van en un archivo aparte, config.py, para modificarlos sin buscar dentro del código.
- La fecha y la hora de la asistencia las pone el sistema con el reloj del momento del registro (RF2.6). El modo corrección existe para corregir un olvido y para la demostración, nunca para inventar un registro: por eso no se acepta nada futuro. Como la lógica nunca lee el reloj (solo app.py lo hace), esa regla vive en la interfaz y registrar\_asistencia() no cambia.
- La hora de llegada de una falta justificada que no tenía registro es la **hora de inicio de la clase**
  (08:00). La justificación cubre la sesión completa y esa es su hora de inicio; además queda dentro del
  rango normal del historial y cumple el formato de la base. No se inventa una hora de llegada real
  porque el estudiante no llegó.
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
  abre la aplicación puede usar las cuatro pantallas. CU06 figura como caso del Docente porque es él
  quien evalúa si el certificado justifica la falta.

### Límites conocidos de RF4.6

- **Basta un solo registro para que una fecha sea clase para todos.** Si el docente registra a un solo
  estudiante y se olvida de los demás, para ellos esa clase cuenta como ausencia. Es lo que se busca (una
  clase sin registro es una falta), pero el olvido se corrige registrando al resto con el modo corrección
  (RF2.6) o justificando la falta (RF2.7).
- **No hay fecha de inscripción.** Un estudiante que se registra a mitad del semestre suma como
  ausencias las clases anteriores a su alta. El sistema no maneja inscripciones (fuera del alcance,
  sección 1); el docente puede justificar esas clases (RF2.7) o consultar el porcentaje con el filtro de
  fechas desde el día de la inscripción (RF3.2).
- **Una base creada antes de RF4.6 se repara sola.** En esa base, las asistencias no estaban
  anotadas en la lista de clases, y el porcentaje las dejaba afuera: un estudiante con 4 ausencias
  y un Presente de hoy daba 100 %. Ahora, al abrir la base, `crear_esquema()` anota como clase
  cada fecha que tenga una asistencia **sin motivo**: CU02 nunca pone motivo y una justificación
  de CU06 siempre lo lleva, así que esas son las asistencias tomadas en clase. Corre en cada
  arranque y no repite ninguna fecha. Lo que no puede reconstruir: una fecha cuyo único registro
  sea una ausencia que después se justificó con motivo, porque ya no se distingue de una
  justificación. Para la demostración conviene igual volver a cargar los datos
  (`python seed_demo.py`), así los números son los del README.
- **El historial y el porcentaje pueden contar distinto.** Un registro de una fecha que no está
  en la lista (una justificación de un día en que nadie registró asistencia) aparece en el
  historial pero no entra al porcentaje. Para que no parezca un error, al calcular el porcentaje
  la pantalla avisa cuántos registros quedan afuera y de qué fechas.

### Límites conocidos de RF2.7

Dos comportamientos de la justificación que el sistema acepta a propósito y conviene tener claros:

- **Se acepta cualquier fecha pasada que haya sido día de clase.** No hay tope hacia atrás: se puede
  justificar un lunes del año pasado. El sistema no maneja períodos académicos ni fecha de inscripción
  (están fuera del alcance, sección 1), así que ese control es administrativo, del docente, no del
  software. Lo único que se verifica de la fecha es que no sea futura y que haya sido día de clase.
- **Justificar hoy antes de la clase bloquea el registro de asistencia de ese día para ese estudiante.**
  Es el caso del permiso anticipado: si a las 07:00 se justifica la falta de hoy, queda un registro
  Justificado de esa fecha, así que a las 08:05 el registro de asistencia se rechaza con
  "ya tiene asistencia registrada en esa fecha" (RF2.3, RNF1.2). Es lo que se busca —el permiso ya está
  resuelto y un estudiante tiene un solo registro por día—, pero se deja escrito para que no sorprenda.
