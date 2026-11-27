"""Estructuras de datos y algoritmos implementados por el grupo.

1. Merge Sort (ordenamiento por mezcla)
   - Se usa para ordenar la nómina de pasajeros (por apellido, nombre o asiento)
     y para construir el índice de clientes por RUT.
   - Complejidad O(n log n) en el peor caso y es ESTABLE: si dos elementos tienen
     la misma clave, conservan su orden relativo. Eso permite desempates
     predecibles mediante claves compuestas (tuplas).
   - Devuelve una lista NUEVA, por lo que nunca altera el orden persistido.

2. Búsqueda binaria
   - Se usa para buscar clientes, buses, viajes y pasajes por ID (los archivos
     quedan ordenados por ID porque los IDs son autoincrementales) y para buscar
     clientes por RUT sobre el índice ordenado con Merge Sort.
   - Complejidad O(log n) frente a O(n) de recorrer toda la lista.

3. Búsqueda secuencial
   - Se usa para la búsqueda de clientes por coincidencia parcial de nombre o
     apellido, donde no existe un orden que permita búsqueda binaria.

No se usan sort(), sorted() ni bisect.
"""

from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


def _mezclar(izquierda: list[T], derecha: list[T], clave: Callable[[T], Any]) -> list[T]:
    """Mezcla dos listas ya ordenadas en una sola lista ordenada."""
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
    """Ordena ascendentemente según ``clave`` y devuelve una lista nueva."""
    if len(elementos) <= 1:
        return list(elementos)
    medio = len(elementos) // 2
    izquierda = merge_sort(elementos[:medio], clave)
    derecha = merge_sort(elementos[medio:], clave)
    return _mezclar(izquierda, derecha, clave)


def busqueda_binaria(elementos: list[T], objetivo: Any, clave: Callable[[T], Any]) -> int:
    """Devuelve el índice del elemento cuya clave es ``objetivo`` o -1.

    Requiere que ``elementos`` esté ordenado ascendentemente por ``clave``.
    """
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
    """Recorre la lista y devuelve todos los elementos que cumplen la condición."""
    encontrados: list[T] = []
    for elemento in elementos:
        if condicion(elemento):
            encontrados.append(elemento)
    return encontrados
