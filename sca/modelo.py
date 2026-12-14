"""Capa de entidad: datos que maneja el SCA.

Clases: Estudiante, RegistroAsistencia, EstadoAsistencia, ResultadoAsistencia,
CondicionAsistencia (ver docs/diagramas/clases_capas.puml, paquete "Entidad").
"""

from dataclasses import dataclass
from datetime import date, time
from enum import Enum
from typing import Optional


class EstadoAsistencia(Enum):
    """Estados posibles de una asistencia. El valor es el texto que se guarda en la base.

    TARDANZA no la elige el docente: el sistema la asigna cuando un PRESENTE llega tarde.

    Cubre: RF2.1, RF2.2, RNF1.4
    """

    PRESENTE = "PRESENTE"
    TARDANZA = "TARDANZA"
    AUSENTE = "AUSENTE"
    JUSTIFICADO = "JUSTIFICADO"


class CondicionAsistencia(Enum):
    """Condición final de un estudiante según su porcentaje y sus faltas.

    Cubre: RF4.2, RF4.3, RF4.5
    """

    REGULAR = "Regular"
    NO_ALCANZA_MINIMO = "No alcanza el mínimo"
    SIN_REGISTROS = "Sin registros"


@dataclass
class Estudiante:
    """Un estudiante de la materia, identificado por su código.

    Cubre: RF1.1
    """

    codigo: str
    nombres: str
    apellidos: str

    def nombre_completo(self) -> str:
        """Devuelve "Nombres Apellidos" para mostrar en la interfaz.

        Cubre: RF1.4
        """
        return f"{self.nombres} {self.apellidos}"


@dataclass
class RegistroAsistencia:
    """La asistencia de un estudiante en una fecha.

    El id lo asigna la base al guardar; por eso es opcional y va al final.

    Cubre: RF2.1
    """

    codigo_estudiante: str
    fecha: date
    hora_llegada: time
    estado: EstadoAsistencia
    id: Optional[int] = None


@dataclass
class ResultadoAsistencia:
    """Resultado del cálculo: porcentaje, condición, motivo y desglose por estado.

    Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5
    """

    porcentaje: float
    condicion: CondicionAsistencia
    motivo: str
    presentes: int
    tardanzas: int
    justificados: int
    ausencias: int
    total: int
