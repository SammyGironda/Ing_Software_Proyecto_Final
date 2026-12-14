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
`calcular_porcentaje()` en la 46 de `sca/calculadora.py`, igual que los informa radon.

**Ni las correcciones de la revisión (fase 6A) ni RF2.7 (fase 7.1) cambiaron estos dos métodos.**
La regla de RF2.6 vive en `app.py` y la de RF2.7 en un método aparte (`justificar_falta()`),
justamente para no tocar la complejidad de los dos módulos ★.

**RF4.6 (porcentaje sobre las clases pasadas) sí los tocó, pero sin cambiar su grafo:**

- `registrar_asistencia()` ahora llama a `guardar(registro, anotar_clase=True)`, que guarda el registro
  y anota su fecha en la lista de clases en la misma transacción. Es una llamada, no una decisión: las
  líneas y el grafo son los mismos (N = 11, E = 15, P = 5 → **6**). El `if anotar_clase` vive en el
  repositorio, no en el módulo ★.
- `calcular_porcentaje()` recibe un segundo parámetro, `total_clases`. D1 pasó de "¿la lista está
  vacía?" a "¿hubo cero clases?", y antes de la fórmula se suman a las ausencias las clases sin registro
  con una resta (`total_clases − len(registros)`), sin ninguna decisión. Los nodos y las aristas son
  los mismos (N = 19, E = 25, P = 7 → **8**); lo que cambia es que **el camino con el bucle sin
  vueltas, que antes era imposible, ahora es posible** (sección 2.6), así que CB_C3 lo prueba.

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
147          Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RF4.6, RNF1.6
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
168          # Guarda el registro y anota la fecha en la lista de clases (RF2.1, RF4.6)
169          registro = RegistroAsistencia(
170              codigo_estudiante=codigo,
171              fecha=fecha,
172              hora_llegada=hora_llegada,
173              estado=estado,
174          )
175          return self._repo_asistencias.guardar(registro, anotar_clase=True)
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
| 10 | 169–175 | Crear el registro, guardarlo (anotando la clase) y devolverlo | |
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
 46      def calcular_porcentaje(
 47          self, registros: list[RegistroAsistencia], total_clases: int
 48      ) -> ResultadoAsistencia:
 49          """★ Calcula porcentaje, condición, motivo y desglose sobre las clases pasadas.
 50
 51          `total_clases` es la cantidad de clases pasadas del período (la lista de clases,
 52          RF4.6) y `registros` son los del estudiante en esas clases: como mucho uno por clase.
 53          Las clases sin registro del estudiante cuentan como ausencia (RF4.1).
 54
 55          Módulo McCabe 2: 7 decisiones (D1-D7), V(G) = 8.
 56
 57          Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5, RF4.6
 58          """
 59          # D1: no hubo ninguna clase -> 0 % y "Sin registros", sin dividir entre cero (RF4.2)
 60          if total_clases == 0:
 61              return ResultadoAsistencia(
 62                  porcentaje=0.0,
 63                  condicion=CondicionAsistencia.SIN_REGISTROS,
 64                  motivo=MOTIVO_SIN_CLASES,
 65                  presentes=0,
 66                  tardanzas=0,
 67                  justificados=0,
 68                  ausencias=0,
 69                  total=0,
 70                  sin_registro=0,
 71              )
 72
 73          presentes = 0
 74          tardanzas = 0
 75          justificados = 0
 76          ausencias = 0
 77          # D2: recorre cada registro y lo cuenta según su estado (RF4.4)
 78          for registro in registros:
 79              # D3
 80              if registro.estado == EstadoAsistencia.PRESENTE:
 81                  presentes += 1
 82              # D4
 83              elif registro.estado == EstadoAsistencia.TARDANZA:
 84                  tardanzas += 1
 85              # D5
 86              elif registro.estado == EstadoAsistencia.JUSTIFICADO:
 87                  justificados += 1
 88              else:
 89                  ausencias += 1
 90
 91          # Las clases pasadas sin registro del estudiante también son ausencias (RF4.1).
 92          # Fórmula de RF4.1 sobre el total de clases. Se multiplica por 100 antes de dividir
 93          # para evitar errores de coma flotante en los límites (7 de 10 da 70.0 exacto).
 94          sin_registro = total_clases - len(registros)
 95          ausencias += sin_registro
 96          asistencia = (
 97              presentes
 98              + self.peso_justificada * justificados
 99              + self.peso_tardanza * tardanzas
100          )
101          porcentaje = round(asistencia * 100 / total_clases, 2)
102
103          # D6: más faltas que el máximo -> no alcanza, aunque el porcentaje sea alto (RF4.5)
104          if ausencias > self.max_faltas:
105              condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
106              motivo = MOTIVO_EXCESO_FALTAS
107          # D7: porcentaje bajo el umbral -> no alcanza (RF4.3)
108          elif porcentaje < self.umbral_minimo:
109              condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
110              motivo = MOTIVO_BAJO_MINIMO
111          else:
112              condicion = CondicionAsistencia.REGULAR
113              motivo = MOTIVO_REGULAR
114
115          return ResultadoAsistencia(
116              porcentaje=porcentaje,
117              condicion=condicion,
118              motivo=motivo,
119              presentes=presentes,
120              tardanzas=tardanzas,
121              justificados=justificados,
122              ausencias=ausencias,
123              total=total_clases,
124              sin_registro=sin_registro,
125          )
```

### 2.2 Nodos

| Nodo | Líneas | Contenido | ¿Decisión? |
| --- | --- | --- | --- |
| 1 | 60 | `total_clases == 0` | **D1** |
| 2 | 61–71 | Devolver 0 %, SIN_REGISTROS, "No hubo clases en el período" | |
| 3 | 73–76 | Poner los cuatro contadores en 0 | |
| 4 | 78 | `for registro in registros`: ¿queda otro registro? | **D2** |
| 5 | 80 | `registro.estado == PRESENTE` | **D3** |
| 6 | 81 | `presentes += 1` | |
| 7 | 83 | `registro.estado == TARDANZA` | **D4** |
| 8 | 84 | `tardanzas += 1` | |
| 9 | 86 | `registro.estado == JUSTIFICADO` | **D5** |
| 10 | 87 | `justificados += 1` | |
| 11 | 89 | `ausencias += 1` (rama `else`) | |
| 12 | 94–101 | Sumar a las ausencias las clases sin registro y calcular asistencia y porcentaje sobre `total_clases` | |
| 13 | 104 | `ausencias > self.max_faltas` | **D6** |
| 14 | 105–106 | NO_ALCANZA_MINIMO, "Supera el máximo de faltas" | |
| 15 | 108 | `porcentaje < self.umbral_minimo` | **D7** |
| 16 | 109–110 | NO_ALCANZA_MINIMO, "Porcentaje bajo el mínimo" | |
| 17 | 112–113 | REGULAR, "Cumple la asistencia mínima" | |
| 18 | 115–125 | Devolver el resultado | |
| 19 | — | Fin del método | |

### 2.3 Grafo de flujo

```mermaid
flowchart TD
    N1{"1 · D1: ¿cero clases?<br/>L60"}
    N2["2 · devolver 0 %, SIN_REGISTROS<br/>L61-71"]
    N3["3 · contadores en 0<br/>L73-76"]
    N4{"4 · D2: ¿queda otro registro?<br/>for, L78"}
    N5{"5 · D3: ¿PRESENTE?<br/>L80"}
    N6["6 · presentes += 1<br/>L81"]
    N7{"7 · D4: ¿TARDANZA?<br/>L83"}
    N8["8 · tardanzas += 1<br/>L84"]
    N9{"9 · D5: ¿JUSTIFICADO?<br/>L86"}
    N10["10 · justificados += 1<br/>L87"]
    N11["11 · ausencias += 1<br/>L89"]
    N12["12 · clases sin registro a ausencias,<br/>asistencia y porcentaje · L94-101"]
    N13{"13 · D6: ¿ausencias mayor que max_faltas?<br/>L104"}
    N14["14 · NO_ALCANZA: exceso de faltas<br/>L105-106"]
    N15{"15 · D7: ¿porcentaje menor que umbral?<br/>L108"}
    N16["16 · NO_ALCANZA: bajo el mínimo<br/>L109-110"]
    N17["17 · REGULAR<br/>L112-113"]
    N18["18 · devolver el resultado<br/>L115-125"]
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

radon da el mismo valor: `M 46:4 CalculadoraAsistencia.calcular_porcentaje - B (8)` (ver `docs/evidencias/radon.txt`).

### 2.6 El camino que antes era imposible

Con el método del **camino base** se parte de un camino típico y se cambia **una decisión cada vez**.
Al cambiar D2 en su primera evaluación (el bucle **sin ninguna vuelta**) sale este camino:

> 1 → 3 → 4 → 12 → 13 → 15 → … (D1 F y D2 F en su primera evaluación)

**Antes de RF4.6 no era posible.** D1 preguntaba "¿la lista está vacía?": para llegar al nodo 3 la
lista tenía al menos un registro, y entonces el `for` daba al menos una vuelta. Ningún dato recorría
ese camino, y CB_C3 lo reemplazaba con un bucle de dos vueltas.

**Con RF4.6 sí es posible.** D1 ahora pregunta por el **total de clases**, que llega aparte de los
registros. Un estudiante **sin ningún registro en un período con clases** pasa D1 por F (hubo clases)
y el bucle no da ninguna vuelta (no tiene registros): es justamente el caso nuevo que pidió RF4.6,
"las clases sin registro cuentan como ausencia".

Igual que en los caminos 4 y 6, cambiar esa decisión arrastra otra: sin vueltas no hay presentes,
tardanzas ni justificados, así que el porcentaje es 0 % y **D7 pasa a V** (0 < 70). Con 2 clases sin
registro, D6 es F (2 faltas no superan el máximo de 3), y el camino completo queda:

> 1 → 3 → 4 → 12 → 13 → 15 → 16 → 18 → 19 (camino 3: `registros = []`, `total_clases = 2`)

La variante que termina en REGULAR (… 15 → 17) sigue siendo imposible: sin vueltas el porcentaje
siempre es 0 %, y 0 % nunca alcanza el 70 %.

### 2.7 Caminos independientes y datos de prueba

P = PRESENTE, T = TARDANZA, J = JUSTIFICADO, A = AUSENTE. Fórmula: (P + 1 × J + 0,5 × T) ÷ total de
clases × 100. Salvo en los caminos 1 y 3, hay una clase por registro (`total_clases` = cantidad de
registros), así que ninguna clase queda sin registro.
Para abreviar, una vuelta del bucle se escribe como su ciclo:

- vuelta P = 5 → 6 → 4
- vuelta T = 5 → 7 → 8 → 4
- vuelta J = 5 → 7 → 9 → 10 → 4
- vuelta A = 5 → 7 → 9 → 11 → 4

| Camino | Nodos | Qué cambia | Entrada | Resultado esperado | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 → 2 → 19 | D1 V | `[]`, 0 clases | 0 %, SIN_REGISTROS, "No hubo clases en el período", desglose en 0 | `test_CB_C1_RF4_2_sin_clases_pasadas` |
| 2 | 1-3-4-(vuelta P)-12-13-15-17-18-19 | **Camino base**: D1 F, D3 V, D6 F, D7 F | [P] | 100 %, REGULAR | `test_CB_C2_RF4_3_un_presente_es_regular` |
| 3 | 1-3-4-12-13-15-16-18-19 | D2 F en su primera evaluación (bucle sin vueltas); con eso D7 pasa a V | `[]`, 2 clases | 0 %, NO_ALCANZA, "Porcentaje bajo el mínimo", 2 ausencias sin registro | `test_CB_C3_RF4_1_clases_sin_registro_cuentan_como_ausencia` |
| 4 | 1-3-4-(vuelta T)-12-13-15-16-18-19 | D3 F, D4 V; con eso D7 pasa a V | [T] | 50 %, NO_ALCANZA, "Porcentaje bajo el mínimo" | `test_CB_C4_RF4_3_una_tardanza_bajo_el_minimo` |
| 5 | 1-3-4-(vuelta J)-12-13-15-17-18-19 | D4 F, D5 V | [J] | 100 %, REGULAR | `test_CB_C5_RF4_1_un_justificado_es_regular` |
| 6 | 1-3-4-(vuelta A)-12-13-15-16-18-19 | D5 F (rama `else`); con eso D7 pasa a V | [A] | 0 %, NO_ALCANZA, "Porcentaje bajo el mínimo" | `test_CB_C6_RF4_4_una_ausencia_bajo_el_minimo` |
| 7 | 1-3-4-(vuelta P)×7-(vuelta A)×3-12-13-15-17-18-19 | D6 F y D7 F en sus límites (3 faltas, 70 %) | 7 P + 3 A | 70 %, REGULAR | `test_CB_C7_RF4_3_tres_faltas_y_setenta_por_ciento` |
| 8 | 1-3-4-(vuelta P)×10-(vuelta A)×4-12-13-14-18-19 | D6 V | 10 P + 4 A | 71,43 %, NO_ALCANZA, "Supera el máximo de faltas" | `test_CB_C8_RF4_5_cuatro_faltas_supera_el_maximo` |

### 2.8 Por qué los 8 caminos son independientes

En el camino 7 no aparece ninguna arista que no esté ya en otro camino: lo que cambia es
**cuántas veces** se recorre cada arista. Por eso cada camino se escribe como un vector con la cantidad
de veces que pasa por cada arista. Los caminos son independientes si ninguno de esos vectores se
puede obtener combinando los demás.

Basta con mirar 8 de las 25 aristas, las que distinguen las salidas de cada decisión:

| Camino | 1→2 | 5→6 | 7→8 | 9→10 | 9→11 | 13→14 | 15→16 | 15→17 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 4 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| 5 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 6 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| 7 | 0 | 7 | 0 | 0 | 3 | 0 | 0 | 1 |
| 8 | 0 | 10 | 0 | 0 | 4 | 1 | 0 | 0 |

El determinante de esta matriz de 8 × 8 es **6**. Como no es cero, las 8 filas son linealmente
independientes, y también lo son los 8 caminos completos: rango 8 = V(G).

Paso a paso, sin determinante:

- El camino 3 es el único que llega a 15→16 sin pasar por ninguna rama del bucle (5→6, 7→8,
  9→10, 9→11): no se puede formar con el 4 ni con el 6, que también terminan en 15→16 pero con una
  vuelta T o una vuelta A.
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
| Complejidad del paquete `sca/` | 66 bloques analizados, promedio **A (2,44)**. Los únicos bloques con letra B son los dos métodos ★ (8 y 6), `justificar_falta()` (6) y la clase `CalculadoraAsistencia` (6, que es el valor de su método ★); todo lo demás es A | `docs/evidencias/radon.txt` |

**`justificar_falta()` (RF2.7) no es un módulo ★.** radon le da `B (6)`, el mismo valor que a
`registrar_asistencia()`, porque también tiene 5 decisiones de una sola condición: ¿el estudiante no
existe?, ¿la fecha es futura?, ¿no fue día de clase?, ¿no hay registro ese día?, ¿el registro no es una
ausencia? (la validación del motivo está aparte, en `_validar_motivo()`, con V(G) = 3). Se deja anotado
porque aparece en la salida de radon, pero el análisis de caminos de este documento es el de los dos
métodos marcados con ★ en el diagrama de clases. Por eso en `docs/evidencias/cobertura_caja_blanca.txt`
el archivo `sca/servicios.py` aparece con 46 %: las pruebas CB solo recorren `registrar_asistencia()`
(sus líneas 136–175 no están en "Missing"); `justificar_falta()` se verifica con las pruebas de caja
negra CN66–CN79, y `obtener_porcentaje()` y `listar_clases()` (RF4.6) con CN80–CN85 y CN88.

Las pruebas inyectan `HorarioClase` y `CalculadoraAsistencia` con los valores de la especificación
(ver `tests/conftest.py`), así que los caminos y sus datos no cambian aunque se modifique `config.py`.
