"""Pruebas de caja blanca de CalculadoraAsistencia.calcular_porcentaje() — módulo McCabe 2.

V(G) = 8, así que hay 8 caminos independientes y un test por camino (CB_C1 a CB_C8).
El grafo de flujo, los nodos y los caminos están en docs/mccabe.md.

El camino "lista con registros pero el bucle no da ninguna vuelta" es imposible (si la lista
no está vacía, el for da al menos una vuelta); CB_C3 lo reemplaza con un bucle de dos vueltas.
"""

from datetime import date, time, timedelta

from sca.modelo import CondicionAsistencia, EstadoAsistencia, RegistroAsistencia

P = EstadoAsistencia.PRESENTE
T = EstadoAsistencia.TARDANZA
J = EstadoAsistencia.JUSTIFICADO
A = EstadoAsistencia.AUSENTE


def _registros(*estados):
    """Un registro por estado, cada uno en una fecha distinta."""
    inicio = date(2026, 1, 1)
    return [
        RegistroAsistencia("1234567", inicio + timedelta(days=i), time(8, 0), estado)
        for i, estado in enumerate(estados)
    ]


def _desglose(resultado):
    """(presentes, tardanzas, justificados, ausencias, total) de un resultado."""
    return (
        resultado.presentes,
        resultado.tardanzas,
        resultado.justificados,
        resultado.ausencias,
        resultado.total,
    )


def test_CB_C1_RF4_2_sin_registros(calculadora):
    """Camino 1: 1 → 2 → 19. D1 = V. Lista vacía → 0 %, SIN_REGISTROS."""
    resultado = calculadora.calcular_porcentaje([])
    assert resultado.porcentaje == 0.0
    assert resultado.condicion is CondicionAsistencia.SIN_REGISTROS
    assert _desglose(resultado) == (0, 0, 0, 0, 0)


def test_CB_C2_RF4_3_un_presente_es_regular(calculadora):
    """Camino 2 (camino base): 1-3-4-5-6-4-12-13-15-17-18-19. D3 = V, D6 = F, D7 = F."""
    resultado = calculadora.calcular_porcentaje(_registros(P))
    assert resultado.porcentaje == 100.0
    assert resultado.condicion is CondicionAsistencia.REGULAR
    assert _desglose(resultado) == (1, 0, 0, 0, 1)


def test_CB_C3_RF4_1_bucle_con_dos_vueltas(calculadora):
    """Camino 3: 1-3-4-(5-6-4)×2-12-13-15-17-18-19. D2 da una segunda vuelta.

    Reemplaza al camino imposible 1-3-4-12-... (lista no vacía y bucle sin vueltas).
    """
    resultado = calculadora.calcular_porcentaje(_registros(P, P))
    assert resultado.porcentaje == 100.0
    assert resultado.condicion is CondicionAsistencia.REGULAR
    assert _desglose(resultado) == (2, 0, 0, 0, 2)


def test_CB_C4_RF4_3_una_tardanza_bajo_el_minimo(calculadora):
    """Camino 4: 1-3-4-5-7-8-4-12-13-15-16-18-19. D3 = F, D4 = V, D7 = V. 50 %."""
    resultado = calculadora.calcular_porcentaje(_registros(T))
    assert resultado.porcentaje == 50.0
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Porcentaje bajo el mínimo"
    assert _desglose(resultado) == (0, 1, 0, 0, 1)


def test_CB_C5_RF4_1_un_justificado_es_regular(calculadora):
    """Camino 5: 1-3-4-5-7-9-10-4-12-13-15-17-18-19. D4 = F, D5 = V. 100 %."""
    resultado = calculadora.calcular_porcentaje(_registros(J))
    assert resultado.porcentaje == 100.0
    assert resultado.condicion is CondicionAsistencia.REGULAR
    assert _desglose(resultado) == (0, 0, 1, 0, 1)


def test_CB_C6_RF4_4_una_ausencia_bajo_el_minimo(calculadora):
    """Camino 6: 1-3-4-5-7-9-11-4-12-13-15-16-18-19. D5 = F (else), D7 = V. 0 %."""
    resultado = calculadora.calcular_porcentaje(_registros(A))
    assert resultado.porcentaje == 0.0
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Porcentaje bajo el mínimo"
    assert _desglose(resultado) == (0, 0, 0, 1, 1)


def test_CB_C7_RF4_3_tres_faltas_y_setenta_por_ciento(calculadora):
    """Camino 7: 1-3-4-(5-6-4)×7-(5-7-9-11-4)×3-12-13-15-17-18-19. D6 = F y D7 = F en el límite."""
    resultado = calculadora.calcular_porcentaje(_registros(*[P] * 7, *[A] * 3))
    assert resultado.porcentaje == 70.0
    assert resultado.condicion is CondicionAsistencia.REGULAR
    assert _desglose(resultado) == (7, 0, 0, 3, 10)


def test_CB_C8_RF4_5_cuatro_faltas_supera_el_maximo(calculadora):
    """Camino 8: 1-3-4-(5-6-4)×10-(5-7-9-11-4)×4-12-13-14-18-19. D6 = V. 71,43 %."""
    resultado = calculadora.calcular_porcentaje(_registros(*[P] * 10, *[A] * 4))
    assert resultado.porcentaje == 71.43
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Supera el máximo de faltas"
    assert _desglose(resultado) == (10, 0, 0, 4, 14)
