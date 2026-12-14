# Pruebas de caja blanca — Complejidad ciclomática de McCabe

Este documento analiza los dos métodos marcados con ★ en el diagrama de clases:

| Módulo | Método | Archivo | V(G) | Pruebas |
| --- | --- | --- | --- | --- |
| 1 | `ServicioAsistencia.registrar_asistencia()` | `sca/servicios.py` | 6 | `tests/test_caja_blanca_registro.py` (CB_R1–CB_R6) |
| 2 | `CalculadoraAsistencia.calcular_porcentaje()` | `sca/calculadora.py` | 8 | `tests/test_caja_blanca_calculo.py` (CB_C1–CB_C8) |

**Cómo se calcula V(G).** Se usan las tres fórmulas, que tienen que dar lo mismo:

1. **V(G) = E − N + 2**, donde E es la cantidad de aristas (flechas) y N la de nodos del grafo de flujo.
2. **V(G) = P + 1**, donde P es la cantidad de nodos predicado (decisiones). En el código cada decisión
   tiene **una sola condición** (sin `and` ni `or`), así que cada `if`, `elif` o `for` cuenta como 1.
3. **V(G) = número de regiones** del grafo dibujado en el plano: las áreas cerradas más la región exterior.

V(G) es la cantidad de **caminos independientes**: cada uno recorre al menos una arista nueva, o una
combinación de aristas que no se puede obtener sumando o restando los otros caminos. Con un test por
camino independiente, cada decisión se prueba por su lado verdadero y por su lado falso.

Convención: **V** = la condición es verdadera, **F** = es falsa. Los números de línea son los del
archivo real: `registrar_asistencia()` empieza en la línea 136 de `sca/servicios.py` y
`calcular_porcentaje()` en la 45 de `sca/calculadora.py`, igual que los informa radon.

**Ni las correcciones de la revisión (fase 6A) ni RF2.7 (fase 7.1) cambiaron estos dos métodos.**
`registrar_asistencia()` se corrió otras 29 líneas hacia abajo (de la 107 a la 136) porque arriba
entraron los imports y la validación del motivo, pero su código es exactamente el mismo: los nodos,
las aristas y V(G) siguen siendo N = 11, E = 15, P = 5 → **6** y N = 19, E = 25, P = 7 → **8**.
La regla de RF2.6 vive en `app.py` y la de RF2.7 en un método aparte (`justificar_falta()`),
justamente para no tocar la complejidad de los dos módulos ★.

---

## 1. Módulo 1 — `ServicioAsistencia.registrar_asistencia()`

### 1.1 Código con líneas numeradas (`sca/servicios.py`)

```python
136      def registrar_asistencia(
137          self,
138          codigo: str,
139          fecha: date,
140          hora_llegada: time,
141          estado: EstadoAsistencia,
142      ) -> RegistroAsistencia:
143          """★ Registra la asistencia de un estudiante en una fecha y devuelve el registro guardado.
144
145          Módulo McCabe 1: 5 decisiones (D1-D5), V(G) = 6.
146
147          Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RNF1.6
148          """
149          estudiante = self._repo_estudiantes.buscar_por_codigo(codigo)
150          # D1: el estudiante no existe (RF2.4)
151          if estudiante is None:
152              raise EstudianteNoEncontrado()
153
154          # D2: no está dentro del horario de clase (RF2.5, RNF1.6)
155          if not self._horario.esta_dentro(fecha, hora_llegada):
156              raise FueraDeHorario()
157
158          # D3: ya existe un registro de este estudiante en esa fecha (RF2.3)
159          if self._repo_asistencias.existe(codigo, fecha):
160              raise AsistenciaDuplicada()
161
162          # D4: el estado elegido es PRESENTE
163          if estado == EstadoAsistencia.PRESENTE:
164              # D5: llegó después de la tolerancia -> se guarda como TARDANZA (RF2.2)
165              if self._horario.es_tardanza(hora_llegada):
166                  estado = EstadoAsistencia.TARDANZA
167
168          # Guarda y devuelve el registro con su id (RF2.1)
169          registro = RegistroAsistencia(
170              codigo_estudiante=codigo,
171              fecha=fecha,
172              hora_llegada=hora_llegada,
173              estado=estado,
174          )
175          return self._repo_asistencias.guardar(registro)
```

### 1.2 Nodos

Un nodo es una sentencia, o un bloque de sentencias seguidas sin decisiones en medio.

| Nodo | Líneas | Contenido | ¿Decisión? |
| --- | --- | --- | --- |
| 1 | 149–151 | Buscar al estudiante y evaluar `estudiante is None` | **D1** |
| 2 | 152 | `raise EstudianteNoEncontrado()` | |
| 3 | 155 | `not self._horario.esta_dentro(fecha, hora_llegada)` | **D2** |
| 4 | 156 | `raise FueraDeHorario()` | |
| 5 | 159 | `self._repo_asistencias.existe(codigo, fecha)` | **D3** |
| 6 | 160 | `raise AsistenciaDuplicada()` | |
| 7 | 163 | `estado == EstadoAsistencia.PRESENTE` | **D4** |
| 8 | 165 | `self._horario.es_tardanza(hora_llegada)` | **D5** |
| 9 | 166 | `estado = EstadoAsistencia.TARDANZA` | |
| 10 | 169–175 | Crear el registro, guardarlo y devolverlo | |
| 11 | — | Fin del método (salida por `return` o por excepción) | |

### 1.3 Grafo de flujo

```mermaid
flowchart TD
    N1{"1 · D1: ¿estudiante es None?<br/>L149-151"}
    N2["2 · raise EstudianteNoEncontrado<br/>L152"]
    N3{"3 · D2: ¿fuera del horario de clase?<br/>L155"}
    N4["4 · raise FueraDeHorario<br/>L156"]
    N5{"5 · D3: ¿ya hay registro ese día?<br/>L159"}
    N6["6 · raise AsistenciaDuplicada<br/>L160"]
    N7{"7 · D4: ¿estado es PRESENTE?<br/>L163"}
    N8{"8 · D5: ¿es tardanza?<br/>L165"}
    N9["9 · estado = TARDANZA<br/>L166"]
    N10["10 · crear, guardar y devolver el registro<br/>L169-175"]
    N11(("11 · fin"))

    N1 -->|V| N2
    N1 -->|F| N3
    N2 --> N11
    N3 -->|V| N4
    N3 -->|F| N5
    N4 --> N11
    N5 -->|V| N6
    N5 -->|F| N7
    N6 --> N11
    N7 -->|V| N8
    N7 -->|F| N10
    N8 -->|V| N9
    N8 -->|F| N10
    N9 --> N10
    N10 --> N11
```

### 1.4 Aristas

| # | Arista | # | Arista | # | Arista |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 → 2 (D1 V) | 6 | 4 → 11 | 11 | 7 → 10 (D4 F) |
| 2 | 1 → 3 (D1 F) | 7 | 5 → 6 (D3 V) | 12 | 8 → 9 (D5 V) |
| 3 | 2 → 11 | 8 | 5 → 7 (D3 F) | 13 | 8 → 10 (D5 F) |
| 4 | 3 → 4 (D2 V) | 9 | 6 → 11 | 14 | 9 → 10 |
| 5 | 3 → 5 (D2 F) | 10 | 7 → 8 (D4 V) | 15 | 10 → 11 |

**N = 11 nodos, E = 15 aristas, P = 5 nodos predicado (1, 3, 5, 7 y 8).**

### 1.5 Complejidad ciclomática

| Fórmula | Cálculo | V(G) |
| --- | --- | --- |
| E − N + 2 | 15 − 11 + 2 | **6** |
| P + 1 | 5 + 1 | **6** |
| Regiones | 5 cerradas + 1 exterior | **6** |

Regiones del grafo:

| Región | Encerrada por |
| --- | --- |
| R1 | 1 → 2 → 11 y 1 → 3 → 4 → 11 (D1) |
| R2 | 3 → 4 → 11 y 3 → 5 → 6 → 11 (D2) |
| R3 | 5 → 6 → 11 y 5 → 7 → … → 10 → 11 (D3) |
| R4 | 7 → 8 → … → 10 y 7 → 10 (D4) |
| R5 | 8 → 9 → 10 y 8 → 10 (D5) |
| R6 | Región exterior |

radon da el mismo valor: `M 136:4 ServicioAsistencia.registrar_asistencia - B (6)` (ver `docs/evidencias/radon.txt`).

### 1.6 Caminos independientes y datos de prueba

Datos comunes: estudiante "1234567" registrado; lunes 14/12/2026 (día de clase); martes 15/12/2026 (sin clase).
Los 6 caminos son posibles.

| Camino | Nodos | Decisiones | Datos de entrada | Resultado esperado | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 → 2 → 11 | D1 V | Código "9999999" (no registrado), lunes 08:05, PRESENTE | `EstudianteNoEncontrado`, no se guarda nada | `test_CB_R1_RF2_4_estudiante_no_existe` |
| 2 | 1 → 3 → 4 → 11 | D1 F, D2 V | "1234567", **martes** 09:00, PRESENTE | `FueraDeHorario`, no se guarda nada | `test_CB_R2_RF2_5_RNF1_6_fuera_de_horario` |
| 3 | 1 → 3 → 5 → 6 → 11 | D1 F, D2 F, D3 V | "1234567", lunes 09:00, AUSENTE, con un registro previo ese lunes | `AsistenciaDuplicada`, sigue habiendo 1 registro | `test_CB_R3_RF2_3_asistencia_duplicada` |
| 4 | 1 → 3 → 5 → 7 → 10 → 11 | D1 F, D2 F, D3 F, D4 F | "1234567", lunes 08:30, **AUSENTE** | Se guarda como AUSENTE | `test_CB_R4_RF2_1_estado_no_presente_se_guarda_igual` |
| 5 | 1 → 3 → 5 → 7 → 8 → 10 → 11 | … D4 V, D5 F | "1234567", lunes **08:05**, PRESENTE | Se guarda como PRESENTE | `test_CB_R5_RF2_1_presente_a_tiempo` |
| 6 | 1 → 3 → 5 → 7 → 8 → 9 → 10 → 11 | … D4 V, D5 V | "1234567", lunes **08:30**, PRESENTE | Se guarda como TARDANZA | `test_CB_R6_RF2_2_presente_tarde_es_tardanza` |

Cada camino agrega al menos una arista nueva respecto de los anteriores (1 → 2; 3 → 4; 5 → 6; 7 → 10;
7 → 8 y 8 → 10; 8 → 9), así que son independientes.

---

## 2. Módulo 2 — `CalculadoraAsistencia.calcular_porcentaje()`

### 2.1 Código con líneas numeradas (`sca/calculadora.py`)

```python
 45      def calcular_porcentaje(self, registros: list[RegistroAsistencia]) -> ResultadoAsistencia:
 46          """★ Calcula porcentaje, condición, motivo y desglose de una lista de registros.
 47
 48          Módulo McCabe 2: 7 decisiones (D1-D7), V(G) = 8.
 49
 50          Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5
 51          """
 52          # D1: sin registros -> 0 % y "Sin registros", sin dividir entre cero (RF4.2)
 53          if not registros:
 54              return ResultadoAsistencia(
 55                  porcentaje=0.0,
 56                  condicion=CondicionAsistencia.SIN_REGISTROS,
 57                  motivo=MOTIVO_SIN_REGISTROS,
 58                  presentes=0,
 59                  tardanzas=0,
 60                  justificados=0,
 61                  ausencias=0,
 62                  total=0,
 63              )
 64
 65          presentes = 0
 66          tardanzas = 0
 67          justificados = 0
 68          ausencias = 0
 69          # D2: recorre cada registro y lo cuenta según su estado (RF4.4)
 70          for registro in registros:
 71              # D3
 72              if registro.estado == EstadoAsistencia.PRESENTE:
 73                  presentes += 1
 74              # D4
 75              elif registro.estado == EstadoAsistencia.TARDANZA:
 76                  tardanzas += 1
 77              # D5
 78              elif registro.estado == EstadoAsistencia.JUSTIFICADO:
 79                  justificados += 1
 80              else:
 81                  ausencias += 1
 82
 83          # Fórmula de RF4.1. Se multiplica por 100 antes de dividir para evitar
 84          # errores de coma flotante en los límites (7 de 10 da 70.0 exacto).
 85          total = len(registros)
 86          asistencia = (
 87              presentes
 88              + self.peso_justificada * justificados
 89              + self.peso_tardanza * tardanzas
 90          )
 91          porcentaje = round(asistencia * 100 / total, 2)
 92
 93          # D6: más faltas que el máximo -> no alcanza, aunque el porcentaje sea alto (RF4.5)
 94          if ausencias > self.max_faltas:
 95              condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
 96              motivo = MOTIVO_EXCESO_FALTAS
 97          # D7: porcentaje bajo el umbral -> no alcanza (RF4.3)
 98          elif porcentaje < self.umbral_minimo:
 99              condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
100              motivo = MOTIVO_BAJO_MINIMO
101          else:
102              condicion = CondicionAsistencia.REGULAR
103              motivo = MOTIVO_REGULAR
104
105          return ResultadoAsistencia(
106              porcentaje=porcentaje,
107              condicion=condicion,
108              motivo=motivo,
109              presentes=presentes,
110              tardanzas=tardanzas,
111              justificados=justificados,
112              ausencias=ausencias,
113              total=total,
114          )
```

### 2.2 Nodos

| Nodo | Líneas | Contenido | ¿Decisión? |
| --- | --- | --- | --- |
| 1 | 53 | `not registros` | **D1** |
| 2 | 54–63 | Devolver 0 %, SIN_REGISTROS | |
| 3 | 65–68 | Poner los cuatro contadores en 0 | |
| 4 | 70 | `for registro in registros`: ¿queda otro registro? | **D2** |
| 5 | 72 | `registro.estado == PRESENTE` | **D3** |
| 6 | 73 | `presentes += 1` | |
| 7 | 75 | `registro.estado == TARDANZA` | **D4** |
| 8 | 76 | `tardanzas += 1` | |
| 9 | 78 | `registro.estado == JUSTIFICADO` | **D5** |
| 10 | 79 | `justificados += 1` | |
| 11 | 81 | `ausencias += 1` (rama `else`) | |
| 12 | 85–91 | Calcular total, asistencia y porcentaje redondeado | |
| 13 | 94 | `ausencias > self.max_faltas` | **D6** |
| 14 | 95–96 | NO_ALCANZA_MINIMO, "Supera el máximo de faltas" | |
| 15 | 98 | `porcentaje < self.umbral_minimo` | **D7** |
| 16 | 99–100 | NO_ALCANZA_MINIMO, "Porcentaje bajo el mínimo" | |
| 17 | 102–103 | REGULAR, "Cumple la asistencia mínima" | |
| 18 | 105–114 | Devolver el resultado | |
| 19 | — | Fin del método | |

### 2.3 Grafo de flujo

```mermaid
flowchart TD
    N1{"1 · D1: ¿lista vacía?<br/>L53"}
    N2["2 · devolver 0 %, SIN_REGISTROS<br/>L54-63"]
    N3["3 · contadores en 0<br/>L65-68"]
    N4{"4 · D2: ¿queda otro registro?<br/>for, L70"}
    N5{"5 · D3: ¿PRESENTE?<br/>L72"}
    N6["6 · presentes += 1<br/>L73"]
    N7{"7 · D4: ¿TARDANZA?<br/>L75"}
    N8["8 · tardanzas += 1<br/>L76"]
    N9{"9 · D5: ¿JUSTIFICADO?<br/>L78"}
    N10["10 · justificados += 1<br/>L79"]
    N11["11 · ausencias += 1<br/>L81"]
    N12["12 · total, asistencia y porcentaje<br/>L85-91"]
    N13{"13 · D6: ¿ausencias mayor que max_faltas?<br/>L94"}
    N14["14 · NO_ALCANZA: exceso de faltas<br/>L95-96"]
    N15{"15 · D7: ¿porcentaje menor que umbral?<br/>L98"}
    N16["16 · NO_ALCANZA: bajo el mínimo<br/>L99-100"]
    N17["17 · REGULAR<br/>L102-103"]
    N18["18 · devolver el resultado<br/>L105-114"]
    N19(("19 · fin"))

    N1 -->|V| N2
    N1 -->|F| N3
    N2 --> N19
    N3 --> N4
    N4 -->|V: hay registro| N5
    N4 -->|F: terminó| N12
    N5 -->|V| N6
    N5 -->|F| N7
    N6 --> N4
    N7 -->|V| N8
    N7 -->|F| N9
    N8 --> N4
    N9 -->|V| N10
    N9 -->|F| N11
    N10 --> N4
    N11 --> N4
    N12 --> N13
    N13 -->|V| N14
    N13 -->|F| N15
    N14 --> N18
    N15 -->|V| N16
    N15 -->|F| N17
    N16 --> N18
    N17 --> N18
    N18 --> N19
```

### 2.4 Aristas

| # | Arista | # | Arista | # | Arista |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 → 2 (D1 V) | 10 | 7 → 8 (D4 V) | 19 | 13 → 15 (D6 F) |
| 2 | 1 → 3 (D1 F) | 11 | 7 → 9 (D4 F) | 20 | 14 → 18 |
| 3 | 2 → 19 | 12 | 8 → 4 | 21 | 15 → 16 (D7 V) |
| 4 | 3 → 4 | 13 | 9 → 10 (D5 V) | 22 | 15 → 17 (D7 F) |
| 5 | 4 → 5 (D2 V) | 14 | 9 → 11 (D5 F) | 23 | 16 → 18 |
| 6 | 4 → 12 (D2 F) | 15 | 10 → 4 | 24 | 17 → 18 |
| 7 | 5 → 6 (D3 V) | 16 | 11 → 4 | 25 | 18 → 19 |
| 8 | 5 → 7 (D3 F) | 17 | 12 → 13 | | |
| 9 | 6 → 4 | 18 | 13 → 14 (D6 V) | | |

**N = 19 nodos, E = 25 aristas, P = 7 nodos predicado (1, 4, 5, 7, 9, 13 y 15).**

### 2.5 Complejidad ciclomática

| Fórmula | Cálculo | V(G) |
| --- | --- | --- |
| E − N + 2 | 25 − 19 + 2 | **8** |
| P + 1 | 7 + 1 | **8** |
| Regiones | 7 cerradas + 1 exterior | **8** |

Regiones del grafo:

| Región | Encerrada por |
| --- | --- |
| R1 | 1 → 2 → 19 y 1 → 3 → … → 18 → 19 (D1) |
| R2 | El ciclo 4 → 5 → 6 → 4 (D2, el bucle) |
| R3 | 5 → 6 → 4 y 5 → 7 → 8 → 4 (D3) |
| R4 | 7 → 8 → 4 y 7 → 9 → 10 → 4 (D4) |
| R5 | 9 → 10 → 4 y 9 → 11 → 4 (D5) |
| R6 | 13 → 14 → 18 y 13 → 15 → … → 18 (D6) |
| R7 | 15 → 16 → 18 y 15 → 17 → 18 (D7) |
| R8 | Región exterior |

radon da el mismo valor: `M 45:4 CalculadoraAsistencia.calcular_porcentaje - B (8)` (ver `docs/evidencias/radon.txt`).

### 2.6 Un camino que no es posible por sí solo

Con el método del **camino base** se parte de un camino típico y se cambia **una decisión cada vez**.
Al cambiar D2 en su primera evaluación sale este camino:

> 1 → 3 → 4 → 12 → 13 → 15 → 17 → 18 → 19 (D1 F y el bucle **sin ninguna vuelta**)

**No es posible.** Para llegar al nodo 3, D1 tiene que ser falsa, o sea que la lista tiene al menos un
registro. Y si la lista tiene al menos un registro, el `for` da al menos una vuelta: en su primera
evaluación D2 es siempre V. Ningún dato de entrada recorre ese camino.

**Reemplazo:** se cambia D2 en su **segunda** evaluación, con un bucle que da dos vueltas
(camino 3: lista [PRESENTE, PRESENTE]). Este camino sí es posible y prueba que el bucle repite
el conteo correctamente.

### 2.7 Caminos independientes y datos de prueba

P = PRESENTE, T = TARDANZA, J = JUSTIFICADO, A = AUSENTE. Fórmula: (P + 1 × J + 0,5 × T) ÷ total × 100.
Para abreviar, una vuelta del bucle se escribe como su ciclo:

- vuelta P = 5 → 6 → 4
- vuelta T = 5 → 7 → 8 → 4
- vuelta J = 5 → 7 → 9 → 10 → 4
- vuelta A = 5 → 7 → 9 → 11 → 4

| Camino | Nodos | Qué cambia | Entrada | Resultado esperado | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 → 2 → 19 | D1 V | `[]` | 0 %, SIN_REGISTROS, desglose en 0 | `test_CB_C1_RF4_2_sin_registros` |
| 2 | 1-3-4-(vuelta P)-12-13-15-17-18-19 | **Camino base**: D1 F, D3 V, D6 F, D7 F | [P] | 100 %, REGULAR | `test_CB_C2_RF4_3_un_presente_es_regular` |
| 3 | 1-3-4-(vuelta P)×2-12-13-15-17-18-19 | D2: segunda vuelta (reemplaza al camino imposible) | [P, P] | 100 %, REGULAR, 2 presentes | `test_CB_C3_RF4_1_bucle_con_dos_vueltas` |
| 4 | 1-3-4-(vuelta T)-12-13-15-16-18-19 | D3 F, D4 V; con eso D7 pasa a V | [T] | 50 %, NO_ALCANZA, "Porcentaje bajo el mínimo" | `test_CB_C4_RF4_3_una_tardanza_bajo_el_minimo` |
| 5 | 1-3-4-(vuelta J)-12-13-15-17-18-19 | D4 F, D5 V | [J] | 100 %, REGULAR | `test_CB_C5_RF4_1_un_justificado_es_regular` |
| 6 | 1-3-4-(vuelta A)-12-13-15-16-18-19 | D5 F (rama `else`); con eso D7 pasa a V | [A] | 0 %, NO_ALCANZA, "Porcentaje bajo el mínimo" | `test_CB_C6_RF4_4_una_ausencia_bajo_el_minimo` |
| 7 | 1-3-4-(vuelta P)×7-(vuelta A)×3-12-13-15-17-18-19 | D6 F y D7 F en sus límites (3 faltas, 70 %) | 7 P + 3 A | 70 %, REGULAR | `test_CB_C7_RF4_3_tres_faltas_y_setenta_por_ciento` |
| 8 | 1-3-4-(vuelta P)×10-(vuelta A)×4-12-13-14-18-19 | D6 V | 10 P + 4 A | 71,43 %, NO_ALCANZA, "Supera el máximo de faltas" | `test_CB_C8_RF4_5_cuatro_faltas_supera_el_maximo` |

### 2.8 Por qué los 8 caminos son independientes

En los caminos 3 y 7 no aparece ninguna arista que no esté ya en otro camino: lo que cambia es
**cuántas veces** se recorre cada arista. Por eso cada camino se escribe como un vector con la cantidad
de veces que pasa por cada arista. Los caminos son independientes si ninguno de esos vectores se
puede obtener combinando los demás.

Basta con mirar 8 de las 25 aristas, las que distinguen las salidas de cada decisión:

| Camino | 1→2 | 5→6 | 7→8 | 9→10 | 9→11 | 13→14 | 15→16 | 15→17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 |
| 4 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| 5 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 6 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| 7 | 0 | 7 | 0 | 0 | 3 | 0 | 0 | 1 |
| 8 | 0 | 10 | 0 | 0 | 4 | 1 | 0 | 0 |

El determinante de esta matriz de 8 × 8 es **3**. Como no es cero, las 8 filas son linealmente
independientes, y también lo son los 8 caminos completos: rango 8 = V(G).

Paso a paso, sin determinante:

- Camino 3 − camino 2 deja **solo** una vuelta P, así que el camino 3 no se puede formar con el 2.
- El camino 7 es el único que combina vueltas A con salida REGULAR (arista 15→17).
- El camino 8 es el único que pasa por 13→14.
- Los demás agregan una arista nueva: 1→2 (camino 1), 7→8 (camino 4), 9→10 (camino 5) y 9→11 (camino 6).

---

## 3. Resultados

| Verificación | Resultado | Evidencia |
| --- | --- | --- |
| V(G) calculado a mano = radon | 6 = 6 y 8 = 8 | `docs/evidencias/radon.txt` |
| Un test por camino independiente | 6 CB_R + 8 CB_C, todos en verde | `docs/evidencias/pytest.txt` |
| Cobertura de ramas de los métodos ★ con solo las pruebas CB | 100 % (ninguna línea de los dos métodos en "Missing") | `docs/evidencias/cobertura_caja_blanca.txt` |
| Complejidad del paquete `sca/` | 64 bloques analizados, promedio **A (2,30)**. Los únicos bloques con letra B son los dos métodos ★ (8 y 6), `justificar_falta()` (6) y la clase `CalculadoraAsistencia` (6, que es el valor de su método ★); todo lo demás es A | `docs/evidencias/radon.txt` |

**`justificar_falta()` (RF2.7) no es un módulo ★.** radon le da `B (6)`, el mismo valor que a
`registrar_asistencia()`, porque también tiene 5 decisiones de una sola condición: ¿el estudiante no
existe?, ¿la fecha es futura?, ¿no fue día de clase?, ¿no hay registro ese día?, ¿el registro no es una
ausencia? (la validación del motivo está aparte, en `_validar_motivo()`, con V(G) = 3). Se deja anotado
porque aparece en la salida de radon, pero el análisis de caminos de este documento es el de los dos
métodos marcados con ★ en el diagrama de clases. Por eso en `docs/evidencias/cobertura_caja_blanca.txt`
el archivo `sca/servicios.py` aparece con 49 %: las pruebas CB solo recorren `registrar_asistencia()`
(sus líneas 136–175 no están en "Missing"); `justificar_falta()` se verifica con las pruebas de caja
negra CN66–CN79.

Las pruebas inyectan `HorarioClase` y `CalculadoraAsistencia` con los valores de la especificación
(ver `tests/conftest.py`), así que los caminos y sus datos no cambian aunque se modifique `config.py`.
