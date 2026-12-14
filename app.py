"""Capa de frontera: interfaz de usuario del SCA en Streamlit.

Clase: InterfazUsuario (ver docs/diagramas/clases_capas.puml, paquete "Frontera").
Cuatro pestañas: Estudiantes (CU01), Asistencia (CU02), Justificar (CU06) e Historial
(CU03, con el botón "Calcular porcentaje" de CU04, que muestra también la lista de clases
pasadas del período, RF4.6).

Este es el ÚNICO archivo que lee el reloj (datetime.now()): la lógica de sca/ recibe
siempre la fecha y la hora como parámetros. Por eso la regla "ni fecha ni hora futuras"
(RF2.6) se aplica aquí y no en ServicioAsistencia.registrar_asistencia().

Ejecutar con:  streamlit run app.py
"""

import sqlite3
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Optional

import streamlit as st

import config
from sca.calculadora import CalculadoraAsistencia
from sca.excepciones import ErrorSCA
from sca.horario import HorarioClase
from sca.modelo import (
    CondicionAsistencia,
    EstadoAsistencia,
    RegistroAsistencia,
    ResultadoAsistencia,
)
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes
from sca.servicios import ServicioAsistencia, ServicioEstudiantes

# Texto exacto del criterio de aceptación de RF3.3.
MENSAJE_SIN_REGISTROS = "Sin registros en el período"

# Lo que se muestra en la lista de clases cuando el estudiante no tiene registro ese día (RF4.6).
TEXTO_SIN_REGISTRO = "Sin registro (cuenta como ausencia)"

# Aviso al justificar una fecha que todavía no está en la lista de clases (RF2.7, RF4.6).
MENSAJE_FECHA_SIN_CLASE = (
    "Ese día todavía no figura en la lista de clases: nadie registró asistencia en esa fecha. "
    "La justificación queda guardada, pero entra al porcentaje recién cuando se registre la "
    "asistencia de ese día (RF4.6)."
)

# Mensaje para cualquier fallo de la base (archivo bloqueado, disco lleno...). Los errores
# de negocio llegan como ErrorSCA y ya traen su propio mensaje en español.
MENSAJE_ERROR_BD = "No se pudo completar la operación en la base de datos. Intente de nuevo."

# Nombres de los días para mostrar, según date.weekday() (0 = lunes ... 6 = domingo).
# Es un dato del calendario, no un parámetro configurable.
_DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

# Los nombres de config.py van sin tilde; esto solo los muestra bien escritos.
_CON_TILDE = {"miercoles": "miércoles", "sabado": "sábado"}

# Estados que puede elegir el docente. TARDANZA no está: la asigna el sistema (RF2.2).
_ESTADOS_ELEGIBLES = [
    EstadoAsistencia.PRESENTE,
    EstadoAsistencia.AUSENTE,
    EstadoAsistencia.JUSTIFICADO,
]

# Color de cada condición al mostrar el resultado del porcentaje.
_COLOR_CONDICION = {
    CondicionAsistencia.REGULAR: "green",
    CondicionAsistencia.NO_ALCANZA_MINIMO: "red",
    CondicionAsistencia.SIN_REGISTROS: "gray",
}


def _ahora() -> datetime:
    """Fecha y hora actuales, al minuto. Único punto del sistema que lee el reloj."""
    return datetime.now().replace(second=0, microsecond=0)


def _texto_dias(nombres: list[str]) -> str:
    """Convierte ["lunes", "miercoles"] en "lunes y miércoles" para mostrar."""
    dias = [_CON_TILDE.get(nombre, nombre) for nombre in nombres]
    if len(dias) == 1:
        return dias[0]
    return ", ".join(dias[:-1]) + " y " + dias[-1]


def _texto_hora(hora: time) -> str:
    """Hora como "08:00"."""
    return hora.strftime("%H:%M")


def _texto_estado(estado: EstadoAsistencia) -> str:
    """Estado como "Presente", "Tardanza"..."""
    return estado.value.capitalize()


def _texto_porcentaje(valor: float) -> str:
    """Porcentaje con coma decimal: 73.33 -> "73,33 %"."""
    return f"{valor:.2f} %".replace(".", ",")


class InterfazUsuario:
    """Pantallas de Streamlit del SCA. Solo muestra datos y llama a los servicios.

    Los errores de negocio (ErrorSCA) se muestran con st.error, los fallos de la base
    (sqlite3.Error) con MENSAJE_ERROR_BD y las confirmaciones con st.success: nunca llega
    un traceback a la pantalla. Ninguna pantalla, salvo el registro de asistencia (que lo
    valida en el servicio), tiene restricción de horario (RNF2.1).

    Cubre: RF1.1-RF1.4, RF2.1-RF2.7, RF3.1-RF3.3, RF4.1-RF4.6, RNF2.1
    """

    def __init__(
        self,
        servicio_estudiantes: ServicioEstudiantes,
        servicio_asistencia: ServicioAsistencia,
    ):
        self._servicio_estudiantes = servicio_estudiantes
        self._servicio_asistencia = servicio_asistencia

    # ------------------------------------------------------------------ CU01
    def pantalla_estudiantes(self) -> None:
        """Formulario para registrar un estudiante y lista de los registrados (CU01).

        Cubre: RF1.1, RF1.2, RF1.3, RF1.4, RNF2.1
        """
        st.subheader("Registrar estudiante")
        # clear_on_submit: tras enviar, los campos quedan vacíos y listos para el siguiente.
        with st.form("form_estudiante", clear_on_submit=True):
            codigo = st.text_input(
                "Código",
                key="est_codigo",
                help=(
                    f"Solo dígitos, de {config.CODIGO_MIN_DIGITOS} "
                    f"a {config.CODIGO_MAX_DIGITOS} caracteres"
                ),
            )
            nombres = st.text_input(
                "Nombres",
                key="est_nombres",
                help=f"Letras y espacios, de {config.NOMBRE_MIN} a {config.NOMBRE_MAX} caracteres",
            )
            apellidos = st.text_input(
                "Apellidos",
                key="est_apellidos",
                help=f"Letras y espacios, de {config.NOMBRE_MIN} a {config.NOMBRE_MAX} caracteres",
            )
            enviado = st.form_submit_button("Registrar", key="btn_registrar_estudiante")

        if enviado:
            try:
                estudiante = self._servicio_estudiantes.registrar_estudiante(
                    codigo, nombres, apellidos
                )
            except ErrorSCA as error:
                st.error(error.mensaje)
            except sqlite3.Error:
                st.error(MENSAJE_ERROR_BD)
            else:
                st.success(
                    f"Estudiante registrado: {estudiante.codigo} — {estudiante.nombre_completo()}"
                )

        st.subheader("Estudiantes registrados")
        try:
            estudiantes = self._servicio_estudiantes.listar_estudiantes()
        except ErrorSCA as error:
            st.error(error.mensaje)
            return
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return
        if not estudiantes:
            st.info("Aún no hay estudiantes registrados.")
            return
        st.caption(f"{len(estudiantes)} estudiante(s), ordenados por apellido.")
        st.dataframe(
            [
                {"Código": e.codigo, "Apellidos": e.apellidos, "Nombres": e.nombres}
                for e in estudiantes
            ],
            hide_index=True,
            width="stretch",
        )

    # ------------------------------------------------------------------ CU02
    def pantalla_asistencia(self) -> None:
        """Formulario para registrar la asistencia de un estudiante (CU02, incluye CU05).

        Por defecto la fecha y la hora se toman del reloj en el momento de pulsar
        "Registrar asistencia" y se muestran como solo lectura (RF2.6). El interruptor
        "Modo corrección" permite editarlas, pero nunca se acepta una fecha futura ni una
        hora futura del día de hoy. El servicio valida que el estudiante exista, el horario
        de clase y el duplicado.

        Cubre: RF2.1, RF2.2, RF2.3, RF2.4, RF2.5, RF2.6, RNF1.6
        """
        st.subheader("Registrar asistencia")
        st.caption(
            f"Horario de clase: {_texto_dias(config.DIAS_CLASE)}, de "
            f"{_texto_hora(config.HORA_INICIO_CLASE)} a {_texto_hora(config.HORA_FIN_CLASE)} "
            f"(ambas incluidas). Un Presente que llega después de "
            f"{config.TOLERANCIA_MINUTOS} minutos de tolerancia se guarda como Tardanza."
        )

        codigo = self._selector_estudiante("asis_estudiante")
        if codigo is None:
            return

        # RF2.6: apagado (lo normal), la fecha y la hora salen del reloj al pulsar el botón.
        # Encendido, se pueden editar para corregir un olvido o mostrar un caso en la
        # demostración, con el límite de que no pueden ser futuras.
        modo_correccion = st.toggle(
            "Modo corrección",
            key="asis_modo_correccion",
            help=(
                "Apagado: se usan la fecha y la hora del momento en que se pulsa "
                "«Registrar asistencia». Encendido: se pueden editar, pero nunca se "
                "acepta una fecha futura ni una hora futura de hoy."
            ),
        )
        # Solo para mostrar: al enviar se vuelve a leer el reloj.
        en_pantalla = _ahora()

        with st.form("form_asistencia"):
            columna_fecha, columna_hora = st.columns(2)
            if modo_correccion:
                fecha = columna_fecha.date_input(
                    "Fecha",
                    value=en_pantalla.date(),
                    key="asis_fecha",
                    format="DD/MM/YYYY",
                )
                hora_llegada = columna_hora.time_input(
                    "Hora de llegada",
                    value=en_pantalla.time(),
                    key="asis_hora",
                    step=timedelta(minutes=1),
                )
            else:
                fecha = None
                hora_llegada = None
                columna_fecha.text_input(
                    "Fecha",
                    value=en_pantalla.strftime("%d/%m/%Y"),
                    key="asis_fecha_texto",
                    disabled=True,
                    help="Se toma del reloj al registrar (RF2.6)",
                )
                columna_hora.text_input(
                    "Hora de llegada",
                    value=_texto_hora(en_pantalla.time()),
                    key="asis_hora_texto",
                    disabled=True,
                    help="Se toma del reloj al registrar (RF2.6)",
                )
            estado = st.selectbox(
                "Estado",
                _ESTADOS_ELEGIBLES,
                format_func=_texto_estado,
                key="asis_estado",
            )
            enviado = st.form_submit_button("Registrar asistencia", key="btn_registrar_asistencia")

        if not enviado:
            return

        # El reloj se lee AQUÍ, al pulsar el botón, no al abrir la página (RF2.6).
        ahora = _ahora()
        if not modo_correccion:
            fecha = ahora.date()
            hora_llegada = ahora.time()
        elif fecha > ahora.date():
            st.error(
                "La fecha no puede ser futura: hoy es "
                f"{ahora.strftime('%d/%m/%Y')}."
            )
            return
        elif fecha == ahora.date() and hora_llegada > ahora.time():
            st.error(
                "La hora no puede ser futura: ahora son las "
                f"{_texto_hora(ahora.time())}."
            )
            return

        try:
            registro = self._servicio_asistencia.registrar_asistencia(
                codigo, fecha, hora_llegada, estado
            )
        except ErrorSCA as error:
            st.error(error.mensaje)
            return
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return
        st.success(
            f"Asistencia registrada: {registro.fecha.strftime('%d/%m/%Y')} a las "
            f"{_texto_hora(registro.hora_llegada)} — estado final: "
            f"**{_texto_estado(registro.estado)}**"
        )
        if registro.estado != estado:
            st.info(
                f"Llegó después de los {config.TOLERANCIA_MINUTOS} minutos de tolerancia: "
                "el sistema lo registró como Tardanza (RF2.2)."
            )

    # ------------------------------------------------------------------ CU06
    def pantalla_justificacion(self) -> None:
        """Formulario para justificar una falta, a cualquier hora y cualquier día (CU06).

        No tiene restricción de horario: justificar es un trámite administrativo, no tomar
        asistencia, así que RF2.5 no aplica (RF2.7, RNF2.1). La fecha se limita a hoy en el
        propio calendario, y el servicio vuelve a comprobarlo con la fecha del reloj al pulsar
        el botón, porque la página puede quedar abierta de un día para otro.

        Si la fecha justificada todavía no está en la lista de clases (nadie registró
        asistencia ese día), avisa que la justificación no entra al porcentaje hasta que
        esa fecha sea una clase (RF4.6).

        Cubre: RF2.7, RF4.6, RNF2.1
        """
        st.subheader("Justificar falta")
        st.caption(
            "Justificar es un trámite administrativo: se puede hacer cualquier día y a "
            "cualquier hora, también fuera del horario de clase. La fecha tiene que ser un "
            "día de clase, de hoy o anterior, y el motivo es obligatorio."
        )

        codigo = self._selector_estudiante("just_estudiante")
        if codigo is None:
            return

        # Solo para armar el calendario: al enviar se vuelve a leer el reloj.
        hoy_en_pantalla = _ahora().date()

        with st.form("form_justificacion", clear_on_submit=True):
            columna_fecha, columna_motivo = st.columns([1, 2])
            fecha = columna_fecha.date_input(
                "Fecha de la falta",
                value=hoy_en_pantalla,
                max_value=hoy_en_pantalla,
                key="just_fecha",
                format="DD/MM/YYYY",
                help="Un día de clase; no se aceptan fechas futuras",
            )
            motivo = columna_motivo.text_input(
                "Motivo",
                key="just_motivo",
                max_chars=config.MOTIVO_MAX,
                placeholder="Certificado médico",
                help=(
                    f"Obligatorio, de {config.MOTIVO_MIN} a {config.MOTIVO_MAX} caracteres"
                ),
            )
            enviado = st.form_submit_button("Justificar falta", key="btn_justificar")

        if not enviado:
            return

        # El reloj se lee AQUÍ, al pulsar el botón, y se pasa al servicio como parámetro.
        hoy = _ahora().date()
        try:
            registro = self._servicio_asistencia.justificar_falta(codigo, fecha, motivo, hoy)
        except ErrorSCA as error:
            st.error(error.mensaje)
            return
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return
        st.success(
            f"Falta justificada: {registro.fecha.strftime('%d/%m/%Y')} — estado final: "
            f"**{_texto_estado(registro.estado)}**, motivo: «{registro.motivo}»"
        )
        try:
            clases = self._servicio_asistencia.listar_clases(registro.fecha, registro.fecha)
        except ErrorSCA as error:
            st.error(error.mensaje)
            return
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return
        if not clases:
            st.warning(MENSAJE_FECHA_SIN_CLASE)
            return
        st.info(
            "Una falta justificada cuenta como asistencia "
            f"({config.PESO_JUSTIFICADA}) y no suma al máximo de faltas (RF4.1, RF4.5): "
            "vuelva a calcular el porcentaje en la pestaña Historial."
        )

    # ------------------------------------------------------------ CU03 + CU04
    def pantalla_historial(self) -> None:
        """Historial de un estudiante con filtro opcional por fechas (CU03) y,
        con el botón "Calcular porcentaje", su porcentaje de asistencia (CU04).

        La tabla incluye la columna Motivo, que muestra el motivo de las faltas
        justificadas con CU06 (RF2.7) y queda vacía en los demás registros.

        El porcentaje se calcula sobre las clases pasadas del período, y debajo se muestra
        esa lista de clases con lo que tiene el estudiante en cada una (RF4.6).

        Cubre: RF2.7, RF3.1, RF3.2, RF3.3, RF4.1, RF4.2, RF4.3, RF4.4, RF4.5, RF4.6, RNF2.1
        """
        st.subheader("Consultar historial")
        codigo = self._selector_estudiante("hist_estudiante")
        if codigo is None:
            return

        desde: Optional[date] = None
        hasta: Optional[date] = None
        if st.checkbox("Filtrar por rango de fechas", key="hist_filtrar"):
            # El rango que se propone se calcula con la fecha actual en cada ejecución,
            # no con la de cuando se abrió la página (RF2.6).
            hoy = _ahora().date()
            columna_desde, columna_hasta = st.columns(2)
            desde = columna_desde.date_input(
                "Desde",
                value=hoy - timedelta(days=config.DIAS_FILTRO_HISTORIAL),
                key="hist_desde",
                format="DD/MM/YYYY",
            )
            hasta = columna_hasta.date_input(
                "Hasta", value=hoy, key="hist_hasta", format="DD/MM/YYYY"
            )

        try:
            registros = self._servicio_asistencia.consultar_historial(codigo, desde, hasta)
        except ErrorSCA as error:
            st.error(error.mensaje)
            return
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return

        if not registros:
            st.info(MENSAJE_SIN_REGISTROS)
        else:
            st.caption(f"{len(registros)} registro(s), del más reciente al más antiguo.")
            st.dataframe(
                [
                    {
                        "Fecha": r.fecha.strftime("%d/%m/%Y"),
                        "Día": _DIAS_SEMANA[r.fecha.weekday()],
                        "Hora de llegada": _texto_hora(r.hora_llegada),
                        "Estado": _texto_estado(r.estado),
                        "Motivo": r.motivo or "",
                    }
                    for r in registros
                ],
                hide_index=True,
                width="stretch",
            )

        # Punto de extensión "Ver porcentaje" -> CU04
        if st.button("Calcular porcentaje", key="btn_calcular", type="primary"):
            try:
                resultado = self._servicio_asistencia.obtener_porcentaje(codigo, desde, hasta)
                clases = self._servicio_asistencia.listar_clases(desde, hasta)
            except ErrorSCA as error:
                st.error(error.mensaje)
                return
            except sqlite3.Error:
                st.error(MENSAJE_ERROR_BD)
                return
            self._mostrar_resultado(resultado)
            self._mostrar_clases(clases, registros)

    # -------------------------------------------------------------- ayudantes
    def _selector_estudiante(self, clave: str) -> Optional[str]:
        """Lista desplegable de estudiantes; devuelve el código elegido o None si no hay ninguno."""
        try:
            estudiantes = self._servicio_estudiantes.listar_estudiantes()
        except ErrorSCA as error:
            st.error(error.mensaje)
            return None
        except sqlite3.Error:
            st.error(MENSAJE_ERROR_BD)
            return None
        if not estudiantes:
            st.info("Primero registre al menos un estudiante en la pestaña Estudiantes.")
            return None
        etiquetas = {e.codigo: f"{e.codigo} — {e.apellidos}, {e.nombres}" for e in estudiantes}
        return st.selectbox(
            "Estudiante",
            list(etiquetas),
            format_func=etiquetas.get,
            key=clave,
        )

    def _mostrar_resultado(self, resultado: ResultadoAsistencia) -> None:
        """Muestra porcentaje, condición con color, motivo y desglose por estado (RF4.4).

        El desglose termina con las clases pasadas del período (RF4.6): presentes +
        tardanzas + justificados + ausencias da ese total, así el docente puede verificarlo.
        """
        color = _COLOR_CONDICION[resultado.condicion]
        columna_porcentaje, columna_condicion = st.columns([1, 2])
        columna_porcentaje.metric("Porcentaje de asistencia", _texto_porcentaje(resultado.porcentaje))
        columna_condicion.markdown(
            f"**Condición:** :{color}-background[**{resultado.condicion.value}**]  \n"
            f"**Motivo:** {resultado.motivo}"
        )
        st.markdown("**Desglose por estado**")
        presentes, tardanzas, justificados, ausencias, total = st.columns(5)
        presentes.metric("Presentes", resultado.presentes)
        tardanzas.metric("Tardanzas", resultado.tardanzas)
        justificados.metric("Justificados", resultado.justificados)
        ausencias.metric("Ausencias", resultado.ausencias)
        total.metric("Clases pasadas", resultado.total)
        st.caption(
            f"Fórmula: (Presentes + {config.PESO_JUSTIFICADA} × Justificados + "
            f"{config.PESO_TARDANZA} × Tardanzas) ÷ Clases pasadas × 100. "
            f"Las ausencias incluyen {resultado.sin_registro} clase(s) pasada(s) sin registro "
            f"del estudiante. Mínimo {_texto_porcentaje(config.UMBRAL_MINIMO)} y como máximo "
            f"{config.MAX_FALTAS} ausencias."
        )

    def _mostrar_clases(self, clases: list[date], registros: list[RegistroAsistencia]) -> None:
        """Muestra la lista de clases pasadas del período y lo que tiene el estudiante en cada una.

        Una clase sin registro del estudiante aparece como "Sin registro (cuenta como
        ausencia)": así se ve de dónde sale cada ausencia del desglose (RF4.6).

        Si el historial tiene registros de fechas que no están en la lista (una justificación
        de un día en que nadie registró asistencia), avisa que esos no entran al porcentaje:
        así el historial y el porcentaje cuentan lo mismo a la vista.
        """
        st.markdown(f"**Lista de clases pasadas del período: {len(clases)}**")
        fechas_de_clase = set(clases)
        fuera_de_la_lista = sorted(r.fecha for r in registros if r.fecha not in fechas_de_clase)
        if fuera_de_la_lista:
            fechas = ", ".join(fecha.strftime("%d/%m/%Y") for fecha in fuera_de_la_lista)
            st.caption(
                f"{len(fuera_de_la_lista)} registro(s) del historial no entra(n) al porcentaje: "
                "su fecha no está en la lista de clases (nadie registró asistencia ese día): "
                f"{fechas}."
            )
        if not clases:
            st.caption("Todavía no se registró asistencia de nadie en ninguna fecha del período.")
            return
        estado_por_fecha = {r.fecha: _texto_estado(r.estado) for r in registros}
        filas = []
        for numero, fecha in enumerate(clases, start=1):
            filas.append(
                {
                    "N.º": numero,
                    "Fecha": fecha.strftime("%d/%m/%Y"),
                    "Día": _DIAS_SEMANA[fecha.weekday()],
                    "Estudiante": estado_por_fecha.get(fecha, TEXTO_SIN_REGISTRO),
                }
            )
        st.dataframe(filas, hide_index=True, width="stretch")


@st.cache_resource
def _crear_servicios(ruta_bd: str) -> tuple[ServicioEstudiantes, ServicioAsistencia]:
    """Arma las capas una sola vez por ruta (inyección de dependencias).

    Si el archivo de la base no existe, BaseDatos lo crea con su esquema (RNF2.3).
    HorarioClase y CalculadoraAsistencia toman sus valores por defecto de config.py.
    """
    bd = BaseDatos(ruta_bd)
    repo_estudiantes = RepositorioEstudiantes(bd)
    repo_asistencias = RepositorioAsistencias(bd)
    servicio_estudiantes = ServicioEstudiantes(repo_estudiantes)
    servicio_asistencia = ServicioAsistencia(
        repo_estudiantes, repo_asistencias, HorarioClase(), CalculadoraAsistencia()
    )
    return servicio_estudiantes, servicio_asistencia


def _barra_lateral() -> None:
    """Parámetros vigentes (leídos de config.py) y hora del sistema, solo informativos."""
    academico = config.HORARIO_ACADEMICO
    with st.sidebar:
        st.header("Parámetros")
        st.caption("Se cambian en config.py")
        st.markdown(
            f"- **Días de clase:** {_texto_dias(config.DIAS_CLASE)}\n"
            f"- **Horario de clase:** {_texto_hora(config.HORA_INICIO_CLASE)} a "
            f"{_texto_hora(config.HORA_FIN_CLASE)}\n"
            f"- **Tolerancia:** {config.TOLERANCIA_MINUTOS} min\n"
            f"- **Asistencia mínima:** {_texto_porcentaje(config.UMBRAL_MINIMO)}\n"
            f"- **Máximo de faltas:** {config.MAX_FALTAS}\n"
            f"- **Peso tardanza / justificada:** {config.PESO_TARDANZA} / {config.PESO_JUSTIFICADA}\n"
            f"- **Motivo de la justificación:** de {config.MOTIVO_MIN} a "
            f"{config.MOTIVO_MAX} caracteres"
        )
        st.divider()
        st.markdown(f"**Hora del sistema:** {_ahora().strftime('%d/%m/%Y %H:%M')}")
        st.caption(
            f"Disponible como mínimo de {_texto_dias(academico['dias'])}, de "
            f"{_texto_hora(academico['hora_inicio'])} a {_texto_hora(academico['hora_fin'])} "
            "(RNF2.1). Fuera de ese horario todo sigue funcionando; solo el registro de "
            "asistencia se limita al horario de clase."
        )


def main() -> None:
    """Punto de entrada: arma la interfaz y dibuja las cuatro pestañas."""
    st.set_page_config(page_title="Control de Asistencia", layout="wide")
    st.title("Sistema de Control de Asistencia")

    # La ruta se lee de config.py en cada ejecución (relativa a la carpeta del proyecto).
    ruta_bd = str(Path(__file__).resolve().parent / config.RUTA_BD)
    interfaz = InterfazUsuario(*_crear_servicios(ruta_bd))

    _barra_lateral()
    pestana_estudiantes, pestana_asistencia, pestana_justificar, pestana_historial = st.tabs(
        ["Estudiantes", "Asistencia", "Justificar", "Historial"]
    )
    with pestana_estudiantes:
        interfaz.pantalla_estudiantes()
    with pestana_asistencia:
        interfaz.pantalla_asistencia()
    with pestana_justificar:
        interfaz.pantalla_justificacion()
    with pestana_historial:
        interfaz.pantalla_historial()


if __name__ == "__main__":
    main()
