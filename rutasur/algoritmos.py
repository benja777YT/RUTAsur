from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


def _mezclar(izquierda: list[T], derecha: list[T], clave: Callable[[T], Any]) -> list[T]:
    resultado: list[T] = []
    i = 0
    j = 0
    while i < len(izquierda) and j < len(derecha):
        # "<=" mantiene la estabilidad: ante empate, primero el de la izquierda.
        if clave(izquierda[i]) <= clave(derecha[j]):
            resultado.append(izquierda[i])
            i += 1
        else:
            resultado.append(derecha[j])
            j += 1
    while i < len(izquierda):
        resultado.append(izquierda[i])
        i += 1
    while j < len(derecha):
        resultado.append(derecha[j])
        j += 1
    return resultado


def merge_sort(elementos: list[T], clave: Callable[[T], Any]) -> list[T]:
    if len(elementos) <= 1:
        return list(elementos)
    medio = len(elementos) // 2
    izquierda = merge_sort(elementos[:medio], clave)
    derecha = merge_sort(elementos[medio:], clave)
    return _mezclar(izquierda, derecha, clave)


def busqueda_binaria(elementos: list[T], objetivo: Any, clave: Callable[[T], Any]) -> int:
    inicio = 0
    fin = len(elementos) - 1
    while inicio <= fin:
        medio = (inicio + fin) // 2
        valor = clave(elementos[medio])
        if valor == objetivo:
            return medio
        if valor < objetivo:
            inicio = medio + 1
        else:
            fin = medio - 1
    return -1


def busqueda_secuencial(elementos: list[T], condicion: Callable[[T], bool]) -> list[T]:
    encontrados: list[T] = []
    for elemento in elementos:
        if condicion(elemento):
            encontrados.append(elemento)
    return encontrados
