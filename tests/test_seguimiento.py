import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import config
import main
from seguimiento import ConfirmadorPlacas


def test_confirma_una_vez_y_rearma():
    c = ConfirmadorPlacas(necesarias=3, ventana=2, rearme=4)

    def leer(placa, ahora):
        if placa:
            c.ver(placa, ahora)
        return c.actualizar(placa, ahora)

    assert [leer("TEST001", t / 10) for t in range(8)] == [False, False, True] + [False] * 5
    assert not leer(None, 6)
    assert [leer("TEST001", 7 + t / 10) for t in range(3)] == [False, False, True]


def test_lecturas_distintas_o_separadas_no_confirman():
    c = ConfirmadorPlacas(necesarias=2, ventana=1, rearme=4)
    for placa, ahora in [("TEST001", 0), ("TEST002", 0.1), ("TEST001", 0.2), ("TEST001", 5)]:
        c.ver(placa, ahora)
        assert not c.actualizar(placa, ahora)


def test_sin_reglas_se_deniega(monkeypatch):
    def falla(*_):
        raise PermissionError("archivo abierto")

    monkeypatch.setattr(main, "evaluar_acceso", falla)
    assert main.evaluar_seguro("TEST001")["autorizado"] is False


def test_url_rtsp_escapa_credenciales(monkeypatch):
    monkeypatch.setattr(main, "CAMERA_IP", "192.0.2.10")
    monkeypatch.setattr(main, "RTSP_USER", "a@b")
    monkeypatch.setattr(main, "RTSP_PASSWORD", "x/y")
    assert main.construir_rtsp_url() == f"rtsp://a%40b:x%2Fy@192.0.2.10:{main.RTSP_PORT}/{main.RTSP_STREAM}"


def test_configuracion_invalida(monkeypatch):
    import pytest

    monkeypatch.setenv("RTSP_PORT", "99999")
    with pytest.raises(SystemExit):
        config._numero("RTSP_PORT", 554, 1, 65535, int)


def test_demo_completa(tmp_path):
    import os

    datos = tmp_path / "datos"
    r = subprocess.run(
        [sys.executable, "main.py", "--demo", "--sin-ventana", "--cuadros", "185"],
        cwd=RAIZ, capture_output=True, text=True, timeout=120,
        env={**os.environ, "DATA_DIR": str(datos), "PYTHONIOENCODING": "utf-8"},
    )
    assert r.returncode == 0, r.stderr
    filas = list(load_workbook(datos / "historial_accesos.xlsx").active.values)[1:]
    assert [(f[3], f[8]) for f in filas] == [
        ("TEST001", "AUTORIZADO"), ("TEMP001", "AUTORIZADO"), ("ZZZ9999", "DENEGADO"),
    ]
    assert len(list((datos / "captures").rglob("*.jpg"))) == 3
