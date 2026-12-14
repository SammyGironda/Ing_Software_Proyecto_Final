"""Carga datos de demostración en la base del SCA (data/asistencia.db).

Ejecutar con:  python seed_demo.py

Los datos se cargan A TRAVÉS DE LOS SERVICIOS, así pasan por todas las reglas del sistema:
validación de datos, horario de clase, duplicados y tardanza automática (RF2.2).
Se puede correr varias veces: lo que ya existe se salta. Para empezar de cero, borre
data/asistencia.db (con la aplicación cerrada) y vuelva a ejecutarlo.

Como la asistencia se registra por el servicio, cada una de las 15 fechas queda anotada en la
lista de clases pasadas (RF4.6), y el porcentaje de cada estudiante se calcula sobre esas 15.

Estudiantes (con los valores de config.py de la especificación):
- 2026001  13 P, 1 T, 0 J, 1 A  -> 90,00 %  Regular
- 2026002   5 P, 6 T, 1 J, 3 A  -> 60,00 %  No alcanza: porcentaje bajo el mínimo  (RF4.3)
- 2026003  10 P, 0 T, 1 J, 4 A  -> 73,33 %  No alcanza: supera el máximo de faltas (RF4.5)
- 2026004  sin registros: las 15 clases cuentan como ausencia
                                ->  0,00 %  No alcanza: supera el máximo de faltas (RF4.1, RF4.6)
  (su historial muestra "Sin registros en el período", RF3.3)
"""

from datetime import date, datetime, time, timedelta
from pathlib import Path

import config
from sca.calculadora import CalculadoraAsistencia
from sca.excepciones import AsistenciaDuplicada, EstudianteDuplicado
from sca.horario import HorarioClase
from sca.modelo import EstadoAsistencia, ResultadoAsistencia
from sca.persistencia import BaseDatos, RepositorioAsistencias, RepositorioEstudiantes
from sca.servicios import ServicioAsistencia, ServicioEstudiantes

# Primer día desde el que se buscan fechas de clase (un lunes).
FECHA_INICIO_DEMO = date(2026, 10, 5)

# Cantidad de clases con asistencia por estudiante.
CANTIDAD_CLASES = 15

# Minutos después de la tolerancia a los que llega un estudiante tarde.
MINUTOS_TARDE = 5

# Una letra por clase, en orden de fecha:
#   P = Presente a tiempo, T = Presente después de la tolerancia (el sistema lo guarda como Tardanza),
#   J = Justificado, A = Ausente.
ESTUDIANTES_DEMO = [
    ("2026001", "María José", "Choque Quispe", "PPPPPPTPPPPPPAP"),
    ("2026002", "Juan Carlos", "Mamani Pérez", "PTTAPTJTPATTPAP"),
    ("2026003", "Lucía", "Fernández Ñuflo", "PPAPPJPAPPAPPAP"),
    ("2026004", "Pedro", "Álvarez Rojas", ""),
]


def _fechas_de_clase(horario: HorarioClase, desde: date, cantidad: int) -> list[date]:
    """Las primeras `cantidad` fechas desde `desde` que son día de clase según el horario."""
    fechas = []
    fecha = desde
    while len(fechas) < cantidad:
        if fecha.weekday() in horario.dias_clase:
            fechas.append(fecha)
        fecha += timedelta(days=1)
    return fechas


def _hora_tarde(horario: HorarioClase) -> time:
    """Hora de inicio + tolerancia + MINUTOS_TARDE (con la configuración de fábrica, 08:15)."""
    inicio = datetime.combine(date.min, horario.hora_inicio)
    return (inicio + timedelta(minutes=horario.tolerancia_min + MINUTOS_TARDE)).time()


def cargar_datos_demo(ruta_bd: str) -> list[tuple[str, str, ResultadoAsistencia]]:
    """Registra los estudiantes y asistencias de demostración en la base de `ruta_bd`.

    Devuelve, por estudiante, (código, nombre completo, resultado del porcentaje).
    """
    bd = BaseDatos(ruta_bd)
    repo_estudiantes = RepositorioEstudiantes(bd)
    repo_asistencias = RepositorioAsistencias(bd)
    horario = HorarioClase()
    servicio_estudiantes = ServicioEstudiantes(repo_estudiantes)
    servicio_asistencia = ServicioAsistencia(
        repo_estudiantes, repo_asistencias, horario, CalculadoraAsistencia()
    )

    # Cada letra se envía con un estado y una hora; T se envía como PRESENTE tarde
    # y es el servicio el que lo convierte en TARDANZA (RF2.2).
    hora_puntual = horario.hora_inicio
    envio_por_letra = {
        "P": (EstadoAsistencia.PRESENTE, hora_puntual),
        "T": (EstadoAsistencia.PRESENTE, _hora_tarde(horario)),
        "J": (EstadoAsistencia.JUSTIFICADO, hora_puntual),
        "A": (EstadoAsistencia.AUSENTE, hora_puntual),
    }
    fechas = _fechas_de_clase(horario, FECHA_INICIO_DEMO, CANTIDAD_CLASES)

    resumen = []
    try:
        for codigo, nombres, apellidos, asistencias in ESTUDIANTES_DEMO:
            try:
                servicio_estudiantes.registrar_estudiante(codigo, nombres, apellidos)
            except EstudianteDuplicado:
                print(f"  {codigo} ya estaba registrado: se conserva.")
            for fecha, letra in zip(fechas, asistencias):
                estado, hora = envio_por_letra[letra]
                try:
                    servicio_asistencia.registrar_asistencia(codigo, fecha, hora, estado)
                except AsistenciaDuplicada:
                    pass  # ya cargado en una ejecución anterior
            resultado = servicio_asistencia.obtener_porcentaje(codigo)
            resumen.append((codigo, f"{nombres} {apellidos}", resultado))
    finally:
        bd.conectar().close()
    return resumen


def main() -> None:
    """Carga los datos en la base de config.RUTA_BD y muestra el resumen."""
    ruta_bd = str(Path(__file__).resolve().parent / config.RUTA_BD)
    print(f"Cargando datos de demostración en {ruta_bd}")
    resumen = cargar_datos_demo(ruta_bd)
    print()
    clases = resumen[0][2].total if resumen else 0
    print(f"Clases pasadas en la lista (RF4.6): {clases}. A incluye las clases sin registro.")
    print(f"{'Código':<9}{'Estudiante':<28}{'P':>3}{'T':>3}{'J':>3}{'A':>3}{'%':>9}  Condición — motivo")
    for codigo, nombre, r in resumen:
        print(
            f"{codigo:<9}{nombre:<28}{r.presentes:>3}{r.tardanzas:>3}{r.justificados:>3}"
            f"{r.ausencias:>3}{r.porcentaje:>9.2f}  {r.condicion.value} — {r.motivo}"
        )
    print()
    print("Listo. Ejecute:  streamlit run app.py")


if __name__ == "__main__":
    main()
