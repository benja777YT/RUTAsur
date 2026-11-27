"""Persistencia en archivos CSV relacionados por identificadores.

Cada entidad (clientes, buses, ciudades, viajes, pasajes) se guarda en su
propio archivo CSV dentro de la carpeta ``datos/``. Las relaciones entre
entidades se hacen solo mediante IDs (como claves foráneas), sin duplicar
datos de otras entidades.

Reglas que se cumplen aquí:
- Si un archivo no existe o está vacío, se trata como una tabla sin registros.
- Las filas incompletas o con IDs/números no enteros se omiten (y se cuentan)
  para que el programa no termine de forma inesperada.
- La escritura es atómica: se escribe un archivo temporal y luego se reemplaza
  el original, así un corte a mitad de escritura no deja el CSV dañado.
- Los IDs son autoincrementales (máximo + 1), por lo que cada archivo queda
  siempre ordenado ascendentemente por su ID. Esa invariante es la que permite
  usar búsqueda binaria por ID en el resto del sistema.
"""

import csv
import os
import tempfile
from pathlib import Path

Registro = dict[str, str]

DIR_DATOS: Path = Path(__file__).resolve().parent.parent / "datos"

ESQUEMAS: dict[str, list[str]] = {
    "clientes": ["id_cliente", "rut", "nombres", "apellido_paterno", "apellido_materno", "contacto"],
    "buses": ["id_bus", "patente", "capacidad", "estado"],
    "ciudades": ["id_ciudad", "nombre", "posicion"],
    "viajes": ["id_viaje", "id_bus", "fecha", "hora", "id_origen", "id_destino", "tarifa_base"],
    "pasajes": ["id_pasaje", "id_viaje", "id_cliente", "id_origen", "id_destino", "asiento", "valor", "estado"],
}

CAMPOS_ENTEROS: dict[str, list[str]] = {
    "clientes": ["id_cliente"],
    "buses": ["id_bus", "capacidad"],
    "ciudades": ["id_ciudad", "posicion"],
    "viajes": ["id_viaje", "id_bus", "id_origen", "id_destino", "tarifa_base"],
    "pasajes": ["id_pasaje", "id_viaje", "id_cliente", "id_origen", "id_destino", "asiento", "valor"],
}

_filas_omitidas: dict[str, int] = {}


class ErrorPersistencia(Exception):
    """Error al leer o escribir un archivo de datos."""


def configurar_directorio(ruta: Path | str) -> None:
    """Cambia la carpeta de datos (se usa en las pruebas automáticas)."""
    global DIR_DATOS
    DIR_DATOS = Path(ruta)


def asegurar_directorio() -> None:
    """Crea la carpeta de datos si no existe."""
    try:
        DIR_DATOS.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ErrorPersistencia(f"No se pudo crear la carpeta de datos '{DIR_DATOS}': {exc}") from exc


def ruta_archivo(entidad: str) -> Path:
    """Devuelve la ruta del CSV de una entidad."""
    if entidad not in ESQUEMAS:
        raise ErrorPersistencia(f"Entidad desconocida: {entidad}")
    return DIR_DATOS / f"{entidad}.csv"


def _fila_valida(entidad: str, fila: dict[str, str | None]) -> bool:
    """Indica si una fila tiene todos los campos y sus enteros son convertibles."""
    for campo in ESQUEMAS[entidad]:
        valor = fila.get(campo)
        if valor is None or valor.strip() == "":
            return False
    for campo in CAMPOS_ENTEROS[entidad]:
        try:
            int(str(fila[campo]).strip())
        except ValueError:
            return False
    return True


def leer(entidad: str) -> list[Registro]:
    """Lee todos los registros válidos de una entidad.

    Un archivo inexistente o vacío devuelve una lista vacía.
    """
    ruta = ruta_archivo(entidad)
    _filas_omitidas[entidad] = 0
    if not ruta.exists():
        return []
    campos = ESQUEMAS[entidad]
    try:
        with open(ruta, newline="", encoding="utf-8") as archivo:
            lector = csv.DictReader(archivo)
            if lector.fieldnames is None:  # archivo vacío
                return []
            faltantes = [c for c in campos if c not in lector.fieldnames]
            if faltantes:
                raise ErrorPersistencia(
                    f"El archivo {ruta.name} no tiene las columnas: {', '.join(faltantes)}"
                )
            registros: list[Registro] = []
            for fila in lector:
                if _fila_valida(entidad, fila):
                    registros.append({c: str(fila[c]).strip() for c in campos})
                else:
                    _filas_omitidas[entidad] += 1
            return registros
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        raise ErrorPersistencia(f"No se pudo leer {ruta.name}: {exc}") from exc


def guardar(entidad: str, registros: list[Registro]) -> None:
    """Sobrescribe el archivo de una entidad de forma atómica."""
    asegurar_directorio()
    ruta = ruta_archivo(entidad)
    campos = ESQUEMAS[entidad]
    descriptor, temporal = tempfile.mkstemp(dir=DIR_DATOS, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", newline="", encoding="utf-8") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=campos)
            escritor.writeheader()
            for registro in registros:
                escritor.writerow({c: registro[c] for c in campos})
        os.replace(temporal, ruta)
    except (OSError, csv.Error, KeyError) as exc:
        if os.path.exists(temporal):
            os.remove(temporal)
        raise ErrorPersistencia(f"No se pudo guardar {ruta.name}: {exc}") from exc


def agregar(entidad: str, registro: Registro) -> None:
    """Agrega un registro al final del archivo de la entidad."""
    registros = leer(entidad)
    registros.append(registro)
    guardar(entidad, registros)


def siguiente_id(registros: list[Registro], campo_id: str) -> int:
    """Genera el siguiente ID autoincremental (máximo actual + 1)."""
    mayor = 0
    for registro in registros:
        mayor = max(mayor, int(registro[campo_id]))
    return mayor + 1


def filas_omitidas(entidad: str) -> int:
    """Cantidad de filas inválidas omitidas en la última lectura de la entidad."""
    return _filas_omitidas.get(entidad, 0)
