from datetime import date


def son_fechas_validas(fecha_inicio: date | None, fecha_fin: date | None) -> bool:
    """Valida que ambas fechas existan y que la fecha de fin no sea anterior a la de inicio."""
    if fecha_inicio is None or fecha_fin is None:
        return False
    return fecha_fin >= fecha_inicio


def tarea_en_fecha(fecha_inicio: date, fecha_fin: date, dia: date) -> bool:
    """Indica si un día específico está dentro del rango [fecha_inicio, fecha_fin]."""
    return fecha_inicio <= dia <= fecha_fin
