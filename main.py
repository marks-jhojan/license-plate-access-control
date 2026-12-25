import os

# Forzar RTSP por TCP antes de importar OpenCV.
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

import argparse
import re
import socket
import textwrap
import time
from datetime import datetime
from urllib.parse import quote

import cv2
import numpy as np

from config import (
    CAMERA_NAME,
    CAMERA_IP,
    RTSP_PORT,
    RTSP_USER,
    RTSP_PASSWORD,
    RTSP_STREAM,
    DETECCIONES_NECESARIAS,
    TIEMPO_CONFIRMACION,
    TIEMPO_REARME,
    MOSTRAR_EVENTO_SEGUNDOS,
    OCR_CONF_MIN,
    DETECTOR_CONF_MIN,
    ALERTA_SONORA,
    REINTENTO_CAMARA_SEGUNDOS,
    TIMEOUT_SOCKET_SEGUNDOS,
    CAPTURES_DIR,
)
import crear_datos_ejemplo
from demo import Demo
from excel_manager import evaluar_acceso, inicializar_sistema, registrar_acceso
from seguimiento import ConfirmadorPlacas


def normalizar_placa(texto):
    return re.sub(r"[^A-Z0-9]", "", str(texto or "").upper())


def placa_valida(placa):
    return 5 <= len(placa) <= 8


def mostrar_placa(placa):
    return f"{placa[:3]}-{placa[3:]}" if len(placa) > 3 else placa


def obtener_confianza_ocr(ocr):
    valores = getattr(ocr, "confidence", None)

    if valores is None:
        return 0.0

    try:
        array = np.asarray(valores, dtype=float).reshape(-1)
        return float(np.mean(array)) if array.size else 0.0
    except Exception:
        try:
            return float(valores)
        except Exception:
            return 0.0


def color_estado(evaluacion):
    if not evaluacion["autorizado"]:
        return (0, 0, 255)

    if evaluacion.get("advertencia"):
        return (0, 165, 255)

    return (0, 200, 0)


def texto_estado(evaluacion):
    if not evaluacion["autorizado"]:
        return "DENEGADO"

    if evaluacion.get("advertencia"):
        return "AUTORIZADO + ALERTA"

    return "AUTORIZADO"


def emitir_alerta(evaluacion):
    if not ALERTA_SONORA or not evaluacion.get("advertencia"):
        return

    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except Exception:
        pass


def puerto_disponible(ip, puerto):
    try:
        with socket.create_connection(
            (ip, puerto),
            timeout=TIMEOUT_SOCKET_SEGUNDOS,
        ):
            return True
    except OSError:
        return False


def construir_rtsp_url():
    credencial = ""
    if RTSP_USER:
        credencial = f"{quote(RTSP_USER, safe='')}:{quote(RTSP_PASSWORD, safe='')}@"
    return f"rtsp://{credencial}{CAMERA_IP}:{RTSP_PORT}/{RTSP_STREAM}"


def abrir_camara():
    print(f"Conectando con {CAMERA_NAME} en {CAMERA_IP}:{RTSP_PORT}...")

    if not puerto_disponible(CAMERA_IP, RTSP_PORT):
        print(f"[CAMARA] Sin respuesta en {CAMERA_IP}:{RTSP_PORT}")
        return None

    cap = cv2.VideoCapture(construir_rtsp_url(), cv2.CAP_FFMPEG)

    try:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    except Exception:
        pass

    if not cap.isOpened():
        cap.release()
        print(
            "[CAMARA] El puerto responde, "
            "pero no se pudo abrir el stream RTSP."
        )
        return None

    inicio = time.time()

    while time.time() - inicio < 5:
        ok, frame = cap.read()

        if ok and frame is not None:
            print(f"{CAMERA_NAME} conectada correctamente.")
            return cap

        time.sleep(0.1)

    cap.release()
    print("[CAMARA] El RTSP abrio, pero no entrego video.")
    return None


def conectar_camara_hasta_lograrlo():
    while True:
        cap = abrir_camara()

        if cap is not None:
            return cap

        print(
            f"Reintentando conexion en "
            f"{REINTENTO_CAMARA_SEGUNDOS} segundos..."
        )
        time.sleep(REINTENTO_CAMARA_SEGUNDOS)


def guardar_captura(frame, placa, bbox, evaluacion):
    ahora = datetime.now()
    carpeta = CAPTURES_DIR / ahora.strftime("%Y-%m-%d")
    carpeta.mkdir(parents=True, exist_ok=True)

    ruta = carpeta / f"{ahora:%H-%M-%S}_{placa}.jpg"
    imagen = frame.copy()

    x1, y1, x2, y2 = map(
        int,
        (bbox.x1, bbox.y1, bbox.x2, bbox.y2),
    )
    color = color_estado(evaluacion)

    cv2.rectangle(imagen, (x1, y1), (x2, y2), color, 3)
    cv2.putText(
        imagen,
        f"{mostrar_placa(placa)} - {texto_estado(evaluacion)}",
        (x1, max(30, y1 - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.70,
        color,
        2,
        cv2.LINE_AA,
    )

    cv2.imwrite(str(ruta), imagen)
    return ruta


def dibujar_deteccion(frame, placa, confianza, bbox):
    x1, y1, x2, y2 = map(
        int,
        (bbox.x1, bbox.y1, bbox.x2, bbox.y2),
    )

    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(
        frame,
        f"{mostrar_placa(placa)} {confianza * 100:.0f}%",
        (x1, max(25, y1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )


def escribir_multilinea(
    imagen,
    texto,
    x,
    y,
    ancho=42,
    max_lineas=2,
    escala=0.42,
    color=(225, 225, 225),
):
    lineas = textwrap.wrap(str(texto or "-"), width=ancho)[:max_lineas] or ["-"]

    for indice, linea in enumerate(lineas):
        cv2.putText(
            imagen,
            linea,
            (x, y + indice * 18),
            cv2.FONT_HERSHEY_SIMPLEX,
            escala,
            color,
            1,
            cv2.LINE_AA,
        )


def crear_interfaz(frame, evento):
    video = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_LINEAR)
    panel = np.full((540, 420, 3), 28, dtype=np.uint8)

    cv2.putText(
        panel,
        "CONTROL DE PLACAS",
        (24, 38),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        panel,
        f"{CAMERA_NAME} - {CAMERA_IP}",
        (25, 66),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (180, 180, 180),
        1,
        cv2.LINE_AA,
    )

    cv2.line(panel, (20, 88), (400, 88), (80, 80, 80), 1)

    if evento is None:
        cv2.putText(
            panel,
            "Esperando vehiculo...",
            (25, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (170, 170, 170),
            1,
            cv2.LINE_AA,
        )
        return np.hstack([video, panel])

    evaluacion = evento["evaluacion"]
    color = color_estado(evaluacion)

    cv2.putText(
        panel,
        mostrar_placa(evento["placa"]),
        (25, 140),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.95,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        panel,
        texto_estado(evaluacion),
        (25, 180),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        color,
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        panel,
        f"Tipo: {evaluacion.get('tipo_autorizacion', '-')}",
        (25, 210),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (210, 210, 210),
        1,
        cv2.LINE_AA,
    )

    cv2.putText(
        panel,
        "RESPONSABLE",
        (25, 245),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        (150, 150, 150),
        1,
        cv2.LINE_AA,
    )
    escribir_multilinea(
        panel,
        evaluacion.get("responsable") or "No registrado",
        25,
        267,
    )

    cv2.putText(
        panel,
        "DEPARTAMENTO",
        (25, 315),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        (150, 150, 150),
        1,
        cv2.LINE_AA,
    )
    escribir_multilinea(
        panel,
        evaluacion.get("departamento") or "-",
        25,
        337,
        max_lineas=1,
    )

    cv2.putText(
        panel,
        "HORARIO",
        (25, 378),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        (150, 150, 150),
        1,
        cv2.LINE_AA,
    )
    escribir_multilinea(
        panel,
        evaluacion.get("estado_horario") or "-",
        25,
        400,
        max_lineas=2,
    )

    if evaluacion.get("advertencia"):
        cv2.putText(
            panel,
            "ADVERTENCIA",
            (25, 456),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.40,
            color,
            1,
            cv2.LINE_AA,
        )
        escribir_multilinea(
            panel,
            evaluacion["advertencia"],
            25,
            478,
            max_lineas=2,
            escala=0.39,
            color=color,
        )
    else:
        cv2.putText(
            panel,
            (
                f"Confianza: {evento['confianza']:.1f}%   "
                f"Hora: {evento['hora']}"
            ),
            (25, 500),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.43,
            (185, 185, 185),
            1,
            cv2.LINE_AA,
        )

    return np.hstack([video, panel])


def imprimir_evento(evaluacion, confianza):
    print("\n" + "=" * 68)
    print("PLACA       :", mostrar_placa(evaluacion["placa"]))
    print("ESTADO      :", texto_estado(evaluacion))
    print("TIPO        :", evaluacion.get("tipo_autorizacion") or "-")
    print("RESPONSABLE :", evaluacion.get("responsable") or "No registrado")
    print("DEPARTAMENTO:", evaluacion.get("departamento") or "-")
    print("HORARIO     :", evaluacion.get("estado_horario") or "-")

    if evaluacion.get("advertencia"):
        print("ADVERTENCIA :", evaluacion["advertencia"])

    if evaluacion.get("motivo"):
        print("MOTIVO      :", evaluacion["motivo"])

    print("CONFIANZA   :", f"{confianza * 100:.1f}%")
    print("=" * 68)


def crear_alpr():
    import onnxruntime as ort
    from fast_alpr import ALPR

    cuda = "CUDAExecutionProvider" in ort.get_available_providers()
    providers = ["CPUExecutionProvider"]
    if cuda:
        providers.insert(0, "CUDAExecutionProvider")
    print("Motor IA:", "GPU" if cuda else "CPU")

    return ALPR(
        detector_model="yolo-v9-t-384-license-plate-end2end",
        detector_conf_thresh=DETECTOR_CONF_MIN,
        detector_providers=providers,
        ocr_model="cct-xs-v2-global-model",
        ocr_device="cuda" if cuda else "cpu",
        ocr_providers=providers,
    )


def evaluar_seguro(placa, momento=None):
    """Si no se pueden leer las reglas, deniega y lo avisa."""
    try:
        return evaluar_acceso(placa, momento)
    except Exception as error:
        print("Error leyendo las reglas de acceso:", error)
        return {
            "placa": placa,
            "autorizado": False,
            "responsable": "",
            "departamento": "",
            "tipo_autorizacion": "ERROR",
            "estado_horario": "-",
            "advertencia": "NO SE PUDIERON LEER LAS REGLAS",
            "motivo": "",
        }


def leer_argumentos():
    parser = argparse.ArgumentParser(description="Control de acceso por placas")
    parser.add_argument("--demo", action="store_true", help="usa una camara y placas ficticias")
    parser.add_argument("--sin-ventana", action="store_true", help="no abre la interfaz")
    parser.add_argument("--cuadros", type=int, default=0, help="termina tras este numero de cuadros")
    parser.add_argument("--guardar-vista", metavar="ARCHIVO", help="guarda la interfaz del ultimo evento")
    return parser.parse_args()


def main():
    args = leer_argumentos()
    print()
    print("CONTROL DE PLACAS")
    if args.demo:
        crear_datos_ejemplo.main()
    elif not CAMERA_IP:
        raise SystemExit("Defina CAMERA_IP en .env o use --demo.")

    if not inicializar_sistema():
        raise SystemExit(
            "Corrija los archivos Excel antes de iniciar el sistema."
        )

    # En la demo se usa una fecha fija que coincide con los datos de ejemplo.
    momento = datetime(2030, 1, 7, 10) if args.demo else None
    nombre_camara = "Demo" if args.demo else CAMERA_NAME
    print("Camara :", nombre_camara)

    if args.demo:
        cap = alpr = Demo()
    else:
        alpr = crear_alpr()
        cap = conectar_camara_hasta_lograrlo()

    confirmador = ConfirmadorPlacas(
        DETECCIONES_NECESARIAS, TIEMPO_CONFIRMACION, TIEMPO_REARME
    )
    cuadros = 0

    ultimo_evento = None
    ultimo_evento_time = 0.0

    ventana = "CONTROL DE PLACAS"

    if not args.sin_ventana:
        cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(ventana, 1380, 540)

    print("\nSistema iniciado. Presione Q o Ctrl+C para salir.\n")

    try:
        while not args.cuadros or cuadros < args.cuadros:
            ok, frame = cap.read()
            cuadros += 1

            if not ok or frame is None:
                print("Conexion con la camara perdida. Reconectando...")
                cap.release()
                time.sleep(1)
                cap = conectar_camara_hasta_lograrlo()
                confirmador.reiniciar()
                continue

            ahora = time.time()
            frame_interfaz = frame.copy()

            mejor_resultado = None
            mejor_confianza = 0.0

            try:
                resultados = alpr.predict(frame)
            except Exception as error:
                print("Error FastALPR:", error)
                resultados = []

            for resultado in resultados:
                ocr = getattr(resultado, "ocr", None)

                if ocr is None:
                    continue

                placa = normalizar_placa(getattr(ocr, "text", ""))
                confianza = obtener_confianza_ocr(ocr)

                if not placa_valida(placa) or confianza < OCR_CONF_MIN:
                    continue

                try:
                    bbox = resultado.detection.bounding_box
                except Exception:
                    continue

                confirmador.ver(placa, ahora)
                dibujar_deteccion(
                    frame_interfaz,
                    placa,
                    confianza,
                    bbox,
                )

                if confianza > mejor_confianza:
                    mejor_resultado = (placa, confianza, bbox)
                    mejor_confianza = confianza

            placa = mejor_resultado[0] if mejor_resultado else None

            if confirmador.actualizar(placa, ahora):
                _, confianza, bbox = mejor_resultado
                evaluacion = evaluar_seguro(placa, momento)

                captura = guardar_captura(frame, placa, bbox, evaluacion)

                registrar_acceso(
                    evaluacion=evaluacion,
                    confianza=confianza * 100,
                    camara=nombre_camara,
                    imagen=captura,
                )

                if not args.demo:
                    emitir_alerta(evaluacion)
                imprimir_evento(evaluacion, confianza)

                ultimo_evento = {
                    "placa": placa,
                    "confianza": confianza * 100,
                    "hora": datetime.now().strftime("%H:%M:%S"),
                    "evaluacion": evaluacion,
                }
                ultimo_evento_time = ahora

                if args.guardar_vista:
                    cv2.imwrite(
                        args.guardar_vista,
                        crear_interfaz(frame_interfaz, ultimo_evento),
                    )

            if (
                ultimo_evento is not None
                and ahora - ultimo_evento_time > MOSTRAR_EVENTO_SEGUNDOS
            ):
                ultimo_evento = None

            if args.sin_ventana:
                continue

            cv2.imshow(
                ventana,
                crear_interfaz(frame_interfaz, ultimo_evento),
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        pass

    finally:
        cap.release()
        if not args.sin_ventana:
            cv2.destroyAllWindows()
        print("Sistema cerrado.")


if __name__ == "__main__":
    main()
