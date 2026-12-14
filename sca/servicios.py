"""Capa de control: servicios que ejecutan los casos de uso.

Clases: ServicioEstudiantes (CU01) y ServicioAsistencia (CU02, CU03, CU04, CU06)
(ver docs/diagramas/clases_capas.puml, paquete "Control").
★ ServicioAsistencia.registrar_asistencia() es el módulo 1 de McCabe: V(G) = 6.
ServicioAsistencia.justificar_falta() (CU06, RF2.7) NO es módulo ★, aunque su V(G) también
sea 6: los dos módulos analizados son los que fija CLAUDE.md.

La lógica nunca lee el reloj: fecha y hora llegan siempre como parámetros.
Las dependencias (repositorios, horario y calculadora) se reciben en el constructor.
"""

from datetime import date, time
from typing import Optional

import config
from sca.calculadora import CalculadoraAsistencia
from sca.excepciones import (
    AsistenciaDuplicada,
    DatosInvalidos,
    EstudianteDuplicado,
    EstudianteNoEncontrado,
    FaltaNoJustificable,
    FechaNoJustificable,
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


# Mensajes de los dos motivos por los que una fecha no se puede justificar (RF2.7).
MENSAJE_FECHA_FUTURA = "No se puede justificar una fecha futura"
MENSAJE_SIN_CLASE = "Esa fecha no fue día de clase: no hay falta que justificar"


def _normalizar_espacios(texto: str) -> str:
    """Quita los espacios de los extremos y deja uno solo entre palabras."""
    return " ".join(texto.split())


def _validar_motivo(motivo: str) -> None:
    """Valida el motivo de una justificación: obligatorio y con el largo de config.py.

    Es una función privada del módulo (como _normalizar_espacios) para que
    justificar_falta() se lea de corrido; no es una clase del diagrama.

    Cubre: RF2.7
    """
    if not motivo:
        raise DatosInvalidos("Motivo: es obligatorio")
    if not config.MOTIVO_MIN <= len(motivo) <= config.MOTIVO_MAX:
        raise DatosInvalidos(
            f"Motivo: debe tener entre {config.MOTIVO_MIN} "
            f"y {config.MOTIVO_MAX} caracteres"
        )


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

    Solo registrar_asistencia() valida el horario de clase; las consultas y la
    justificación de faltas funcionan a cualquier hora y cualquier día (RNF2.1, RF2.7).

    Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RF2.7, RF3.1, RF3.2, RF4.1-RF4.6,
    RNF1.6, RNF2.1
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

        Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RF4.6, RNF1.6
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

        # Guarda el registro y anota la fecha en la lista de clases (RF2.1, RF4.6)
        registro = RegistroAsistencia(
            codigo_estudiante=codigo,
            fecha=fecha,
            hora_llegada=hora_llegada,
            estado=estado,
        )
        return self._repo_asistencias.guardar(registro, anotar_clase=True)

    def justificar_falta(
        self,
        codigo: str,
        fecha: date,
        motivo: str,
        hoy: date,
    ) -> RegistroAsistencia:
        """Justifica una falta de una fecha pasada o de hoy, y devuelve el registro guardado (CU06).

        Es un trámite administrativo, no tomar asistencia: se puede hacer a cualquier hora y
        cualquier día, así que NO se valida el horario de clase (RF2.5 no aplica). Lo único que
        se exige de la fecha es que no sea futura y que haya sido día de clase.

        Justificar NO anota una clase en la lista de clases (RF4.6): solo tomar asistencia lo
        hace. Si nadie registró asistencia esa fecha, la justificación queda guardada, pero
        entra al porcentaje recién cuando esa fecha sea una clase de la lista.

        Si el estudiante ya tiene un registro AUSENTE en esa fecha, pasa a JUSTIFICADO con su
        motivo. Si no tiene ningún registro, se crea uno JUSTIFICADO con la hora de inicio de la
        clase (la justificación cubre la sesión completa). Si el registro es Presente, Tardanza o
        ya está justificado, se rechaza: no hay falta que justificar.

        `hoy` llega como parámetro: la lógica nunca lee el reloj (solo app.py lo hace).

        Cubre: RF2.7, RF4.6
        """
        motivo = _normalizar_espacios(motivo)
        _validar_motivo(motivo)

        estudiante = self._repo_estudiantes.buscar_por_codigo(codigo)
        if estudiante is None:
            raise EstudianteNoEncontrado()

        if fecha > hoy:
            raise FechaNoJustificable(MENSAJE_FECHA_FUTURA)

        if not self._horario.es_dia_de_clase(fecha):
            raise FechaNoJustificable(MENSAJE_SIN_CLASE)

        registro = self._repo_asistencias.buscar_por_fecha(codigo, fecha)
        if registro is None:
            # No se pasó lista ese día (o nunca se registró a este estudiante): se crea la
            # falta justificada con la hora de inicio de la clase.
            nuevo = RegistroAsistencia(
                codigo_estudiante=codigo,
                fecha=fecha,
                hora_llegada=self._horario.hora_inicio,
                estado=EstadoAsistencia.JUSTIFICADO,
                motivo=motivo,
            )
            return self._repo_asistencias.guardar(nuevo)

        if registro.estado != EstadoAsistencia.AUSENTE:
            raise FaltaNoJustificable(
                f"Ese día el estudiante figura como {registro.estado.value.capitalize()}: "
                "no es una falta sin justificar"
            )

        return self._repo_asistencias.actualizar_estado(
            registro, EstadoAsistencia.JUSTIFICADO, motivo
        )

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
        """Calcula el porcentaje del estudiante sobre las clases pasadas del período.

        El total es la cantidad de fechas de la lista de clases (RF4.6) dentro del rango; una
        clase sin registro del estudiante cuenta como ausencia. Solo entran al cálculo los
        registros de fechas que están en esa lista: una falta justificada de un día en que
        nadie registró asistencia no es una clase, así que no suma ni resta.

        Cubre: RF4.1, RF4.2, RF4.3, RF4.4, RF4.5, RF4.6, RNF2.1
        """
        registros = self.consultar_historial(codigo, desde, hasta)
        clases = self.listar_clases(desde, hasta)
        fechas_de_clase = set(clases)
        registros_de_clase = [r for r in registros if r.fecha in fechas_de_clase]
        return self._calculadora.calcular_porcentaje(registros_de_clase, len(clases))

    def listar_clases(
        self,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
    ) -> list[date]:
        """Devuelve la lista de clases pasadas, de la más antigua a la más reciente.

        Una clase pasada es una fecha en la que se registró la asistencia de al menos un
        estudiante dentro del horario de clase (registrar_asistencia() la anota al guardar).
        El rango es opcional; si "desde" es posterior a "hasta", lanza RangoFechasInvalido.
        Funciona a cualquier hora (RNF2.1).

        Cubre: RF4.6, RNF2.1
        """
        if desde is not None and hasta is not None and desde > hasta:
            raise RangoFechasInvalido()
        return self._repo_asistencias.listar_clases(desde, hasta)
