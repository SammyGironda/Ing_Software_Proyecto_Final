"""Pruebas de la capa de persistencia, directamente sobre la base SQLite.

Demuestran que las reglas de integridad (RNF1.1 a RNF1.5), la lista de clases pasadas
(RF4.6) y la creación automática de la base (RNF2.3) se cumplen en la propia base, sin pasar
por los servicios.

Cuando el rechazo pasa por guardar(), el repositorio traduce el sqlite3.IntegrityError
al error de negocio que corresponde; cuando se inserta con SQL directo, se ve el
IntegrityError crudo de SQLite.
"""

import sqlite3
from dataclasses import replace
from datetime import date, time

import pytest

from sca.excepciones import (
    AsistenciaDuplicada,
    DatosInvalidos,
    ErrorSCA,
    EstudianteDuplicado,
    EstudianteNoEncontrado,
)
from sca.modelo import Estudiante, EstadoAsistencia, RegistroAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes

LUNES_07 = date(2026, 12, 7)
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
    """La PRIMARY KEY impide dos estudiantes con el mismo código (traducido a EstudianteDuplicado)."""
    otro = Estudiante(codigo=estudiante.codigo, nombres="Luis", apellidos="Pérez")
    with pytest.raises(EstudianteDuplicado):
        repo_estudiantes.guardar(otro)
    assert _contar(bd, "estudiantes") == 1


def test_RNF1_1_codigo_invalido_al_guardar_da_datos_invalidos(repo_estudiantes, bd):
    """El CHECK de formato del código es la última defensa de RF1.2: se traduce a DatosInvalidos."""
    with pytest.raises(DatosInvalidos):
        repo_estudiantes.guardar(Estudiante(codigo="abc", nombres="Luis", apellidos="Pérez"))
    assert _contar(bd, "estudiantes") == 0


def test_RNF1_1_existe_detecta_codigo(repo_estudiantes, estudiante):
    """existe() permite al servicio verificar antes de insertar."""
    assert repo_estudiantes.existe(estudiante.codigo) is True
    assert repo_estudiantes.existe("9999999") is False


# ---------------------------------------------------------------- RNF1.2
def test_RNF1_2_dos_registros_misma_fecha_falla(repo_asistencias, estudiante, bd):
    """UNIQUE(codigo_estudiante, fecha): un solo registro por día (traducido a AsistenciaDuplicada)."""
    repo_asistencias.guardar(_registro(estudiante.codigo))
    with pytest.raises(AsistenciaDuplicada):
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
    """La FOREIGN KEY impide una asistencia de un código no registrado (EstudianteNoEncontrado)."""
    with pytest.raises(EstudianteNoEncontrado):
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


def test_RNF1_4_fecha_no_iso_al_guardar_da_datos_invalidos(repo_asistencias, estudiante, bd):
    """El CHECK de formato ISO también protege de un dato raro que llegue desde el código.

    Se usa un objeto que finge ser una fecha y devuelve "hoy": la base lo rechaza y el
    repositorio lo traduce a DatosInvalidos, no a un error técnico de SQLite.
    """

    class FechaFalsa:
        """Imita a date pero su texto no es ISO."""

        def isoformat(self):
            return "hoy"

    registro = _registro(estudiante.codigo)
    registro.fecha = FechaFalsa()

    with pytest.raises(DatosInvalidos):
        repo_asistencias.guardar(registro)
    assert _contar(bd, "asistencias") == 0


@pytest.mark.parametrize(
    "estado, motivo, caso",
    [
        ("PRESENTE", "Certificado médico", "un presente no puede llevar motivo"),
        ("TARDANZA", "Certificado médico", "una tardanza tampoco"),
        ("AUSENTE", "Certificado médico", "una ausencia sin justificar tampoco"),
    ],
)
def test_RNF1_4_motivo_solo_en_justificado_falla(bd, estudiante, estado, motivo, caso):
    """El CHECK deja el motivo (RF2.7) solo en una falta justificada, ni con SQL directo."""
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute(
                "INSERT INTO asistencias "
                "(codigo_estudiante, fecha, hora_llegada, estado, motivo) "
                "VALUES (?, '2026-12-14', '08:00:00', ?, ?)",
                (estudiante.codigo, estado, motivo),
            )
    assert _contar(bd, "asistencias") == 0


@pytest.mark.parametrize("largo, se_acepta", [(2, False), (3, True), (200, True), (201, False)])
def test_RNF1_4_motivo_fuera_de_los_limites_falla(bd, estudiante, largo, se_acepta):
    """El CHECK también aplica los límites de largo del motivo (3 a 200 caracteres)."""
    conexion = bd.conectar()
    insertar = (
        "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado, motivo) "
        "VALUES (?, '2026-12-14', '08:00:00', 'JUSTIFICADO', ?)"
    )
    if se_acepta:
        with conexion:
            conexion.execute(insertar, (estudiante.codigo, "a" * largo))
        assert _contar(bd, "asistencias") == 1
        return
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute(insertar, (estudiante.codigo, "a" * largo))
    assert _contar(bd, "asistencias") == 0


# ---------------------------------------------------------------- RF2.7
def test_RF2_7_RNF1_5_actualizar_estado_sin_filas_avisa(repo_asistencias, estudiante, bd):
    """Si el registro desaparece entre la lectura y el UPDATE, avisa en español.

    Simula dos instancias de la aplicación: una lee el registro y la otra lo borra antes de
    que la primera lo actualice. Sin esto, el UPDATE no modificaría ninguna fila y la
    pantalla diría que la falta quedó justificada.
    """
    guardado = repo_asistencias.guardar(
        _registro(estudiante.codigo, estado=EstadoAsistencia.AUSENTE)
    )
    leido = repo_asistencias.buscar_por_fecha(estudiante.codigo, LUNES)
    assert leido == guardado

    conexion = bd.conectar()
    with conexion:  # la "otra instancia" borra la fila
        conexion.execute("DELETE FROM asistencias WHERE id = ?", (guardado.id,))

    with pytest.raises(ErrorSCA, match="el registro cambió mientras se guardaba"):
        repo_asistencias.actualizar_estado(
            leido, EstadoAsistencia.JUSTIFICADO, "Certificado médico"
        )
    assert _contar(bd, "asistencias") == 0


def test_RF2_7_RNF1_4_buscar_por_fecha_con_fila_danada_da_datos_invalidos(
    repo_asistencias, estudiante, bd
):
    """Una fila con el estado dañado no revienta la justificación: da DatosInvalidos.

    La fila se inserta con el CHECK desactivado, que es como quedaría una base editada
    por fuera o creada por una versión anterior.
    """
    conexion = bd.conectar()
    conexion.execute("PRAGMA ignore_check_constraints = ON")
    with conexion:
        conexion.execute(
            "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado) "
            "VALUES (?, '2026-12-14', '08:00:00', 'TARDE')",
            (estudiante.codigo,),
        )

    with pytest.raises(DatosInvalidos, match="registro dañado"):
        repo_asistencias.buscar_por_fecha(estudiante.codigo, LUNES)


def test_RF2_7_RNF1_4_actualizar_estado_con_motivo_invalido_da_datos_invalidos(
    repo_asistencias, estudiante, bd
):
    """Si un motivo demasiado largo llegara hasta la base, el CHECK lo rechaza traducido.

    Se salta la validación del servicio a propósito: la base es la última defensa (RNF1.4)
    y su error tiene que llegar a la pantalla en español.
    """
    guardado = repo_asistencias.guardar(
        _registro(estudiante.codigo, estado=EstadoAsistencia.AUSENTE)
    )

    with pytest.raises(DatosInvalidos):
        repo_asistencias.actualizar_estado(
            guardado, EstadoAsistencia.JUSTIFICADO, "a" * 201
        )

    [sin_cambios] = repo_asistencias.listar_por_estudiante(estudiante.codigo)
    assert sin_cambios.estado is EstadoAsistencia.AUSENTE
    assert sin_cambios.motivo is None


def test_RF2_7_buscar_por_fecha_devuelve_none_si_no_hay_registro(repo_asistencias, estudiante):
    """buscar_por_fecha() distingue "no hay registro" de "hay uno": devuelve None."""
    assert repo_asistencias.buscar_por_fecha(estudiante.codigo, LUNES) is None
    guardado = repo_asistencias.guardar(_registro(estudiante.codigo))
    assert repo_asistencias.buscar_por_fecha(estudiante.codigo, LUNES) == guardado
    assert repo_asistencias.buscar_por_fecha(estudiante.codigo, MIERCOLES) is None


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
    with pytest.raises(AsistenciaDuplicada):
        repo_asistencias.guardar(_registro(estudiante.codigo))
    assert repo_asistencias.listar_por_estudiante(estudiante.codigo) == antes == [guardado]
    repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES))
    assert _contar(bd, "asistencias") == 2


# ---------------------------------------------------------------- RF4.6
def test_RF4_6_guardar_anota_la_clase_una_sola_vez(
    repo_asistencias, repo_estudiantes, estudiante, bd
):
    """Con anotar_clase=True la fecha entra a la lista de clases una sola vez, aunque se
    registren dos estudiantes ese día."""
    repo_estudiantes.guardar(Estudiante("7654321", "Luis", "Pérez"))
    repo_asistencias.guardar(_registro(estudiante.codigo), anotar_clase=True)
    repo_asistencias.guardar(_registro("7654321"), anotar_clase=True)
    assert repo_asistencias.listar_clases() == [LUNES]
    assert _contar(bd, "clases") == 1


def test_RF4_6_guardar_sin_anotar_no_crea_clase(repo_asistencias, estudiante, bd):
    """Sin anotar_clase (como en una justificación) el registro se guarda pero no es una clase."""
    justificacion = replace(
        _registro(estudiante.codigo, estado=EstadoAsistencia.JUSTIFICADO),
        motivo="Certificado médico",
    )
    repo_asistencias.guardar(justificacion)
    assert _contar(bd, "asistencias") == 1
    assert repo_asistencias.listar_clases() == []


def test_RF4_6_RNF1_5_guardar_rechazado_no_anota_la_clase(repo_asistencias, estudiante, bd):
    """Si la base rechaza el registro, la clase tampoco se anota: es una sola transacción."""
    with pytest.raises(EstudianteNoEncontrado):
        repo_asistencias.guardar(_registro("0000000"), anotar_clase=True)
    repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES), anotar_clase=True)
    with pytest.raises(AsistenciaDuplicada):
        repo_asistencias.guardar(_registro(estudiante.codigo, MIERCOLES), anotar_clase=True)
    assert _contar(bd, "asistencias") == 1
    assert repo_asistencias.listar_clases() == [MIERCOLES]


def test_RF4_6_clase_repetida_falla_por_clave_primaria(bd):
    """SQL directo: la misma fecha no se puede anotar dos veces en la lista de clases."""
    conexion = bd.conectar()
    with conexion:
        conexion.execute("INSERT INTO clases (fecha) VALUES ('2026-12-14')")
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute("INSERT INTO clases (fecha) VALUES ('2026-12-14')")
    assert _contar(bd, "clases") == 1


@pytest.mark.parametrize("fecha", [None, "hoy", "14/12/2026", "2026-02-31"])
def test_RF4_6_RNF1_4_clase_con_fecha_mal_formada_falla(bd, fecha):
    """SQL directo: la lista de clases solo admite fechas ISO reales (NOT NULL y CHECK)."""
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute("INSERT INTO clases (fecha) VALUES (?)", (fecha,))
    assert _contar(bd, "clases") == 0


def test_RF4_6_listar_clases_en_orden_y_con_rango(repo_asistencias, estudiante):
    """La lista sale de la más antigua a la más reciente y respeta el rango (extremos incluidos)."""
    for fecha in (MIERCOLES, LUNES, LUNES_07):
        repo_asistencias.guardar(_registro(estudiante.codigo, fecha), anotar_clase=True)
    assert repo_asistencias.listar_clases() == [LUNES_07, LUNES, MIERCOLES]
    assert repo_asistencias.listar_clases(LUNES, MIERCOLES) == [LUNES, MIERCOLES]
    assert repo_asistencias.listar_clases(hasta=LUNES) == [LUNES_07, LUNES]


def test_RF4_6_RNF1_4_listar_clases_con_fila_danada_da_datos_invalidos(repo_asistencias, bd):
    """Una fecha dañada en la lista de clases da DatosInvalidos, no un ValueError crudo.

    La fila se inserta con el CHECK desactivado, como quedaría una base editada por fuera.
    """
    conexion = bd.conectar()
    conexion.execute("PRAGMA ignore_check_constraints = ON")
    with conexion:
        conexion.execute("INSERT INTO clases (fecha) VALUES ('hoy')")

    with pytest.raises(DatosInvalidos, match="registro dañado"):
        repo_asistencias.listar_clases()


def test_RF4_6_RNF2_3_al_abrir_una_base_anterior_se_anotan_sus_clases(tmp_path):
    """Una base de antes de RF4.6 no tiene lista de clases: al abrirla, se arma sola.

    Entran las fechas de las asistencias tomadas en clase (sin motivo). No entran la de una
    justificación (con motivo) ni una fecha dañada, y la base abre igual. Abrirla de nuevo
    no repite ninguna clase.
    """
    ruta = str(tmp_path / "asistencia.db")
    vieja = BaseDatos(ruta)
    RepositorioEstudiantes(vieja).guardar(Estudiante("1234567", "Ana", "Quispe"))
    conexion = vieja.conectar()
    conexion.execute("PRAGMA ignore_check_constraints = ON")  # para dejar una fecha dañada
    with conexion:
        conexion.execute("DROP TABLE clases")  # como quedó una base anterior a RF4.6
        conexion.executemany(
            "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado, motivo)"
            " VALUES ('1234567', ?, '08:05:00', ?, ?)",
            [
                ("2026-12-16", "PRESENTE", None),
                ("2026-12-07", "AUSENTE", None),
                ("2026-12-09", "JUSTIFICADO", "Certificado médico"),
                ("hoy", "PRESENTE", None),
            ],
        )
    conexion.close()

    for _ in range(2):
        bd = BaseDatos(ruta)
        assert RepositorioAsistencias(bd).listar_clases() == [LUNES_07, MIERCOLES]
        assert _contar(bd, "clases") == 2
        bd.conectar().close()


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
    assert {"estudiantes", "asistencias", "clases"} <= tablas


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
