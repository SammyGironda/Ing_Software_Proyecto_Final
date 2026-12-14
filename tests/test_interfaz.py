"""Pruebas de caja negra sobre la interfaz (app.py), sin navegador.

Usan streamlit.testing.v1.AppTest, que ejecuta app.py como lo haría `streamlit run`
y permite escribir en los campos, pulsar botones y leer lo que se muestra.

Cada prueba usa una base SQLite temporal (tmp_path): se reemplaza config.RUTA_BD solo
durante la prueba, así nunca se toca data/asistencia.db.

El reloj se simula con la fixture `reloj`, sin tocar app.py: Streamlit vuelve a ejecutar
el archivo en cada corrida, así que su `from datetime import datetime` toma cada vez la
clase que está en el módulo datetime, y la fixture la reemplaza por una subclase cuyo
now() devuelve una hora que la prueba puede adelantar.
"""

import datetime as modulo_datetime
import sqlite3
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import config
from sca.modelo import EstadoAsistencia, Estudiante, RegistroAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes

RUTA_APP = Path(__file__).resolve().parent.parent / "app.py"

# Lunes 14/12/2026, día de clase de la especificación.
LUNES = date(2026, 12, 14)
LUNES_SIGUIENTE = date(2026, 12, 21)
LUNES_ANTERIOR = date(2026, 12, 7)
MARTES_ANTERIOR = date(2026, 12, 8)  # martes: no es día de clase
MIERCOLES_ANTERIOR = date(2026, 12, 9)


@pytest.fixture
def ruta_bd(tmp_path, monkeypatch):
    """Ruta de una base temporal que app.py usará en lugar de data/asistencia.db."""
    ruta = tmp_path / "asistencia.db"
    monkeypatch.setattr(config, "RUTA_BD", str(ruta))
    st.cache_resource.clear()  # que app.py arme sus servicios con la ruta temporal
    yield ruta
    st.cache_resource.clear()


@pytest.fixture
def reloj(monkeypatch):
    """Reloj simulado: empieza el lunes 14/12/2026 a las 08:05 y se puede adelantar.

    `reloj.adelantar_a(time(8, 30))` o `reloj.poner(datetime(...))` cambian lo que
    app.py verá en su próxima ejecución.
    """

    class RelojSimulado(modulo_datetime.datetime):
        """Subclase de datetime cuyo now() devuelve la hora que fija la prueba."""

        @classmethod
        def now(cls, tz=None):
            return RelojSimulado.momento

    RelojSimulado.momento = datetime(2026, 12, 14, 8, 5)
    RelojSimulado.poner = staticmethod(
        lambda momento: setattr(RelojSimulado, "momento", momento)
    )
    RelojSimulado.adelantar_a = staticmethod(
        lambda hora: setattr(
            RelojSimulado, "momento", datetime.combine(RelojSimulado.momento.date(), hora)
        )
    )
    monkeypatch.setattr(modulo_datetime, "datetime", RelojSimulado)
    return RelojSimulado


def _asistencias_guardadas(ruta: Path) -> list[RegistroAsistencia]:
    """Lee de la base temporal las asistencias del estudiante de prueba."""
    bd = BaseDatos(str(ruta))
    try:
        return RepositorioAsistencias(bd).listar_por_estudiante("1234567")
    finally:
        bd.conectar().close()


def _con_estudiante(ruta: Path) -> None:
    """Deja en la base temporal al estudiante de prueba 1234567."""
    bd = BaseDatos(str(ruta))
    RepositorioEstudiantes(bd).guardar(
        Estudiante(codigo="1234567", nombres="Ana María", apellidos="Quispe Mamani")
    )
    bd.conectar().close()


def _con_registro(
    ruta: Path,
    fecha: date,
    estado: EstadoAsistencia = EstadoAsistencia.PRESENTE,
    codigo: str = "1234567",
) -> None:
    """Deja en la base temporal un registro tomado en clase: su fecha queda en la lista de clases."""
    bd = BaseDatos(str(ruta))
    RepositorioAsistencias(bd).guardar(
        RegistroAsistencia(
            codigo_estudiante=codigo,
            fecha=fecha,
            hora_llegada=time(8, 0),
            estado=estado,
        ),
        anotar_clase=True,
    )
    bd.conectar().close()


def _con_ausencia(ruta: Path, fecha: date) -> None:
    """Deja en la base temporal una ausencia del estudiante de prueba, tomada en clase."""
    _con_registro(ruta, fecha, EstadoAsistencia.AUSENTE)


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


# ================================================= RF2.6 — Fecha y hora del registro
def test_CN53_RF2_6_RF2_2_usa_la_hora_del_momento_de_registrar(ruta_bd, reloj):
    """La página se abre a las 08:05 y se registra a las 08:30: se guarda 08:30 (Tardanza).

    Antes, la hora se congelaba al abrir la página y un estudiante que llegaba 08:30
    quedaba como Presente 08:05.
    """
    _con_estudiante(ruta_bd)
    app = _abrir_app()
    assert app.text_input(key="asis_hora_texto").value == "08:05"

    reloj.adelantar_a(time(8, 30))  # pasan 25 minutos con la página abierta
    app.button(key="btn_registrar_asistencia").click().run()

    assert not app.exception
    [registro] = _asistencias_guardadas(ruta_bd)
    assert registro.hora_llegada == time(8, 30)
    assert registro.estado is EstadoAsistencia.TARDANZA
    assert "Tardanza" in app.success[0].value


def test_CN54_RF2_6_fecha_futura_se_rechaza(ruta_bd, reloj):
    """Con el modo corrección encendido, una fecha futura se rechaza con un mensaje claro."""
    _con_estudiante(ruta_bd)
    app = _abrir_app()

    app.toggle(key="asis_modo_correccion").set_value(True).run()
    app.date_input(key="asis_fecha").set_value(LUNES_SIGUIENTE)
    app.button(key="btn_registrar_asistencia").click().run()

    assert not app.exception
    assert any("fecha no puede ser futura" in error.value for error in app.error)
    assert _asistencias_guardadas(ruta_bd) == []


def test_CN55_RF2_6_hora_futura_de_hoy_se_rechaza(ruta_bd, reloj):
    """Mismo día pero una hora que todavía no llegó (son las 08:05 y se escribe 09:00)."""
    _con_estudiante(ruta_bd)
    app = _abrir_app()

    app.toggle(key="asis_modo_correccion").set_value(True).run()
    app.date_input(key="asis_fecha").set_value(LUNES)
    app.time_input(key="asis_hora").set_value(time(9, 0))
    app.button(key="btn_registrar_asistencia").click().run()

    assert not app.exception
    assert any("hora no puede ser futura" in error.value for error in app.error)
    assert _asistencias_guardadas(ruta_bd) == []


def test_CN56_RF2_6_modo_correccion_acepta_una_hora_pasada(ruta_bd, reloj):
    """El modo corrección sirve para lo que se creó: registrar un olvido de hace un rato."""
    _con_estudiante(ruta_bd)
    app = _abrir_app()

    app.toggle(key="asis_modo_correccion").set_value(True).run()
    app.date_input(key="asis_fecha").set_value(LUNES)
    app.time_input(key="asis_hora").set_value(time(8, 0))
    app.button(key="btn_registrar_asistencia").click().run()

    assert not app.exception
    [registro] = _asistencias_guardadas(ruta_bd)
    assert registro.fecha == LUNES
    assert registro.hora_llegada == time(8, 0)
    assert registro.estado is EstadoAsistencia.PRESENTE


# ============================================ RF3.1 — Una fila dañada no rompe la pantalla
def test_CN62_RF3_1_RNF1_4_una_fila_danada_muestra_un_error_amable(ruta_bd):
    """Una asistencia con la fecha dañada muestra st.error en el Historial, no un traceback.

    La fila se inserta con el CHECK desactivado, que es como quedaría una base creada por
    una versión anterior del sistema o editada por fuera.
    """
    _con_estudiante(ruta_bd)
    conexion = sqlite3.connect(str(ruta_bd))
    conexion.execute("PRAGMA ignore_check_constraints = ON")
    with conexion:
        conexion.execute(
            "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado) "
            "VALUES ('1234567', 'hoy', '08:00:00', 'PRESENTE')"
        )
    conexion.close()

    app = _abrir_app()

    assert not app.exception
    assert any("registro dañado" in error.value for error in app.error)


# ======================================== RF4.4 y RF4.5 — Lo que se ve en el Historial
def test_CN63_RF4_4_RF4_5_la_pantalla_muestra_desglose_y_motivo(ruta_bd):
    """Con 10 Presentes y 4 Ausencias, la pantalla muestra el desglose y el motivo del RF4.5."""
    _con_estudiante(ruta_bd)
    estados = [EstadoAsistencia.PRESENTE] * 10 + [EstadoAsistencia.AUSENTE] * 4
    for numero, estado in enumerate(estados):
        _con_registro(ruta_bd, LUNES - timedelta(days=numero), estado)

    app = _abrir_app()
    app.button(key="btn_calcular").click().run()

    assert not app.exception
    metricas = {metrica.label: metrica.value for metrica in app.metric}
    assert metricas["Porcentaje de asistencia"] == "71,43 %"
    assert metricas["Presentes"] == "10"
    assert metricas["Tardanzas"] == "0"
    assert metricas["Justificados"] == "0"
    assert metricas["Ausencias"] == "4"
    assert metricas["Clases pasadas"] == "14"
    textos = " ".join(marca.value for marca in app.markdown)
    assert "No alcanza el mínimo" in textos
    assert "Supera el máximo de faltas" in textos


# ============================================= RF1.1 — El formulario queda listo para otro
def test_CN65_RF1_1_el_formulario_se_limpia_tras_un_registro_correcto(ruta_bd):
    """Tras registrar, los campos quedan vacíos: volver a pulsar pide el código, no lo repite.

    Antes, los datos se quedaban escritos y el segundo clic mostraba "El código ya está
    registrado", que confunde al usuario.
    """
    app = _abrir_app()

    app.text_input(key="est_codigo").input("7654321")
    app.text_input(key="est_nombres").input("Luis")
    app.text_input(key="est_apellidos").input("Pérez")
    app.button(key="btn_registrar_estudiante").click().run()
    assert not app.exception
    assert len(app.success) == 1

    app.button(key="btn_registrar_estudiante").click().run()  # segundo clic, sin escribir nada

    assert not app.exception
    assert [error.value for error in app.error] == ["Código: es obligatorio"]
    assert len(_estudiantes_guardados(ruta_bd)) == 1


# ====================================== RF2.7 — Justificar una falta desde la pantalla
MOTIVO = "Certificado médico"


def test_CN77_RF2_7_RF3_1_justificar_desde_la_pantalla_y_ver_el_motivo(ruta_bd, reloj):
    """Se justifica una ausencia pasada: cambia el estado y el motivo aparece en el historial."""
    _con_estudiante(ruta_bd)
    _con_ausencia(ruta_bd, LUNES_ANTERIOR)

    app = _abrir_app()
    app.date_input(key="just_fecha").set_value(LUNES_ANTERIOR)
    app.text_input(key="just_motivo").input(MOTIVO)
    app.button(key="btn_justificar").click().run()

    assert not app.exception
    assert any("Falta justificada" in exito.value for exito in app.success)
    [registro] = _asistencias_guardadas(ruta_bd)
    assert registro.estado is EstadoAsistencia.JUSTIFICADO
    assert registro.motivo == MOTIVO
    # El motivo se ve en la tabla del historial (la última tabla: la primera es la de
    # estudiantes, de la pestaña Estudiantes)
    tabla = app.dataframe[-1].value
    assert list(tabla["Motivo"]) == [MOTIVO]
    assert list(tabla["Estado"]) == ["Justificado"]


def test_CN78_RF2_7_dia_sin_clase_se_rechaza_en_pantalla(ruta_bd, reloj):
    """Un martes pasado no fue día de clase: error en español en pantalla y nada se guarda."""
    _con_estudiante(ruta_bd)

    app = _abrir_app()
    app.date_input(key="just_fecha").set_value(MARTES_ANTERIOR)
    app.text_input(key="just_motivo").input(MOTIVO)
    app.button(key="btn_justificar").click().run()

    assert not app.exception
    assert any("no fue día de clase" in error.value for error in app.error)
    assert len(app.success) == 0
    assert _asistencias_guardadas(ruta_bd) == []


# ================================== RF4.6 — La lista de clases pasadas en la pantalla
def _con_otro_estudiante(ruta: Path, codigo: str = "7654321") -> None:
    """Deja en la base temporal a un segundo estudiante (Luis Pérez)."""
    bd = BaseDatos(str(ruta))
    RepositorioEstudiantes(bd).guardar(Estudiante(codigo=codigo, nombres="Luis", apellidos="Pérez"))
    bd.conectar().close()


def test_CN86_RF4_4_RF4_6_la_pantalla_muestra_la_lista_de_clases_pasadas(ruta_bd):
    """Hubo 3 clases y Ana estuvo en 2: 66,67 %, 3 clases pasadas y la que falta sin registro."""
    _con_estudiante(ruta_bd)
    _con_otro_estudiante(ruta_bd)
    _con_registro(ruta_bd, LUNES_ANTERIOR)
    _con_registro(ruta_bd, MIERCOLES_ANTERIOR, codigo="7654321")  # Ana no tiene registro
    _con_registro(ruta_bd, LUNES)

    app = _abrir_app()
    app.selectbox(key="hist_estudiante").set_value("1234567").run()
    app.button(key="btn_calcular").click().run()

    assert not app.exception
    metricas = {metrica.label: metrica.value for metrica in app.metric}
    assert metricas["Porcentaje de asistencia"] == "66,67 %"
    assert metricas["Presentes"] == "2"
    assert metricas["Ausencias"] == "1"
    assert metricas["Clases pasadas"] == "3"
    leyendas = " ".join(leyenda.value for leyenda in app.caption)
    assert "Las ausencias incluyen 1 clase(s) pasada(s) sin registro" in leyendas
    textos = " ".join(marca.value for marca in app.markdown)
    assert "Lista de clases pasadas del período: 3" in textos
    # La lista de clases es la última tabla: de la más antigua a la más reciente
    tabla = app.dataframe[-1].value
    assert list(tabla["Fecha"]) == ["07/12/2026", "09/12/2026", "14/12/2026"]
    assert list(tabla["Estudiante"]) == [
        "Presente",
        "Sin registro (cuenta como ausencia)",
        "Presente",
    ]


def test_CN87_RF2_7_RF4_6_aviso_al_justificar_una_fecha_sin_clase_anotada(ruta_bd, reloj):
    """Justificar un día en que nadie registró asistencia: se guarda, pero avisa que no cuenta aún.

    En cambio, una ausencia de un día que sí está en la lista de clases se justifica sin aviso.
    """
    _con_estudiante(ruta_bd)
    _con_ausencia(ruta_bd, LUNES_ANTERIOR)  # el lunes 07/12 sí es una clase de la lista

    app = _abrir_app()
    app.date_input(key="just_fecha").set_value(MIERCOLES_ANTERIOR)  # nadie registró ese día
    app.text_input(key="just_motivo").input(MOTIVO)
    app.button(key="btn_justificar").click().run()

    assert not app.exception
    assert any("Falta justificada" in exito.value for exito in app.success)
    assert any("todavía no figura en la lista de clases" in aviso.value for aviso in app.warning)

    app.date_input(key="just_fecha").set_value(LUNES_ANTERIOR)
    app.text_input(key="just_motivo").input(MOTIVO)
    app.button(key="btn_justificar").click().run()

    assert not app.exception
    assert any("Falta justificada" in exito.value for exito in app.success)
    assert len(app.warning) == 0
    assert len(_asistencias_guardadas(ruta_bd)) == 2


def test_CN89_RF4_6_el_historial_avisa_los_registros_que_no_cuentan(ruta_bd):
    """El historial tiene 2 registros, pero solo 1 es de una clase de la lista.

    La justificación del miércoles 09/12 (nadie registró asistencia ese día) aparece en el
    historial, y al calcular el porcentaje se avisa que no entra: así no parece un error que
    el historial y el porcentaje cuenten distinto.
    """
    _con_estudiante(ruta_bd)
    bd = BaseDatos(str(ruta_bd))
    RepositorioAsistencias(bd).guardar(  # una justificación: no anota la clase
        RegistroAsistencia(
            codigo_estudiante="1234567",
            fecha=MIERCOLES_ANTERIOR,
            hora_llegada=time(8, 0),
            estado=EstadoAsistencia.JUSTIFICADO,
            motivo=MOTIVO,
        )
    )
    bd.conectar().close()
    _con_registro(ruta_bd, LUNES)

    app = _abrir_app()
    app.selectbox(key="hist_estudiante").set_value("1234567").run()
    # El historial (la última tabla antes de calcular) muestra los dos registros
    assert list(app.dataframe[-1].value["Estado"]) == ["Presente", "Justificado"]
    app.button(key="btn_calcular").click().run()

    assert not app.exception
    metricas = {metrica.label: metrica.value for metrica in app.metric}
    assert metricas["Clases pasadas"] == "1"
    assert metricas["Porcentaje de asistencia"] == "100,00 %"
    leyendas = " ".join(leyenda.value for leyenda in app.caption)
    assert "1 registro(s) del historial no entra(n) al porcentaje" in leyendas
    assert "09/12/2026" in leyendas
