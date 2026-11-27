"""Validaciones de entrada y normalización de datos.

Cada función ``validar_*`` devuelve el valor ya normalizado o lanza
``ErrorValidacion`` con un mensaje claro para el usuario.
"""

import re
import unicodedata
from datetime import date, datetime


class ErrorValidacion(ValueError):
    """Dato inválido o regla de negocio no cumplida."""


_PATRON_RUT = re.compile(r"^(\d{7,8})-([\dK])$")
_PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' -]{2,40}$")
_PATRON_EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
_PATRON_TELEFONO = re.compile(r"^\+?\d{8,12}$")
_PATRON_PATENTE = re.compile(r"^([A-Z]{2}\d{4}|[A-Z]{4}\d{2})$")


def normalizar(texto: str) -> str:
    """Pasa a minúsculas y quita tildes (para comparar y ordenar alfabéticamente)."""
    descompuesto = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def calcular_dv(cuerpo: str) -> str:
    """Calcula el dígito verificador de un RUT chileno (módulo 11)."""
    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador = multiplicador + 1 if multiplicador < 7 else 2
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def validar_rut(rut: str) -> str:
    """Valida formato y dígito verificador. Devuelve el RUT como 12345678-9."""
    limpio = rut.replace(".", "").replace(" ", "").upper()
    if "-" not in limpio and len(limpio) >= 8:
        limpio = f"{limpio[:-1]}-{limpio[-1]}"
    coincidencia = _PATRON_RUT.match(limpio)
    if not coincidencia:
        raise ErrorValidacion("RUT con formato inválido. Ejemplo válido: 12345678-5")
    cuerpo, dv = coincidencia.groups()
    if calcular_dv(cuerpo) != dv:
        raise ErrorValidacion("RUT inválido: el dígito verificador no corresponde.")
    return f"{int(cuerpo)}-{dv}"


def validar_nombre(texto: str, campo: str) -> str:
    """Valida nombres y apellidos (solo letras, espacios, guion y apóstrofo)."""
    limpio = " ".join(texto.split())
    if not limpio:
        raise ErrorValidacion(f"El campo '{campo}' es obligatorio.")
    if not _PATRON_NOMBRE.match(limpio):
        raise ErrorValidacion(f"'{campo}' solo admite letras y debe tener entre 2 y 40 caracteres.")
    return limpio.title()


def validar_contacto(texto: str) -> str:
    """Acepta un correo electrónico o un teléfono de 8 a 12 dígitos."""
    limpio = texto.strip()
    if not limpio:
        raise ErrorValidacion("El contacto es obligatorio (correo o teléfono).")
    if _PATRON_EMAIL.match(limpio):
        return limpio.lower()
    telefono = limpio.replace(" ", "").replace("-", "")
    if _PATRON_TELEFONO.match(telefono):
        return telefono
    raise ErrorValidacion("Contacto inválido: ingrese un correo o un teléfono (ej: +56912345678).")


def validar_patente(patente: str) -> str:
    """Valida patentes chilenas: antigua AA1234 o nueva BBBB12."""
    limpio = patente.upper().replace("-", "").replace(" ", "").replace(".", "").replace("·", "")
    if not _PATRON_PATENTE.match(limpio):
        raise ErrorValidacion("Patente inválida. Formatos aceptados: AB1234 o BCDF12.")
    return limpio


def validar_entero(texto: str, campo: str, minimo: int | None = None, maximo: int | None = None) -> int:
    """Convierte a entero y verifica el rango permitido."""
    try:
        valor = int(str(texto).strip())
    except ValueError as exc:
        raise ErrorValidacion(f"'{campo}' debe ser un número entero.") from exc
    if minimo is not None and valor < minimo:
        raise ErrorValidacion(f"'{campo}' debe ser mayor o igual a {minimo}.")
    if maximo is not None and valor > maximo:
        raise ErrorValidacion(f"'{campo}' debe ser menor o igual a {maximo}.")
    return valor


def validar_fecha(texto: str, permitir_pasado: bool = False) -> str:
    """Valida una fecha AAAA-MM-DD. Por defecto no acepta fechas pasadas."""
    try:
        fecha = datetime.strptime(texto.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ErrorValidacion("Fecha inválida. Use el formato AAAA-MM-DD (ej: 2026-12-15).") from exc
    if not permitir_pasado and fecha < date.today():
        raise ErrorValidacion("La fecha del viaje no puede ser anterior a hoy.")
    return fecha.isoformat()


def validar_hora(texto: str) -> str:
    """Valida una hora HH:MM en formato 24 horas."""
    try:
        hora = datetime.strptime(texto.strip(), "%H:%M")
    except ValueError as exc:
        raise ErrorValidacion("Hora inválida. Use el formato HH:MM de 24 horas (ej: 08:30).") from exc
    return hora.strftime("%H:%M")


def minutos_del_dia(hora: str) -> int:
    """Convierte 'HH:MM' en minutos transcurridos desde las 00:00."""
    horas, minutos = hora.split(":")
    return int(horas) * 60 + int(minutos)
