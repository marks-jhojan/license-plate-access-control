import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _numero(nombre, defecto, minimo, maximo, tipo=float):
    texto = os.getenv(nombre, "").strip() or str(defecto)
    try:
        valor = tipo(texto)
    except ValueError:
        raise SystemExit(f"{nombre} debe ser un numero.") from None
    if not minimo <= valor <= maximo:
        raise SystemExit(f"{nombre} debe estar entre {minimo} y {maximo}.")
    return valor


CAMERA_NAME = os.getenv("CAMERA_NAME", "Camara")
CAMERA_IP = os.getenv("CAMERA_IP", "")
RTSP_PORT = _numero("RTSP_PORT", 554, 1, 65535, int)
RTSP_USER = os.getenv("RTSP_USER", "")
RTSP_PASSWORD = os.getenv("RTSP_PASSWORD", "")
RTSP_STREAM = os.getenv("RTSP_STREAM", "stream")

DETECCIONES_NECESARIAS = _numero("DETECCIONES_NECESARIAS", 3, 1, 50, int)
TIEMPO_CONFIRMACION = _numero("TIEMPO_CONFIRMACION", 2.0, 0.1, 60)
TIEMPO_REARME = _numero("TIEMPO_REARME", 4.0, 0.1, 3600)
MOSTRAR_EVENTO_SEGUNDOS = 8.0

OCR_CONF_MIN = _numero("OCR_CONF_MIN", 0.50, 0, 1)
DETECTOR_CONF_MIN = _numero("DETECTOR_CONF_MIN", 0.25, 0, 1)

ALERTA_SONORA = os.getenv("ALERTA_SONORA", "1") == "1"
REINTENTO_CAMARA_SEGUNDOS = 5
TIMEOUT_SOCKET_SEGUNDOS = 2

DATA_DIR = Path(os.getenv("DATA_DIR", "").strip() or BASE_DIR / "data")
CAPTURES_DIR = DATA_DIR / "captures"
HORARIO_PATH = DATA_DIR / "horario_general.xlsx"
TEMPORALES_PATH = DATA_DIR / "autorizaciones_temporales.xlsx"
EXCEPCIONES_PATH = DATA_DIR / "excepciones_horario.xlsx"
HISTORIAL_PATH = DATA_DIR / "historial_accesos.xlsx"
