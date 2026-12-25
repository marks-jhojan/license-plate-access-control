import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

print("=" * 64)
print("VERIFICACION DEL SISTEMA")
print("=" * 64)

try:
    import cv2
    import numpy
    import openpyxl
    import onnxruntime as ort
    from fast_alpr import ALPR
except Exception as error:
    print("\nERROR importando dependencias:")
    print(error)
    raise SystemExit(1)

print("Python :", sys.version.split()[0])
print("OpenCV :", cv2.__version__)
print("NumPy  :", numpy.__version__)
print("ONNX   :", ort.__version__)

providers_disponibles = ort.get_available_providers()
print("ORT providers:", providers_disponibles)

if "CUDAExecutionProvider" in providers_disponibles:
    providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
    ocr_device = "cuda"
else:
    providers = ["CPUExecutionProvider"]
    ocr_device = "cpu"

print("\nPreparando modelos FastALPR...")
print("La primera instalacion puede descargarlos y tardar varios minutos.")

try:
    ALPR(
        detector_model="yolo-v9-t-384-license-plate-end2end",
        detector_conf_thresh=0.25,
        detector_providers=providers,
        ocr_model="cct-xs-v2-global-model",
        ocr_device=ocr_device,
        ocr_providers=providers,
    )
except Exception as error:
    print("\nERROR preparando FastALPR:")
    print(error)
    print(
        "\nVerifique que el servidor tenga Internet durante la primera "
        "instalacion y vuelva a ejecutar este programa."
    )
    raise SystemExit(1)

from excel_manager import validar_configuracion

if not validar_configuracion():
    raise SystemExit(1)

print("\nDependencias, modelos y Excel verificados correctamente.")
