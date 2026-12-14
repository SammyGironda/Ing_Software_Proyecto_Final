"""Capa de control: cálculo del porcentaje de asistencia y de la condición (CU04).

Clase: CalculadoraAsistencia (ver docs/diagramas/clases_capas.puml, paquete "Control").
★ calcular_porcentaje() es el módulo 2 de McCabe: V(G) = 8.
Los valores por defecto se leen de config.py.
"""

import config
from sca.modelo import (
    CondicionAsistencia,
    EstadoAsistencia,
    RegistroAsistencia,
    ResultadoAsistencia,
)

# Textos del motivo que se muestra junto a la condición (RF4.5).
MOTIVO_SIN_REGISTROS = "Sin registros"
MOTIVO_EXCESO_FALTAS = "Supera el máximo de faltas"
MOTIVO_BAJO_MINIMO = "Porcentaje bajo el mínimo"
MOTIVO_REGULAR = "Cumple la asistencia mínima"


class CalculadoraAsistencia:
    """Aplica la fórmula del porcentaje y clasifica la condición del estudiante.

    Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5
    """

    def __init__(
        self,
        umbral_minimo: float = config.UMBRAL_MINIMO,
        peso_tardanza: float = config.PESO_TARDANZA,
        peso_justificada: float = config.PESO_JUSTIFICADA,
        max_faltas: int = config.MAX_FALTAS,
    ):
        """Guarda los parámetros del cálculo (por defecto, los de config.py).

        Cubre: RF4.1, RF4.3, RF4.5
        """
        self.umbral_minimo = umbral_minimo
        self.peso_tardanza = peso_tardanza
        self.peso_justificada = peso_justificada
        self.max_faltas = max_faltas

    def calcular_porcentaje(self, registros: list[RegistroAsistencia]) -> ResultadoAsistencia:
        """★ Calcula porcentaje, condición, motivo y desglose de una lista de registros.

        Módulo McCabe 2: 7 decisiones (D1-D7), V(G) = 8.

        Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5
        """
        # D1: sin registros -> 0 % y "Sin registros", sin dividir entre cero (RF4.2)
        if not registros:
            return ResultadoAsistencia(
                porcentaje=0.0,
                condicion=CondicionAsistencia.SIN_REGISTROS,
                motivo=MOTIVO_SIN_REGISTROS,
                presentes=0,
                tardanzas=0,
                justificados=0,
                ausencias=0,
                total=0,
            )

        presentes = 0
        tardanzas = 0
        justificados = 0
        ausencias = 0
        # D2: recorre cada registro y lo cuenta según su estado (RF4.4)
        for registro in registros:
            # D3
            if registro.estado == EstadoAsistencia.PRESENTE:
                presentes += 1
            # D4
            elif registro.estado == EstadoAsistencia.TARDANZA:
                tardanzas += 1
            # D5
            elif registro.estado == EstadoAsistencia.JUSTIFICADO:
                justificados += 1
            else:
                ausencias += 1

        # Fórmula de RF4.1. Se multiplica por 100 antes de dividir para evitar
        # errores de coma flotante en los límites (7 de 10 da 70.0 exacto).
        total = len(registros)
        asistencia = (
            presentes
            + self.peso_justificada * justificados
            + self.peso_tardanza * tardanzas
        )
        porcentaje = round(asistencia * 100 / total, 2)

        # D6: más faltas que el máximo -> no alcanza, aunque el porcentaje sea alto (RF4.5)
        if ausencias > self.max_faltas:
            condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
            motivo = MOTIVO_EXCESO_FALTAS
        # D7: porcentaje bajo el umbral -> no alcanza (RF4.3)
        elif porcentaje < self.umbral_minimo:
            condicion = CondicionAsistencia.NO_ALCANZA_MINIMO
            motivo = MOTIVO_BAJO_MINIMO
        else:
            condicion = CondicionAsistencia.REGULAR
            motivo = MOTIVO_REGULAR

        return ResultadoAsistencia(
            porcentaje=porcentaje,
            condicion=condicion,
            motivo=motivo,
            presentes=presentes,
            tardanzas=tardanzas,
            justificados=justificados,
            ausencias=ausencias,
            total=total,
        )
