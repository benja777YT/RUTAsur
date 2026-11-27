"""Reglas de tramos y tarifas (lógica pura, sin archivos).

Un tramo se representa por las posiciones de origen y destino (0 a 5).
Para comparar tramos se usa el intervalo semiabierto [menor, mayor):
el pasajero ocupa el asiento desde su ciudad de subida hasta justo antes de
su ciudad de bajada. Así, quien baja en Chillán libera el asiento para quien
sube en Chillán.
"""

from rutasur.validaciones import ErrorValidacion

NUM_SEGMENTOS: int = 5
DESCUENTO_POR_SEGMENTO: float = 0.10


def sentido(pos_inicio: int, pos_fin: int) -> int:
    """+1 si el viaje va de sur a norte, -1 si va de norte a sur."""
    return 1 if pos_fin > pos_inicio else -1


def segmentos_usados(pos_origen: int, pos_destino: int) -> int:
    """Cantidad de segmentos entre dos ciudades."""
    return abs(pos_destino - pos_origen)


def calcular_tarifa(tarifa_base: int, pos_origen: int, pos_destino: int) -> int:
    """Tarifa = base - 10% de la base por cada segmento NO usado (acumulativo).

    Ejemplos con base $10.000: Concepción-Santiago (5 segmentos) = $10.000;
    Chillán-Santiago (4) = $9.000; Santiago-Rancagua (1) = $6.000.
    """
    if pos_origen == pos_destino:
        raise ErrorValidacion("El origen y el destino no pueden ser la misma ciudad.")
    usados = segmentos_usados(pos_origen, pos_destino)
    no_usados = NUM_SEGMENTOS - usados
    descuento = round(tarifa_base * DESCUENTO_POR_SEGMENTO * no_usados)
    return tarifa_base - descuento


def respeta_sentido(pos_inicio_viaje: int, pos_fin_viaje: int, pos_origen: int, pos_destino: int) -> bool:
    """Indica si el tramo del pasajero va en el mismo sentido del viaje."""
    if pos_origen == pos_destino:
        return False
    menor = min(pos_inicio_viaje, pos_fin_viaje)
    mayor = max(pos_inicio_viaje, pos_fin_viaje)
    if not (menor <= pos_origen <= mayor and menor <= pos_destino <= mayor):
        return False
    return sentido(pos_origen, pos_destino) == sentido(pos_inicio_viaje, pos_fin_viaje)


def intervalo(pos_origen: int, pos_destino: int) -> tuple[int, int]:
    """Intervalo [menor, mayor) que ocupa un tramo."""
    return min(pos_origen, pos_destino), max(pos_origen, pos_destino)


def se_superponen(origen_a: int, destino_a: int, origen_b: int, destino_b: int) -> bool:
    """True si dos tramos comparten al menos un segmento del recorrido."""
    inicio_a, fin_a = intervalo(origen_a, destino_a)
    inicio_b, fin_b = intervalo(origen_b, destino_b)
    return inicio_a < fin_b and inicio_b < fin_a
