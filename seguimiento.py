class ConfirmadorPlacas:
    """Confirma una placa tras varias lecturas y evita eventos repetidos."""

    def __init__(self, necesarias, ventana, rearme):
        self.necesarias = necesarias
        self.ventana = ventana
        self.rearme = rearme
        self.vistas = {}
        self.bloqueadas = set()
        self.reiniciar()

    def reiniciar(self):
        self.candidato = None
        self.contador = 0
        self.ultimo = 0.0

    def ver(self, placa, ahora):
        self.vistas[placa] = ahora

    def actualizar(self, placa, ahora):
        """Devuelve True cuando la placa queda confirmada como evento nuevo."""
        self.vistas = {p: t for p, t in self.vistas.items() if ahora - t <= self.rearme}
        self.bloqueadas &= self.vistas.keys()

        if placa is None:
            if ahora - self.ultimo > self.ventana:
                self.reiniciar()
            return False

        if placa == self.candidato and ahora - self.ultimo <= self.ventana:
            self.contador += 1
        else:
            self.candidato = placa
            self.contador = 1
        self.ultimo = ahora

        if self.contador < self.necesarias:
            return False
        self.contador = 0
        if placa in self.bloqueadas:
            return False
        self.bloqueadas.add(placa)
        return True
