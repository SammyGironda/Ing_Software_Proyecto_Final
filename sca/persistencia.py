"""Capa de persistencia: base de datos SQLite y repositorios.

Las reglas de integridad (RNF1) viven en la propia base, así se cumplen aunque
alguien se salte la lógica de los servicios:
- PRIMARY KEY NOT NULL en el código del estudiante, con CHECK de formato (RNF1.1, RF1.2)
- UNIQUE (codigo_estudiante, fecha)                  (RNF1.2)
- FOREIGN KEY hacia estudiantes + PRAGMA foreign_keys (RNF1.3)
- CHECK del estado, del formato ISO de fecha y hora, y del motivo (RNF1.4)
- cada escritura dentro de una transacción           (RNF1.5)
- PRIMARY KEY en la fecha de la lista de clases       (RF4.6): cada clase se anota una sola vez

Cuando la base rechaza una escritura, guardar() traduce el sqlite3.IntegrityError al
ErrorSCA que corresponde: así la interfaz muestra un mensaje en español y nunca un
traceback. Al leer, una fila con fecha, hora o estado dañados da DatosInvalidos.
"""

import sqlite3
import unicodedata
from dataclasses import replace
from datetime import date, time
from pathlib import Path
from typing import Optional

import config
from sca.excepciones import (
    AsistenciaDuplicada,
    DatosInvalidos,
    ErrorSCA,
    EstudianteDuplicado,
    EstudianteNoEncontrado,
)
from sca.modelo import Estudiante, EstadoAsistencia, RegistroAsistencia

# Ruta especial de SQLite para una base temporal en memoria (la usan las pruebas).
MEMORIA = ":memory:"

# Mensaje para una fila que la base ya tenía guardada con datos dañados (H04 de la revisión).
MENSAJE_REGISTRO_DANADO = "Hay un registro dañado en la base"

# Mensaje para un UPDATE que no encontró su fila: otra instancia borró el registro entre
# la lectura y la escritura (RF2.7).
MENSAJE_REGISTRO_DESAPARECIDO = (
    "No se pudo justificar la falta: el registro cambió mientras se guardaba. Intente de nuevo."
)

# Columnas de una asistencia, en el orden en que las leen los dos métodos de consulta.
COLUMNAS_ASISTENCIA = "id, codigo_estudiante, fecha, hora_llegada, estado, motivo"


class BaseDatos:
    """Conexión SQLite y esquema con sus restricciones de integridad.

    Mantiene UNA sola conexión compartida: así una base ":memory:" conserva sus
    datos entre repositorios. Al crearse, crea el archivo y las tablas si no existen.

    Cubre: RF4.6, RNF1.1, RNF1.2, RNF1.3, RNF1.4, RNF1.5, RNF2.2, RNF2.3
    """

    def __init__(self, ruta: str = config.RUTA_BD):
        """Abre (o crea) la base en `ruta` y asegura su esquema.

        Cubre: RNF2.3
        """
        self._ruta = ruta
        self._conexion: Optional[sqlite3.Connection] = None
        self.crear_esquema()

    def conectar(self) -> sqlite3.Connection:
        """Devuelve la conexión compartida; la primera vez la abre y activa las claves foráneas.

        SQLite trae las claves foráneas apagadas por defecto: hay que activarlas en cada conexión.
        `check_same_thread=False` permite usarla desde los hilos de Streamlit.
        El tiempo de espera (config.TIMEOUT_BD_SEGUNDOS) evita el error "database is locked"
        cuando otro proceso (otra instancia de la app, seed_demo.py) está escribiendo.

        Cubre: RNF1.3, RNF1.5, RNF2.2
        """
        if self._conexion is None:
            if self._ruta != MEMORIA:
                # Si la carpeta (por ejemplo data/) no existe, se crea (RNF2.3).
                Path(self._ruta).parent.mkdir(parents=True, exist_ok=True)
            self._conexion = sqlite3.connect(
                self._ruta,
                check_same_thread=False,
                timeout=config.TIMEOUT_BD_SEGUNDOS,
            )
            self._conexion.execute("PRAGMA foreign_keys = ON")
            espera_ms = int(config.TIMEOUT_BD_SEGUNDOS * 1000)
            self._conexion.execute(f"PRAGMA busy_timeout = {espera_ms}")
        return self._conexion

    def crear_esquema(self) -> None:
        """Crea las tablas con todas sus restricciones, solo si todavía no existen.

        En SQLite, una PRIMARY KEY de tipo TEXT admite NULL si no se declara NOT NULL;
        por eso el código lleva NOT NULL y un CHECK de formato (solo dígitos y largo
        permitido), con los límites tomados de config.py igual que la lista de estados
        sale de la enumeración: una sola fuente para cada valor.

        La fecha se compara con date(fecha) usando IS (no "=") porque un CHECK que da NULL
        se considera cumplido: con "=" una fecha como 'hoy' pasaría. Así solo entran fechas
        ISO reales ('2026-02-31' se rechaza) y horas ISO con hora, minuto y segundo.

        El motivo (RF2.7) solo puede existir en una falta justificada y con el largo
        permitido: así la base impide que un Presente o una Tardanza lleven motivo. Puede ser
        NULL porque un Justificado marcado durante la clase (CU02) no lleva motivo.

        La tabla `clases` es la lista de clases pasadas (RF4.6): una fila por cada fecha en
        la que se registró la asistencia de al menos un estudiante. La fecha es la clave
        primaria, así una clase no se anota dos veces aunque se registren muchos estudiantes.

        Al abrir la base, además, se anotan las clases que falten: toda asistencia tomada en
        clase tiene el motivo vacío (CU02 nunca pone motivo; una justificación de CU06 siempre
        lo lleva), así que su fecha es una clase. Esto repara una base creada antes de RF4.6
        (o editada por fuera), cuyas asistencias no estaban en la lista y quedaban fuera del
        porcentaje. Se saltan las fechas dañadas para que la base abra igual, y no se repite
        ninguna fecha (ON CONFLICT DO NOTHING): se puede correr en cada arranque.

        Cubre: RF1.2, RF2.7, RF4.6, RNF1.1, RNF1.2, RNF1.3, RNF1.4, RNF2.3
        """
        # La lista del CHECK sale del enum: una sola fuente para los estados válidos.
        estados_validos = ", ".join(f"'{estado.value}'" for estado in EstadoAsistencia)
        justificado = EstadoAsistencia.JUSTIFICADO.value
        conexion = self.conectar()
        with conexion:
            conexion.execute(
                f"""
                CREATE TABLE IF NOT EXISTS estudiantes (
                    codigo    TEXT PRIMARY KEY NOT NULL
                              CHECK (length(codigo) BETWEEN {config.CODIGO_MIN_DIGITOS}
                                                        AND {config.CODIGO_MAX_DIGITOS}
                                     AND codigo NOT GLOB '*[^0-9]*'),
                    nombres   TEXT NOT NULL CHECK (length(trim(nombres)) > 0),
                    apellidos TEXT NOT NULL CHECK (length(trim(apellidos)) > 0)
                )
                """
            )
            conexion.execute(
                f"""
                CREATE TABLE IF NOT EXISTS asistencias (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo_estudiante TEXT NOT NULL REFERENCES estudiantes(codigo),
                    fecha             TEXT NOT NULL
                                      CHECK (date(fecha) IS fecha),
                    hora_llegada      TEXT NOT NULL
                                      CHECK (hora_llegada GLOB
                                             '[0-9][0-9]:[0-9][0-9]:[0-9][0-9]*'
                                             AND time(hora_llegada) IS NOT NULL),
                    estado            TEXT NOT NULL CHECK (estado IN ({estados_validos})),
                    motivo            TEXT
                                      CHECK (motivo IS NULL
                                             OR (estado = '{justificado}'
                                                 AND length(trim(motivo))
                                                     BETWEEN {config.MOTIVO_MIN}
                                                         AND {config.MOTIVO_MAX})),
                    UNIQUE (codigo_estudiante, fecha)
                )
                """
            )
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS clases (
                    fecha TEXT PRIMARY KEY NOT NULL
                          CHECK (date(fecha) IS fecha)
                )
                """
            )
            # Anota las clases que falten (base anterior a RF4.6): toda asistencia tomada en
            # clase, o sea sin motivo, hace de su fecha una clase. Las justificaciones no.
            conexion.execute(
                """
                INSERT INTO clases (fecha)
                SELECT DISTINCT fecha FROM asistencias
                WHERE motivo IS NULL AND date(fecha) IS fecha
                ON CONFLICT (fecha) DO NOTHING
                """
            )


def _error_de_negocio_estudiante(error: sqlite3.IntegrityError) -> Exception:
    """Traduce el error de la base al guardar un estudiante (RNF1.1, RF1.2, RF1.3)."""
    detalle = str(error).upper()
    if "CHECK" in detalle:
        return DatosInvalidos("Los datos del estudiante no cumplen el formato permitido")
    return EstudianteDuplicado()


def _error_de_negocio_asistencia(error: sqlite3.IntegrityError) -> Exception:
    """Traduce el error de la base al guardar una asistencia (RNF1.2, RNF1.3, RNF1.4)."""
    detalle = str(error).upper()
    if "FOREIGN KEY" in detalle:
        return EstudianteNoEncontrado()
    if "CHECK" in detalle:
        return DatosInvalidos("Los datos de la asistencia no cumplen el formato permitido")
    return AsistenciaDuplicada()


def _clave_orden(texto: str) -> str:
    """Clave para ordenar sin distinguir mayúsculas ni tildes ("Álvarez" antes que "Báez")."""
    descompuesto = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return sin_tildes.casefold()


class RepositorioEstudiantes:
    """Lectura y escritura de estudiantes en la base.

    Cubre: RF1.1, RF1.3, RF1.4, RF2.4, RNF1.1, RNF1.5
    """

    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def guardar(self, estudiante: Estudiante) -> None:
        """Inserta el estudiante dentro de una transacción.

        La base es la última defensa: si el código ya existe o no cumple el formato, la
        rechaza y no se guarda nada. Ese sqlite3.IntegrityError se traduce aquí al error
        de negocio que corresponde, para que la interfaz muestre un mensaje en español.

        Cubre: RF1.1, RF1.2, RF1.3, RNF1.1, RNF1.5
        """
        conexion = self._bd.conectar()
        try:
            with conexion:
                conexion.execute(
                    "INSERT INTO estudiantes (codigo, nombres, apellidos) VALUES (?, ?, ?)",
                    (estudiante.codigo, estudiante.nombres, estudiante.apellidos),
                )
        except sqlite3.IntegrityError as error:
            raise _error_de_negocio_estudiante(error) from error

    def buscar_por_codigo(self, codigo: str) -> Optional[Estudiante]:
        """Devuelve el estudiante con ese código, o None si no existe.

        Cubre: RF2.4
        """
        fila = self._bd.conectar().execute(
            "SELECT codigo, nombres, apellidos FROM estudiantes WHERE codigo = ?",
            (codigo,),
        ).fetchone()
        if fila is None:
            return None
        return Estudiante(*fila)

    def existe(self, codigo: str) -> bool:
        """Indica si ya hay un estudiante con ese código.

        Cubre: RF1.3, RNF1.1
        """
        return self.buscar_por_codigo(codigo) is not None

    def listar(self) -> list[Estudiante]:
        """Devuelve todos los estudiantes ordenados por apellidos y luego por nombres.

        Cubre: RF1.4
        """
        filas = self._bd.conectar().execute(
            "SELECT codigo, nombres, apellidos FROM estudiantes"
        ).fetchall()
        estudiantes = [Estudiante(*fila) for fila in filas]
        return sorted(
            estudiantes,
            key=lambda e: (_clave_orden(e.apellidos), _clave_orden(e.nombres)),
        )


def _registro_desde_fila(fila: tuple) -> RegistroAsistencia:
    """Arma un RegistroAsistencia con una fila leída con COLUMNAS_ASISTENCIA."""
    return RegistroAsistencia(
        id=fila[0],
        codigo_estudiante=fila[1],
        fecha=date.fromisoformat(fila[2]),
        hora_llegada=time.fromisoformat(fila[3]),
        estado=EstadoAsistencia(fila[4]),
        motivo=fila[5],
    )


class RepositorioAsistencias:
    """Lectura y escritura de asistencias en la base.

    Fecha y hora se guardan como texto ISO ("2026-12-14", "08:05:00"), que ordena bien.
    También lleva la lista de clases pasadas (tabla `clases`, RF4.6).

    Cubre: RF2.1, RF2.3, RF2.7, RF3.1, RF3.2, RF4.6, RNF1.2, RNF1.3, RNF1.4, RNF1.5
    """

    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def guardar(
        self, registro: RegistroAsistencia, anotar_clase: bool = False
    ) -> RegistroAsistencia:
        """Inserta el registro dentro de una transacción y lo devuelve con su id.

        Con `anotar_clase=True` (lo usa registrar_asistencia(), que ya validó el horario de
        clase), la fecha se anota además en la lista de clases (RF4.6) DENTRO DE LA MISMA
        transacción: o se guardan las dos cosas o ninguna (RNF1.5). Si la fecha ya estaba en
        la lista, no se repite (ON CONFLICT DO NOTHING, que solo pasa por alto la clave
        primaria repetida, no un CHECK). justificar_falta() lo deja en False:
        justificar no es tomar asistencia, así que no crea una clase.

        La base es la última defensa: rechaza un segundo registro en la misma fecha, un
        estudiante inexistente o un estado inválido, y en ese caso no se guarda nada. Ese
        sqlite3.IntegrityError se traduce aquí al error de negocio que corresponde
        (AsistenciaDuplicada, EstudianteNoEncontrado o DatosInvalidos).

        Cubre: RF2.1, RF2.3, RF2.4, RF2.7, RF4.6, RNF1.2, RNF1.3, RNF1.4, RNF1.5
        """
        conexion = self._bd.conectar()
        try:
            with conexion:
                cursor = conexion.execute(
                    "INSERT INTO asistencias "
                    "(codigo_estudiante, fecha, hora_llegada, estado, motivo) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        registro.codigo_estudiante,
                        registro.fecha.isoformat(),
                        registro.hora_llegada.isoformat(),
                        registro.estado.value,
                        registro.motivo,
                    ),
                )
                if anotar_clase:
                    conexion.execute(
                        "INSERT INTO clases (fecha) VALUES (?) "
                        "ON CONFLICT (fecha) DO NOTHING",
                        (registro.fecha.isoformat(),),
                    )
        except sqlite3.IntegrityError as error:
            raise _error_de_negocio_asistencia(error) from error
        return replace(registro, id=cursor.lastrowid)

    def existe(self, codigo: str, fecha: date) -> bool:
        """Indica si el estudiante ya tiene un registro en esa fecha.

        Cubre: RF2.3, RNF1.2
        """
        fila = self._bd.conectar().execute(
            "SELECT 1 FROM asistencias WHERE codigo_estudiante = ? AND fecha = ?",
            (codigo, fecha.isoformat()),
        ).fetchone()
        return fila is not None

    def listar_por_estudiante(
        self, codigo: str, desde: Optional[date] = None, hasta: Optional[date] = None
    ) -> list[RegistroAsistencia]:
        """Devuelve los registros del estudiante, del más reciente al más antiguo.

        `desde` y `hasta` son opcionales e incluyen sus extremos. Que el rango no esté
        invertido lo valida el servicio (RF3.2), no el repositorio.

        Cubre: RF3.1, RF3.2
        """
        consulta = (
            f"SELECT {COLUMNAS_ASISTENCIA} FROM asistencias WHERE codigo_estudiante = ?"
        )
        parametros: list = [codigo]
        if desde is not None:
            consulta += " AND fecha >= ?"
            parametros.append(desde.isoformat())
        if hasta is not None:
            consulta += " AND fecha <= ?"
            parametros.append(hasta.isoformat())
        consulta += " ORDER BY fecha DESC"
        filas = self._bd.conectar().execute(consulta, parametros).fetchall()
        # Una base creada con una versión anterior (o editada por fuera) puede tener una
        # fila con fecha, hora o estado inválidos. Sin esto, saldría un ValueError crudo
        # en la pantalla; así la interfaz muestra un mensaje en español.
        try:
            return [_registro_desde_fila(fila) for fila in filas]
        except ValueError as error:
            raise DatosInvalidos(MENSAJE_REGISTRO_DANADO) from error

    def buscar_por_fecha(self, codigo: str, fecha: date) -> Optional[RegistroAsistencia]:
        """Devuelve el registro de ese estudiante en esa fecha, o None si no tiene ninguno.

        Lo usa la justificación de una falta (RF2.7), que necesita el estado actual del
        registro, no solo saber si existe (para eso está existe()).

        Cubre: RF2.7
        """
        fila = self._bd.conectar().execute(
            f"SELECT {COLUMNAS_ASISTENCIA} FROM asistencias "
            "WHERE codigo_estudiante = ? AND fecha = ?",
            (codigo, fecha.isoformat()),
        ).fetchone()
        if fila is None:
            return None
        try:
            return _registro_desde_fila(fila)
        except ValueError as error:
            raise DatosInvalidos(MENSAJE_REGISTRO_DANADO) from error

    def actualizar_estado(
        self, registro: RegistroAsistencia, estado: EstadoAsistencia, motivo: str
    ) -> RegistroAsistencia:
        """Cambia el estado y el motivo de un registro ya guardado, y lo devuelve actualizado.

        Lo usa la justificación de una falta (RF2.7). La escritura va dentro de una transacción
        (RNF1.5) y el sqlite3.IntegrityError se traduce igual que en guardar(): si el CHECK del
        motivo o del estado rechaza el cambio, sale DatosInvalidos y no un error crudo. Si el
        UPDATE no modificó ninguna fila (otra instancia borró el registro entre la lectura y la
        escritura), avisa con un ErrorSCA en español en vez de dar por guardado el cambio.

        Cubre: RF2.7, RNF1.4, RNF1.5
        """
        conexion = self._bd.conectar()
        try:
            with conexion:
                cursor = conexion.execute(
                    "UPDATE asistencias SET estado = ?, motivo = ? WHERE id = ?",
                    (estado.value, motivo, registro.id),
                )
        except sqlite3.IntegrityError as error:
            raise _error_de_negocio_asistencia(error) from error
        if cursor.rowcount == 0:
            raise ErrorSCA(MENSAJE_REGISTRO_DESAPARECIDO)
        return replace(registro, estado=estado, motivo=motivo)

    def listar_clases(
        self, desde: Optional[date] = None, hasta: Optional[date] = None
    ) -> list[date]:
        """Devuelve las fechas de la lista de clases pasadas, de la más antigua a la más reciente.

        Una clase pasada es una fecha en la que se registró la asistencia de al menos un
        estudiante (RF4.6). `desde` y `hasta` son opcionales e incluyen sus extremos, igual
        que en listar_por_estudiante(); que el rango no esté invertido lo valida el servicio.

        Cubre: RF4.6
        """
        consulta = "SELECT fecha FROM clases WHERE 1 = 1"
        parametros: list = []
        if desde is not None:
            consulta += " AND fecha >= ?"
            parametros.append(desde.isoformat())
        if hasta is not None:
            consulta += " AND fecha <= ?"
            parametros.append(hasta.isoformat())
        consulta += " ORDER BY fecha"
        filas = self._bd.conectar().execute(consulta, parametros).fetchall()
        try:
            return [date.fromisoformat(fila[0]) for fila in filas]
        except ValueError as error:
            raise DatosInvalidos(MENSAJE_REGISTRO_DANADO) from error
