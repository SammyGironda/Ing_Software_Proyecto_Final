"""Capa de entidad: datos que maneja el SCA.

Clases: Estudiante, RegistroAsistencia, EstadoAsistencia, ResultadoAsistencia,
CondicionAsistencia (ver docs/diagramas/clases_capas.puml, paquete "Entidad").
"""

from dataclasses import dataclass
from datetime import date, time
from enum import Enum
from typing import Optional

from sca.excepciones import DatosInvalidos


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

    SIN_REGISTROS es para un período en el que todavía no hubo ninguna clase (RF4.2): un
    estudiante sin registros en un período CON clases tiene 0 % y todas esas clases como
    ausencias, no "Sin registros".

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
    El motivo solo lo lleva una falta justificada por CU06 ("Certificado médico",
    "Permiso"): un Justificado marcado durante la clase (CU02) lo deja en None.
    Va después del id para no mover ningún argumento posicional ya existente.

    Cubre: RF2.1, RF2.7, RNF1.4
    """

    codigo_estudiante: str
    fecha: date
    hora_llegada: time
    estado: EstadoAsistencia
    id: Optional[int] = None
    motivo: Optional[str] = None

    def __post_init__(self) -> None:
        """Verifica que el estado sea uno de la enumeración (RNF1.4).

        Sin esto, un estado que no es del enum (un texto, None) llegaría hasta la
        persistencia y reventaría con AttributeError en vez de dar un error de negocio.

        Cubre: RF2.1, RNF1.4
        """
        if not isinstance(self.estado, EstadoAsistencia):
            raise DatosInvalidos(
                "Estado: debe ser uno de "
                + ", ".join(estado.value for estado in EstadoAsistencia)
            )


@dataclass
class ResultadoAsistencia:
    """Resultado del cálculo: porcentaje, condición, motivo y desglose por estado.

    `total` es la cantidad de clases pasadas del período (RF4.6), no la de registros.
    `ausencias` incluye las clases pasadas en las que el estudiante no tiene ningún
    registro; `sin_registro` dice cuántas de esas ausencias son de ese tipo, para que el
    docente pueda verificar la cuenta: presentes + tardanzas + justificados + ausencias = total.

    Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5, RF4.6
    """

    porcentaje: float
    condicion: CondicionAsistencia
    motivo: str
    presentes: int
    tardanzas: int
    justificados: int
    ausencias: int
    total: int
    sin_registro: int
