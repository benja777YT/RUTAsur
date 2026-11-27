"""RF04 · Programación y consulta de viajes Concepción–Santiago / Santiago–Concepción."""

from rutasur import buses, ciudades, tramos
from rutasur import persistencia as db
from rutasur import ui
from rutasur.algoritmos import busqueda_binaria, busqueda_secuencial
from rutasur.persistencia import Registro
from rutasur.validaciones import (
    ErrorValidacion,
    minutos_del_dia,
    validar_entero,
    validar_fecha,
    validar_hora,
)

ENTIDAD = "viajes"
TARIFA_BASE_DEFECTO: int = 10000
TARIFA_MAXIMA: int = 500000
HORAS_SEPARACION_BUS: int = 6  # un bus no puede tener dos salidas a menos de 6 h el mismo día


def listar_viajes() -> list[Registro]:
    """Todos los viajes (orden ascendente por ID)."""
    return db.leer(ENTIDAD)


def _clave_id_viaje(viaje: Registro) -> int:
    return int(viaje["id_viaje"])


def buscar_por_id(id_viaje: int, viajes: list[Registro] | None = None) -> Registro | None:
    """Búsqueda binaria por ID."""
    datos = viajes if viajes is not None else listar_viajes()
    indice = busqueda_binaria(datos, id_viaje, _clave_id_viaje)
    return datos[indice] if indice != -1 else None


def posiciones(viaje: Registro) -> tuple[int, int]:
    """Posiciones de la ciudad inicial y final del viaje."""
    return ciudades.posicion_de(int(viaje["id_origen"])), ciudades.posicion_de(int(viaje["id_destino"]))


def recorrido(viaje: Registro) -> list[Registro]:
    """Ciudades del viaje en el orden en que el bus las recorre."""
    lista = ciudades.listar_ciudades()
    inicio, fin = posiciones(viaje)
    if tramos.sentido(inicio, fin) == 1:
        return lista
    invertida: list[Registro] = []
    for indice in range(len(lista) - 1, -1, -1):
        invertida.append(lista[indice])
    return invertida


def describir(viaje: Registro) -> str:
    """Texto corto que identifica un viaje."""
    origen = ciudades.nombre_de(int(viaje["id_origen"]))
    destino = ciudades.nombre_de(int(viaje["id_destino"]))
    return f"Viaje {viaje['id_viaje']}: {origen} -> {destino}, {viaje['fecha']} {viaje['hora']}"


def programar_viaje(
    id_bus: int,
    fecha: str,
    hora: str,
    id_origen: int,
    id_destino: int,
    tarifa_base: int | str = TARIFA_BASE_DEFECTO,
    permitir_pasado: bool = False,
) -> Registro:
    """Valida y programa un viaje de recorrido completo."""
    bus = buses.buscar_por_id(id_bus)
    if bus is None:
        raise ErrorValidacion(f"No existe el bus con ID {id_bus}.")
    if bus["estado"] != buses.ESTADO_DISPONIBLE:
        raise ErrorValidacion(f"El bus {bus['patente']} no está disponible.")
    fecha_valida = validar_fecha(fecha, permitir_pasado)
    hora_valida = validar_hora(hora)
    pos_origen = ciudades.posicion_de(id_origen)
    pos_destino = ciudades.posicion_de(id_destino)
    extremos = {ciudades.POSICION_INICIAL, ciudades.POSICION_FINAL}
    if pos_origen == pos_destino or {pos_origen, pos_destino} != extremos:
        raise ErrorValidacion("Solo se programan viajes Concepción–Santiago o Santiago–Concepción.")
    tarifa = validar_entero(str(tarifa_base), "tarifa base", 1, TARIFA_MAXIMA)

    viajes = listar_viajes()
    minutos = minutos_del_dia(hora_valida)

    def mismo_bus_cercano(otro: Registro) -> bool:
        return (
            int(otro["id_bus"]) == id_bus
            and otro["fecha"] == fecha_valida
            and abs(minutos_del_dia(otro["hora"]) - minutos) < HORAS_SEPARACION_BUS * 60
        )

    choques = busqueda_secuencial(viajes, mismo_bus_cercano)
    if choques:
        raise ErrorValidacion(
            f"El bus {bus['patente']} ya está asignado al viaje {choques[0]['id_viaje']} "
            f"({choques[0]['fecha']} {choques[0]['hora']}). Debe haber al menos "
            f"{HORAS_SEPARACION_BUS} horas entre salidas del mismo bus."
        )
    registro: Registro = {
        "id_viaje": str(db.siguiente_id(viajes, "id_viaje")),
        "id_bus": str(id_bus),
        "fecha": fecha_valida,
        "hora": hora_valida,
        "id_origen": str(id_origen),
        "id_destino": str(id_destino),
        "tarifa_base": str(tarifa),
    }
    viajes.append(registro)
    db.guardar(ENTIDAD, viajes)
    return registro


# ----------------------------------------------------------------- consola --

def mostrar_viajes(viajes: list[Registro]) -> None:
    """Tabla de viajes con datos del bus relacionado."""
    lista_buses = buses.listar_buses()
    filas: list[list[str]] = []
    for v in viajes:
        bus = buses.buscar_por_id(int(v["id_bus"]), lista_buses)
        filas.append([
            v["id_viaje"],
            v["fecha"],
            v["hora"],
            f"{ciudades.nombre_de(int(v['id_origen']))} -> {ciudades.nombre_de(int(v['id_destino']))}",
            bus["patente"] if bus else "(no existe)",
            bus["capacidad"] if bus else "-",
            ui.formato_pesos(int(v["tarifa_base"])),
        ])
    ui.tabla(["ID", "Fecha", "Hora", "Recorrido", "Bus", "Asientos", "Tarifa base"], filas)


def pedir_viaje() -> Registro:
    """Muestra los viajes y pide el ID de uno existente."""
    viajes = listar_viajes()
    if not viajes:
        raise ErrorValidacion("No hay viajes programados.")
    mostrar_viajes(viajes)
    while True:
        viaje = buscar_por_id(ui.pedir_entero("ID del viaje", 1), viajes)
        if viaje is not None:
            return viaje
        ui.error("No existe un viaje con ese ID.")


def pedir_tramo(viaje: Registro) -> tuple[int, int]:
    """Pide origen y destino respetando el sentido del viaje. Devuelve IDs de ciudad."""
    paradas = recorrido(viaje)
    ui.subtitulo("Paradas del viaje (en orden de recorrido)")
    for numero, ciudad in enumerate(paradas, start=1):
        print(f"  [{numero}] {ciudad['nombre']}")
    while True:
        subida = ui.pedir_entero("Número de la ciudad de embarque", 1, len(paradas) - 1)
        bajada = ui.pedir_entero("Número de la ciudad de destino", 1, len(paradas))
        if bajada > subida:
            return int(paradas[subida - 1]["id_ciudad"]), int(paradas[bajada - 1]["id_ciudad"])
        if bajada == subida:
            ui.error("El origen y el destino no pueden ser la misma ciudad.")
        else:
            ui.error("El destino debe estar después del embarque, según el sentido del viaje.")


def _ui_programar() -> None:
    ui.subtitulo("Programar viaje")
    disponibles = [b for b in buses.listar_buses() if b["estado"] == buses.ESTADO_DISPONIBLE]
    if not disponibles:
        raise ErrorValidacion("No hay buses disponibles. Registre un bus primero.")
    buses.mostrar_buses(disponibles)
    id_bus = int(buses.pedir_bus()["id_bus"])
    while True:
        try:
            fecha = validar_fecha(ui.pedir_texto("Fecha (AAAA-MM-DD)"))
            break
        except ErrorValidacion as exc:
            ui.error(str(exc))
    while True:
        try:
            hora = validar_hora(ui.pedir_texto("Hora de salida (HH:MM)"))
            break
        except ErrorValidacion as exc:
            ui.error(str(exc))
    print("  [1] Concepción -> Santiago")
    print("  [2] Santiago -> Concepción")
    opcion = ui.pedir_entero("Sentido", 1, 2)
    id_concepcion = ciudades.id_por_posicion(ciudades.POSICION_INICIAL)
    id_santiago = ciudades.id_por_posicion(ciudades.POSICION_FINAL)
    origen, destino = (id_concepcion, id_santiago) if opcion == 1 else (id_santiago, id_concepcion)
    texto_tarifa = ui.pedir_texto(f"Tarifa base [Enter = {ui.formato_pesos(TARIFA_BASE_DEFECTO)}]", obligatorio=False)
    tarifa = texto_tarifa.replace(".", "").replace("$", "") if texto_tarifa else str(TARIFA_BASE_DEFECTO)
    viaje = programar_viaje(id_bus, fecha, hora, origen, destino, tarifa)
    ui.exito(f"{describir(viaje)} programado con tarifa base {ui.formato_pesos(int(viaje['tarifa_base']))}.")


def _ui_listar() -> None:
    ui.subtitulo("Viajes programados")
    mostrar_viajes(listar_viajes())


def _ui_consultar() -> None:
    ui.subtitulo("Consultar viaje")
    viaje = pedir_viaje()
    ui.subtitulo(describir(viaje))
    paradas = " -> ".join(c["nombre"] for c in recorrido(viaje))
    ui.info(f"Recorrido: {paradas}")
    ui.info(f"Tarifa base: {ui.formato_pesos(int(viaje['tarifa_base']))}")


def menu_viajes() -> None:
    """Submenú de viajes."""
    ui.ciclo_menu(
        "Viajes",
        [
            ("1", "Programar viaje"),
            ("2", "Listar viajes programados"),
            ("3", "Consultar viaje"),
            ("0", "Volver"),
        ],
        {"1": _ui_programar, "2": _ui_listar, "3": _ui_consultar},
    )
