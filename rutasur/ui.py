"""Interfaz de consola con señales visuales coherentes usando colorama.

Convención de colores:
- Cian brillante: títulos y menús.
- Amarillo: encabezados de tablas y reportes.
- Verde: confirmaciones / operaciones exitosas.
- Rojo: errores.
- Magenta: advertencias.
- Azul: información.
"""

from collections.abc import Callable

from colorama import Fore, Style, init

from rutasur.persistencia import ErrorPersistencia
from rutasur.validaciones import ErrorValidacion

init(autoreset=True)

ANCHO: int = 64


class OperacionCancelada(Exception):
    """El usuario escribió 'x' para cancelar la operación en curso."""


def titulo(texto: str) -> None:
    """Muestra un título principal enmarcado."""
    print()
    print(Fore.CYAN + Style.BRIGHT + "=" * ANCHO)
    print(Fore.CYAN + Style.BRIGHT + texto.upper().center(ANCHO))
    print(Fore.CYAN + Style.BRIGHT + "=" * ANCHO)


def subtitulo(texto: str) -> None:
    """Muestra el encabezado de un reporte o sección."""
    print()
    print(Fore.YELLOW + Style.BRIGHT + f"--- {texto} ---")


def exito(mensaje: str) -> None:
    """Mensaje de confirmación."""
    print(Fore.GREEN + Style.BRIGHT + f"[OK] {mensaje}")


def error(mensaje: str) -> None:
    """Mensaje de error."""
    print(Fore.RED + Style.BRIGHT + f"[ERROR] {mensaje}")


def advertencia(mensaje: str) -> None:
    """Mensaje de advertencia."""
    print(Fore.MAGENTA + Style.BRIGHT + f"[AVISO] {mensaje}")


def info(mensaje: str) -> None:
    """Mensaje informativo."""
    print(Fore.BLUE + Style.BRIGHT + f"[INFO] {mensaje}")


def formato_pesos(valor: int) -> str:
    """Formatea un monto en pesos chilenos: 10000 -> $10.000."""
    return "$" + f"{valor:,}".replace(",", ".")


def tabla(encabezados: list[str], filas: list[list[str]], colores: list[str] | None = None) -> None:
    """Imprime una tabla alineada. ``colores`` permite colorear filas (ej: anuladas en rojo)."""
    if not filas:
        advertencia("No hay registros para mostrar.")
        return
    anchos = [len(h) for h in encabezados]
    for fila in filas:
        for i, celda in enumerate(fila):
            anchos[i] = max(anchos[i], len(str(celda)))
    separador = "  "
    print(Fore.YELLOW + Style.BRIGHT + separador.join(h.ljust(anchos[i]) for i, h in enumerate(encabezados)))
    print(Fore.YELLOW + separador.join("-" * a for a in anchos))
    for indice, fila in enumerate(filas):
        color = colores[indice] if colores else ""
        print(color + separador.join(str(c).ljust(anchos[i]) for i, c in enumerate(fila)))


def _leer(mensaje: str) -> str:
    """Lee una línea del usuario; 'x' cancela la operación."""
    valor = input(Fore.WHITE + Style.BRIGHT + f"{mensaje}: " + Style.RESET_ALL).strip()
    if valor.lower() == "x":
        raise OperacionCancelada()
    return valor


def pedir_texto(mensaje: str, obligatorio: bool = True) -> str:
    """Pide un texto. Si es obligatorio, insiste hasta recibir algo."""
    while True:
        valor = _leer(mensaje)
        if valor or not obligatorio:
            return valor
        error("Este campo es obligatorio (escriba 'x' para cancelar).")


def pedir_entero(mensaje: str, minimo: int | None = None, maximo: int | None = None) -> int:
    """Pide un entero dentro de un rango; repite la pregunta si el dato es inválido."""
    while True:
        texto = pedir_texto(mensaje)
        try:
            valor = int(texto)
        except ValueError:
            error("Debe ingresar un número entero.")
            continue
        if minimo is not None and valor < minimo:
            error(f"El valor debe ser mayor o igual a {minimo}.")
        elif maximo is not None and valor > maximo:
            error(f"El valor debe ser menor o igual a {maximo}.")
        else:
            return valor


def confirmar(mensaje: str) -> bool:
    """Pregunta sí/no."""
    while True:
        respuesta = pedir_texto(f"{mensaje} (s/n)").lower()
        if respuesta in ("s", "si", "sí"):
            return True
        if respuesta in ("n", "no"):
            return False
        error("Responda 's' o 'n'.")


def pausar() -> None:
    """Espera a que el usuario presione Enter."""
    input(Style.DIM + "Presione Enter para continuar..." + Style.RESET_ALL)


def menu(nombre: str, opciones: list[tuple[str, str]]) -> str:
    """Muestra un menú y devuelve la clave de la opción elegida."""
    titulo(nombre)
    for clave, texto in opciones:
        print(Fore.CYAN + f"  [{clave}] " + Style.RESET_ALL + texto)
    claves = [clave for clave, _ in opciones]
    while True:
        eleccion = input(Fore.WHITE + Style.BRIGHT + "Seleccione una opción: " + Style.RESET_ALL).strip()
        if eleccion in claves:
            return eleccion
        error("Opción inválida.")


def ejecutar(accion: Callable[[], None]) -> None:
    """Ejecuta una acción del menú capturando errores previsibles."""
    info("Puede escribir 'x' en cualquier pregunta para cancelar.")
    try:
        accion()
    except OperacionCancelada:
        advertencia("Operación cancelada por el usuario.")
    except ErrorValidacion as exc:
        error(str(exc))
    except ErrorPersistencia as exc:
        error(f"Problema con los archivos de datos: {exc}")
    pausar()


def ciclo_menu(nombre: str, opciones: list[tuple[str, str]], acciones: dict[str, Callable[[], None]]) -> None:
    """Repite un submenú hasta que el usuario elige '0' (volver)."""
    while True:
        eleccion = menu(nombre, opciones)
        if eleccion == "0":
            return
        ejecutar(acciones[eleccion])
