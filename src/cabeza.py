"""Cabeza adulta de vóxeles construida con formas geométricas.

Dimensiones aproximadas de un adulto típico, no de un paciente concreto: deben contrastarse
con valores de referencia (por ejemplo ICRP 89) antes de presentarlas como tales.
Ejes: x hacia la izquierda del paciente, y anterior, z superior; origen cerca del centro del cráneo.
Todas las longitudes en cm.
"""
from __future__ import annotations

from voxeles import Lienzo, PhantomVoxel

LIMITES = ((-8.5, -11.5, -13.0), (8.5, 11.5, 12.5))

CRANEO = dict(centro=(0.0, -0.6, 2.5), semiejes=(7.6, 9.6, 9.5))   # superficie del cuero cabelludo
CUERO_CABELLUDO, HUESO_CRANEO, LCR = 0.5, 0.6, 0.2
CARA = dict(centro=(0.0, 2.6, -3.8), semiejes=(6.2, 6.6, 7.2))
TEJIDO_CARA, HUESO_CARA = 0.8, 0.5
CEJAS_POMULOS = dict(centro=(0.0, 4.5, 0.0), semiejes=(6.0, 3.9, 3.0))
NARIZ = dict(centro=(0.0, 9.0, -2.6), semiejes=(0.9, 1.5, 2.0))
CUELLO = dict(centro=(0.0, -1.0, -10.0), semiejes=(5.5, 6.0, 20.0))
VERTEBRA = dict(centro=(0.0, -3.0, -10.0), semiejes=(1.0, 1.0, 20.0))
VENTRICULOS = [dict(centro=(s * 1.1, -0.5, 4.0), semiejes=(0.5, 3.0, 1.0), rot_z=s * 10) for s in (-1, 1)]

OJO_X, OJO_Y, OJO_Z = 3.15, 7.05, 0.0            # centro del globo ocular (distancia interpupilar 6.3)
RADIO_OJO, ESCLERA = 1.2, 0.1                    # diámetro axial 2.4
CRISTALINO = dict(desplazamiento=0.62, semiejes=(0.45, 0.2, 0.45))  # 9 mm de diámetro, 4 mm de grosor
RETINA = 0.1
ORBITA = dict(semiejes=(1.9, 2.6, 1.8), dy=-0.85, rot_z=20.0, pared=0.25)
SENO_FRONTAL = dict(centro=(0.0, 8.0, 3.0), semiejes=(1.4, 0.4, 0.9), pared=0.3)
SENOS_MAXILARES = [dict(centro=(s * 2.5, 5.3, -3.0), semiejes=(1.3, 1.7, 1.5), pared=0.2) for s in (-1, 1)]
CAVIDAD_NASAL = dict(centro=(0.0, 5.8, -2.8), semiejes=(0.7, 2.6, 1.8))

ORGANOS = ("cristalino", "retina", "humor_vitreo", "cerebro")


def base_craneo(x, y, z):
    """Encima de la base del cráneo: fosa anterior alta (sobre las órbitas), media y posterior bajas,
    más profundas hacia los lados (fosas temporales) que en la línea media."""
    t = ((y - 2.0) / 2.0).clip(0, 1)
    piso = -3.5 + 4.7 * t * t * (3 - 2 * t) - 0.04 * x * x
    return z > piso


def construir_cabeza(tamano_voxel_cm: float = 0.1) -> PhantomVoxel:
    L = Lienzo(*LIMITES, tamano_voxel_cm)
    c, s = CRANEO["centro"], CRANEO["semiejes"]
    interior = lambda d: [v - d for v in s]  # noqa: E731

    L.pintar(L.elipsoide(**CUELLO, condicion=lambda x, y, z: z < -5.0), "tejido_blando")
    L.pintar(L.elipsoide(**VERTEBRA, condicion=lambda x, y, z: z < -4.0), "hueso_cortical")
    L.pintar(L.elipsoide(c, s), "tejido_blando")
    L.pintar(L.elipsoide(**CARA), "tejido_blando")
    L.pintar(L.elipsoide(**CEJAS_POMULOS), "tejido_blando")
    L.pintar(L.elipsoide(**NARIZ), "tejido_blando")

    # esqueleto de la cara (maxilar, mandíbula, pómulos) como cáscara ósea bajo los tejidos blandos
    cs = [v - TEJIDO_CARA for v in CARA["semiejes"]]
    L.pintar(L.elipsoide(CARA["centro"], cs, grosor=HUESO_CARA, condicion=lambda x, y, z: (z < 1.5) & (y > -1.0)),
             "hueso_cortical", solo_sobre=["tejido_blando"])

    # bóveda craneal, líquido cefalorraquídeo, base del cráneo y encéfalo
    sobre_base = lambda x, y, z: base_craneo(x, y, z)  # noqa: E731
    L.pintar(L.elipsoide(c, interior(CUERO_CABELLUDO), grosor=HUESO_CRANEO,
                         condicion=lambda x, y, z: base_craneo(x, y, z + 1.0)), "hueso_cortical")
    L.pintar(L.elipsoide(c, interior(CUERO_CABELLUDO + HUESO_CRANEO),
                         condicion=lambda x, y, z: base_craneo(x, y, z + 0.6) & ~base_craneo(x, y, z)), "hueso_cortical")
    L.pintar(L.elipsoide(c, interior(CUERO_CABELLUDO + HUESO_CRANEO), condicion=sobre_base), "agua")
    L.pintar(L.elipsoide(c, interior(CUERO_CABELLUDO + HUESO_CRANEO + LCR), condicion=sobre_base), "cerebro", "cerebro")
    for v in VENTRICULOS:
        L.pintar(L.elipsoide(**v), "agua")

    # senos paranasales y cavidad nasal (aire con paredes óseas)
    for seno in (SENO_FRONTAL, *SENOS_MAXILARES):
        p = seno["pared"]
        L.pintar(L.elipsoide(seno["centro"], [v + p for v in seno["semiejes"]]), "hueso_cortical")
        L.pintar(L.elipsoide(seno["centro"], seno["semiejes"]), "aire")
    L.pintar(L.elipsoide(**CAVIDAD_NASAL), "aire")

    for lado in (-1, 1):
        _ojo(L, lado)
    return L.phantom()


def _ojo(L: Lienzo, lado: int) -> None:
    ex, ey, ez = lado * OJO_X, OJO_Y, OJO_Z
    o = ORBITA
    centro_orbita = (ex, ey + o["dy"], ez)
    rot = -lado * o["rot_z"]                       # el vértice de la órbita apunta hacia la línea media
    abierta = lambda x, y, z: y < ey + 0.3          # noqa: E731 el reborde orbitario no cubre el ojo por delante
    cabeza = ["tejido_blando", "hueso_cortical", "cerebro", "agua"]
    L.pintar(L.elipsoide(centro_orbita, o["semiejes"], rot, condicion=abierta), "hueso_cortical", solo_sobre=cabeza)
    L.pintar(L.elipsoide(centro_orbita, [v - o["pared"] for v in o["semiejes"]], rot), "adiposo",
             solo_sobre=[*cabeza, "hueso_cortical"])

    # hendidura palpebral: aire delante de la córnea (ojos abiertos)
    delante = lambda x, y, z: y > ey + 0.5          # noqa: E731
    L.pintar(L.elipsoide((ex, ey + 1.6, ez), (1.3, 1.1, 0.7), condicion=delante), "aire")

    L.pintar(L.elipsoide((ex, ey, ez), [RADIO_OJO] * 3), "tejido_blando")
    L.pintar(L.elipsoide((ex, ey, ez), [RADIO_OJO - ESCLERA] * 3), "agua", "humor_vitreo")
    camara = lambda x, y, z: y > ey + CRISTALINO["desplazamiento"]  # noqa: E731 humor acuoso
    L.pintar(L.elipsoide((ex, ey, ez), [RADIO_OJO - ESCLERA] * 3, condicion=camara), "agua")
    detras = lambda x, y, z: y < ey + 0.2           # noqa: E731
    L.pintar(L.elipsoide((ex, ey, ez), [RADIO_OJO - ESCLERA] * 3, grosor=RETINA, condicion=detras),
             "tejido_blando", "retina")
    L.pintar(L.elipsoide((ex, ey + CRISTALINO["desplazamiento"], ez), CRISTALINO["semiejes"]), "cristalino", "cristalino")
