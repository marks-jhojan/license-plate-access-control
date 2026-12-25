# Licence plate access control

*[Versión en español](README.md)*

Reads a camera stream, recognises the vehicle's licence plate and checks it against rules kept in Excel. Every event is logged with a snapshot.

![Demo with fictional data](docs/demo.jpg)

## How it works

| File | Role |
|---|---|
| `main.py` | Camera, recognition, interface and event logging |
| `seguimiento.py` | Confirms a plate after several readings and avoids repeated events |
| `excel_manager.py` | Schedules, temporary permits, exceptions and history |
| `config.py` | Reads and validates the settings in `.env` |
| `demo.py` | Simulated camera and reader |

A permanently registered plate is always authorised; outside its schedule the event carries a warning. A temporary permit is valid only between its dates. Unknown plates are denied, and so is every plate when the rules cannot be read.

## Try it without a camera

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # on Linux: .venv/bin/python
.venv/Scripts/python main.py --demo
.venv/Scripts/python -m pytest -q
```

The demo uses drawn vehicles and made-up plates. Add `--sin-ventana --cuadros 185` to run it without a window and stop on its own.

## Use it with a camera

1. Copy `.env.example` to `.env` and fill in your RTSP camera details.
2. Run `python crear_datos_ejemplo.py`, then replace the Excel files in `data/` with your own rules.
3. Run `python main.py`. The first run downloads the recognition models.

For an NVIDIA GPU, change `fast-alpr[onnx]` to `fast-alpr[onnx-gpu]` in `requirements.txt`.

## What has been tested

- 18 automated tests pass, covering rules, plate confirmation, settings, history and the full demo.
- A real camera and the recognition models were not tested in this version.
- The program shows and logs the decision but does not open barriers. Do not use it as the only control at an entrance.

## Privacy

Plates, owners and snapshots are personal data. Tell people about it, limit who can open `data/` and delete what you no longer need. Git ignores `.env`, the Excel files and the snapshots.

## Licence

[MIT](LICENSE). Recognition uses [FastALPR](https://github.com/ankandrew/fast-alpr), [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr) and [open-image-models](https://github.com/ankandrew/open-image-models), all published under MIT. Their models are downloaded separately and are not included here.
