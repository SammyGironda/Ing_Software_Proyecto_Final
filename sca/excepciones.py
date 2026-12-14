"""Errores de negocio del SCA.

Todos heredan de ErrorSCA, así la interfaz puede atraparlos juntos y mostrar
su mensaje (en español) al usuario.
"""

from typing import Optional


class ErrorSCA(Exception):
    """Base de todos los errores de negocio. Guarda un mensaje listo para mostrar.

    Cubre: RF1.2, RF1.3, RF2.3, RF2.4, RF2.5, RF2.7, RF3.2 (a través de sus subclases)
    """

    mensaje_por_defecto = "Error en el sistema de control de asistencia"

    def __init__(self, mensaje: Optional[str] = None):
        self.mensaje = mensaje if mensaje is not None else self.mensaje_por_defecto
        super().__init__(self.mensaje)


class DatosInvalidos(ErrorSCA):
    """Un código o nombre no cumple el formato. El mensaje indica el campo.

    Cubre: RF1.2
    """

    mensaje_por_defecto = "Los datos ingresados no son válidos"


class EstudianteDuplicado(ErrorSCA):
    """Se intentó registrar un código que ya existe.

    Cubre: RF1.3, RNF1.1
    """

    mensaje_por_defecto = "El código ya está registrado"


class EstudianteNoEncontrado(ErrorSCA):
    """El código del estudiante no está registrado.

    Cubre: RF2.4, RNF1.3
    """

    mensaje_por_defecto = "El estudiante no está registrado"


class FueraDeHorario(ErrorSCA):
    """Se intentó registrar asistencia fuera de la sesión de clase.

    Cubre: RF2.5, RNF1.6
    """

    mensaje_por_defecto = "Fuera del horario de clase: no se puede registrar asistencia"


class AsistenciaDuplicada(ErrorSCA):
    """El estudiante ya tiene un registro en esa fecha.

    Cubre: RF2.3, RNF1.2
    """

    mensaje_por_defecto = "El estudiante ya tiene asistencia registrada en esa fecha"


class RangoFechasInvalido(ErrorSCA):
    """La fecha "desde" es posterior a la fecha "hasta".

    Cubre: RF3.2
    """

    mensaje_por_defecto = "La fecha 'desde' no puede ser posterior a la fecha 'hasta'"


class FechaNoJustificable(ErrorSCA):
    """La fecha que se quiere justificar es futura o no fue día de clase.

    Cada caso llega con su propio mensaje (ver sca/servicios.py).

    Cubre: RF2.7
    """

    mensaje_por_defecto = "No se puede justificar esa fecha"


class FaltaNoJustificable(ErrorSCA):
    """Ese día no hay una falta que justificar: el registro es Presente, Tardanza o ya Justificado.

    Cubre: RF2.7
    """

    mensaje_por_defecto = "Ese día no hay una falta que justificar"
