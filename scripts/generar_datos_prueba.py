"""Regenera la carpeta datos/ con registros de prueba coherentes.

Usa las mismas funciones del sistema (con todas sus validaciones), por lo que los
datos resultantes respetan las reglas de negocio. Ejecutar desde la raíz:

    python scripts/generar_datos_prueba.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from rutasur import buses, ciudades, clientes, pasajes, viajes  # noqa: E402
from rutasur import persistencia as db  # noqa: E402
from rutasur.validaciones import calcular_dv  # noqa: E402


def rut(cuerpo: int) -> str:
    """Arma un RUT válido a partir de su cuerpo numérico."""
    return f"{cuerpo}-{calcular_dv(str(cuerpo))}"


def generar() -> None:
    """Borra los datos actuales y crea el escenario de prueba."""
    db.configurar_directorio(RAIZ / "datos")
    db.asegurar_directorio()
    for entidad in db.ESQUEMAS:
        db.guardar(entidad, [])
    ciudades.inicializar_ciudades()

    personas = [
        (19876543, "Valentina Andrea", "Soto", "Muñoz", "valentina.soto@mail.cl"),
        (20123456, "Matías Ignacio", "Rojas", "Pérez", "+56911112222"),
        (18765432, "Camila Fernanda", "Soto", "Araya", "camila.soto@mail.cl"),
        (17654321, "José Tomás", "Álvarez", "Contreras", "+56933334444"),
        (16543210, "Francisca", "Muñoz", "Vega", "fran.munoz@mail.cl"),
        (21098765, "Diego Alonso", "Fuentes", "Rojas", "+56955556666"),
        (15432109, "Antonia", "Herrera", "Castro", "antonia.h@mail.cl"),
        (20987654, "Benjamín", "Navarro", "Lagos", "+56977778888"),
    ]
    for cuerpo, nombres, paterno, materno, contacto in personas:
        clientes.registrar_cliente(rut(cuerpo), nombres, paterno, materno, contacto)

    buses.registrar_bus("ABCD12", 40)
    buses.registrar_bus("BCDF34", 44)
    buses.registrar_bus("KL1234", 20)
    buses.cambiar_estado(3, buses.ESTADO_NO_DISPONIBLE)

    # Ciudades: 1 Concepción, 2 Chillán, 3 Linares, 4 Talca, 5 Rancagua, 6 Santiago
    viajes.programar_viaje(1, "2026-12-15", "08:00", 1, 6, 10000, permitir_pasado=True)
    viajes.programar_viaje(2, "2026-12-15", "09:30", 6, 1, 12000, permitir_pasado=True)
    viajes.programar_viaje(1, "2026-12-20", "15:00", 1, 6, 10000, permitir_pasado=True)

    # Viaje 1 (Concepción -> Santiago): asiento 12 reutilizado en 3 tramos consecutivos
    pasajes.vender_pasaje(1, 1, 1, 2, 12)   # Concepción -> Chillán
    pasajes.vender_pasaje(2, 1, 2, 4, 12)   # Chillán -> Talca
    pasajes.vender_pasaje(3, 1, 4, 6, 12)   # Talca -> Santiago
    pasajes.vender_pasaje(4, 1, 1, 6, 5)    # Concepción -> Santiago
    pasajes.vender_pasaje(5, 1, 3, 5, 6)    # Linares -> Rancagua (sube en ciudad intermedia)
    p_anulado = pasajes.vender_pasaje(6, 1, 2, 6, 7)  # Chillán -> Santiago (se anulará)
    pasajes.anular_pasaje(int(p_anulado["id_pasaje"]))
    pasajes.vender_pasaje(7, 1, 1, 3, 7)    # Concepción -> Linares: posible solo porque el anterior se anuló
    pasajes.vender_pasaje(8, 1, 1, 4, 1)    # Concepción -> Talca

    # Viaje 2 (Santiago -> Concepción): asiento 3 reutilizado
    pasajes.vender_pasaje(1, 2, 6, 5, 3)    # Santiago -> Rancagua
    pasajes.vender_pasaje(2, 2, 5, 1, 3)    # Rancagua -> Concepción
    pasajes.vender_pasaje(5, 2, 4, 3, 10)   # Talca -> Linares
    pasajes.vender_pasaje(3, 2, 6, 1, 20)   # Santiago -> Concepción

    print("Datos de prueba generados en", RAIZ / "datos")


if __name__ == "__main__":
    generar()
