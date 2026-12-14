"""Capa de persistencia: base de datos SQLite y repositorios.

Las reglas de integridad (RNF1) viven en la propia base, así se cumplen aunque
alguien se salte la lógica de los servicios:
- PRIMARY KEY en el código del estudiante            (RNF1.1)
- UNIQUE (codigo_estudiante, fecha)                  (RNF1.2)
- FOREIGN KEY hacia estudiantes + PRAGMA foreign_keys (RNF1.3)
- CHECK del estado                                   (RNF1.4)
- cada escritura dentro de una transacción           (RNF1.5)
"""

import sqlite3
import unicodedata
from dataclasses import replace
from datetime import date, time
from pathlib import Path
from typing import Optional

import config
from sca.modelo import Estudiante, EstadoAsistencia, RegistroAsistencia

# Ruta especial de SQLite para una base temporal en memoria (la usan las pruebas).
MEMORIA = ":memory:"


class BaseDatos:
    """Conexión SQLite y esquema con sus restricciones de integridad.

    Mantiene UNA sola conexión compartida: así una base ":memory:" conserva sus
    datos entre repositorios. Al crearse, crea el archivo y las tablas si no existen.

    Cubre: RNF1.1, RNF1.2, RNF1.3, RNF1.4, RNF1.5, RNF2.2, RNF2.3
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

        Cubre: RNF1.3, RNF1.5, RNF2.2
        """
        if self._conexion is None:
            if self._ruta != MEMORIA:
                # Si la carpeta (por ejemplo data/) no existe, se crea (RNF2.3).
                Path(self._ruta).parent.mkdir(parents=True, exist_ok=True)
            self._conexion = sqlite3.connect(self._ruta, check_same_thread=False)
            self._conexion.execute("PRAGMA foreign_keys = ON")
        return self._conexion

    def crear_esquema(self) -> None:
        """Crea las tablas con todas sus restricciones, solo si todavía no existen.

        Cubre: RNF1.1, RNF1.2, RNF1.3, RNF1.4, RNF2.3
        """
        # La lista del CHECK sale del enum: una sola fuente para los estados válidos.
        estados_validos = ", ".join(f"'{estado.value}'" for estado in EstadoAsistencia)
        conexion = self.conectar()
        with conexion:
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS estudiantes (
                    codigo    TEXT PRIMARY KEY,
                    nombres   TEXT NOT NULL,
                    apellidos TEXT NOT NULL
                )
                """
            )
            conexion.execute(
                f"""
                CREATE TABLE IF NOT EXISTS asistencias (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo_estudiante TEXT NOT NULL REFERENCES estudiantes(codigo),
                    fecha             TEXT NOT NULL,
                    hora_llegada      TEXT NOT NULL,
                    estado            TEXT NOT NULL CHECK (estado IN ({estados_validos})),
                    UNIQUE (codigo_estudiante, fecha)
                )
                """
            )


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

        Si el código ya existe, la PRIMARY KEY lanza sqlite3.IntegrityError y no se guarda nada.

        Cubre: RF1.1, RNF1.1, RNF1.5
        """
        conexion = self._bd.conectar()
        with conexion:
            conexion.execute(
                "INSERT INTO estudiantes (codigo, nombres, apellidos) VALUES (?, ?, ?)",
                (estudiante.codigo, estudiante.nombres, estudiante.apellidos),
            )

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


class RepositorioAsistencias:
    """Lectura y escritura de asistencias en la base.

    Fecha y hora se guardan como texto ISO ("2026-12-14", "08:05:00"), que ordena bien.

    Cubre: RF2.1, RF2.3, RF3.1, RF3.2, RNF1.2, RNF1.3, RNF1.4, RNF1.5
    """

    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def guardar(self, registro: RegistroAsistencia) -> RegistroAsistencia:
        """Inserta el registro dentro de una transacción y lo devuelve con su id.

        La base rechaza (sqlite3.IntegrityError) un segundo registro en la misma fecha,
        un estudiante inexistente o un estado inválido; en ese caso no se guarda nada.

        Cubre: RF2.1, RNF1.2, RNF1.3, RNF1.4, RNF1.5
        """
        conexion = self._bd.conectar()
        with conexion:
            cursor = conexion.execute(
                "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado) "
                "VALUES (?, ?, ?, ?)",
                (
                    registro.codigo_estudiante,
                    registro.fecha.isoformat(),
                    registro.hora_llegada.isoformat(),
                    registro.estado.value,
                ),
            )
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
            "SELECT id, codigo_estudiante, fecha, hora_llegada, estado "
            "FROM asistencias WHERE codigo_estudiante = ?"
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
        return [
            RegistroAsistencia(
                id=fila[0],
                codigo_estudiante=fila[1],
                fecha=date.fromisoformat(fila[2]),
                hora_llegada=time.fromisoformat(fila[3]),
                estado=EstadoAsistencia(fila[4]),
            )
            for fila in filas
        ]
