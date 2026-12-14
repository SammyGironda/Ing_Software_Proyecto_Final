"""Verifica que config.py tenga los valores documentados en la sección 2 de docs/requerimientos.md.

Las pruebas CN y CB inyectan los valores de la especificación (ver conftest.py), así que
no fallan si se cambia config.py. Esta es la única prueba que avisa cuando config.py se
aparta de lo documentado: si el cambio es a propósito, hay que actualizar también la
especificación.

También verifica que un día de clase mal escrito en DIAS_CLASE se detecte con un mensaje
claro al crear HorarioClase (decisión 3 de CLAUDE.md).
"""

from datetime import time

import pytest

import config
from sca.horario import HorarioClase


def test_config_coincide_con_especificacion():
    """Cada parámetro de config.py tiene el valor de la sección 2 de la especificación."""
    # Días y horario de la clase (RF2.2, RF2.5, RNF1.6)
    assert config.DIAS_CLASE == ["lunes", "miercoles"]
    assert config.HORA_INICIO_CLASE == time(8, 0)
    assert config.HORA_FIN_CLASE == time(10, 0)
    assert config.TOLERANCIA_MINUTOS == 10
    # Cálculo del porcentaje (RF4.1, RF4.3, RF4.5)
    assert config.PESO_TARDANZA == 0.5
    assert config.PESO_JUSTIFICADA == 1.0
    assert config.UMBRAL_MINIMO == 70.0
    assert config.MAX_FALTAS == 3
    # Formato de los datos del estudiante (RF1.2)
    assert config.CODIGO_MIN_DIGITOS == 6
    assert config.CODIGO_MAX_DIGITOS == 10
    assert config.NOMBRE_MIN == 2
    assert config.NOMBRE_MAX == 50
    # Motivo de la justificación de una falta (RF2.7)
    assert config.MOTIVO_MIN == 3
    assert config.MOTIVO_MAX == 200
    # Filtro del historial y espera de la base (parámetros de la interfaz y la persistencia)
    assert config.DIAS_FILTRO_HISTORIAL == 30
    assert config.TIMEOUT_BD_SEGUNDOS == 10.0
    # Horario académico, solo informativo (RNF2.1)
    assert config.HORARIO_ACADEMICO == {
        "dias": ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado"],
        "hora_inicio": time(7, 0),
        "hora_fin": time(22, 0),
    }


def test_config_dia_de_clase_invalido_lanza_value_error():
    """Un nombre que no es un día de la semana ("lunez") se rechaza al crear HorarioClase."""
    with pytest.raises(ValueError, match=r"^Día de clase inválido: 'lunez'\. Use uno de estos: lunes"):
        HorarioClase(["lunes", "lunez"])
