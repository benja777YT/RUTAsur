"""RF02 · Gestión de buses: registrar, listar, consultar y cambiar estado."""

from colorama import Fore

from rutasur import persistencia as db
from rutasur import ui
from rutasur.algoritmos import busqueda_binaria, busqueda_secuencial
from rutasur.persistencia import Registro
from rutasur.validaciones import ErrorValidacion, validar_entero, validar_patente

ENTIDAD = "buses"
ESTADO_DISPONIBLE = "disponible"
ESTADO_NO_DISPONIBLE = "no disponible"
ESTADOS: list[str] = [ESTADO_DISPONIBLE, ESTADO_NO_DISPONIBLE]
CAPACIDAD_MAXIMA: int = 80


def listar_buses() -> list[Registro]:
    """Todos los buses (orden ascendente por ID)."""
    return db.leer(ENTIDAD)


def _clave_id_bus(bus: Registro) -> int:
    return int(bus["id_bus"])


def buscar_por_id(id_bus: int, buses: list[Registro] | None = None) -> Registro | None:
    """Búsqueda binaria por ID."""
    datos = buses if buses is not None else listar_buses()
    indice = busqueda_binaria(datos, id_bus, _clave_id_bus)
    return datos[indice] if indice != -1 else None


def buscar_por_patente(patente: str, buses: list[Registro] | None = None) -> Registro | None:
    """Búsqueda secuencial por patente (las patentes no están ordenadas)."""
    datos = buses if buses is not None else listar_buses()

    def misma_patente(bus: Registro) -> bool:
        return bus["patente"] == patente

    encontrados = busqueda_secuencial(datos, misma_patente)
    return encontrados[0] if encontrados else None


def registrar_bus(patente: str, capacidad: str | int, estado: str = ESTADO_DISPONIBLE) -> Registro:
    """Valida y registra un bus. Rechaza patentes duplicadas y capacidades inválidas."""
    patente_valida = validar_patente(patente)
    capacidad_valida = validar_entero(str(capacidad), "capacidad", 1, CAPACIDAD_MAXIMA)
    if estado not in ESTADOS:
        raise ErrorValidacion(f"Estado inválido. Use: {', '.join(ESTADOS)}.")
    buses = listar_buses()
    if buscar_por_patente(patente_valida, buses) is not None:
        raise ErrorValidacion(f"Ya existe un bus con la patente {patente_valida}.")
    registro: Registro = {
        "id_bus": str(db.siguiente_id(buses, "id_bus")),
        "patente": patente_valida,
        "capacidad": str(capacidad_valida),
        "estado": estado,
    }
    buses.append(registro)
    db.guardar(ENTIDAD, buses)
    return registro


def cambiar_estado(id_bus: int, estado: str) -> Registro:
    """Cambia el estado de disponibilidad de un bus."""
    if estado not in ESTADOS:
        raise ErrorValidacion(f"Estado inválido. Use: {', '.join(ESTADOS)}.")
    buses = listar_buses()
    bus = buscar_por_id(id_bus, buses)
    if bus is None:
        raise ErrorValidacion(f"No existe el bus con ID {id_bus}.")
    bus["estado"] = estado
    db.guardar(ENTIDAD, buses)
    return bus


# ----------------------------------------------------------------- consola --

def mostrar_buses(buses: list[Registro]) -> None:
    """Tabla de buses (no disponibles en rojo)."""
    filas = [[b["id_bus"], b["patente"], b["capacidad"], b["estado"]] for b in buses]
    colores = [Fore.GREEN if b["estado"] == ESTADO_DISPONIBLE else Fore.RED for b in buses]
    ui.tabla(["ID", "Patente", "Capacidad", "Estado"], filas, colores)


def pedir_bus() -> Registro:
    """Pide el ID de un bus existente."""
    while True:
        bus = buscar_por_id(ui.pedir_entero("ID del bus", 1))
        if bus is not None:
            return bus
        ui.error("No existe un bus con ese ID.")


def _ui_registrar() -> None:
    ui.subtitulo("Registrar bus")
    while True:
        try:
            patente = validar_patente(ui.pedir_texto("Patente (ej: ABCD12)"))
            if buscar_por_patente(patente) is not None:
                ui.error(f"La patente {patente} ya está registrada.")
                continue
            break
        except ErrorValidacion as exc:
            ui.error(str(exc))
    capacidad = ui.pedir_entero(f"Capacidad (1 a {CAPACIDAD_MAXIMA} asientos)", 1, CAPACIDAD_MAXIMA)
    bus = registrar_bus(patente, capacidad)
    ui.exito(f"Bus registrado con ID {bus['id_bus']} ({bus['patente']}, {bus['capacidad']} asientos).")


def _ui_listar() -> None:
    ui.subtitulo("Listado de buses")
    mostrar_buses(listar_buses())


def _ui_consultar() -> None:
    ui.subtitulo("Consultar bus")
    mostrar_buses([pedir_bus()])


def _ui_cambiar_estado() -> None:
    ui.subtitulo("Cambiar estado de disponibilidad")
    mostrar_buses(listar_buses())
    bus = pedir_bus()
    nuevo = ESTADO_NO_DISPONIBLE if bus["estado"] == ESTADO_DISPONIBLE else ESTADO_DISPONIBLE
    if ui.confirmar(f"El bus {bus['patente']} está '{bus['estado']}'. ¿Cambiar a '{nuevo}'?"):
        cambiar_estado(int(bus["id_bus"]), nuevo)
        ui.exito(f"Bus {bus['patente']} ahora está '{nuevo}'.")
    else:
        ui.advertencia("No se realizaron cambios.")


def menu_buses() -> None:
    """Submenú de buses."""
    ui.ciclo_menu(
        "Buses",
        [
            ("1", "Registrar bus"),
            ("2", "Listar buses"),
            ("3", "Consultar bus por ID"),
            ("4", "Cambiar estado de disponibilidad"),
            ("0", "Volver"),
        ],
        {"1": _ui_registrar, "2": _ui_listar, "3": _ui_consultar, "4": _ui_cambiar_estado},
    )
