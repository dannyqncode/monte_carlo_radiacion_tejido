from partes.muslo import CAPAS, LADO

ETIQUETAS_MUSLO = ["Grasa anterior", "Cuádriceps", "Fémur, cortical anterior", "Cavidad medular",
                   "Fémur, cortical posterior", "Músculo posterior", "Grasa posterior"]


def _capas(capas, etiquetas):
    return [{"material": m, "espesor_cm": e, "etiqueta": t} for (m, e), t in zip(capas, etiquetas)]


# Para agregar otra parte del cuerpo basta con añadir una entrada aquí
PARTES_ANATOMICAS = {
    "muslo": {"nombre": "Muslo", "lado_cm": LADO, "capas": _capas(CAPAS, ETIQUETAS_MUSLO)},
}
