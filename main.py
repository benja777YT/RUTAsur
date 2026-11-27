"""Sistema de Gestión de Pasajes Interurbanos · RutaSur Transportes.

Punto de entrada de la aplicación de consola. Ejecutar con:  python main.py
"""

from collections.abc import Callable

from rutasur import buses, ciudades, clientes, pasajes, reportes, viajes
from rutasur import persistencia as db
from rutasur import ui


def inicializar() -> bool:
    """Prepara la carpeta de datos y el catálogo de ciudades, y revisa la integridad de los archivos."""
    try:
        db.asegurar_directorio()
        if ciudades.inicializar_ciudades():
            ui.info("Catálogo de ciudades creado en datos/ciudades.csv.")
        for entidad in db.ESQUEMAS:
            db.leer(entidad)
            omitidas = db.filas_omitidas(entidad)
            if omitidas:
                ui.advertencia(f"Se omitieron {omitidas} fila(s) inválida(s) en {entidad}.csv.")
    except db.ErrorPersistencia as exc:
        ui.error(f"No se pudo iniciar el sistema: {exc}")
        return False
    return True


def main() -> None:
    """Menú principal: se repite hasta que el usuario elige salir."""
    ui.titulo("RutaSur Transportes · Sistema de pasajes")
    if not inicializar():
        return
    opciones: list[tuple[str, str]] = [
        ("1", "Clientes"),
        ("2", "Buses"),
        ("3", "Ciudades"),
        ("4", "Viajes"),
        ("5", "Pasajes (venta y anulación)"),
        ("6", "Consultas y reportes"),
        ("0", "Salir"),
    ]
    acciones: dict[str, Callable[[], None]] = {
        "1": clientes.menu_clientes,
        "2": buses.menu_buses,
        "3": ciudades.menu_ciudades,
        "4": viajes.menu_viajes,
        "5": pasajes.menu_pasajes,
        "6": reportes.menu_reportes,
    }
    try:
        while True:
            eleccion = ui.menu("Menú principal", opciones)
            if eleccion == "0":
                break
            acciones[eleccion]()
    except (KeyboardInterrupt, EOFError):
        print()
        ui.advertencia("Entrada interrumpida.")
    ui.exito("Datos guardados. ¡Hasta pronto!")


if __name__ == "__main__":
    main()
