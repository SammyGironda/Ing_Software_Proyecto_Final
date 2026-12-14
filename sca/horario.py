"""Capa de control: horario de la sesión de clase y regla de tardanza (CU05).

Clase: HorarioClase (ver docs/diagramas/clases_capas.puml, paquete "Control").
Los valores por defecto se leen de config.py.
"""

import unicodedata
from datetime import date, datetime, time, timedelta

import config

# Número de cada día según date.weekday() (0 = lunes ... 6 = domingo).
# Es un dato del calendario, no un parámetro configurable.
_NUMERO_DIA = {
    "lunes": 0,
    "martes": 1,
    "miercoles": 2,
    "jueves": 3,
    "viernes": 4,
    "sabado": 5,
    "domingo": 6,
}


def _normalizar_dia(nombre: str) -> str:
    """Pasa el nombre a minúscula y le quita las tildes ("Miércoles" -> "miercoles")."""
    descompuesto = unicodedata.normalize("NFD", nombre.strip().lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def _sin_segundos(hora: time) -> time:
    """Deja la hora con precisión de minutos (08:10:45 -> 08:10)."""
    return hora.replace(second=0, microsecond=0)


class HorarioClase:
    """Días y horas de la sesión de clase, y regla para decidir si una llegada es tardanza.

    Las horas se comparan al minuto: se ignoran los segundos.

    Cubre: RF2.2, RF2.5, RF2.7, RNF1.6
    """

    def __init__(
        self,
        dias_clase: list[str] = config.DIAS_CLASE,
        hora_inicio: time = config.HORA_INICIO_CLASE,
        hora_fin: time = config.HORA_FIN_CLASE,
        tolerancia_min: int = config.TOLERANCIA_MINUTOS,
    ):
        """Convierte los nombres de los días de clase a números (0 = lunes ... 6 = domingo).

        Acepta nombres con o sin tilde ("miércoles" o "miercoles"). Un nombre que no es
        un día de la semana lanza ValueError con un mensaje claro.

        Cubre: RF2.5, RNF1.6
        """
        self.dias_clase: list[int] = []
        for nombre in dias_clase:
            clave = _normalizar_dia(nombre)
            if clave not in _NUMERO_DIA:
                validos = ", ".join(_NUMERO_DIA)
                raise ValueError(
                    f"Día de clase inválido: '{nombre}'. Use uno de estos: {validos}"
                )
            self.dias_clase.append(_NUMERO_DIA[clave])
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.tolerancia_min = tolerancia_min

    def es_dia_de_clase(self, fecha: date) -> bool:
        """Indica si esa fecha cae en uno de los días de clase configurados.

        Lo usan el registro de asistencia (RF2.5, dentro de esta_dentro) y la
        justificación de faltas (RF2.7), que exige que la fecha haya sido día de clase
        pero NO mira la hora.

        Cubre: RF2.5, RF2.7, RNF1.6
        """
        return fecha.weekday() in self.dias_clase

    def esta_dentro(self, fecha: date, hora: time) -> bool:
        """Indica si la fecha es día de clase y la hora está entre el inicio y el fin (ambos incluidos).

        Cubre: RF2.5, RNF1.6
        """
        hora = _sin_segundos(hora)
        en_horario = self.hora_inicio <= hora <= self.hora_fin
        return self.es_dia_de_clase(fecha) and en_horario

    def es_tardanza(self, hora: time) -> bool:
        """Indica si la hora de llegada es posterior al inicio más la tolerancia.

        Con inicio 08:00 y tolerancia 10: 08:10 no es tardanza, 08:11 sí.

        Cubre: RF2.2
        """
        inicio = datetime.combine(date.min, self.hora_inicio)
        limite = (inicio + timedelta(minutes=self.tolerancia_min)).time()
        return _sin_segundos(hora) > limite
