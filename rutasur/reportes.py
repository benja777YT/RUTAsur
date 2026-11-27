"""RF08 y RF09 · Nómina de pasajeros ordenada, recaudación, ocupación y listados."""

from typing import TypedDict

from rutasur import buses, ciudades, clientes, pasajes, viajes
from rutasur import ui
from rutasur.algoritmos import merge_sort
from rutasur.validaciones import ErrorValidacion, normalizar


class FilaNomina(TypedDict):
    """Una fila de la nómina (cruce entre pasajes y clientes)."""

    id_pasaje: int
    asiento: int
    apellido_paterno: str
    apellido_materno: str
    nombres: str
    embarque: str
    destino: str
    orden_embarque: int  # 0 = sube en la ciudad inicial del viaje, 1 = en la siguiente, etc.


def construir_nomina(id_viaje: int) -> list[FilaNomina]:
    """Relaciona los pasajes VIGENTES del viaje con sus clientes (sin crear otro archivo)."""
    viaje = viajes.buscar_por_id(id_viaje)
    if viaje is None:
        raise ErrorValidacion(f"No existe el viaje con ID {id_viaje}.")
    inicio, _ = viajes.posiciones(viaje)
    lista_clientes = clientes.listar_clientes()
    nomina: list[FilaNomina] = []
    for pasaje in pasajes.pasajes_de_viaje(id_viaje, solo_vigentes=True):
        cliente = clientes.buscar_por_id(int(pasaje["id_cliente"]), lista_clientes)
        pos_origen, _ = pasajes.posiciones_pasaje(pasaje)
        nomina.append({
            "id_pasaje": int(pasaje["id_pasaje"]),
            "asiento": int(pasaje["asiento"]),
            "apellido_paterno": cliente["apellido_paterno"] if cliente else "(cliente no existe)",
            "apellido_materno": cliente["apellido_materno"] if cliente else "",
            "nombres": cliente["nombres"] if cliente else "",
            "embarque": ciudades.nombre_de(int(pasaje["id_origen"])),
            "destino": ciudades.nombre_de(int(pasaje["id_destino"])),
            "orden_embarque": abs(pos_origen - inicio),
        })
    return nomina


# Criterios de orden. Cada clave es una tupla: el primer elemento es el criterio
# principal y los siguientes resuelven los empates.

def clave_apellido(fila: FilaNomina) -> tuple[str, str, str, int, int]:
    """(a) Apellido paterno; empates: apellido materno, nombres, asiento, orden de embarque."""
    return (
        normalizar(fila["apellido_paterno"]),
        normalizar(fila["apellido_materno"]),
        normalizar(fila["nombres"]),
        fila["asiento"],
        fila["orden_embarque"],
    )


def clave_nombres(fila: FilaNomina) -> tuple[str, str, str, int, int]:
    """(b) Nombres; empates: apellido paterno, apellido materno, asiento, orden de embarque."""
    return (
        normalizar(fila["nombres"]),
        normalizar(fila["apellido_paterno"]),
        normalizar(fila["apellido_materno"]),
        fila["asiento"],
        fila["orden_embarque"],
    )


def clave_asiento(fila: FilaNomina) -> tuple[int, int, str, str]:
    """(c) Asiento; empates: orden de embarque en el recorrido, apellido paterno, nombres."""
    return (
        fila["asiento"],
        fila["orden_embarque"],
        normalizar(fila["apellido_paterno"]),
        normalizar(fila["nombres"]),
    )


CRITERIOS: dict[str, str] = {
    "a": "Apellido paterno (A-Z)",
    "b": "Nombres (A-Z)",
    "c": "Número de asiento (ascendente)",
}


def ordenar_nomina(nomina: list[FilaNomina], criterio: str) -> list[FilaNomina]:
    """Ordena con Merge Sort. Devuelve una lista nueva: no altera los archivos."""
    if criterio == "a":
        return merge_sort(nomina, clave_apellido)
    if criterio == "b":
        return merge_sort(nomina, clave_nombres)
    if criterio == "c":
        return merge_sort(nomina, clave_asiento)
    raise ErrorValidacion("Criterio de orden inválido. Use a, b o c.")


def recaudacion(id_viaje: int) -> tuple[int, int, int, int]:
    """(monto vigente, cantidad vigentes, monto anulado, cantidad anulados)."""
    monto_vigente = cantidad_vigente = monto_anulado = cantidad_anulado = 0
    for pasaje in pasajes.pasajes_de_viaje(id_viaje):
        if pasaje["estado"] == pasajes.ESTADO_VIGENTE:
            monto_vigente += int(pasaje["valor"])
            cantidad_vigente += 1
        else:
            monto_anulado += int(pasaje["valor"])
            cantidad_anulado += 1
    return monto_vigente, cantidad_vigente, monto_anulado, cantidad_anulado


# ----------------------------------------------------------------- consola --

def mostrar_nomina(nomina: list[FilaNomina]) -> None:
    """Tabla de la nómina."""
    filas = [
        [str(f["asiento"]), f["apellido_paterno"], f["apellido_materno"], f["nombres"], f["embarque"], f["destino"]]
        for f in nomina
    ]
    ui.tabla(["Asiento", "Ap. paterno", "Ap. materno", "Nombres", "Embarque", "Destino final"], filas)


def _ui_nomina() -> None:
    ui.subtitulo("Nómina de pasajeros por viaje")
    viaje = viajes.pedir_viaje()
    for clave, texto in CRITERIOS.items():
        print(f"  [{clave}] {texto}")
    criterio = ""
    while criterio not in CRITERIOS:
        criterio = ui.pedir_texto("Ordenar por").lower()
        if criterio not in CRITERIOS:
            ui.error("Opción inválida. Use a, b o c.")
    nomina = ordenar_nomina(construir_nomina(int(viaje["id_viaje"])), criterio)
    ui.subtitulo(f"NÓMINA · {viajes.describir(viaje)} · Orden: {CRITERIOS[criterio]}")
    mostrar_nomina(nomina)
    ui.info(f"Pasajes vigentes: {len(nomina)}")


def _ui_recaudacion() -> None:
    ui.subtitulo("Recaudación vigente de un viaje")
    viaje = viajes.pedir_viaje()
    monto, vigentes, monto_anulado, anulados = recaudacion(int(viaje["id_viaje"]))
    ui.subtitulo(f"RECAUDACIÓN · {viajes.describir(viaje)}")
    ui.tabla(
        ["Concepto", "Pasajes", "Monto"],
        [
            ["Vigente (recaudación)", str(vigentes), ui.formato_pesos(monto)],
            ["Anulados (excluidos)", str(anulados), ui.formato_pesos(monto_anulado)],
        ],
    )
    ui.exito(f"Recaudación vigente: {ui.formato_pesos(monto)}")


def _ui_ocupacion() -> None:
    ui.subtitulo("Ocupación y disponibilidad por tramo")
    viaje = viajes.pedir_viaje()
    id_origen, id_destino = viajes.pedir_tramo(viaje)
    ocupacion = pasajes.ocupacion_tramo(viaje, ciudades.posicion_de(id_origen), ciudades.posicion_de(id_destino))
    ui.subtitulo(
        f"OCUPACIÓN · {viajes.describir(viaje)} · Tramo "
        f"{ciudades.nombre_de(id_origen)} -> {ciudades.nombre_de(id_destino)}"
    )
    pasajes.mostrar_mapa_asientos(ocupacion)
    lista_clientes = clientes.listar_clientes()
    filas: list[list[str]] = []
    for asiento, pasaje in ocupacion.items():
        if pasaje is not None:
            cliente = clientes.buscar_por_id(int(pasaje["id_cliente"]), lista_clientes)
            filas.append([
                str(asiento),
                clientes.nombre_completo(cliente) if cliente else "(cliente no existe)",
                f"{ciudades.nombre_de(int(pasaje['id_origen']))} -> {ciudades.nombre_de(int(pasaje['id_destino']))}",
            ])
    if filas:
        ui.subtitulo("Asientos ocupados en el tramo")
        ui.tabla(["Asiento", "Pasajero", "Tramo del pasajero"], filas)


def _ui_listado_clientes() -> None:
    ui.subtitulo("Listado de clientes")
    clientes.mostrar_clientes(clientes.listar_clientes())


def _ui_listado_buses() -> None:
    ui.subtitulo("Listado de buses")
    buses.mostrar_buses(buses.listar_buses())


def _ui_listado_viajes() -> None:
    ui.subtitulo("Viajes programados")
    viajes.mostrar_viajes(viajes.listar_viajes())


def menu_reportes() -> None:
    """Submenú de consultas y reportes."""
    ui.ciclo_menu(
        "Consultas y reportes",
        [
            ("1", "Nómina de pasajeros por viaje (ordenada)"),
            ("2", "Pasajes vigentes y anulados de un viaje"),
            ("3", "Recaudación vigente de un viaje"),
            ("4", "Ocupación y disponibilidad de asientos por tramo"),
            ("5", "Listado de clientes"),
            ("6", "Listado de buses"),
            ("7", "Listado de viajes programados"),
            ("0", "Volver"),
        ],
        {
            "1": _ui_nomina,
            "2": pasajes.ui_pasajes_viaje,
            "3": _ui_recaudacion,
            "4": _ui_ocupacion,
            "5": _ui_listado_clientes,
            "6": _ui_listado_buses,
            "7": _ui_listado_viajes,
        },
    )

