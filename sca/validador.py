"""Capa de control: validación del formato de los datos del estudiante.

Clase: ValidadorEstudiante (ver docs/diagramas/clases_capas.puml, paquete "Control").
Los límites de largo se leen de config.py.
"""

import re

import config
from sca.excepciones import DatosInvalidos

# Solo dígitos ASCII. No se usa str.isdigit() porque acepta caracteres como "²".
_SOLO_DIGITOS = re.compile(r"[0-9]+")

# Letras (con tildes, diéresis y ñ, en mayúscula o minúscula) y espacios.
_SOLO_LETRAS_Y_ESPACIOS = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+")


class ValidadorEstudiante:
    """Verifica que el código y los nombres del estudiante cumplan el formato de la sección 2.

    Si un dato no cumple, lanza DatosInvalidos con un mensaje que empieza por el campo.

    Cubre: RF1.2
    """

    @staticmethod
    def validar_codigo(codigo: str) -> None:
        """Valida que el código sea obligatorio, solo dígitos y de largo permitido.

        Cubre: RF1.2
        """
        if not codigo:
            raise DatosInvalidos("Código: es obligatorio")
        if not _SOLO_DIGITOS.fullmatch(codigo):
            raise DatosInvalidos("Código: solo puede contener dígitos (0-9)")
        if not config.CODIGO_MIN_DIGITOS <= len(codigo) <= config.CODIGO_MAX_DIGITOS:
            raise DatosInvalidos(
                f"Código: debe tener entre {config.CODIGO_MIN_DIGITOS} "
                f"y {config.CODIGO_MAX_DIGITOS} dígitos"
            )

    @staticmethod
    def validar_nombre(texto: str, campo: str) -> None:
        """Valida nombres o apellidos: obligatorio, solo letras y espacios, largo permitido.

        `campo` es el nombre que se muestra en el mensaje ("Nombres" o "Apellidos").

        Cubre: RF1.2
        """
        if not texto:
            raise DatosInvalidos(f"{campo}: es obligatorio")
        if not _SOLO_LETRAS_Y_ESPACIOS.fullmatch(texto):
            raise DatosInvalidos(f"{campo}: solo puede contener letras y espacios")
        if not config.NOMBRE_MIN <= len(texto) <= config.NOMBRE_MAX:
            raise DatosInvalidos(
                f"{campo}: debe tener entre {config.NOMBRE_MIN} "
                f"y {config.NOMBRE_MAX} caracteres"
            )
