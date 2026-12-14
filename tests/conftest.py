"""Fixtures compartidas: una base SQLite en memoria, nueva para cada prueba."""

import pytest

from sca.modelo import Estudiante
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes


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
