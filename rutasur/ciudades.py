"""RF03 · Catálogo persistente de ciudades del recorrido (sur a norte)."""

from rutasur import persistencia as db
from rutasur import ui
from rutasur.persistencia import Registro
from rutasur.validaciones import ErrorValidacion

ENTIDAD = "ciudades"

CIUDADES_BASE: list[tuple[int, str, int]] = [
    (1, "Concepción", 0),
    (2, "Chillán", 1),
    (3, "Linares", 2),
    (4, "Talca", 3),
    (5, "Rancagua", 4),
    (6, "Santiago", 5),
]

POSICION_INICIAL: int = 0
POSICION_FINAL: int = 5


def _catalogo_base() -> list[Registro]:
    """Registros del catálogo fijo."""
    return [
        {"id_ciudad": str(i), "nombre": nombre, "posicion": str(pos)}
        for i, nombre, pos in CIUDADES_BASE
    ]


def inicializar_ciudades() -> bool:
    """Crea o repara el catálogo. Devuelve True si tuvo que (re)escribirlo."""
    actuales = db.leer(ENTIDAD)
    if actuales != _catalogo_base():
        db.guardar(ENTIDAD, _catalogo_base())
        return True
    return False


def listar_ciudades() -> list[Registro]:
    """Ciudades ordenadas por posición (sur a norte)."""
    ciudades = db.leer(ENTIDAD)
    if not ciudades:
        inicializar_ciudades()
        ciudades = db.leer(ENTIDAD)
    return ciudades


def obtener_ciudad(id_ciudad: int) -> Registro | None:
    """Busca una ciudad por ID."""
    for ciudad in listar_ciudades():
        if int(ciudad["id_ciudad"]) == id_ciudad:
            return ciudad
    return None


def posicion_de(id_ciudad: int) -> int:
    """Posición de una ciudad en el recorrido."""
    ciudad = obtener_ciudad(id_ciudad)
    if ciudad is None:
        raise ErrorValidacion(f"No existe la ciudad con ID {id_ciudad}.")
    return int(ciudad["posicion"])


def nombre_de(id_ciudad: int) -> str:
    """Nombre de una ciudad (o un texto de aviso si no existe)."""
    ciudad = obtener_ciudad(id_ciudad)
    return ciudad["nombre"] if ciudad else f"(ciudad {id_ciudad} no existe)"


def id_por_posicion(posicion: int) -> int:
    """ID de la ciudad que ocupa una posición."""
    for ciudad in listar_ciudades():
        if int(ciudad["posicion"]) == posicion:
            return int(ciudad["id_ciudad"])
    raise ErrorValidacion(f"No existe una ciudad en la posición {posicion}.")


def mostrar_ciudades() -> None:
    """Muestra el catálogo de ciudades."""
    ui.subtitulo("Catálogo de ciudades (sur a norte)")
    filas = [[c["id_ciudad"], c["posicion"], c["nombre"]] for c in listar_ciudades()]
    ui.tabla(["ID", "Posición", "Ciudad"], filas)


def menu_ciudades() -> None:
    """Opción de menú: consulta del catálogo."""
    ui.titulo("Ciudades")
    ui.ejecutar(mostrar_ciudades)
