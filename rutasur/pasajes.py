"""RF05, RF06 y RF07 · Venta de pasajes, reutilización de asientos por tramo y anulación."""

from colorama import Fore, Style

from rutasur import buses, ciudades, clientes, tramos, viajes
from rutasur import persistencia as db
from rutasur import ui
from rutasur.algoritmos import busqueda_binaria, busqueda_secuencial
from rutasur.persistencia import Registro
from rutasur.validaciones import ErrorValidacion

ENTIDAD = "pasajes"
ESTADO_VIGENTE = "vigente"
ESTADO_ANULADO = "anulado"


def listar_pasajes() -> list[Registro]:
    """Todos los pasajes (orden ascendente por ID)."""
    return db.leer(ENTIDAD)


def _clave_id_pasaje(pasaje: Registro) -> int:
    return int(pasaje["id_pasaje"])


def buscar_por_id(id_pasaje: int, pasajes: list[Registro] | None = None) -> Registro | None:
    """Búsqueda binaria por ID."""
    datos = pasajes if pasajes is not None else listar_pasajes()
    indice = busqueda_binaria(datos, id_pasaje, _clave_id_pasaje)
    return datos[indice] if indice != -1 else None


def pasajes_de_viaje(id_viaje: int, solo_vigentes: bool = False, pasajes: list[Registro] | None = None) -> list[Registro]:
    """Pasajes de un viaje (búsqueda secuencial por id_viaje)."""
    datos = pasajes if pasajes is not None else listar_pasajes()

    def pertenece(pasaje: Registro) -> bool:
        if int(pasaje["id_viaje"]) != id_viaje:
            return False
        return not solo_vigentes or pasaje["estado"] == ESTADO_VIGENTE

    return busqueda_secuencial(datos, pertenece)


def posiciones_pasaje(pasaje: Registro) -> tuple[int, int]:
    """Posiciones de origen y destino de un pasaje."""
    return ciudades.posicion_de(int(pasaje["id_origen"])), ciudades.posicion_de(int(pasaje["id_destino"]))


def conflicto_asiento(id_viaje: int, asiento: int, pos_origen: int, pos_destino: int,
                      pasajes: list[Registro] | None = None) -> Registro | None:
    """Devuelve el pasaje VIGENTE que ya ocupa ese asiento en un tramo superpuesto, o None."""
    for pasaje in pasajes_de_viaje(id_viaje, solo_vigentes=True, pasajes=pasajes):
        if int(pasaje["asiento"]) != asiento:
            continue
        otro_origen, otro_destino = posiciones_pasaje(pasaje)
        if tramos.se_superponen(pos_origen, pos_destino, otro_origen, otro_destino):
            return pasaje
    return None


def ocupacion_tramo(viaje: Registro, pos_origen: int, pos_destino: int,
                    pasajes: list[Registro] | None = None) -> dict[int, Registro | None]:
    """Para cada asiento del bus: el pasaje que lo ocupa en el tramo, o None si está libre."""
    bus = buses.buscar_por_id(int(viaje["id_bus"]))
    if bus is None:
        raise ErrorValidacion(f"El bus {viaje['id_bus']} del viaje no existe.")
    datos = pasajes if pasajes is not None else listar_pasajes()
    ocupacion: dict[int, Registro | None] = {}
    for asiento in range(1, int(bus["capacidad"]) + 1):
        ocupacion[asiento] = conflicto_asiento(int(viaje["id_viaje"]), asiento, pos_origen, pos_destino, datos)
    return ocupacion


def vender_pasaje(id_cliente: int, id_viaje: int, id_origen: int, id_destino: int, asiento: int | str) -> Registro:
    """Valida todas las reglas de negocio y registra el pasaje con su precio calculado."""
    if clientes.buscar_por_id(id_cliente) is None:
        raise ErrorValidacion(f"No existe el cliente con ID {id_cliente}.")
    viaje = viajes.buscar_por_id(id_viaje)
    if viaje is None:
        raise ErrorValidacion(f"No existe el viaje con ID {id_viaje}.")
    bus = buses.buscar_por_id(int(viaje["id_bus"]))
    if bus is None:
        raise ErrorValidacion(f"El bus asignado al viaje {id_viaje} no existe.")
    pos_origen = ciudades.posicion_de(id_origen)
    pos_destino = ciudades.posicion_de(id_destino)
    if pos_origen == pos_destino:
        raise ErrorValidacion("El origen y el destino no pueden ser la misma ciudad.")
    inicio, fin = viajes.posiciones(viaje)
    if not tramos.respeta_sentido(inicio, fin, pos_origen, pos_destino):
        raise ErrorValidacion(
            f"El tramo {ciudades.nombre_de(id_origen)} -> {ciudades.nombre_de(id_destino)} "
            "no respeta el sentido del viaje."
        )
    try:
        numero_asiento = int(str(asiento).strip())
    except ValueError as exc:
        raise ErrorValidacion("El asiento debe ser un número entero.") from exc
    capacidad = int(bus["capacidad"])
    if not 1 <= numero_asiento <= capacidad:
        raise ErrorValidacion(f"Asiento inválido: el bus tiene asientos del 1 al {capacidad}.")

    pasajes = listar_pasajes()
    ocupado = conflicto_asiento(id_viaje, numero_asiento, pos_origen, pos_destino, pasajes)
    if ocupado is not None:
        raise ErrorValidacion(
            f"El asiento {numero_asiento} está ocupado en un tramo superpuesto "
            f"(pasaje {ocupado['id_pasaje']}: {ciudades.nombre_de(int(ocupado['id_origen']))} -> "
            f"{ciudades.nombre_de(int(ocupado['id_destino']))})."
        )
    registro: Registro = {
        "id_pasaje": str(db.siguiente_id(pasajes, "id_pasaje")),
        "id_viaje": str(id_viaje),
        "id_cliente": str(id_cliente),
        "id_origen": str(id_origen),
        "id_destino": str(id_destino),
        "asiento": str(numero_asiento),
        "valor": str(tramos.calcular_tarifa(int(viaje["tarifa_base"]), pos_origen, pos_destino)),
        "estado": ESTADO_VIGENTE,
    }
    pasajes.append(registro)
    db.guardar(ENTIDAD, pasajes)
    return registro


def anular_pasaje(id_pasaje: int) -> Registro:
    """Marca un pasaje como anulado. Solo libera el asiento en el tramo de ese pasaje."""
    pasajes = listar_pasajes()
    pasaje = buscar_por_id(id_pasaje, pasajes)
    if pasaje is None:
        raise ErrorValidacion(f"No existe el pasaje con ID {id_pasaje}.")
    if pasaje["estado"] == ESTADO_ANULADO:
        raise ErrorValidacion(f"El pasaje {id_pasaje} ya se encuentra anulado.")
    pasaje["estado"] = ESTADO_ANULADO
    db.guardar(ENTIDAD, pasajes)
    return pasaje


# ----------------------------------------------------------------- consola --

def mostrar_mapa_asientos(ocupacion: dict[int, Registro | None]) -> None:
    """Dibuja los asientos en filas de 4 (2 + pasillo + 2). Verde libre, rojo ocupado."""
    ui.subtitulo("Mapa de asientos para el tramo (verde = libre, rojo = ocupado)")
    linea = ""
    for asiento, pasaje in ocupacion.items():
        color = Fore.GREEN if pasaje is None else Fore.RED
        marca = f"{asiento:02d}" if pasaje is None else "XX"
        linea += color + Style.BRIGHT + f"[{marca}]" + Style.RESET_ALL
        linea += "   " if asiento % 4 == 2 else " "
        if asiento % 4 == 0:
            print("  " + linea)
            linea = ""
    if linea:
        print("  " + linea)
    libres = sum(1 for p in ocupacion.values() if p is None)
    ui.info(f"Libres: {libres} de {len(ocupacion)}")


def mostrar_pasajes(lista: list[Registro]) -> None:
    """Tabla de pasajes con su estado (anulados en rojo)."""
    lista_clientes = clientes.listar_clientes()
    filas: list[list[str]] = []
    colores: list[str] = []
    for p in lista:
        cliente = clientes.buscar_por_id(int(p["id_cliente"]), lista_clientes)
        filas.append([
            p["id_pasaje"],
            p["id_viaje"],
            p["asiento"],
            clientes.nombre_completo(cliente) if cliente else "(cliente no existe)",
            f"{ciudades.nombre_de(int(p['id_origen']))} -> {ciudades.nombre_de(int(p['id_destino']))}",
            ui.formato_pesos(int(p["valor"])),
            p["estado"].upper(),
        ])
        colores.append(Fore.GREEN if p["estado"] == ESTADO_VIGENTE else Fore.RED)
    ui.tabla(["ID", "Viaje", "Asiento", "Pasajero", "Tramo", "Valor", "Estado"], filas, colores)


def pedir_cliente() -> Registro:
    """Pide un cliente por RUT (con guion) o por ID."""
    while True:
        texto = ui.pedir_texto("RUT o ID del cliente")
        try:
            cliente = clientes.buscar_por_rut(texto) if "-" in texto else clientes.buscar_por_id(int(texto))
        except (ErrorValidacion, ValueError):
            ui.error("Ingrese un RUT válido (12345678-5) o un ID numérico.")
            continue
        if cliente is not None:
            return cliente
        ui.error("Cliente no encontrado. Regístrelo primero en el menú Clientes.")


def _ui_vender() -> None:
    ui.subtitulo("Venta de pasaje")
    viaje = viajes.pedir_viaje()
    cliente = pedir_cliente()
    ui.info(f"Cliente: {clientes.nombre_completo(cliente)} ({cliente['rut']})")
    id_origen, id_destino = viajes.pedir_tramo(viaje)
    pos_origen, pos_destino = ciudades.posicion_de(id_origen), ciudades.posicion_de(id_destino)
    ocupacion = ocupacion_tramo(viaje, pos_origen, pos_destino)
    mostrar_mapa_asientos(ocupacion)
    if all(p is not None for p in ocupacion.values()):
        raise ErrorValidacion("No quedan asientos libres para ese tramo.")
    while True:
        asiento = ui.pedir_entero("Número de asiento", 1, len(ocupacion))
        if ocupacion[asiento] is None:
            break
        ui.error(f"El asiento {asiento} está ocupado en ese tramo. Elija uno en verde.")
    precio = tramos.calcular_tarifa(int(viaje["tarifa_base"]), pos_origen, pos_destino)
    ui.info(
        f"Tramo {ciudades.nombre_de(id_origen)} -> {ciudades.nombre_de(id_destino)}, "
        f"asiento {asiento}, valor {ui.formato_pesos(precio)}"
    )
    if not ui.confirmar("¿Confirmar la venta?"):
        ui.advertencia("Venta no realizada.")
        return
    pasaje = vender_pasaje(int(cliente["id_cliente"]), int(viaje["id_viaje"]), id_origen, id_destino, asiento)
    ui.exito(f"Pasaje {pasaje['id_pasaje']} vendido por {ui.formato_pesos(int(pasaje['valor']))}.")


def _ui_anular() -> None:
    ui.subtitulo("Anular pasaje")
    pasaje = buscar_por_id(ui.pedir_entero("ID del pasaje", 1))
    if pasaje is None:
        raise ErrorValidacion("No existe un pasaje con ese ID.")
    mostrar_pasajes([pasaje])
    if pasaje["estado"] == ESTADO_ANULADO:
        raise ErrorValidacion(f"El pasaje {pasaje['id_pasaje']} ya se encuentra anulado.")
    if not ui.confirmar("¿Anular este pasaje?"):
        ui.advertencia("No se realizaron cambios.")
        return
    anular_pasaje(int(pasaje["id_pasaje"]))
    ui.exito(
        f"Pasaje {pasaje['id_pasaje']} anulado. El asiento {pasaje['asiento']} quedó libre solo en el tramo "
        f"{ciudades.nombre_de(int(pasaje['id_origen']))} -> {ciudades.nombre_de(int(pasaje['id_destino']))}."
    )


def ui_pasajes_viaje() -> None:
    """Pasajes vigentes y anulados de un viaje."""
    ui.subtitulo("Pasajes vigentes y anulados de un viaje")
    viaje = viajes.pedir_viaje()
    ui.subtitulo(viajes.describir(viaje))
    lista = pasajes_de_viaje(int(viaje["id_viaje"]))
    mostrar_pasajes(lista)
    vigentes = sum(1 for p in lista if p["estado"] == ESTADO_VIGENTE)
    ui.info(f"Vigentes: {vigentes} | Anulados: {len(lista) - vigentes}")


def menu_pasajes() -> None:
    """Submenú de pasajes."""
    ui.ciclo_menu(
        "Pasajes",
        [
            ("1", "Vender pasaje"),
            ("2", "Anular pasaje"),
            ("3", "Ver pasajes de un viaje (vigentes y anulados)"),
            ("0", "Volver"),
        ],
        {"1": _ui_vender, "2": _ui_anular, "3": ui_pasajes_viaje},
    )
