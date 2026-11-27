from rutasur.validaciones import ErrorValidacion

NUM_SEGMENTOS: int = 5
DESCUENTO_POR_SEGMENTO: float = 0.10


def sentido(pos_inicio: int, pos_fin: int) -> int:
    return 1 if pos_fin > pos_inicio else -1


def segmentos_usados(pos_origen: int, pos_destino: int) -> int:
    return abs(pos_destino - pos_origen)


def calcular_tarifa(tarifa_base: int, pos_origen: int, pos_destino: int) -> int:
    if pos_origen == pos_destino:
        raise ErrorValidacion("El origen y el destino no pueden ser la misma ciudad.")
    usados = segmentos_usados(pos_origen, pos_destino)
    no_usados = NUM_SEGMENTOS - usados
    descuento = round(tarifa_base * DESCUENTO_POR_SEGMENTO * no_usados)
    return tarifa_base - descuento


def respeta_sentido(pos_inicio_viaje: int, pos_fin_viaje: int, pos_origen: int, pos_destino: int) -> bool:
    if pos_origen == pos_destino:
        return False
    menor = min(pos_inicio_viaje, pos_fin_viaje)
    mayor = max(pos_inicio_viaje, pos_fin_viaje)
    if not (menor <= pos_origen <= mayor and menor <= pos_destino <= mayor):
        return False
    return sentido(pos_origen, pos_destino) == sentido(pos_inicio_viaje, pos_fin_viaje)


def intervalo(pos_origen: int, pos_destino: int) -> tuple[int, int]:
    return min(pos_origen, pos_destino), max(pos_origen, pos_destino)


def se_superponen(origen_a: int, destino_a: int, origen_b: int, destino_b: int) -> bool:
    inicio_a, fin_a = intervalo(origen_a, destino_a)
    inicio_b, fin_b = intervalo(origen_b, destino_b)
    return inicio_a < fin_b and inicio_b < fin_a
