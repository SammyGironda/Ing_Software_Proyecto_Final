"""Pruebas de caja negra sobre la interfaz (app.py), sin navegador.

Usan streamlit.testing.v1.AppTest, que ejecuta app.py como lo haría `streamlit run`
y permite escribir en los campos, pulsar botones y leer lo que se muestra.

Cada prueba usa una base SQLite temporal (tmp_path): se reemplaza config.RUTA_BD solo
durante la prueba, así nunca se toca data/asistencia.db.
"""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import config
from sca.modelo import Estudiante
from sca.persistencia import BaseDatos, RepositorioEstudiantes

RUTA_APP = Path(__file__).resolve().parent.parent / "app.py"


@pytest.fixture
def ruta_bd(tmp_path, monkeypatch):
    """Ruta de una base temporal que app.py usará en lugar de data/asistencia.db."""
    ruta = tmp_path / "asistencia.db"
    monkeypatch.setattr(config, "RUTA_BD", str(ruta))
    st.cache_resource.clear()  # que app.py arme sus servicios con la ruta temporal
    yield ruta
    st.cache_resource.clear()


def _abrir_app() -> AppTest:
    """Ejecuta app.py y verifica que cargue sin excepciones."""
    app = AppTest.from_file(str(RUTA_APP), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def _estudiantes_guardados(ruta: Path) -> list[Estudiante]:
    """Lee directamente de la base temporal los estudiantes guardados."""
    bd = BaseDatos(str(ruta))
    try:
        return RepositorioEstudiantes(bd).listar()
    finally:
        bd.conectar().close()


def test_CN51_RF3_3_mensaje_sin_registros(ruta_bd):
    """Un estudiante sin asistencias: la pestaña Historial muestra "Sin registros en el período"."""
    bd = BaseDatos(str(ruta_bd))
    RepositorioEstudiantes(bd).guardar(
        Estudiante(codigo="1234567", nombres="Ana María", apellidos="Quispe Mamani")
    )
    bd.conectar().close()

    app = _abrir_app()

    assert app.selectbox(key="hist_estudiante").value == "1234567"
    mensajes = [info.value for info in app.info]
    assert "Sin registros en el período" in mensajes


def test_CN52_RF1_2_codigo_de_5_digitos_se_rechaza_en_pantalla(ruta_bd):
    """Código "12345" en la pantalla Estudiantes: error que indica el campo y no se guarda nada."""
    app = _abrir_app()

    app.text_input(key="est_codigo").input("12345")
    app.text_input(key="est_nombres").input("Ana María")
    app.text_input(key="est_apellidos").input("Quispe Mamani")
    app.button(key="btn_registrar_estudiante").click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.error[0].value.startswith("Código")
    assert len(app.success) == 0
    assert _estudiantes_guardados(ruta_bd) == []
