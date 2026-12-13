# Guía de trabajo con Claude Code en VS Code

Cada fase es una conversación con Claude Code. Copia el prompt de la fase en el cuadro de Claude
y envíalo. Empieza con `/plan`: Claude muestra primero un plan en Markdown, tú lo revisas
(puedes comentarlo) y recién al aceptarlo escribe código.

Al terminar cada fase:

1. Revisa los cambios: paleta de comandos (`Ctrl+Shift+P`) → **Claude Code: Review Session Changes**.
2. Corre tú misma las pruebas en la terminal: `python -m pytest -v`.
3. Si todo está bien, pide: "haz commit con el mensaje que propusiste".
4. Si algo salió mal: pasa el mouse sobre tu mensaje anterior → flecha curva → **Rewind code to here**.

---

## Fase 0 — Preparación (una sola vez)

En la terminal de VS Code, dentro de la carpeta del proyecto:

```
git init
git add .
git commit -m "Fase 0: requerimientos y diagramas"
```

Abre Claude Code (ícono de Claude arriba a la derecha del editor, o **Claude Code** en la barra
de estado) y envía esto para comprobar que leyó `CLAUDE.md`:

```
Antes de empezar: resume en 5 puntos qué proyecto es, qué reglas de CLAUDE.md vas a seguir y
cómo deben estar construidos los dos módulos de McCabe. No escribas código todavía.
```

---

## Fase 1 — Base del proyecto

```
/plan Fase 1 — Base del proyecto.
Lee docs/requerimientos.md (secciones 2, 4 y 6) y docs/diagramas/clases_capas.puml.
1. Crea el entorno virtual .venv y requirements.txt (streamlit, pytest, pytest-cov, radon) e instálalos.
2. Crea config.py exactamente con las constantes de CLAUDE.md, cada una con su comentario.
3. Crea sca/__init__.py, sca/modelo.py, sca/excepciones.py y sca/persistencia.py
   (BaseDatos y los dos repositorios, con todas las restricciones de RNF1).
4. Crea tests/conftest.py con una base en memoria y tests/test_persistencia.py que demuestre
   RNF1.1 a RNF1.5 y RNF2.3 directamente sobre la base (el ID del requerimiento en cada nombre de test).
Ejecuta las pruebas y muéstrame el resultado. No avances a la fase 2.
```

## Fase 2 — Lógica de negocio

```
/plan Fase 2 — Lógica de negocio.
Implementa sca/validador.py, sca/horario.py, sca/calculadora.py y sca/servicios.py según
CLAUDE.md, docs/requerimientos.md (secciones 3 y 5) y docs/diagramas/clases_capas.puml.
Los dos métodos ★ deben seguir EXACTAMENTE la estructura de decisiones de CLAUDE.md.
Al terminar:
1. Ejecuta `radon cc sca -s -a` y confirma que registrar_asistencia da 6 y calcular_porcentaje da 8.
2. Ejecuta las pruebas de la fase 1 (deben seguir en verde).
3. Explícame cada método ★ línea por línea, señalando dónde está cada decisión D1, D2…
No escribas todavía las pruebas de caja negra ni de caja blanca.
```

## Fase 3 — Pruebas de caja negra y de caja blanca

```
/plan Fase 3 — Pruebas de caja negra y de caja blanca.
Caja negra:
- Crea docs/pruebas_caja_negra.md con una tabla: ID (CN01…), requerimiento, técnica
  (partición de equivalencia o valor límite), entrada y resultado esperado.
- Cubre todos los criterios de aceptación de las secciones 3 y 4 de docs/requerimientos.md,
  incluidos estos valores límite: código de 5, 6, 10 y 11 dígitos; nombres de 1, 2, 50 y 51
  caracteres; horas 07:59, 08:00, 08:10, 08:11, 10:00 y 10:01; un día sin clase; 69,99 % y
  70,00 %; 3 y 4 faltas; un estudiante con 4 faltas y más de 70 %; rango de fechas invertido;
  y registrar un estudiante y consultar un historial a las 23:00 (RNF2.1).
- Implementa cada fila en tests/test_caja_negra.py con el ID en el nombre del test.
Caja blanca, para cada módulo ★:
- Crea docs/mccabe.md con: el código con líneas numeradas, el grafo de flujo en Mermaid con
  nodos numerados, la lista de nodos y aristas, V(G) con las 3 fórmulas (E − N + 2, P + 1 y
  regiones), los caminos independientes y los datos de entrada de cada camino.
- Si un camino no es posible por sí solo (por ejemplo, el bucle sin iteraciones cuando hay
  registros), explica por qué y elige otro camino independiente que sí lo sea.
- Implementa un test por camino: tests/test_caja_blanca_registro.py (CB_R1 a CB_R6) y
  tests/test_caja_blanca_calculo.py (CB_C1 a CB_C8).
Ejecuta pytest con cobertura de ramas y radon, y guarda las salidas en docs/evidencias/.
```

## Fase 4 — Interfaz en Streamlit

```
/plan Fase 4 — Interfaz en Streamlit.
Crea app.py con tres pestañas: Estudiantes (CU01), Asistencia (CU02) e Historial (CU03, con
el botón "Calcular porcentaje" de CU04).
- Fecha y hora de llegada por defecto = ahora, pero editables (para la demostración).
- Errores de negocio con st.error y confirmaciones con st.success.
- Resultado del porcentaje: porcentaje, condición con color, motivo y desglose por estado.
- Crea seed_demo.py con datos de demostración: un estudiante Regular, uno con menos de 70 %
  y uno con 4 faltas pero más de 70 % (para mostrar RF4.5).
Dime cómo ejecutarlo y qué probar en la demo.
```

## Fase 5 — Evidencias y entrega

```
/plan Fase 5 — Evidencias y entrega.
1. Crea docs/matriz_trazabilidad.md: requerimiento → CU → clase → método → pruebas (CN y CB),
   tomando los IDs de los nombres de los tests. Señala cualquier requerimiento sin prueba.
2. Actualiza docs/evidencias/ con la salida final de pytest, cobertura y radon.
3. Escribe README.md: qué es, cómo instalar, cómo correr la app y las pruebas, y dónde está
   cada entregable.
4. Revisa que config.py sea el único lugar con parámetros y que el código coincida con los diagramas.
Al final, dame un guion de 5 minutos para la presentación.
```

Para subir a GitHub: crea un repositorio vacío en github.com y pide a Claude
"conecta este repositorio con <URL del repositorio> y haz push".
