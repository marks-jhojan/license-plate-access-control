"""Camara y lector simulados: no usan video, modelos ni datos reales."""

from types import SimpleNamespace

import cv2
import numpy as np

SECUENCIA = ["TEST001", "TEMP001", "ZZZ9999"]
CUADROS_POR_PLACA = 60


class Demo:
    def __init__(self):
        self.cuadro = 0
        self.placa = None

    def read(self):
        turno, paso = divmod(self.cuadro, CUADROS_POR_PLACA)
        self.cuadro += 1
        # Hay unos cuadros vacios entre un vehiculo y el siguiente.
        self.placa = SECUENCIA[turno % len(SECUENCIA)] if paso >= 15 else None

        frame = np.full((720, 1280, 3), (92, 84, 76), dtype=np.uint8)
        cv2.rectangle(frame, (0, 470), (1280, 720), (62, 62, 62), -1)
        cv2.putText(frame, "DEMO - DATOS FICTICIOS", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        if self.placa:
            cv2.rectangle(frame, (400, 240), (880, 400), (150, 110, 60), -1)
            cv2.rectangle(frame, (330, 370), (950, 590), (180, 130, 70), -1)
            for x in (400, 880):
                cv2.circle(frame, (x, 450), 34, (220, 240, 250), -1)
            cv2.rectangle(frame, (520, 490), (760, 560), (245, 245, 245), -1)
            cv2.putText(frame, self.placa, (535, 540), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (20, 20, 20), 3)
        return True, frame

    def predict(self, _frame):
        if not self.placa:
            return []
        caja = SimpleNamespace(x1=520, y1=490, x2=760, y2=560)
        return [SimpleNamespace(
            ocr=SimpleNamespace(text=self.placa, confidence=0.95),
            detection=SimpleNamespace(bounding_box=caja),
        )]

    def release(self):
        pass
