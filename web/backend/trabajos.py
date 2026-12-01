import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from simulacion import SimulacionCancelada

MAX_ACTIVOS = 4
SIMULTANEOS = 2
ABANDONO_S = 120   # sin consultas durante este tiempo, se detiene
RETENCION_S = 60   # tiempo que se guarda un trabajo ya terminado


@dataclass
class Trabajo:
    id: str
    total: int
    estado: str = "en_cola"
    hechos: int = 0
    cancelado: bool = False
    resultado: dict | None = None
    error: str | None = None
    inicio: float | None = None
    fin: float | None = None
    visto: float = field(default_factory=time.monotonic)


class Trabajos:
    def __init__(self):
        self._trabajos = {}
        self._cerrojo = threading.Lock()
        self._pool = ThreadPoolExecutor(SIMULTANEOS)

    def crear(self, total, funcion):
        """Devuelve el trabajo, o None si el servidor ya tiene demasiados activos."""
        with self._cerrojo:
            ahora = time.monotonic()
            self._trabajos = {k: t for k, t in self._trabajos.items()
                              if t.fin is None or ahora - t.fin < RETENCION_S}
            if sum(t.fin is None for t in self._trabajos.values()) >= MAX_ACTIVOS:
                return None
            t = Trabajo(uuid.uuid4().hex, total)
            self._trabajos[t.id] = t
        self._pool.submit(self._correr, t, funcion)
        return t

    def _correr(self, t, funcion):
        def progreso(hechos, _):
            t.hechos = hechos
            if t.cancelado or time.monotonic() - t.visto > ABANDONO_S:
                raise SimulacionCancelada

        t.inicio = time.monotonic()
        t.estado = "calculando"
        try:
            t.resultado = funcion(progreso)
            t.estado = "terminado"
        except SimulacionCancelada:
            t.estado = "cancelado"
        except ValueError as error:
            t.error, t.estado = str(error), "error"
        except Exception:
            t.error, t.estado = "Error interno del simulador", "error"
        t.fin = time.monotonic()

    def consultar(self, id_trabajo):
        t = self._trabajos.get(id_trabajo)
        if t is not None:
            t.visto = time.monotonic()
        return t

    def cancelar(self, id_trabajo):
        t = self._trabajos.get(id_trabajo)
        if t is not None:
            t.cancelado = True
        return t
