"""Pruebas de la capa de persistencia, directamente sobre la base SQLite.

Demuestran que las reglas de integridad (RNF1.1 a RNF1.5) y la creación automática
de la base (RNF2.3) se cumplen en la propia base, sin pasar por los servicios.
"""

import sqlite3
from datetime import date, time

import pytest

from sca.modelo import Estudiante, EstadoAsistencia, RegistroAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes

LUNES = date(2026, 12, 14)
MIERCOLES = date(2026, 12, 16)


def _registro(codigo, fecha=LUNES, estado=EstadoAsistencia.PRESENTE):
    """Crea un registro de asistencia de ejemplo."""
    return RegistroAsistencia(
        codigo_estudiante=codigo, fecha=fecha, hora_llegada=time(8, 5), estado=estado
    )


def _contar(bd, tabla):
    """Cuenta las filas de una tabla."""
    return bd.conectar().execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]


# ---------------------------------------------------------------- RNF1.1
def test_RNF1_1_codigo_repetido_falla(repo_estudiantes, estudiante, bd):
    """La PRIMARY KEY impide dos estudiantes con el mismo código."""
    otro = Estudiante(codigo=estudiante.codigo, nombres="Luis", apellidos="Pérez")
    with pytest.raises(sqlite3.IntegrityError):
        repo_estudiantes.guardar(otro)
    assert _contar(bd, "estudiantes") == 1


def test_RNF1_1_existe_detecta_codigo(repo_estudiantes, estudiante):
    """existe() permite al servicio verificar antes de insertar."""
    assert repo_estudiantes.existe(estudiante.codigo) is True
    assert repo_estudiantes.existe("9999999") is False


# ---------------------------------------------------------------- RNF1.2
def test_RNF1_2_dos_registros_misma_fecha_falla(repo_asistencias, estudiante, bd):
    """UNIQUE(codigo_estudiante, fecha): un solo registro por día."""
    repo_asistencias.guardar(_registro(estudiante.codigo))
    with pytest.raises(sqlite3.IntegrityError):
        repo_asistencias.guardar(_registro(estudiante.codigo, estado=EstadoAsistencia.AUSENTE))
    assert _contar(bd, "asistencias") == 1
    assert repo_asistencias.existe(estudiante.codigo, LUNES) is True


def test_RNF1_2_otra_fecha_se_permite(repo_asistencias, estudiante, bd):
    """El mismo estudiante sí puede tener registros en fechas distintas."""
    repo_asistencias.guardar(_registro(estudiante.codigo, LUNES))
    repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES))
    assert _contar(bd, "asistencias") == 2


# ---------------------------------------------------------------- RNF1.3
def test_RNF1_3_asistencia_de_estudiante_inexistente_falla(repo_asistencias, bd):
    """La FOREIGN KEY impide una asistencia de un código no registrado."""
    with pytest.raises(sqlite3.IntegrityError):
        repo_asistencias.guardar(_registro("0000000"))
    assert _contar(bd, "asistencias") == 0


def test_RNF1_3_claves_foraneas_activas(bd):
    """SQLite las trae apagadas: la conexión debe activarlas."""
    assert bd.conectar().execute("PRAGMA foreign_keys").fetchone()[0] == 1


# ---------------------------------------------------------------- RNF1.4
def test_RNF1_4_estado_invalido_falla(bd, estudiante):
    """El CHECK rechaza un estado fuera de la lista, aunque se inserte con SQL directo."""
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute(
                "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado) "
                "VALUES (?, '2026-12-14', '08:00:00', 'TARDE')",
                (estudiante.codigo,),
            )
    assert _contar(bd, "asistencias") == 0


@pytest.mark.parametrize("estado", list(EstadoAsistencia))
def test_RNF1_4_estados_validos_se_guardan(repo_asistencias, estudiante, estado):
    """Los cuatro estados del enum pasan el CHECK y se leen igual."""
    repo_asistencias.guardar(_registro(estudiante.codigo, estado=estado))
    [leido] = repo_asistencias.listar_por_estudiante(estudiante.codigo)
    assert leido.estado is estado


# ---------------------------------------------------------------- RNF1.5
def test_RNF1_5_transaccion_fallida_no_deja_cambios(bd):
    """Si falla la 2.ª escritura de una transacción, la 1.ª también se deshace."""
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute("INSERT INTO estudiantes VALUES ('7654321', 'Luis', 'Pérez')")
            conexion.execute("INSERT INTO estudiantes VALUES ('7654321', 'Otro', 'Código')")
    assert _contar(bd, "estudiantes") == 0


def test_RNF1_5_guardar_fallido_no_modifica_la_base(repo_asistencias, estudiante, bd):
    """Tras un guardar() rechazado, la base queda igual que antes y sigue usable."""
    guardado = repo_asistencias.guardar(_registro(estudiante.codigo))
    antes = repo_asistencias.listar_por_estudiante(estudiante.codigo)
    with pytest.raises(sqlite3.IntegrityError):
        repo_asistencias.guardar(_registro(estudiante.codigo))
    assert repo_asistencias.listar_por_estudiante(estudiante.codigo) == antes == [guardado]
    repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES))
    assert _contar(bd, "asistencias") == 2


# ---------------------------------------------------------------- RNF2.3
def test_RNF2_3_crea_base_si_no_existe(tmp_path):
    """Si el archivo (y su carpeta) no existen, se crean con el esquema completo."""
    ruta = tmp_path / "data" / "asistencia.db"
    assert not ruta.exists()
    bd = BaseDatos(str(ruta))
    tablas = {
        fila[0]
        for fila in bd.conectar().execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    bd.conectar().close()
    assert ruta.exists()
    assert {"estudiantes", "asistencias"} <= tablas


def test_RNF2_3_reabrir_conserva_datos(tmp_path):
    """Abrir una base que ya existe no borra ni recrea sus datos."""
    ruta = str(tmp_path / "asistencia.db")
    primera = BaseDatos(ruta)
    RepositorioEstudiantes(primera).guardar(Estudiante("1234567", "Ana", "Quispe"))
    primera.conectar().close()

    segunda = BaseDatos(ruta)
    assert RepositorioEstudiantes(segunda).existe("1234567") is True
    segunda.conectar().close()


# ------------------------------------------------- ida y vuelta de los repositorios
def test_RF1_1_guardar_y_buscar_estudiante(repo_estudiantes, estudiante):
    """Lo que se guarda se lee igual; un código desconocido da None."""
    assert repo_estudiantes.buscar_por_codigo(estudiante.codigo) == estudiante
    assert repo_estudiantes.buscar_por_codigo("9999999") is None


def test_RF1_4_listar_ordenado_por_apellido(repo_estudiantes):
    """La lista sale por apellido, sin importar tildes ni mayúsculas."""
    for codigo, nombres, apellidos in [
        ("100001", "Carla", "Zárate"),
        ("100002", "Bruno", "álvarez"),
        ("100003", "Diego", "Báez"),
        ("100004", "Ana", "Báez"),
    ]:
        repo_estudiantes.guardar(Estudiante(codigo, nombres, apellidos))
    orden = [e.nombre_completo() for e in repo_estudiantes.listar()]
    assert orden == ["Bruno álvarez", "Ana Báez", "Diego Báez", "Carla Zárate"]


def test_RF3_1_historial_mas_reciente_primero(repo_asistencias, estudiante):
    """El historial sale del más reciente al más antiguo, con fecha y hora como objetos."""
    repo_asistencias.guardar(_registro(estudiante.codigo, LUNES))
    repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES))
    historial = repo_asistencias.listar_por_estudiante(estudiante.codigo)
    assert [r.fecha for r in historial] == [MIERCOLES, LUNES]
    assert historial[0].hora_llegada == time(8, 5)
    assert all(r.id is not None for r in historial)


def test_RF3_2_filtro_por_rango(repo_asistencias, estudiante):
    """desde y hasta son opcionales e incluyen sus extremos."""
    fechas = [date(2026, 12, 7), date(2026, 12, 9), date(2026, 12, 14), date(2026, 12, 16)]
    for fecha in fechas:
        repo_asistencias.guardar(_registro(estudiante.codigo, fecha))

    def fechas_de(**rango):
        return [r.fecha for r in repo_asistencias.listar_por_estudiante(estudiante.codigo, **rango)]

    assert fechas_de(desde=date(2026, 12, 9), hasta=date(2026, 12, 14)) == [fechas[2], fechas[1]]
    assert fechas_de(desde=date(2026, 12, 14)) == [fechas[3], fechas[2]]
    assert fechas_de(hasta=date(2026, 12, 7)) == [fechas[0]]
    assert len(fechas_de()) == 4
