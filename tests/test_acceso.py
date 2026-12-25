import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crear_datos_ejemplo
import excel_manager


@pytest.fixture(autouse=True)
def datos(tmp_path, monkeypatch):
    for nombre in ("HORARIO_PATH", "TEMPORALES_PATH", "EXCEPCIONES_PATH", "HISTORIAL_PATH"):
        ruta = tmp_path / f"{nombre}.xlsx"
        monkeypatch.setattr(excel_manager, nombre, ruta)
        if hasattr(crear_datos_ejemplo, nombre):
            monkeypatch.setattr(crear_datos_ejemplo, nombre, ruta)
    crear_datos_ejemplo.main()
    assert excel_manager.inicializar_sistema()


# 7 de enero de 2030 es lunes.
@pytest.mark.parametrize("placa, momento, autorizado, con_aviso", [
    ("TEST001", datetime(2030, 1, 7, 10), True, False),
    ("test-001", datetime(2030, 1, 7, 10), True, False),
    ("TEST001", datetime(2030, 1, 7, 20), True, True),
    ("TEST001", datetime(2030, 1, 12, 10), True, True),
    ("TEST002", datetime(2030, 1, 7, 23), True, False),
    ("TEST001", datetime(2030, 1, 8, 13), True, False),
    ("TEST001", datetime(2030, 1, 8, 16), True, True),
    ("TEST001", datetime(2030, 1, 9, 10), True, True),
    ("TEMP001", datetime(2030, 1, 7, 12), True, False),
    ("TEMP001", datetime(2030, 1, 8, 12), False, True),
    ("ZZZ9999", datetime(2030, 1, 7, 12), False, True),
])
def test_evaluar_acceso(placa, momento, autorizado, con_aviso):
    r = excel_manager.evaluar_acceso(placa, momento)
    assert r["autorizado"] is autorizado
    assert bool(r["advertencia"]) is con_aviso


def test_registrar_acceso():
    r = excel_manager.evaluar_acceso("ZZZ9999", datetime(2030, 1, 7, 12))
    assert excel_manager.registrar_acceso(r, 91.234, "Camara de ejemplo")
    wb = excel_manager.load_workbook(excel_manager.HISTORIAL_PATH)
    assert wb.active.cell(2, 9).value == "DENEGADO"
    assert wb.active.cell(2, 13).value == 91.23
