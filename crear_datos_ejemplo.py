"""Crea los tres Excel de configuracion con datos ficticios."""

from datetime import date, datetime, time

from openpyxl import Workbook

from config import EXCEPCIONES_PATH, HORARIO_PATH, TEMPORALES_PATH
from excel_manager import (
    ENCABEZADOS_EXCEPCIONES,
    ENCABEZADOS_HORARIO,
    ENCABEZADOS_TEMPORALES,
    HOJA_EXCEPCIONES,
    HOJA_HORARIO,
    HOJA_TEMPORALES,
)

LABORABLES = ["SI", "SI", "SI", "SI", "SI", "NO", "NO"]


def crear(ruta, hoja, encabezados, filas):
    if ruta.exists():
        print(f"{ruta.name} ya existe; no se modifica.")
        return
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = hoja
    ws.append(encabezados)
    for fila in filas:
        ws.append(fila)
    wb.save(ruta)
    print(f"{ruta.name} creado.")


def main():
    crear(HORARIO_PATH, HOJA_HORARIO, ENCABEZADOS_HORARIO, [
        ["TEST001", "Persona de ejemplo A", "Area 1", *LABORABLES, time(8), time(18)],
        ["TEST002", "Persona de ejemplo B", "Area 2", *LABORABLES, time(22), time(6)],
    ])
    crear(TEMPORALES_PATH, HOJA_TEMPORALES, ENCABEZADOS_TEMPORALES, [
        ["TEMP001", "Visitante de ejemplo", "Visitas", datetime(2030, 1, 7, 8),
         datetime(2030, 1, 7, 18), "TEST001", "Reemplazo", "SI"],
    ])
    crear(EXCEPCIONES_PATH, HOJA_EXCEPCIONES, ENCABEZADOS_EXCEPCIONES, [
        ["TEST001", date(2030, 1, 8), "HORARIO_ESPECIAL", time(12), time(14), "Media jornada", "SI"],
        ["TEST001", date(2030, 1, 9), "SIN_OPERACION", None, None, "Mantenimiento", "SI"],
    ])


if __name__ == "__main__":
    main()
