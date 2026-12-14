"""Parámetros configurables del Sistema de Control de Asistencia (SCA).

ÚNICO lugar del proyecto donde se escriben estos valores. Para cambiar una regla
(días de clase, tolerancia, umbral, etc.) basta con modificar este archivo:
la lógica los lee desde aquí.

Cubre: sección 2 de docs/requerimientos.md (Parámetros del sistema).
"""

from datetime import time

# ---------------------------------------------------------------------------
# Sesión de clase (RF2.2, RF2.5, RNF1.6)
# ---------------------------------------------------------------------------

# Días en que se dicta la clase: nombres en minúscula y sin tilde
# ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo").
# Pueden ser cualesquiera días de la semana.
DIAS_CLASE = ["lunes", "miercoles"]

# Hora de inicio de la clase. Se puede registrar asistencia desde esta hora (incluida).
HORA_INICIO_CLASE = time(12, 0)

# Hora de fin de la clase. Se puede registrar asistencia hasta esta hora (incluida).
HORA_FIN_CLASE = time(14, 0)

# Minutos de tolerancia después del inicio. Con 10: 12:10 es Presente y desde 12:11 es Tardanza.
TOLERANCIA_MINUTOS = 60

# ---------------------------------------------------------------------------
# Cálculo del porcentaje (RF4.1, RF4.3, RF4.5)
# ---------------------------------------------------------------------------

# Cuánto vale una tardanza en el porcentaje (0.5 = media asistencia).
PESO_TARDANZA = 0.5

# Cuánto vale una falta justificada en el porcentaje (1.0 = cuenta como asistencia completa).
PESO_JUSTIFICADA = 1.0

# Porcentaje mínimo para quedar Regular. 70.00 % ya es Regular; 69.99 % no alcanza.
UMBRAL_MINIMO = 70.0

# Máximo de ausencias sin justificar permitidas. Con la 4.ª ausencia: No alcanza el mínimo.
MAX_FALTAS = 3

# ---------------------------------------------------------------------------
# Formato de los datos del estudiante (RF1.2)
# ---------------------------------------------------------------------------

# Cantidad mínima de dígitos del código de estudiante (solo dígitos).
CODIGO_MIN_DIGITOS = 6

# Cantidad máxima de dígitos del código de estudiante.
CODIGO_MAX_DIGITOS = 10

# Largo mínimo de nombres y de apellidos (letras con tildes y ñ, y espacios).
NOMBRE_MIN = 2

# Largo máximo de nombres y de apellidos.
NOMBRE_MAX = 50

# ---------------------------------------------------------------------------
# Justificación de faltas (RF2.7)
# ---------------------------------------------------------------------------

# Largo mínimo del motivo de la justificación ("Certificado médico", "Permiso").
# El motivo es obligatorio: un texto vacío o de menos caracteres se rechaza.
MOTIVO_MIN = 3

# Largo máximo del motivo de la justificación.
MOTIVO_MAX = 200

# ---------------------------------------------------------------------------
# Disponibilidad (RNF2.1)
# ---------------------------------------------------------------------------

# Horario académico en el que el sistema DEBE estar disponible como mínimo.
# Solo informativo: NO bloquea ninguna función. El sistema funciona a cualquier hora;
# lo único restringido es el registro de asistencia, por el horario de clase de arriba.
HORARIO_ACADEMICO = {
    "dias": ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado"],
    "hora_inicio": time(7, 0),
    "hora_fin": time(22, 0),
}

# ---------------------------------------------------------------------------
# Historial (RF3.2)
# ---------------------------------------------------------------------------

# Cuántos días hacia atrás propone el filtro de fechas del historial.
# La interfaz lo calcula siempre desde la fecha actual, no desde que se abrió la página.
DIAS_FILTRO_HISTORIAL = 30

# ---------------------------------------------------------------------------
# Persistencia (RNF2.2, RNF2.3, RNF1.5)
# ---------------------------------------------------------------------------

# Ruta del archivo SQLite. Si no existe, se crea con su esquema al iniciar.
RUTA_BD = "data/asistencia.db"

# Segundos que una operación espera si otro proceso tiene la base ocupada antes de
# darse por vencida (SQLite bloquea el archivo completo mientras alguien escribe).
# De aquí sale también el PRAGMA busy_timeout, en milisegundos.
TIMEOUT_BD_SEGUNDOS = 10.0
