"""Pruebas de caja blanca de ServicioAsistencia.registrar_asistencia() — módulo McCabe 1.

V(G) = 6, así que hay 6 caminos independientes y un test por camino (CB_R1 a CB_R6).
El grafo de flujo, los nodos y los caminos están en docs/mccabe.md.
Cada test indica el camino de nodos que recorre y el valor de cada decisión (V = verdadero, F = falso).
"""

from datetime import date, time

import pytest

from sca.excepciones import AsistenciaDuplicada, EstudianteNoEncontrado, FueraDeHorario
from sca.modelo import EstadoAsistencia

LUNES = date(2026, 12, 14)
MARTES = date(2026, 12, 15)


def test_CB_R1_RF2_4_estudiante_no_existe(servicio_asistencia):
    """Camino 1: 1 → 2 → 11. D1 = V. Código no registrado → EstudianteNoEncontrado."""
    with pytest.raises(EstudianteNoEncontrado):
        servicio_asistencia.registrar_asistencia(
            "9999999", LUNES, time(8, 5), EstadoAsistencia.PRESENTE
        )
    assert servicio_asistencia.consultar_historial("9999999") == []


def test_CB_R2_RF2_5_RNF1_6_fuera_de_horario(servicio_asistencia, estudiante):
    """Camino 2: 1 → 3 → 4 → 11. D1 = F, D2 = V. Martes (sin clase) → FueraDeHorario."""
    with pytest.raises(FueraDeHorario):
        servicio_asistencia.registrar_asistencia(
            estudiante.codigo, MARTES, time(9, 0), EstadoAsistencia.PRESENTE
        )
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == []


def test_CB_R3_RF2_3_asistencia_duplicada(servicio_asistencia, repo_asistencias, estudiante):
    """Camino 3: 1 → 3 → 5 → 6 → 11. D1 = F, D2 = F, D3 = V. Ya hay registro ese lunes."""
    servicio_asistencia.registrar_asistencia(
        estudiante.codigo, LUNES, time(8, 5), EstadoAsistencia.PRESENTE
    )
    assert repo_asistencias.existe(estudiante.codigo, LUNES)  # precondición de D3 = V
    with pytest.raises(AsistenciaDuplicada):
        servicio_asistencia.registrar_asistencia(
            estudiante.codigo, LUNES, time(9, 0), EstadoAsistencia.AUSENTE
        )
    assert len(servicio_asistencia.consultar_historial(estudiante.codigo)) == 1


def test_CB_R4_RF2_1_estado_no_presente_se_guarda_igual(servicio_asistencia, estudiante):
    """Camino 4: 1 → 3 → 5 → 7 → 10 → 11. D1..D3 = F, D4 = F. AUSENTE a las 08:30 → AUSENTE."""
    registro = servicio_asistencia.registrar_asistencia(
        estudiante.codigo, LUNES, time(8, 30), EstadoAsistencia.AUSENTE
    )
    assert registro.estado is EstadoAsistencia.AUSENTE
    assert registro.id is not None


def test_CB_R5_RF2_1_presente_a_tiempo(servicio_asistencia, estudiante):
    """Camino 5: 1 → 3 → 5 → 7 → 8 → 10 → 11. D4 = V, D5 = F. PRESENTE 08:05 → PRESENTE."""
    registro = servicio_asistencia.registrar_asistencia(
        estudiante.codigo, LUNES, time(8, 5), EstadoAsistencia.PRESENTE
    )
    assert registro.estado is EstadoAsistencia.PRESENTE
    assert registro.id is not None


def test_CB_R6_RF2_2_presente_tarde_es_tardanza(servicio_asistencia, estudiante):
    """Camino 6: 1 → 3 → 5 → 7 → 8 → 9 → 10 → 11. D4 = V, D5 = V. PRESENTE 08:30 → TARDANZA."""
    registro = servicio_asistencia.registrar_asistencia(
        estudiante.codigo, LUNES, time(8, 30), EstadoAsistencia.PRESENTE
    )
    assert registro.estado is EstadoAsistencia.TARDANZA
    [guardado] = servicio_asistencia.consultar_historial(estudiante.codigo)
    assert guardado.estado is EstadoAsistencia.TARDANZA
