"""Carga 20 estudiantes con su asistencia desde el lunes 19/10/2026 en la base del SCA.

Ejecutar con:  python seeds.py

Igual que seed_demo.py, los datos se cargan A TRAVÉS DE LOS SERVICIOS, así pasan por todas las
reglas del sistema: validación de datos (RF1.2), horario de clase (RF2.5), duplicados (RF2.3),
tardanza automática (RF2.2) y justificación de faltas con motivo (RF2.7).
Se puede correr varias veces: lo que ya existe se salta. Para empezar de cero, cierre la
aplicación, borre data/asistencia.db y vuelva a ejecutarlo.

Período: las 16 clases (lunes y miércoles, según config.DIAS_CLASE) entre el lunes 19/10/2026
y el miércoles 09/12/2026. El lunes 14/12/2026 queda libre para registrar asistencia en vivo.

Resultados esperados (con los valores de config.py de la especificación):

    Código    P  T  J  A       %  Condición — motivo
    2026001  16  0  0  0  100,00  Regular
    2026002  15  1  0  0   96,88  Regular
    2026003  14  0  1  1   93,75  Regular
    2026004  13  2  0  1   87,50  Regular
    2026005  12  3  0  1   84,38  Regular
    2026006  11  2  1  2   81,25  Regular
    2026007  10  4  0  2   75,00  Regular
    2026008  12  0  1  3   81,25  Regular (3 faltas: el máximo permitido)
    2026009   9  5  0  2   71,88  Regular (el más cercano al mínimo)
    2026010  14  0  2  0  100,00  Regular (una justificada vale 1)
    2026011  10  6  0  0   81,25  Regular (sin faltas, muchas tardanzas)
    2026012  12  2  1  1   87,50  Regular
    2026013  15  0  0  1   93,75  Regular
    2026014   8  6  0  2   68,75  No alcanza: porcentaje bajo el mínimo (justo debajo, RF4.3)
    2026015   5  8  0  3   56,25  No alcanza: porcentaje bajo el mínimo (RF4.3)
    2026016   4 11  0  1   59,38  No alcanza: porcentaje bajo el mínimo (llega tarde casi siempre)
    2026017  12  0  0  4   75,00  No alcanza: supera el máximo de faltas (RF4.5, aunque tenga 75 %)
    2026018  10  0  1  5   68,75  No alcanza: supera el máximo de faltas (fallan las dos reglas)
    2026019   7  0  0  9   43,75  No alcanza: supera el máximo de faltas (dejó de venir el 11/11)
    2026020  11  1  0  4   71,88  No alcanza: supera el máximo de faltas (RF4.5)

Para mostrar RF2.7: justificar una de las 4 faltas de 2026017 lo pasa de 75,00 % "No alcanza el
mínimo" a 81,25 % Regular (sus faltas son el 28/10, 11/11, 23/11 y 07/12).
"""

from datetime import date, datetime, time, timedelta
from pathlib import Path

import config
from sca.calculadora import CalculadoraAsistencia
from sca.excepciones import AsistenciaDuplicada, EstudianteDuplicado, FaltaNoJustificable
from sca.horario import HorarioClase
from sca.modelo import EstadoAsistencia, ResultadoAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes
from sca.servicios import ServicioAsistencia, ServicioEstudiantes

# Primer día del período (un lunes). Incluido.
FECHA_INICIO = date(2026, 10, 19)

# Último día del período (un miércoles). Incluido. También es el "hoy" con el que se tramitan
# las justificaciones: tiene que ser igual o posterior a cada falta justificada (RF2.7).
FECHA_FIN = date(2026, 12, 9)

# Llegadas a tiempo, en minutos después del inicio, como tercios de la tolerancia (0, 1/3, 2/3
# y la tolerancia completa): así siempre son Presente aunque cambie TOLERANCIA_MINUTOS.
# Con 10 minutos: 08:00, 08:03, 08:06 y 08:10 (el límite: todavía Presente).
TERCIOS_PUNTUAL = (0, 1, 2, 3)

# Llegadas tarde, en minutos DESPUÉS de la tolerancia.
# Con 10 minutos: 08:11 (el límite: ya es Tardanza), 08:15, 08:22 y 08:35.
MINUTOS_TARDE = (1, 5, 12, 25)

# Motivos de las faltas justificadas (entre MOTIVO_MIN y MOTIVO_MAX caracteres).
MOTIVOS = (
    "Certificado médico por gripe",
    "Permiso por viaje familiar",
    "Representó a la universidad en un torneo deportivo",
    "Cita médica con constancia",
    "Duelo familiar",
)

# Una letra por clase, en orden de fecha (16 clases, del 19/10 al 09/12):
#   P = Presente a tiempo
#   T = Presente después de la tolerancia (el sistema lo guarda como Tardanza, RF2.2)
#   A = Ausente
#   J = Ausente en clase y después justificado con un motivo (RF2.7)
ESTUDIANTES = [
    # Regular
    ("2026001", "Ana Belén", "Quispe Mamani", "PPPPPPPPPPPPPPPP"),
    ("2026002", "Carlos Andrés", "Condori Huanca", "PPPPPPPPPTPPPPPP"),
    ("2026003", "Daniela", "Gutiérrez Flores", "PPPPAPPPPPPJPPPP"),
    ("2026004", "Diego Alejandro", "Choque Limachi", "PTPPPPPAPPPPTPPP"),
    ("2026005", "Fernanda", "Vargas Céspedes", "PPTPPPTPPAPPPTPP"),
    ("2026006", "Gabriel", "Ticona Apaza", "PPAPTPPJPPPTPAPP"),
    ("2026007", "Valeria", "Rojas Arce", "TPPTPAPPTPPPATPP"),
    ("2026008", "José Luis", "Mamani Callisaya", "PPPAPPJPPPAPPPAP"),
    ("2026009", "Camila", "Ortiz Saavedra", "PTPTAPPTPPTPATPP"),
    ("2026010", "Luis Fernando", "Huanca Poma", "PPPPPJPPPPPPJPPP"),
    ("2026011", "Sofía", "Peñaranda Ríos", "TPPTPPTPPTPTPPTP"),
    ("2026012", "Miguel Ángel", "Cruz Laura", "PPPTPPPPAJPPPTPP"),
    ("2026013", "Paola Andrea", "Zeballos Nina", "PPPPPPPPPPPAPPPP"),
    # No alcanza el mínimo: porcentaje bajo el mínimo (RF4.3)
    ("2026014", "Rodrigo", "Aliaga Torrez", "PTTPAPTPTPPATPTP"),
    ("2026015", "Andrea", "Villca Copa", "TTPATTPTATPTTAPP"),
    ("2026016", "Javier", "Paredes Muñoz", "TTPTTTATTPTTTPTP"),
    # No alcanza el mínimo: supera el máximo de faltas (RF4.5)
    ("2026017", "Natalia", "Ibáñez Calle", "PPPAPPPAPPAPPPAP"),
    ("2026018", "Marco Antonio", "Gonzales Yupanqui", "PAPPAPJPAPPAPPAP"),
    ("2026019", "Ximena", "Salazar Ticona", "PPPPPPPAAAAAAAAA"),
    ("2026020", "Bruno", "Castro Patiño", "PPAPPTPAPPAPPAPP"),
]


def _fechas_de_clase(horario: HorarioClase, desde: date, hasta: date) -> list[date]:
    """Las fechas entre `desde` y `hasta` (ambas incluidas) que son día de clase."""
    fechas = []
    fecha = desde
    while fecha <= hasta:
        if horario.es_dia_de_clase(fecha):
            fechas.append(fecha)
        fecha += timedelta(days=1)
    return fechas


def _validar_patrones(fechas: list[date]) -> None:
    """Cada patrón debe tener una letra válida por clase; si no, avisa antes de cargar nada."""
    for codigo, _, _, patron in ESTUDIANTES:
        if len(patron) != len(fechas):
            raise ValueError(
                f"{codigo}: el patrón tiene {len(patron)} letras, pero hay {len(fechas)} "
                f"clases entre {FECHA_INICIO:%d/%m/%Y} y {FECHA_FIN:%d/%m/%Y}. "
                "Ajuste ESTUDIANTES o el período."
            )
        letras_invalidas = set(patron) - set("PTAJ")
        if letras_invalidas:
            raise ValueError(f"{codigo}: letras no válidas en el patrón: {letras_invalidas}")


def _sumar_minutos(hora: time, minutos: int) -> time:
    """La hora `minutos` minutos después de `hora`."""
    return (datetime.combine(date.min, hora) + timedelta(minutes=minutos)).time()


def _hora_puntual(horario: HorarioClase, turno: int) -> time:
    """Una hora de llegada dentro de la tolerancia (va rotando según `turno`)."""
    tercio = TERCIOS_PUNTUAL[turno % len(TERCIOS_PUNTUAL)]
    return _sumar_minutos(horario.hora_inicio, horario.tolerancia_min * tercio // 3)


def _hora_tarde(horario: HorarioClase, turno: int) -> time:
    """Una hora de llegada después de la tolerancia (va rotando según `turno`)."""
    extra = MINUTOS_TARDE[turno % len(MINUTOS_TARDE)]
    return _sumar_minutos(horario.hora_inicio, horario.tolerancia_min + extra)


def _cargar_clase(
    servicio: ServicioAsistencia,
    horario: HorarioClase,
    codigo: str,
    fecha: date,
    letra: str,
    turno: int,
) -> None:
    """Registra la asistencia de un estudiante en una clase según la letra de su patrón."""
    # T se envía como PRESENTE tarde: es el servicio el que lo convierte en TARDANZA (RF2.2).
    if letra == "P":
        estado, hora = EstadoAsistencia.PRESENTE, _hora_puntual(horario, turno)
    elif letra == "T":
        estado, hora = EstadoAsistencia.PRESENTE, _hora_tarde(horario, turno)
    else:
        # A y J: faltó a la clase. Se registra a la hora de inicio, dentro del horario.
        estado, hora = EstadoAsistencia.AUSENTE, horario.hora_inicio
    try:
        servicio.registrar_asistencia(codigo, fecha, hora, estado)
    except AsistenciaDuplicada:
        pass  # ya cargado en una ejecución anterior

    if letra == "J":
        # La falta se justifica después, como trámite administrativo (RF2.7, CU06).
        motivo = MOTIVOS[turno % len(MOTIVOS)]
        try:
            servicio.justificar_falta(codigo, fecha, motivo, FECHA_FIN)
        except FaltaNoJustificable:
            pass  # ya se justificó en una ejecución anterior


def cargar_seeds(ruta_bd: str) -> tuple[list[date], list[tuple[str, str, ResultadoAsistencia]]]:
    """Registra los 20 estudiantes y su asistencia en la base de `ruta_bd`.

    Devuelve las fechas de clase cargadas y, por estudiante,
    (código, nombre completo, resultado del porcentaje).
    """
    horario = HorarioClase()
    fechas = _fechas_de_clase(horario, FECHA_INICIO, FECHA_FIN)
    _validar_patrones(fechas)

    bd = BaseDatos(ruta_bd)
    repo_estudiantes = RepositorioEstudiantes(bd)
    repo_asistencias = RepositorioAsistencias(bd)
    servicio_estudiantes = ServicioEstudiantes(repo_estudiantes)
    servicio_asistencia = ServicioAsistencia(
        repo_estudiantes, repo_asistencias, horario, CalculadoraAsistencia()
    )

    resumen = []
    try:
        for indice_estudiante, (codigo, nombres, apellidos, patron) in enumerate(ESTUDIANTES):
            try:
                servicio_estudiantes.registrar_estudiante(codigo, nombres, apellidos)
            except EstudianteDuplicado:
                print(f"  {codigo} ya estaba registrado: se conserva.")
            for indice_clase, (fecha, letra) in enumerate(zip(fechas, patron)):
                turno = indice_estudiante + indice_clase  # para variar las horas de llegada
                _cargar_clase(servicio_asistencia, horario, codigo, fecha, letra, turno)
            resultado = servicio_asistencia.obtener_porcentaje(codigo)
            resumen.append((codigo, f"{nombres} {apellidos}", resultado))
    finally:
        bd.conectar().close()
    return fechas, resumen


def main() -> None:
    """Carga los datos en la base de config.RUTA_BD y muestra el resumen."""
    ruta_bd = str(Path(__file__).resolve().parent / config.RUTA_BD)
    print(f"Cargando {len(ESTUDIANTES)} estudiantes en {ruta_bd}")
    fechas, resumen = cargar_seeds(ruta_bd)
    print(
        f"{len(fechas)} clases, del {fechas[0]:%d/%m/%Y} al {fechas[-1]:%d/%m/%Y} "
        f"({len(fechas) * len(ESTUDIANTES)} registros)"
    )
    print()
    print(f"{'Código':<9}{'Estudiante':<34}{'P':>3}{'T':>3}{'J':>3}{'A':>3}{'%':>9}  Condición — motivo")
    for codigo, nombre, r in resumen:
        print(
            f"{codigo:<9}{nombre:<34}{r.presentes:>3}{r.tardanzas:>3}{r.justificados:>3}"
            f"{r.ausencias:>3}{r.porcentaje:>9.2f}  {r.condicion.value} — {r.motivo}"
        )
    print()
    print("Listo. Ejecute:  streamlit run app.py")


if __name__ == "__main__":
    main()
