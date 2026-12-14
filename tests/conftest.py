"""Fixtures compartidas: una base SQLite en memoria, nueva para cada prueba.

HorarioClase y CalculadoraAsistencia se construyen con los valores de la sección 2 de
docs/requerimientos.md escritos aquí a mano (inyección de dependencias), NO con los de
config.py. Así, si alguien cambia config.py, las pruebas CN y CB siguen verificando la
especificación, y la única que avisa del cambio es test_config_coincide_con_especificacion.
"""

from datetime import time

import pytest

from sca.calculadora import CalculadoraAsistencia
from sca.horario import HorarioClase
from sca.modelo import Estudiante
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes
from sca.servicios import ServicioAsistencia, ServicioEstudiantes


@pytest.fixture
def bd():
    """Base en memoria con su esquema. Se cierra al terminar la prueba."""
    base = BaseDatos(":memory:")
    yield base
    base.conectar().close()


@pytest.fixture
def repo_estudiantes(bd):
    """Repositorio de estudiantes sobre la base en memoria."""
    return RepositorioEstudiantes(bd)


@pytest.fixture
def repo_asistencias(bd):
    """Repositorio de asistencias sobre la misma base en memoria."""
    return RepositorioAsistencias(bd)


@pytest.fixture
def estudiante(repo_estudiantes):
    """Un estudiante ya guardado en la base."""
    est = Estudiante(codigo="1234567", nombres="Ana María", apellidos="Quispe Mamani")
    repo_estudiantes.guardar(est)
    return est


@pytest.fixture
def horario():
    """Horario de la especificación: lunes y miércoles, 08:00-10:00, tolerancia de 10 min."""
    return HorarioClase(
        dias_clase=["lunes", "miercoles"],
        hora_inicio=time(8, 0),
        hora_fin=time(10, 0),
        tolerancia_min=10,
    )


@pytest.fixture
def calculadora():
    """Calculadora de la especificación: mínimo 70 %, tardanza 0,5, justificada 1, máximo 3 faltas."""
    return CalculadoraAsistencia(
        umbral_minimo=70.0,
        peso_tardanza=0.5,
        peso_justificada=1.0,
        max_faltas=3,
    )


@pytest.fixture
def servicio_estudiantes(repo_estudiantes):
    """Servicio de estudiantes (CU01) sobre la base en memoria."""
    return ServicioEstudiantes(repo_estudiantes)


@pytest.fixture
def servicio_asistencia(repo_estudiantes, repo_asistencias, horario, calculadora):
    """Servicio de asistencia (CU02, CU03, CU04) con sus dependencias inyectadas."""
    return ServicioAsistencia(repo_estudiantes, repo_asistencias, horario, calculadora)
