"""Capa de control: servicios que ejecutan los casos de uso.

Clases: ServicioEstudiantes (CU01) y ServicioAsistencia (CU02, CU03, CU04)
(ver docs/diagramas/clases_capas.puml, paquete "Control").
★ ServicioAsistencia.registrar_asistencia() es el módulo 1 de McCabe: V(G) = 6.

La lógica nunca lee el reloj: fecha y hora llegan siempre como parámetros.
Las dependencias (repositorios, horario y calculadora) se reciben en el constructor.
"""

from datetime import date, time
from typing import Optional

from sca.calculadora import CalculadoraAsistencia
from sca.excepciones import (
    AsistenciaDuplicada,
    EstudianteDuplicado,
    EstudianteNoEncontrado,
    FueraDeHorario,
    RangoFechasInvalido,
)
from sca.horario import HorarioClase
from sca.modelo import (
    EstadoAsistencia,
    Estudiante,
    RegistroAsistencia,
    ResultadoAsistencia,
)
from sca.persistencia import RepositorioAsistencias, RepositorioEstudiantes
from sca.validador import ValidadorEstudiante


def _normalizar_espacios(texto: str) -> str:
    """Quita los espacios de los extremos y deja uno solo entre palabras."""
    return " ".join(texto.split())


class ServicioEstudiantes:
    """Registro, listado y búsqueda de estudiantes. Funciona a cualquier hora (RNF2.1).

    Cubre: RF1.1, RF1.2, RF1.3, RF1.4, RNF1.1, RNF2.1
    """

    def __init__(self, repo_estudiantes: RepositorioEstudiantes):
        self._repo_estudiantes = repo_estudiantes

    def registrar_estudiante(self, codigo: str, nombres: str, apellidos: str) -> Estudiante:
        """Valida los datos, verifica que el código no exista y guarda al estudiante.

        Normaliza los espacios antes de validar y de guardar: quita los de los extremos y
        deja uno solo entre palabras ("De    la   Cruz" -> "De la Cruz"), así dos grafías
        del mismo nombre quedan iguales y el largo no cuenta espacios de más.

        Cubre: RF1.1, RF1.2, RF1.3, RNF1.1, RNF2.1
        """
        codigo = _normalizar_espacios(codigo)
        nombres = _normalizar_espacios(nombres)
        apellidos = _normalizar_espacios(apellidos)

        ValidadorEstudiante.validar_codigo(codigo)
        ValidadorEstudiante.validar_nombre(nombres, "Nombres")
        ValidadorEstudiante.validar_nombre(apellidos, "Apellidos")

        if self._repo_estudiantes.existe(codigo):
            raise EstudianteDuplicado()

        estudiante = Estudiante(codigo=codigo, nombres=nombres, apellidos=apellidos)
        self._repo_estudiantes.guardar(estudiante)
        return estudiante

    def listar_estudiantes(self) -> list[Estudiante]:
        """Devuelve los estudiantes ordenados por apellido.

        Cubre: RF1.4
        """
        return self._repo_estudiantes.listar()

    def buscar(self, codigo: str) -> Optional[Estudiante]:
        """Devuelve el estudiante con ese código, o None si no existe.

        Cubre: RF2.4
        """
        return self._repo_estudiantes.buscar_por_codigo(codigo)


class ServicioAsistencia:
    """Registro de asistencia, historial y porcentaje de un estudiante.

    Solo registrar_asistencia() valida el horario de clase; las consultas funcionan
    a cualquier hora (RNF2.1).

    Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RF3.1, RF3.2, RF4.1-RF4.5, RNF1.6, RNF2.1
    """

    def __init__(
        self,
        repo_estudiantes: RepositorioEstudiantes,
        repo_asistencias: RepositorioAsistencias,
        horario: HorarioClase,
        calculadora: CalculadoraAsistencia,
    ):
        self._repo_estudiantes = repo_estudiantes
        self._repo_asistencias = repo_asistencias
        self._horario = horario
        self._calculadora = calculadora

    def registrar_asistencia(
        self,
        codigo: str,
        fecha: date,
        hora_llegada: time,
        estado: EstadoAsistencia,
    ) -> RegistroAsistencia:
        """★ Registra la asistencia de un estudiante en una fecha y devuelve el registro guardado.

        Módulo McCabe 1: 5 decisiones (D1-D5), V(G) = 6.

        Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RNF1.6
        """
        estudiante = self._repo_estudiantes.buscar_por_codigo(codigo)
        # D1: el estudiante no existe (RF2.4)
        if estudiante is None:
            raise EstudianteNoEncontrado()

        # D2: no está dentro del horario de clase (RF2.5, RNF1.6)
        if not self._horario.esta_dentro(fecha, hora_llegada):
            raise FueraDeHorario()

        # D3: ya existe un registro de este estudiante en esa fecha (RF2.3)
        if self._repo_asistencias.existe(codigo, fecha):
            raise AsistenciaDuplicada()

        # D4: el estado elegido es PRESENTE
        if estado == EstadoAsistencia.PRESENTE:
            # D5: llegó después de la tolerancia -> se guarda como TARDANZA (RF2.2)
            if self._horario.es_tardanza(hora_llegada):
                estado = EstadoAsistencia.TARDANZA

        # Guarda y devuelve el registro con su id (RF2.1)
        registro = RegistroAsistencia(
            codigo_estudiante=codigo,
            fecha=fecha,
            hora_llegada=hora_llegada,
            estado=estado,
        )
        return self._repo_asistencias.guardar(registro)

    def consultar_historial(
        self,
        codigo: str,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
    ) -> list[RegistroAsistencia]:
        """Devuelve los registros del estudiante, del más reciente al más antiguo.

        El rango es opcional; si "desde" es posterior a "hasta", lanza RangoFechasInvalido.

        Cubre: RF3.1, RF3.2, RNF2.1
        """
        if desde is not None and hasta is not None and desde > hasta:
            raise RangoFechasInvalido()
        return self._repo_asistencias.listar_por_estudiante(codigo, desde, hasta)

    def obtener_porcentaje(
        self,
        codigo: str,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
    ) -> ResultadoAsistencia:
        """Calcula el porcentaje sobre los mismos registros que muestra el historial.

        Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5, RNF2.1
        """
        registros = self.consultar_historial(codigo, desde, hasta)
        return self._calculadora.calcular_porcentaje(registros)
