"""Verificación automática de la trazabilidad: documentos contra nombres de las pruebas.

Ejecutar con:  python tools/verificar_trazabilidad.py

La regla del proyecto es que cada prueba lleva en su nombre su ID y TODOS los requerimientos
que verifica (por ejemplo `test_CN70_RF2_7_RF2_5_RNF1_6_dia_sin_clase_no_se_puede_justificar`),
y que aparece en la matriz exactamente en las filas de esos requerimientos. Este script
comprueba esa regla sola, sin ejecutar las pruebas:

1. Lee los nombres de las funciones `test_*` de `tests/*.py`.
2. Lee la columna CN y la columna CB de la sección 2 de `docs/matriz_trazabilidad.md` y la
   tabla "Cobertura de los criterios de aceptación" de `docs/pruebas_caja_negra.md`
   (expandiendo los rangos tipo `CN02–CN14`).
3. Compara en los dos sentidos: documento -> prueba y prueba -> documento.
4. Comprueba que los nombres de la columna "Otras" de la matriz existan de verdad en `tests/`.

Devuelve 0 si no hay discrepancias y 1 si hay alguna, para poder usarlo en una revisión.
"""

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_TESTS = RAIZ / "tests"
MATRIZ = RAIZ / "docs" / "matriz_trazabilidad.md"
CAJA_NEGRA = RAIZ / "docs" / "pruebas_caja_negra.md"

# Un ID de caso de prueba dentro de una celda de la tabla: CN01... o CB_R1 / CB_C1...
ID_CASO = re.compile(r"\b(CN\d+|CB_[RC]\d+)\b")
# Lo mismo dentro del nombre de una función: ahí los separadores son "_", que no es un
# límite de palabra, así que hacen falta estas dos miradas al costado.
ID_CASO_EN_NOMBRE = re.compile(r"(?<![A-Za-z0-9])(CN\d+|CB_[RC]\d+)(?!\d)")
# Un ID de requerimiento dentro del nombre de un test: RF2_7 -> RF2.7, RNF1_6 -> RNF1.6
ID_REQUERIMIENTO_EN_NOMBRE = re.compile(r"(?<![A-Za-z])(RNF|RF)(\d+)_(\d+)(?!\d)")
# Nombre de una función de prueba.
NOMBRE_TEST = re.compile(r"^def (test_\w+)", re.MULTILINE)
# Un rango de casos: CN02–CN14 (guion largo o corto).
RANGO = re.compile(r"\b(CN|CB_[RC])(\d+)\s*[–-]\s*(?:CN|CB_[RC])?(\d+)\b")


def numero(caso: str) -> int:
    """Devuelve la parte numérica de un ID de caso (CN07 -> 7)."""
    return int(re.sub(r"\D", "", caso))


def casos_de_celda(celda: str) -> set:
    """Saca los IDs de casos de una celda de la tabla, expandiendo los rangos.

    Quita lo que va entre paréntesis ("(pantalla)", "(y `test_persistencia.py`)") y el
    resaltado en negrita, porque son aclaraciones y no IDs.
    """
    celda = re.sub(r"\([^)]*\)", " ", celda).replace("*", " ")
    casos = set()
    for prefijo, desde, hasta in RANGO.findall(celda):
        ancho = len(desde)
        for valor in range(int(desde), int(hasta) + 1):
            casos.add(f"{prefijo}{str(valor).zfill(ancho)}")
    celda = RANGO.sub(" ", celda)
    casos.update(ID_CASO.findall(celda))
    return casos


def filas_de_tabla(texto: str, titulo: str, siguiente: str) -> list:
    """Devuelve las filas (listas de celdas) de la tabla que sigue a `titulo`."""
    inicio = texto.index(titulo) + len(titulo)
    fin = texto.index(siguiente, inicio) if siguiente in texto[inicio:] else len(texto)
    filas = []
    for linea in texto[inicio:fin].splitlines():
        linea = linea.strip()
        if not linea.startswith("|") or set(linea) <= set("|- "):
            continue
        celdas = [celda.strip() for celda in linea.strip("|").split("|")]
        filas.append(celdas)
    return filas


def requerimiento_valido(texto: str) -> bool:
    """Indica si la celda es un ID de requerimiento concreto (RF2.7, RNF1.6)."""
    return bool(re.fullmatch(r"(RNF|RF)\d+\.\d+", texto.replace("*", "").strip()))


def leer_nombres_de_tests() -> list:
    """Nombres de todas las funciones test_* de tests/*.py."""
    nombres = []
    for archivo in sorted(CARPETA_TESTS.glob("test_*.py")):
        nombres.extend(NOMBRE_TEST.findall(archivo.read_text(encoding="utf-8")))
    return nombres


def casos_por_requerimiento_segun_tests(nombres: list) -> dict:
    """requerimiento -> conjunto de IDs de caso, leído de los NOMBRES de las pruebas."""
    mapa = {}
    for nombre in nombres:
        casos = ID_CASO_EN_NOMBRE.findall(nombre)
        if not casos:
            continue  # pruebas sin ID (persistencia y configuración): van en "Otras"
        for tipo, mayor, menor in ID_REQUERIMIENTO_EN_NOMBRE.findall(nombre):
            mapa.setdefault(f"{tipo}{mayor}.{menor}", set()).update(casos)
    return mapa


def comparar(titulo: str, esperado: dict, real: dict, informe: list) -> int:
    """Compara dos mapas requerimiento -> casos en los dos sentidos. Devuelve las discrepancias."""
    discrepancias = 0
    informe.append(f"\n{titulo}")
    for requerimiento in sorted(set(esperado) | set(real), key=orden_requerimiento):
        documentados = esperado.get(requerimiento, set())
        en_nombres = real.get(requerimiento, set())
        faltan = documentados - en_nombres
        sobran = en_nombres - documentados
        if not faltan and not sobran:
            informe.append(f"  OK  {requerimiento:8} {len(documentados)} caso(s)")
            continue
        discrepancias += len(faltan) + len(sobran)
        if faltan:
            informe.append(
                f"  !!  {requerimiento:8} en el documento pero NO en el nombre de ninguna "
                f"prueba: {', '.join(sorted(faltan, key=numero))}"
            )
        if sobran:
            informe.append(
                f"  !!  {requerimiento:8} en el nombre de una prueba pero NO en esa fila del "
                f"documento: {', '.join(sorted(sobran, key=numero))}"
            )
    return discrepancias


def orden_requerimiento(requerimiento: str) -> tuple:
    """Ordena RF antes que RNF y por número (RF2.7 antes que RF10.1)."""
    tipo, mayor, menor = re.fullmatch(r"(RNF|RF)(\d+)\.(\d+)", requerimiento).groups()
    return (tipo == "RNF", int(mayor), int(menor))


def main() -> int:
    """Corre las cuatro comprobaciones y escribe el informe."""
    nombres = leer_nombres_de_tests()
    segun_tests = casos_por_requerimiento_segun_tests(nombres)

    texto_matriz = MATRIZ.read_text(encoding="utf-8")
    filas_matriz = filas_de_tabla(texto_matriz, "## 2. Matriz principal", "## 3.")
    segun_matriz = {}
    nombres_en_otras = set()
    for celdas in filas_matriz:
        if not requerimiento_valido(celdas[0]):
            continue
        requerimiento = celdas[0].replace("*", "").strip()
        segun_matriz[requerimiento] = casos_de_celda(celdas[4]) | casos_de_celda(celdas[5])
        nombres_en_otras.update(re.findall(r"test_\w+", celdas[6]))

    texto_negra = CAJA_NEGRA.read_text(encoding="utf-8")
    filas_negra = filas_de_tabla(
        texto_negra, "## Cobertura de los criterios de aceptación", "## Parámetros usados"
    )
    segun_caja_negra = {
        celdas[0].replace("*", "").strip(): casos_de_celda(celdas[1])
        for celdas in filas_negra
        if requerimiento_valido(celdas[0])
    }

    informe = ["VERIFICACIÓN AUTOMÁTICA DE TRAZABILIDAD", "=" * 72]
    informe.append(f"Pruebas encontradas en tests/: {len(nombres)} funciones")
    informe.append(f"Requerimientos en la matriz:   {len(segun_matriz)}")

    total = 0
    total += comparar(
        "1) docs/matriz_trazabilidad.md (columnas CN y CB)  <->  nombres de las pruebas",
        segun_matriz,
        segun_tests,
        informe,
    )
    # La tabla de cobertura solo tiene casos CN: se compara contra los CN de los nombres.
    solo_cn = {
        requerimiento: {caso for caso in casos if caso.startswith("CN")}
        for requerimiento, casos in segun_tests.items()
    }
    total += comparar(
        "2) docs/pruebas_caja_negra.md (cobertura)  <->  nombres de las pruebas",
        segun_caja_negra,
        solo_cn,
        informe,
    )

    informe.append("\n3) La columna CN de la matriz dice lo mismo que la tabla de cobertura")
    for requerimiento in sorted(set(segun_matriz) | set(segun_caja_negra), key=orden_requerimiento):
        cn_matriz = {c for c in segun_matriz.get(requerimiento, set()) if c.startswith("CN")}
        cn_doc = segun_caja_negra.get(requerimiento, set())
        if cn_matriz == cn_doc:
            continue
        total += 1
        informe.append(
            f"  !!  {requerimiento:8} matriz: {', '.join(sorted(cn_matriz, key=numero)) or '—'} "
            f"| cobertura: {', '.join(sorted(cn_doc, key=numero)) or '—'}"
        )
    if total == 0 or all("!!" not in linea for linea in informe[-5:]):
        informe.append("  OK  las dos tablas coinciden en todas las filas")

    informe.append('\n4) Nombres citados en la columna "Otras" de la matriz')
    existentes = set(nombres)
    faltantes = sorted(nombre for nombre in nombres_en_otras if nombre not in existentes)
    for nombre in faltantes:
        total += 1
        informe.append(f"  !!  la matriz cita {nombre}, que no existe en tests/")
    if not faltantes:
        informe.append(f"  OK  las {len(nombres_en_otras)} funciones citadas existen en tests/")

    informe.append("=" * 72)
    informe.append(f"TOTAL DISCREPANCIAS: {total}")
    print("\n".join(informe))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
