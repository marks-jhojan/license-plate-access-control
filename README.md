# Control de acceso por placas

*[English version](README.en.md)*

Lee el video de una cámara, reconoce la placa del vehículo y decide si tiene autorización según reglas guardadas en Excel. Cada evento queda en un historial con su captura.

![Demostración con datos ficticios](docs/demo.jpg)

## Cómo funciona

| Archivo | Función |
|---|---|
| `main.py` | Cámara, reconocimiento, interfaz y registro de eventos |
| `seguimiento.py` | Confirma una placa tras varias lecturas y evita eventos repetidos |
| `excel_manager.py` | Horarios, permisos temporales, excepciones e historial |
| `config.py` | Lee y valida la configuración de `.env` |
| `demo.py` | Cámara y lector simulados |

Una placa con registro permanente se autoriza siempre; si está fuera de su horario, el evento lleva una advertencia. Un permiso temporal solo vale entre sus fechas. Una placa desconocida se deniega, igual que cualquier placa cuando no se pueden leer las reglas.

## Probarlo sin cámara

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # en Linux: .venv/bin/python
.venv/Scripts/python main.py --demo
.venv/Scripts/python -m pytest -q
```

La demostración usa vehículos dibujados y placas inventadas. Con `--sin-ventana --cuadros 185` termina sola y no abre la interfaz.

## Usarlo con una cámara

1. Copia `.env.example` como `.env` y escribe los datos de tu cámara RTSP.
2. Ejecuta `python crear_datos_ejemplo.py` y cambia los Excel de `data/` por tus reglas.
3. Ejecuta `python main.py`. La primera vez descarga los modelos de reconocimiento.

Para usar una GPU NVIDIA, cambia `fast-alpr[onnx]` por `fast-alpr[onnx-gpu]` en `requirements.txt`.

## Qué está probado

- Pasan 18 pruebas automáticas de reglas, confirmación de placas, configuración, historial y demostración completa.
- En esta versión no se probaron una cámara real ni los modelos de reconocimiento.
- El programa muestra y registra la decisión, pero no abre barreras. No debe ser el único control de una entrada.

## Privacidad

Las placas, los responsables y las capturas son datos personales. Informa a las personas, limita quién accede a `data/` y borra lo que ya no necesites. Git ignora `.env`, los Excel y las capturas.

## Licencia

[MIT](LICENSE). El reconocimiento usa [FastALPR](https://github.com/ankandrew/fast-alpr), [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr) y [open-image-models](https://github.com/ankandrew/open-image-models), publicados con licencia MIT. Sus modelos se descargan aparte y no se incluyen aquí.
