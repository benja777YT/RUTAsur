"""RF01 · Gestión de clientes: registrar, listar y buscar."""

from rutasur import persistencia as db
from rutasur import ui
from rutasur.algoritmos import busqueda_binaria, busqueda_secuencial, merge_sort
from rutasur.persistencia import Registro
from rutasur.validaciones import (
    ErrorValidacion,
    normalizar,
    validar_contacto,
    validar_nombre,
    validar_rut,
)

ENTIDAD = "clientes"


def listar_clientes() -> list[Registro]:
    """Todos los clientes en el orden persistido (ascendente por ID)."""
    return db.leer(ENTIDAD)


def _clave_id_cliente(cliente: Registro) -> int:
    return int(cliente["id_cliente"])


def _clave_rut(cliente: Registro) -> str:
    return cliente["rut"]


def buscar_por_id(id_cliente: int, clientes: list[Registro] | None = None) -> Registro | None:
    """Búsqueda binaria por ID (el archivo está ordenado por ID)."""
    datos = clientes if clientes is not None else listar_clientes()
    indice = busqueda_binaria(datos, id_cliente, _clave_id_cliente)
    return datos[indice] if indice != -1 else None


def buscar_por_rut(rut: str, clientes: list[Registro] | None = None) -> Registro | None:
    """Ordena un índice por RUT con Merge Sort y luego aplica búsqueda binaria."""
    datos = clientes if clientes is not None else listar_clientes()
    rut_normalizado = validar_rut(rut)
    indice_rut = merge_sort(datos, _clave_rut)
    posicion = busqueda_binaria(indice_rut, rut_normalizado, _clave_rut)
    return indice_rut[posicion] if posicion != -1 else None


def buscar_por_nombre(texto: str) -> list[Registro]:
    """Búsqueda secuencial por coincidencia parcial en nombres o apellidos."""
    patron = normalizar(texto)
    if not patron:
        raise ErrorValidacion("Ingrese al menos una letra para buscar.")

    def coincide(cliente: Registro) -> bool:
        return patron in normalizar(nombre_completo(cliente))

    return busqueda_secuencial(listar_clientes(), coincide)


def nombre_completo(cliente: Registro) -> str:
    """Nombre completo de un cliente."""
    return f"{cliente['nombres']} {cliente['apellido_paterno']} {cliente['apellido_materno']}"


def registrar_cliente(
    rut: str, nombres: str, apellido_paterno: str, apellido_materno: str, contacto: str
) -> Registro:
    """Valida y registra un cliente nuevo. Rechaza RUT duplicados."""
    rut_valido = validar_rut(rut)
    cliente: Registro = {
        "rut": rut_valido,
        "nombres": validar_nombre(nombres, "nombres"),
        "apellido_paterno": validar_nombre(apellido_paterno, "apellido paterno"),
        "apellido_materno": validar_nombre(apellido_materno, "apellido materno"),
        "contacto": validar_contacto(contacto),
    }
    clientes = listar_clientes()
    if buscar_por_rut(rut_valido, clientes) is not None:
        raise ErrorValidacion(f"Ya existe un cliente registrado con el RUT {rut_valido}.")
    registro: Registro = {"id_cliente": str(db.siguiente_id(clientes, "id_cliente")), **cliente}
    clientes.append(registro)
    db.guardar(ENTIDAD, clientes)
    return registro


# ----------------------------------------------------------------- consola --

def mostrar_clientes(clientes: list[Registro]) -> None:
    """Tabla de clientes."""
    filas = [
        [c["id_cliente"], c["rut"], c["nombres"], c["apellido_paterno"], c["apellido_materno"], c["contacto"]]
        for c in clientes
    ]
    ui.tabla(["ID", "RUT", "Nombres", "Ap. paterno", "Ap. materno", "Contacto"], filas)


def _ui_registrar() -> None:
    ui.subtitulo("Registrar cliente")
    while True:
        try:
            rut = validar_rut(ui.pedir_texto("RUT (ej: 12345678-5)"))
            if buscar_por_rut(rut) is not None:
                ui.error(f"El RUT {rut} ya está registrado.")
                continue
            break
        except ErrorValidacion as exc:
            ui.error(str(exc))
    nombres = ui.pedir_texto("Nombres")
    paterno = ui.pedir_texto("Apellido paterno")
    materno = ui.pedir_texto("Apellido materno")
    contacto = ui.pedir_texto("Contacto (correo o teléfono)")
    cliente = registrar_cliente(rut, nombres, paterno, materno, contacto)
    ui.exito(f"Cliente registrado con ID {cliente['id_cliente']}: {nombre_completo(cliente)}")


def _ui_listar() -> None:
    ui.subtitulo("Listado de clientes")
    mostrar_clientes(listar_clientes())


def _ui_buscar_rut() -> None:
    ui.subtitulo("Buscar cliente por RUT")
    cliente = buscar_por_rut(ui.pedir_texto("RUT"))
    if cliente is None:
        ui.advertencia("No se encontró un cliente con ese RUT.")
    else:
        mostrar_clientes([cliente])


def _ui_buscar_nombre() -> None:
    ui.subtitulo("Buscar cliente por nombre o apellido")
    encontrados = buscar_por_nombre(ui.pedir_texto("Texto a buscar"))
    if encontrados:
        ui.info(f"{len(encontrados)} coincidencia(s).")
    mostrar_clientes(encontrados)


def menu_clientes() -> None:
    """Submenú de clientes."""
    ui.ciclo_menu(
        "Clientes",
        [
            ("1", "Registrar cliente"),
            ("2", "Listar clientes"),
            ("3", "Buscar por RUT"),
            ("4", "Buscar por nombre o apellido"),
            ("0", "Volver"),
        ],
        {"1": _ui_registrar, "2": _ui_listar, "3": _ui_buscar_rut, "4": _ui_buscar_nombre},
    )
