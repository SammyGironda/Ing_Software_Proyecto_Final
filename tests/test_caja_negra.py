"""Pruebas de caja negra (CN01 a CN89; CN51 a CN56, CN62, CN63, CN65, CN77, CN78, CN86, CN87
y CN89 están en test_interfaz.py).

Salen de los criterios de aceptación de las secciones 3 y 4 de docs/requerimientos.md,
sin mirar el código: partición de equivalencia (PE) y valores límite (VL).
La tabla con entrada y resultado esperado de cada caso está en docs/pruebas_caja_negra.md.

Los valores (08:10, 70 %, 3 faltas...) son los de la especificación, escritos a mano a
propósito: HorarioClase y CalculadoraAsistencia se inyectan desde conftest.py con esos valores.
"""

import socket
import sqlite3
from datetime import date, time, timedelta

import pytest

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
from sca.modelo import CondicionAsistencia, EstadoAsistencia, Estudiante, RegistroAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes
from sca.servicios import ServicioAsistencia, ServicioEstudiantes

# Fechas fijas (diciembre de 2026). Los días de clase de la especificación son lunes y miércoles.
LUNES_07 = date(2026, 12, 7)
MIERCOLES_09 = date(2026, 12, 9)
LUNES = date(2026, 12, 14)
MARTES = date(2026, 12, 15)
MIERCOLES = date(2026, 12, 16)
DOMINGO = date(2026, 12, 20)

P = EstadoAsistencia.PRESENTE
T = EstadoAsistencia.TARDANZA
J = EstadoAsistencia.JUSTIFICADO
A = EstadoAsistencia.AUSENTE


def _lista(presentes=0, tardanzas=0, justificados=0, ausentes=0):
    """Arma una lista de registros con las cantidades pedidas, cada uno en una fecha distinta."""
    estados = [P] * presentes + [T] * tardanzas + [J] * justificados + [A] * ausentes
    inicio = date(2026, 1, 1)
    return [
        RegistroAsistencia("1234567", inicio + timedelta(days=i), time(8, 0), estado)
        for i, estado in enumerate(estados)
    ]


def _calcular(calculadora, **cantidades):
    """Calcula el porcentaje de una lista armada con _lista(), con una clase por registro.

    Así ninguna clase queda sin registro y el total de clases pasadas es el de registros:
    estas pruebas verifican la fórmula y los límites, no la lista de clases (RF4.6).
    """
    registros = _lista(**cantidades)
    return calculadora.calcular_porcentaje(registros, total_clases=len(registros))


def _registrar(servicio, codigo, fecha=LUNES, hora=time(8, 5), estado=P):
    """Registra una asistencia por el servicio (por defecto: lunes 08:05, PRESENTE)."""
    return servicio.registrar_asistencia(codigo, fecha, hora, estado)


def _fechas_de_clase(cantidad, desde=date(2026, 10, 5)):
    """Las primeras `cantidad` fechas desde `desde` que caen lunes o miércoles."""
    fechas = []
    fecha = desde
    while len(fechas) < cantidad:
        if fecha.weekday() in (0, 2):  # lunes y miércoles, como la especificación
            fechas.append(fecha)
        fecha += timedelta(days=1)
    return fechas


# ===================================================================== RF1 — Registrar estudiantes
def test_CN01_RF1_1_registrar_estudiante_valido(servicio_estudiantes):
    """Un estudiante con datos válidos queda guardado y aparece en la lista."""
    nuevo = servicio_estudiantes.registrar_estudiante("1234567", "Ana María", "Quispe Mamani")
    assert nuevo.codigo == "1234567"
    assert servicio_estudiantes.listar_estudiantes() == [nuevo]
    assert servicio_estudiantes.buscar("1234567") == nuevo


def test_CN02_RF1_2_codigo_de_5_digitos_se_rechaza(servicio_estudiantes):
    """Límite inferior - 1: 5 dígitos se rechaza indicando el campo, y no se guarda nada."""
    with pytest.raises(DatosInvalidos, match=r"^Código"):
        servicio_estudiantes.registrar_estudiante("12345", "Ana", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN03_RF1_2_codigo_de_6_digitos_se_acepta(servicio_estudiantes):
    """Límite inferior: 6 dígitos es válido."""
    servicio_estudiantes.registrar_estudiante("123456", "Ana", "Quispe")
    assert servicio_estudiantes.buscar("123456") is not None


def test_CN04_RF1_2_codigo_de_10_digitos_se_acepta(servicio_estudiantes):
    """Límite superior: 10 dígitos es válido."""
    servicio_estudiantes.registrar_estudiante("1234567890", "Ana", "Quispe")
    assert servicio_estudiantes.buscar("1234567890") is not None


def test_CN05_RF1_2_codigo_de_11_digitos_se_rechaza(servicio_estudiantes):
    """Límite superior + 1: 11 dígitos se rechaza."""
    with pytest.raises(DatosInvalidos, match=r"^Código"):
        servicio_estudiantes.registrar_estudiante("12345678901", "Ana", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN06_RF1_2_codigo_con_letras_se_rechaza(servicio_estudiantes):
    """Clase inválida: el código solo admite dígitos."""
    with pytest.raises(DatosInvalidos, match=r"^Código"):
        servicio_estudiantes.registrar_estudiante("12A456", "Ana", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN07_RF1_2_codigo_vacio_es_obligatorio(servicio_estudiantes):
    """Clase inválida: el código es obligatorio."""
    with pytest.raises(DatosInvalidos, match=r"^Código: es obligatorio"):
        servicio_estudiantes.registrar_estudiante("", "Ana", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN08_RF1_2_nombre_de_1_caracter_se_rechaza(servicio_estudiantes):
    """Límite inferior - 1: un nombre de 1 carácter se rechaza indicando el campo."""
    with pytest.raises(DatosInvalidos, match=r"^Nombres"):
        servicio_estudiantes.registrar_estudiante("1234567", "A", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN09_RF1_2_nombre_de_2_caracteres_se_acepta(servicio_estudiantes):
    """Límite inferior: 2 caracteres es válido."""
    servicio_estudiantes.registrar_estudiante("1234567", "Al", "Quispe")
    assert servicio_estudiantes.buscar("1234567").nombres == "Al"


def test_CN10_RF1_2_nombre_de_50_caracteres_se_acepta(servicio_estudiantes):
    """Límite superior: 50 caracteres es válido."""
    nombre = "A" * 50
    servicio_estudiantes.registrar_estudiante("1234567", nombre, "Quispe")
    assert servicio_estudiantes.buscar("1234567").nombres == nombre


def test_CN11_RF1_2_nombre_de_51_caracteres_se_rechaza(servicio_estudiantes):
    """Límite superior + 1: 51 caracteres se rechaza."""
    with pytest.raises(DatosInvalidos, match=r"^Nombres"):
        servicio_estudiantes.registrar_estudiante("1234567", "A" * 51, "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN12_RF1_2_nombre_con_digitos_se_rechaza(servicio_estudiantes):
    """Clase inválida: el nombre solo admite letras y espacios."""
    with pytest.raises(DatosInvalidos, match=r"^Nombres"):
        servicio_estudiantes.registrar_estudiante("1234567", "Ana3", "Quispe")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN13_RF1_2_nombre_con_tildes_y_enie_se_acepta(servicio_estudiantes):
    """Clase válida: letras con tildes, ñ y espacios."""
    servicio_estudiantes.registrar_estudiante("1234567", "José Ñuñez", "Peñaranda Ávila")
    guardado = servicio_estudiantes.buscar("1234567")
    assert guardado.nombre_completo() == "José Ñuñez Peñaranda Ávila"


def test_CN14_RF1_2_apellidos_vacios_se_rechazan(servicio_estudiantes):
    """Clase inválida: los apellidos son obligatorios; el mensaje indica el campo."""
    with pytest.raises(DatosInvalidos, match=r"^Apellidos"):
        servicio_estudiantes.registrar_estudiante("1234567", "Ana", "")
    assert servicio_estudiantes.listar_estudiantes() == []


def test_CN15_RF1_3_RNF1_1_codigo_duplicado_se_rechaza(servicio_estudiantes):
    """Un código ya registrado se rechaza con "El código ya está registrado" (RNF1.1)."""
    servicio_estudiantes.registrar_estudiante("1234567", "Ana", "Quispe")
    with pytest.raises(EstudianteDuplicado) as error:
        servicio_estudiantes.registrar_estudiante("1234567", "Luis", "Pérez")
    assert error.value.mensaje == "El código ya está registrado"
    [unico] = servicio_estudiantes.listar_estudiantes()
    assert unico.nombres == "Ana"


def test_CN16_RF1_4_lista_ordenada_por_apellido(servicio_estudiantes):
    """La lista sale ordenada por apellido, sin importar el orden de registro."""
    servicio_estudiantes.registrar_estudiante("100001", "Carla", "Zárate")
    servicio_estudiantes.registrar_estudiante("100002", "Bruno", "Álvarez")
    servicio_estudiantes.registrar_estudiante("100003", "Diego", "Mendoza")
    apellidos = [e.apellidos for e in servicio_estudiantes.listar_estudiantes()]
    assert apellidos == ["Álvarez", "Mendoza", "Zárate"]


# ===================================================================== RF2 — Registrar asistencia
def test_CN17_RF2_1_registrar_presente_guarda_todos_los_datos(servicio_asistencia, estudiante):
    """Se guardan estudiante, fecha, hora de llegada y estado."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 5), P)
    assert registro.id is not None
    assert registro.codigo_estudiante == estudiante.codigo
    assert registro.fecha == LUNES
    assert registro.hora_llegada == time(8, 5)
    assert registro.estado is P
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == [registro]


def test_CN18_RF2_1_ausente_tarde_se_guarda_como_ausente(servicio_asistencia, estudiante):
    """AUSENTE se guarda tal cual: la regla de tardanza es solo para PRESENTE."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 30), A)
    assert registro.estado is A


def test_CN19_RF2_1_justificado_se_guarda_como_justificado(servicio_asistencia, estudiante):
    """JUSTIFICADO se guarda tal cual, aunque la hora sea posterior a 08:10."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(9, 0), J)
    assert registro.estado is J


def test_CN20_RF2_2_presente_a_las_0810_sigue_presente(servicio_asistencia, estudiante):
    """Límite de la tolerancia: 08:10 todavía es Presente."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 10), P)
    assert registro.estado is P


def test_CN21_RF2_2_presente_a_las_0811_es_tardanza(servicio_asistencia, estudiante):
    """Límite + 1 minuto: 08:11 se guarda como Tardanza."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 11), P)
    assert registro.estado is T
    [guardado] = servicio_asistencia.consultar_historial(estudiante.codigo)
    assert guardado.estado is T


def test_CN22_RF2_3_RNF1_2_registro_duplicado_se_rechaza(servicio_asistencia, estudiante):
    """Un segundo registro del mismo estudiante en la misma fecha se rechaza (RNF1.2)."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 5), P)
    with pytest.raises(AsistenciaDuplicada):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(9, 0), A)
    [unico] = servicio_asistencia.consultar_historial(estudiante.codigo)
    assert unico.estado is P


def test_CN23_RF2_3_otra_fecha_se_acepta(servicio_asistencia, estudiante):
    """El mismo estudiante sí puede registrarse en otra fecha de clase."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES)
    _registrar(servicio_asistencia, estudiante.codigo, MIERCOLES)
    assert len(servicio_asistencia.consultar_historial(estudiante.codigo)) == 2


def test_CN24_RF2_4_RNF1_3_estudiante_no_registrado_se_rechaza(servicio_asistencia):
    """Un código no registrado se rechaza y no se guarda nada (RNF1.3)."""
    with pytest.raises(EstudianteNoEncontrado):
        _registrar(servicio_asistencia, "9999999")
    assert servicio_asistencia.consultar_historial("9999999") == []


def test_CN25_RF2_5_RNF1_6_a_las_0759_fuera_de_horario(servicio_asistencia, estudiante):
    """Límite de inicio - 1 minuto: 07:59 se rechaza (RNF1.6)."""
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(7, 59))
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == []


def test_CN26_RF2_5_RNF1_6_a_las_0800_se_acepta(servicio_asistencia, estudiante):
    """Límite de inicio: 08:00 se acepta (RNF1.6)."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 0))
    assert registro.estado is P


def test_CN27_RF2_2_RF2_5_RNF1_6_a_las_1000_se_acepta_como_tardanza(servicio_asistencia, estudiante):
    """Límite de fin: 10:00 se acepta; un PRESENTE a esa hora es Tardanza (RNF1.6)."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(10, 0), P)
    assert registro.estado is T


def test_CN28_RF2_5_RNF1_6_a_las_1001_fuera_de_horario(servicio_asistencia, estudiante):
    """Límite de fin + 1 minuto: 10:01 se rechaza (RNF1.6)."""
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(10, 1))
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == []


def test_CN29_RF2_5_RNF1_6_dia_sin_clase_se_rechaza(servicio_asistencia, estudiante):
    """Clase inválida: el martes no hay clase, aunque la hora esté dentro (RNF1.6)."""
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, MARTES, time(9, 0))
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == []


def test_CN30_RF2_5_miercoles_es_dia_de_clase(servicio_asistencia, estudiante):
    """Clase válida: el miércoles, segundo día de clase, se acepta."""
    registro = _registrar(servicio_asistencia, estudiante.codigo, MIERCOLES, time(9, 0), J)
    assert registro.fecha == MIERCOLES


# ===================================================================== RF3 — Consultar historial
def _cuatro_registros(servicio, codigo):
    """Registra asistencia el 7, 9, 14 y 16 de diciembre (lunes y miércoles)."""
    for fecha in (LUNES_07, MIERCOLES_09, LUNES, MIERCOLES):
        _registrar(servicio, codigo, fecha)


def test_CN31_RF3_1_historial_del_mas_reciente_al_mas_antiguo(servicio_asistencia, estudiante):
    """Se listan fecha, hora y estado, del más reciente al más antiguo."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(8, 5), P)
    _registrar(servicio_asistencia, estudiante.codigo, MIERCOLES, time(8, 30), P)
    historial = servicio_asistencia.consultar_historial(estudiante.codigo)
    assert [(r.fecha, r.hora_llegada, r.estado) for r in historial] == [
        (MIERCOLES, time(8, 30), T),
        (LUNES, time(8, 5), P),
    ]


def test_CN32_RF3_2_filtro_por_rango_valido(servicio_asistencia, estudiante):
    """Con rango, solo salen los registros dentro de él (extremos incluidos)."""
    _cuatro_registros(servicio_asistencia, estudiante.codigo)
    historial = servicio_asistencia.consultar_historial(estudiante.codigo, MIERCOLES_09, LUNES)
    assert [r.fecha for r in historial] == [LUNES, MIERCOLES_09]


def test_CN33_RF3_2_rango_de_un_solo_dia(servicio_asistencia, estudiante):
    """Límite: "desde" igual a "hasta" es válido y devuelve los registros de ese día."""
    _cuatro_registros(servicio_asistencia, estudiante.codigo)
    historial = servicio_asistencia.consultar_historial(estudiante.codigo, LUNES, LUNES)
    assert [r.fecha for r in historial] == [LUNES]


def test_CN34_RF3_2_rango_invertido_se_rechaza(servicio_asistencia, estudiante):
    """Clase inválida: "desde" posterior a "hasta" se rechaza."""
    _cuatro_registros(servicio_asistencia, estudiante.codigo)
    with pytest.raises(RangoFechasInvalido):
        servicio_asistencia.consultar_historial(estudiante.codigo, MIERCOLES, LUNES)


def test_CN35_RF3_3_periodo_sin_registros_devuelve_lista_vacia(servicio_asistencia, estudiante):
    """Sin registros en el período: lista vacía, sin error.

    El texto "Sin registros en el período" lo muestra la interfaz (pantalla_historial, fase 4).
    """
    assert servicio_asistencia.consultar_historial(estudiante.codigo) == []
    _cuatro_registros(servicio_asistencia, estudiante.codigo)
    vacio = servicio_asistencia.consultar_historial(
        estudiante.codigo, date(2026, 12, 21), date(2026, 12, 31)
    )
    assert vacio == []


# ===================================================================== RF4 — Calcular porcentaje
def test_CN36_RF4_1_formula_del_porcentaje(calculadora):
    """(2 presentes + 1 justificado + 0,5 × 1 tardanza) / 4 clases × 100 = 87,5 %."""
    resultado = _calcular(calculadora, presentes=2, tardanzas=1, justificados=1)
    assert resultado.porcentaje == 87.5


def test_CN37_RF4_1_porcentaje_redondeado_a_2_decimales(calculadora):
    """2 de 3 = 66,666... se redondea a 66,67."""
    resultado = _calcular(calculadora, presentes=2, ausentes=1)
    assert resultado.porcentaje == 66.67


def test_CN38_RF4_1_porcentaje_sobre_las_clases_del_periodo(servicio_asistencia, estudiante):
    """De punta a punta: el porcentaje usa solo las clases (y los registros) del rango consultado."""
    codigo = estudiante.codigo
    _registrar(servicio_asistencia, codigo, LUNES_07, time(8, 5), P)
    _registrar(servicio_asistencia, codigo, MIERCOLES_09, time(8, 5), A)
    _registrar(servicio_asistencia, codigo, LUNES, time(8, 5), P)
    _registrar(servicio_asistencia, codigo, MIERCOLES, time(8, 30), P)  # -> Tardanza

    todo = servicio_asistencia.obtener_porcentaje(codigo)
    assert (todo.total, todo.porcentaje) == (4, 62.5)

    rango = servicio_asistencia.obtener_porcentaje(codigo, LUNES, MIERCOLES)
    assert (rango.total, rango.porcentaje) == (2, 75.0)
    assert rango.condicion is CondicionAsistencia.REGULAR


def test_CN39_RF4_2_sin_clases_da_cero_sin_error(calculadora):
    """Ninguna clase en el período: 0 % y condición "Sin registros", sin dividir entre cero."""
    resultado = calculadora.calcular_porcentaje([], total_clases=0)
    assert resultado.porcentaje == 0.0
    assert resultado.condicion is CondicionAsistencia.SIN_REGISTROS
    assert resultado.motivo == "No hubo clases en el período"
    assert resultado.total == 0


def test_CN40_RF4_3_setenta_por_ciento_es_regular(calculadora):
    """Límite: (6 + 0,5 × 2) / 10 = 70,00 % ya es Regular, con su motivo."""
    resultado = _calcular(calculadora, presentes=6, tardanzas=2, ausentes=2)
    assert resultado.porcentaje == 70.0
    assert resultado.condicion is CondicionAsistencia.REGULAR
    assert resultado.motivo == "Cumple la asistencia mínima"


def test_CN41_RF4_3_sesenta_y_nueve_noventa_y_nueve_no_alcanza(calculadora):
    """Límite - 0,01: (1999 + 0,5 × 3001) / 5000 = 69,99 % no alcanza el mínimo."""
    resultado = _calcular(calculadora, presentes=1999, tardanzas=3001)
    assert resultado.porcentaje == 69.99
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Porcentaje bajo el mínimo"


def test_CN42_RF4_4_desglose_por_estado(calculadora):
    """Se informan las cantidades de presentes, tardanzas, justificados y ausencias."""
    resultado = _calcular(calculadora, presentes=3, tardanzas=2, justificados=1, ausentes=4)
    desglose = (
        resultado.presentes,
        resultado.tardanzas,
        resultado.justificados,
        resultado.ausencias,
        resultado.total,
    )
    assert desglose == (3, 2, 1, 4, 10)
    assert resultado.sin_registro == 0  # una clase por registro: ninguna sin registro


def test_CN43_RF4_5_tres_faltas_sigue_regular(calculadora):
    """Límite: con 3 faltas y 75 % el estudiante sigue Regular."""
    resultado = _calcular(calculadora, presentes=9, ausentes=3)
    assert resultado.porcentaje == 75.0
    assert resultado.condicion is CondicionAsistencia.REGULAR


def test_CN44_RF4_5_cuatro_faltas_con_mas_de_70_no_alcanza(calculadora):
    """Límite + 1: con 4 faltas no alcanza el mínimo aunque tenga 75 %, y se indica el motivo."""
    resultado = _calcular(calculadora, presentes=12, ausentes=4)
    assert resultado.porcentaje == 75.0
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Supera el máximo de faltas"


def test_CN45_RF4_5_tardanzas_y_justificadas_no_son_falta(calculadora):
    """4 tardanzas y 4 justificadas no cuentan como faltas: 0 ausencias, 80 %, Regular."""
    resultado = _calcular(calculadora, presentes=2, tardanzas=4, justificados=4)
    assert resultado.ausencias == 0
    assert resultado.porcentaje == 80.0
    assert resultado.condicion is CondicionAsistencia.REGULAR


# ===================================================================== RNF1 — Integridad
def test_CN46_RNF1_4_estado_fuera_de_la_lista_falla(
    servicio_asistencia, repo_asistencias, estudiante
):
    """Un estado que no es de la lista se rechaza al registrar la asistencia.

    Se prueba a través del sistema (el servicio), no solo con el Enum de Python: antes, un
    estado que no era del enum reventaba con AttributeError en la persistencia.
    El CHECK de la base se prueba en test_persistencia.py::test_RNF1_4_estado_invalido_falla.
    """
    assert {e.value for e in EstadoAsistencia} == {
        "PRESENTE",
        "TARDANZA",
        "AUSENTE",
        "JUSTIFICADO",
    }
    for estado_invalido in ["PRESENTE", "TARDE", None, 1]:
        with pytest.raises(DatosInvalidos):
            servicio_asistencia.registrar_asistencia(
                estudiante.codigo, LUNES, time(8, 5), estado_invalido
            )
    assert repo_asistencias.listar_por_estudiante(estudiante.codigo) == []


def test_CN47_RNF1_5_registro_rechazado_no_modifica_la_base(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Tras un registro rechazado, la base queda igual que antes."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES)
    historial_antes = servicio_asistencia.consultar_historial(estudiante.codigo)
    estudiantes_antes = servicio_estudiantes.listar_estudiantes()

    with pytest.raises(AsistenciaDuplicada):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(9, 0), A)
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, MARTES)
    with pytest.raises(DatosInvalidos):
        servicio_estudiantes.registrar_estudiante("12", "Luis", "Pérez")

    assert servicio_asistencia.consultar_historial(estudiante.codigo) == historial_antes
    assert servicio_estudiantes.listar_estudiantes() == estudiantes_antes


# ===================================================================== RNF2 — Disponibilidad
def test_CN48_RNF2_1_a_las_2300_solo_se_bloquea_la_asistencia(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Domingo 23:00 (fuera del horario académico): todo funciona menos registrar asistencia.

    La lógica nunca lee el reloj: la hora "actual" simulada solo la recibe registrar_asistencia,
    que es la única función con restricción de horario.
    """
    _registrar(servicio_asistencia, estudiante.codigo, LUNES)  # registro previo, en clase
    hora_simulada = time(23, 0)

    nuevo = servicio_estudiantes.registrar_estudiante("7654321", "Luis", "Pérez")
    assert servicio_estudiantes.buscar("7654321") == nuevo
    assert len(servicio_asistencia.consultar_historial(estudiante.codigo)) == 1
    assert servicio_asistencia.obtener_porcentaje(estudiante.codigo).porcentaje == 100.0

    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, DOMINGO, hora_simulada)


def test_CN49_RNF2_2_funciona_sin_conexion_a_internet(tmp_path, monkeypatch):
    """Con la red bloqueada (cualquier socket falla), el flujo completo funciona."""

    def sin_red(*args, **kwargs):
        raise OSError("Red desactivada para la prueba")

    monkeypatch.setattr(socket, "socket", sin_red)
    with pytest.raises(OSError):
        socket.create_connection(("example.com", 80))  # la red de verdad está bloqueada

    bd = BaseDatos(str(tmp_path / "asistencia.db"))
    repo_est = RepositorioEstudiantes(bd)
    servicio = ServicioAsistencia(
        repo_est,
        RepositorioAsistencias(bd),
        HorarioClase(["lunes", "miercoles"], time(8, 0), time(10, 0), 10),
        CalculadoraAsistencia(70.0, 0.5, 1.0, 3),
    )
    ServicioEstudiantes(repo_est).registrar_estudiante("1234567", "Ana", "Quispe")
    _registrar(servicio, "1234567", LUNES)
    assert servicio.obtener_porcentaje("1234567").porcentaje == 100.0
    bd.conectar().close()


def test_CN50_RNF2_3_arranca_aunque_falte_la_base(tmp_path):
    """Si el archivo de la base no existe, se crea con su esquema y se puede usar."""
    ruta = tmp_path / "data" / "asistencia.db"
    assert not ruta.exists()

    bd = BaseDatos(str(ruta))
    ServicioEstudiantes(RepositorioEstudiantes(bd)).registrar_estudiante("1234567", "Ana", "Quispe")
    assert ruta.exists()
    assert RepositorioEstudiantes(bd).existe("1234567")
    bd.conectar().close()


# ============================================== RNF1 — La base traduce sus errores (H03)
def test_CN57_RNF1_1_integrityerror_se_traduce_a_estudiante_duplicado(
    servicio_estudiantes, repo_estudiantes, estudiante, monkeypatch
):
    """Si otra instancia inserta el mismo código entre existe() y guardar(), el rechazo de la
    base llega como EstudianteDuplicado y no como sqlite3.IntegrityError.

    El servicio verifica y después inserta; simular que la verificación no encuentra nada
    reproduce lo que pasa cuando dos instancias escriben a la vez.
    """
    monkeypatch.setattr(repo_estudiantes, "existe", lambda codigo: False)

    with pytest.raises(EstudianteDuplicado):
        servicio_estudiantes.registrar_estudiante(estudiante.codigo, "Luis", "Pérez")


def test_CN58_RNF1_2_integrityerror_se_traduce_a_asistencia_duplicada(
    servicio_asistencia, repo_asistencias, estudiante, monkeypatch
):
    """Lo mismo con UNIQUE(estudiante, fecha): el rechazo llega como AsistenciaDuplicada."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES)
    monkeypatch.setattr(repo_asistencias, "existe", lambda codigo, fecha: False)

    with pytest.raises(AsistenciaDuplicada):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(9, 0), A)

    assert len(repo_asistencias.listar_por_estudiante(estudiante.codigo)) == 1


def test_CN59_RNF1_3_integrityerror_se_traduce_a_estudiante_no_encontrado(
    servicio_asistencia, repo_estudiantes, monkeypatch
):
    """Si el estudiante se borra entre la consulta y el guardado, la clave foránea rechaza la
    asistencia y el error llega como EstudianteNoEncontrado."""
    fantasma = Estudiante(codigo="9999999", nombres="Nadie", apellidos="Borrado")
    monkeypatch.setattr(repo_estudiantes, "buscar_por_codigo", lambda codigo: fantasma)

    with pytest.raises(EstudianteNoEncontrado):
        _registrar(servicio_asistencia, fantasma.codigo, LUNES)


# =========================================== RNF1 — El esquema garantiza el formato (H05)
@pytest.mark.parametrize(
    "codigo, caso",
    [(None, "NULL"), ("", "vacío"), ("abc", "con letras"), ("12345", "5 dígitos")],
)
def test_CN60_RNF1_1_RF1_2_la_base_rechaza_un_codigo_invalido(bd, codigo, caso):
    """Ni con SQL directo entra un código nulo, vacío, con letras o de largo inválido.

    En SQLite una PRIMARY KEY de tipo TEXT admite NULL si no se declara NOT NULL; por eso
    la tabla lleva NOT NULL y un CHECK de formato.
    """
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute(
                "INSERT INTO estudiantes (codigo, nombres, apellidos) VALUES (?, 'Ana', 'Quispe')",
                (codigo,),
            )
    assert conexion.execute("SELECT COUNT(*) FROM estudiantes").fetchone()[0] == 0


@pytest.mark.parametrize(
    "fecha, hora",
    [
        ("hoy", "08:00:00"),
        ("14/12/2026", "08:00:00"),
        ("2026-02-31", "08:00:00"),
        ("2026-12-14", "25:99"),
        ("2026-12-14", "08:00"),
    ],
)
def test_CN61_RNF1_4_la_base_rechaza_fecha_u_hora_mal_formadas(bd, estudiante, fecha, hora):
    """El CHECK de formato ISO impide guardar una fecha o una hora que luego no se podrían leer."""
    conexion = bd.conectar()
    with pytest.raises(sqlite3.IntegrityError):
        with conexion:
            conexion.execute(
                "INSERT INTO asistencias (codigo_estudiante, fecha, hora_llegada, estado) "
                "VALUES (?, ?, ?, 'PRESENTE')",
                (estudiante.codigo, fecha, hora),
            )
    assert conexion.execute("SELECT COUNT(*) FROM asistencias").fetchone()[0] == 0


# ======================================================= RF1 — Normalización de espacios
def test_CN64_RF1_1_RF1_2_espacios_internos_se_normalizan(servicio_estudiantes):
    """Los espacios de más se reducen a uno solo, así dos grafías del mismo nombre quedan iguales."""
    guardado = servicio_estudiantes.registrar_estudiante(
        "  1234567  ", "  José   María ", "De    la   Cruz"
    )

    assert guardado.codigo == "1234567"
    assert guardado.nombres == "José María"
    assert guardado.apellidos == "De la Cruz"
    assert servicio_estudiantes.buscar("1234567") == guardado


# ============================================== RF2.7 — Justificar una falta (CU06)
# La justificación es un trámite administrativo: no pasa por el horario de clase (RF2.5).
# `hoy` llega como parámetro, así que estas pruebas no dependen de la fecha real.
MOTIVO = "Certificado médico"


def test_CN66_RF2_7_ausente_pasa_a_justificado_con_su_motivo(
    servicio_asistencia, repo_asistencias, estudiante
):
    """Un AUSENTE del lunes pasado se convierte en JUSTIFICADO y guarda el motivo."""
    _registrar(servicio_asistencia, "1234567", fecha=LUNES_07, estado=A)

    registro = servicio_asistencia.justificar_falta("1234567", LUNES_07, MOTIVO, hoy=LUNES)

    assert registro.estado is J
    assert registro.motivo == MOTIVO
    [guardado] = repo_asistencias.listar_por_estudiante("1234567")
    assert guardado.estado is J
    assert guardado.motivo == MOTIVO
    assert guardado.hora_llegada == time(8, 5)  # conserva la hora del registro original


def test_CN67_RF2_7_sin_registro_previo_se_crea_justificado_a_la_hora_de_inicio(
    servicio_asistencia, repo_asistencias, estudiante
):
    """Si ese día no se pasó lista, se crea el registro JUSTIFICADO con la hora de inicio (08:00)."""
    registro = servicio_asistencia.justificar_falta("1234567", LUNES_07, MOTIVO, hoy=LUNES)

    assert registro.estado is J
    assert registro.hora_llegada == time(8, 0)
    assert registro.motivo == MOTIVO
    assert len(repo_asistencias.listar_por_estudiante("1234567")) == 1


def test_CN68_RF2_7_la_fecha_de_hoy_se_puede_justificar(servicio_asistencia, estudiante):
    """Límite: hoy (día de clase) sí se puede justificar; el permiso puede llegar el mismo día."""
    registro = servicio_asistencia.justificar_falta("1234567", LUNES, MOTIVO, hoy=LUNES)

    assert registro.fecha == LUNES
    assert registro.estado is J


def test_CN69_RF2_7_fecha_futura_se_rechaza(servicio_asistencia, repo_asistencias, estudiante):
    """Límite + 1: mañana (el martes siguiente a hoy) se rechaza y no se guarda nada."""
    with pytest.raises(FechaNoJustificable, match="futura"):
        servicio_asistencia.justificar_falta("1234567", MARTES, MOTIVO, hoy=LUNES)

    assert repo_asistencias.listar_por_estudiante("1234567") == []


def test_CN70_RF2_7_RF2_5_RNF1_6_dia_sin_clase_no_se_puede_justificar(
    servicio_asistencia, repo_asistencias, estudiante
):
    """Un martes pasado no fue día de clase: no hay falta que justificar y no se guarda nada."""
    with pytest.raises(FechaNoJustificable, match="no fue día de clase"):
        servicio_asistencia.justificar_falta("1234567", MARTES, MOTIVO, hoy=MIERCOLES)

    assert repo_asistencias.listar_por_estudiante("1234567") == []


@pytest.mark.parametrize(
    "estado_previo, hora, texto",
    [
        (P, time(8, 5), "Presente"),
        (P, time(8, 30), "Tardanza"),  # el servicio lo guardó como TARDANZA (RF2.2)
        (J, time(8, 5), "Justificado"),
    ],
)
def test_CN71_RF2_7_un_registro_que_no_es_falta_se_rechaza(
    servicio_asistencia, repo_asistencias, estudiante, estado_previo, hora, texto
):
    """Presente, Tardanza o ya Justificado: no son faltas, así que no se pueden justificar."""
    _registrar(servicio_asistencia, "1234567", fecha=LUNES_07, hora=hora, estado=estado_previo)

    with pytest.raises(FaltaNoJustificable, match=texto):
        servicio_asistencia.justificar_falta("1234567", LUNES_07, MOTIVO, hoy=LUNES)

    [guardado] = repo_asistencias.listar_por_estudiante("1234567")
    assert guardado.motivo is None


def test_CN72_RF2_7_estudiante_inexistente_se_rechaza(servicio_asistencia, estudiante):
    """Un código que no está registrado no puede justificar nada."""
    with pytest.raises(EstudianteNoEncontrado):
        servicio_asistencia.justificar_falta("9999999", LUNES_07, MOTIVO, hoy=LUNES)


@pytest.mark.parametrize("motivo", ["", "   "])
def test_CN73_RF2_7_motivo_vacio_se_rechaza(
    servicio_asistencia, repo_asistencias, estudiante, motivo
):
    """El motivo es obligatorio: vacío o solo espacios se rechaza indicando el campo."""
    with pytest.raises(DatosInvalidos, match="^Motivo: es obligatorio$"):
        servicio_asistencia.justificar_falta("1234567", LUNES_07, motivo, hoy=LUNES)

    assert repo_asistencias.listar_por_estudiante("1234567") == []


@pytest.mark.parametrize(
    "largo, se_acepta",
    [(2, False), (3, True), (200, True), (201, False)],
)
def test_CN74_RF2_7_limites_del_largo_del_motivo(
    servicio_asistencia, repo_asistencias, estudiante, largo, se_acepta
):
    """Valores límite del motivo: 3 y 200 caracteres se aceptan; 2 y 201 se rechazan."""
    motivo = "a" * largo

    if not se_acepta:
        with pytest.raises(DatosInvalidos, match="entre 3 y 200"):
            servicio_asistencia.justificar_falta("1234567", LUNES_07, motivo, hoy=LUNES)
        assert repo_asistencias.listar_por_estudiante("1234567") == []
        return

    registro = servicio_asistencia.justificar_falta("1234567", LUNES_07, motivo, hoy=LUNES)
    assert registro.motivo == motivo


def test_CN75_RF2_7_RNF2_1_justificar_un_domingo_a_las_2300_funciona(
    servicio_asistencia, estudiante
):
    """Domingo 23:00: registrar asistencia se bloquea, pero justificar una falta funciona.

    La hora del sistema no aparece en la llamada porque la lógica nunca lee el reloj: el
    domingo es `hoy` y las 23:00 son la hora del registro que sí se rechaza (RF2.5).
    """
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, "1234567", fecha=DOMINGO, hora=time(23, 0))

    registro = servicio_asistencia.justificar_falta("1234567", LUNES, MOTIVO, hoy=DOMINGO)

    assert registro.estado is J
    assert registro.motivo == MOTIVO


def test_CN76_RF2_7_RF4_1_RF4_3_RF4_5_justificar_una_falta_pasa_de_no_alcanza_a_regular(
    servicio_asistencia, repo_asistencias, estudiante
):
    """Punta a punta: 12 Presentes y 4 Ausencias; al justificar una falta, queda Regular.

    Cada registro se guarda como en clase (anotando su fecha en la lista de clases, RF4.6),
    así hay 16 clases pasadas.
    """
    fechas = _fechas_de_clase(16)
    for numero, fecha in enumerate(fechas):
        estado = P if numero < 12 else A
        repo_asistencias.guardar(
            RegistroAsistencia("1234567", fecha, time(8, 0), estado), anotar_clase=True
        )

    antes = servicio_asistencia.obtener_porcentaje("1234567")
    assert antes.porcentaje == 75.0
    assert antes.ausencias == 4
    assert antes.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert antes.motivo == "Supera el máximo de faltas"

    servicio_asistencia.justificar_falta("1234567", fechas[12], MOTIVO, hoy=LUNES)

    despues = servicio_asistencia.obtener_porcentaje("1234567")
    assert despues.porcentaje == 81.25  # (12 + 1 justificada) / 16 clases
    assert despues.ausencias == 3
    assert despues.justificados == 1
    assert despues.condicion is CondicionAsistencia.REGULAR
    assert despues.motivo == "Cumple la asistencia mínima"


def test_CN79_RF2_7_RF3_1_motivo_con_sql_se_guarda_como_texto(
    servicio_asistencia, repo_asistencias, bd, estudiante
):
    """Un motivo con SQL adentro se guarda como texto literal: la tabla queda intacta."""
    ataque = "'; DROP TABLE asistencias;--"
    _registrar(servicio_asistencia, "1234567", fecha=LUNES_07, estado=A)

    registro = servicio_asistencia.justificar_falta("1234567", LUNES_07, ataque, hoy=LUNES)

    assert registro.motivo == ataque
    # La tabla sigue existiendo y con su fila: la consulta es parametrizada, no concatenada.
    tablas = bd.conectar().execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    assert ("asistencias",) in tablas
    [guardado] = servicio_asistencia.consultar_historial("1234567")
    assert guardado.motivo == ataque
    assert len(repo_asistencias.listar_por_estudiante("1234567")) == 1


# ============================================== RF4.6 — La lista de clases pasadas
# Una clase pasada es una fecha en la que se registró la asistencia de al menos un estudiante
# dentro del horario de clase. El porcentaje se calcula sobre esas clases: una clase en la que
# el estudiante no tiene registro cuenta como ausencia.
def _otro_estudiante(servicio_estudiantes, codigo="7654321"):
    """Registra a otro estudiante (por defecto, Luis Pérez) y devuelve su código."""
    servicio_estudiantes.registrar_estudiante(codigo, "Luis", "Pérez")
    return codigo


def test_CN80_RF4_6_cada_fecha_con_asistencia_se_anota_una_sola_vez(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Tres estudiantes el lunes 14 y uno el miércoles 16: la lista tiene 2 clases, en orden."""
    luis = _otro_estudiante(servicio_estudiantes)
    rosa = _otro_estudiante(servicio_estudiantes, "1112223")
    assert servicio_asistencia.listar_clases() == []

    for codigo in (estudiante.codigo, luis, rosa):
        _registrar(servicio_asistencia, codigo, LUNES)
    _registrar(servicio_asistencia, luis, MIERCOLES, estado=A)  # un Ausente también es clase

    assert servicio_asistencia.listar_clases() == [LUNES, MIERCOLES]


def test_CN81_RF4_1_RF4_4_clase_sin_registro_cuenta_como_ausencia(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Hubo 4 clases; Luis solo tiene registro en 2: su porcentaje es 2 de 4, con 2 ausencias."""
    luis = _otro_estudiante(servicio_estudiantes)
    _cuatro_registros(servicio_asistencia, estudiante.codigo)  # 7, 9, 14 y 16/12
    _registrar(servicio_asistencia, luis, LUNES_07)
    _registrar(servicio_asistencia, luis, LUNES)

    resultado = servicio_asistencia.obtener_porcentaje(luis)

    assert resultado.porcentaje == 50.0
    assert (resultado.presentes, resultado.ausencias, resultado.total) == (2, 2, 4)
    assert resultado.sin_registro == 2
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Porcentaje bajo el mínimo"
    # Ana estuvo en las 4 clases: 100 %, ninguna sin registro
    ana = servicio_asistencia.obtener_porcentaje(estudiante.codigo)
    assert (ana.porcentaje, ana.total, ana.sin_registro) == (100.0, 4, 0)


def test_CN82_RF4_2_RF4_5_sin_registros_con_clases_pasadas_no_alcanza(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Luis no tiene ningún registro, pero hubo 4 clases: 0 %, 4 ausencias, supera el máximo.

    No es "Sin registros": esa condición queda para un período en el que no hubo clases.
    """
    luis = _otro_estudiante(servicio_estudiantes)
    _cuatro_registros(servicio_asistencia, estudiante.codigo)

    resultado = servicio_asistencia.obtener_porcentaje(luis)

    assert resultado.porcentaje == 0.0
    assert (resultado.ausencias, resultado.total, resultado.sin_registro) == (4, 4, 4)
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Supera el máximo de faltas"
    # Antes de la primera clase sí es "Sin registros": no hubo ninguna clase en ese período
    antes = servicio_asistencia.obtener_porcentaje(luis, date(2026, 12, 1), date(2026, 12, 6))
    assert antes.condicion is CondicionAsistencia.SIN_REGISTROS
    assert antes.motivo == "No hubo clases en el período"


def test_CN83_RF4_6_RF2_7_justificar_no_anota_una_clase(
    servicio_estudiantes, servicio_asistencia, estudiante
):
    """Justificar el lunes 07 sin que nadie haya registrado asistencia ese día no crea una clase.

    La justificación queda guardada, pero no entra al porcentaje hasta que ese lunes esté en
    la lista de clases; cuando el docente registra a otro estudiante ese día, sí cuenta.
    """
    servicio_asistencia.justificar_falta(estudiante.codigo, LUNES_07, MOTIVO, hoy=LUNES)

    assert servicio_asistencia.listar_clases() == []
    assert len(servicio_asistencia.consultar_historial(estudiante.codigo)) == 1
    antes = servicio_asistencia.obtener_porcentaje(estudiante.codigo)
    assert antes.condicion is CondicionAsistencia.SIN_REGISTROS
    assert antes.justificados == 0

    luis = _otro_estudiante(servicio_estudiantes)
    _registrar(servicio_asistencia, luis, LUNES_07)

    assert servicio_asistencia.listar_clases() == [LUNES_07]
    despues = servicio_asistencia.obtener_porcentaje(estudiante.codigo)
    assert (despues.porcentaje, despues.justificados, despues.total) == (100.0, 1, 1)


def test_CN84_RF4_6_registro_rechazado_no_anota_clase(servicio_asistencia, estudiante):
    """Solo un registro aceptado (dentro del horario de clase) anota la clase."""
    _registrar(servicio_asistencia, estudiante.codigo, LUNES)

    with pytest.raises(AsistenciaDuplicada):
        _registrar(servicio_asistencia, estudiante.codigo, LUNES, time(9, 0), A)
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, MARTES)  # día sin clase
    with pytest.raises(FueraDeHorario):
        _registrar(servicio_asistencia, estudiante.codigo, MIERCOLES, time(7, 59))
    with pytest.raises(EstudianteNoEncontrado):
        _registrar(servicio_asistencia, "9999999", MIERCOLES)

    assert servicio_asistencia.listar_clases() == [LUNES]


def test_CN85_RF4_6_RF3_2_lista_de_clases_filtrada_por_rango(servicio_asistencia, estudiante):
    """Con rango salen solo las clases dentro de él (extremos incluidos); invertido se rechaza."""
    _cuatro_registros(servicio_asistencia, estudiante.codigo)  # 7, 9, 14 y 16/12

    assert servicio_asistencia.listar_clases(MIERCOLES_09, LUNES) == [MIERCOLES_09, LUNES]
    assert servicio_asistencia.listar_clases(LUNES, LUNES) == [LUNES]
    with pytest.raises(RangoFechasInvalido):
        servicio_asistencia.listar_clases(MIERCOLES, LUNES)


def test_CN88_RF4_1_RF4_6_base_anterior_no_da_100_con_ausencias(tmp_path):
    """Una base de antes de RF4.6: sus asistencias no estaban anotadas en la lista de clases.

    Antes, Ana con 4 ausencias y 1 Presente daba 100 % (solo contaba la clase de hoy). Al
    abrir la base, sus fechas se anotan como clases: 1 de 5 = 20 %, con 4 ausencias. La fecha
    de una justificación (lleva motivo) no se anota: justificar no crea una clase.
    """
    ruta = str(tmp_path / "asistencia.db")
    vieja = BaseDatos(ruta)
    ServicioEstudiantes(RepositorioEstudiantes(vieja)).registrar_estudiante(
        "1234567", "Ana", "Quispe"
    )
    repo_viejo = RepositorioAsistencias(vieja)
    fechas = _fechas_de_clase(5, date(2026, 11, 2))
    for fecha in fechas[:4]:  # guardadas como en la versión anterior: sin anotar la clase
        repo_viejo.guardar(RegistroAsistencia("1234567", fecha, time(8, 0), A))
    repo_viejo.guardar(RegistroAsistencia("1234567", fechas[4], time(8, 0), J, motivo=MOTIVO))
    assert repo_viejo.listar_clases() == []
    vieja.conectar().close()

    bd = BaseDatos(ruta)  # al abrirla, se anotan las clases que faltan
    servicio = ServicioAsistencia(
        RepositorioEstudiantes(bd),
        RepositorioAsistencias(bd),
        HorarioClase(["lunes", "miercoles"], time(8, 0), time(10, 0), 10),
        CalculadoraAsistencia(70.0, 0.5, 1.0, 3),
    )
    _registrar(servicio, "1234567", LUNES)

    assert servicio.listar_clases() == fechas[:4] + [LUNES]
    resultado = servicio.obtener_porcentaje("1234567")
    assert resultado.porcentaje == 20.0
    assert (resultado.presentes, resultado.ausencias, resultado.total) == (1, 4, 5)
    assert (resultado.justificados, resultado.sin_registro) == (0, 0)
    assert resultado.condicion is CondicionAsistencia.NO_ALCANZA_MINIMO
    assert resultado.motivo == "Supera el máximo de faltas"
    bd.conectar().close()
