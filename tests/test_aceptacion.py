"""Pruebas mínimas de aceptación (sección 8 de la evaluación).

Ejecutar desde la raíz del proyecto:

    python -m unittest -v

Cada prueba trabaja en una carpeta temporal, así los datos reales de datos/
no se modifican.
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from rutasur import algoritmos, buses, ciudades, clientes, pasajes, reportes, tramos, viajes  # noqa: E402
from rutasur import persistencia as db  # noqa: E402
from rutasur.validaciones import ErrorValidacion, calcular_dv  # noqa: E402

# IDs de ciudad: 1 Concepción, 2 Chillán, 3 Linares, 4 Talca, 5 Rancagua, 6 Santiago
CONCE, CHILLAN, LINARES, TALCA, RANCAGUA, SANTIAGO = 1, 2, 3, 4, 5, 6
FECHA = (date.today() + timedelta(days=10)).isoformat()


def rut(cuerpo: int) -> str:
    """RUT válido a partir del cuerpo."""
    return f"{cuerpo}-{calcular_dv(str(cuerpo))}"


class BaseRutaSur(unittest.TestCase):
    """Prepara una carpeta temporal con clientes, un bus y dos viajes."""

    def setUp(self) -> None:
        self.carpeta = Path(tempfile.mkdtemp(prefix="rutasur_test_"))
        db.configurar_directorio(self.carpeta)
        ciudades.inicializar_ciudades()
        clientes.registrar_cliente(rut(19876543), "Valentina", "Soto", "Muñoz", "vale@mail.cl")
        clientes.registrar_cliente(rut(20123456), "Matías", "Rojas", "Pérez", "+56911112222")
        clientes.registrar_cliente(rut(18765432), "Camila", "Soto", "Araya", "cami@mail.cl")
        clientes.registrar_cliente(rut(17654321), "José", "Álvarez", "Contreras", "+56933334444")
        buses.registrar_bus("ABCD12", 40)
        viajes.programar_viaje(1, FECHA, "08:00", CONCE, SANTIAGO, 10000)   # viaje 1, sur -> norte
        buses.registrar_bus("BCDF34", 40)
        viajes.programar_viaje(2, FECHA, "08:00", SANTIAGO, CONCE, 10000)   # viaje 2, norte -> sur

    def tearDown(self) -> None:
        shutil.rmtree(self.carpeta, ignore_errors=True)


class TestRegistros(BaseRutaSur):
    def test_01_cliente_duplicado_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            clientes.registrar_cliente("19.876.543-0", "Otra", "Persona", "Igual", "otra@mail.cl")
        self.assertEqual(len(clientes.listar_clientes()), 4)

    def test_01_patente_duplicada_rechazada(self) -> None:
        with self.assertRaises(ErrorValidacion):
            buses.registrar_bus("abcd-12", 30)
        self.assertEqual(len(buses.listar_buses()), 2)

    def test_01_rut_invalido_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            clientes.registrar_cliente("12345678-0", "Ana", "Pérez", "Soto", "ana@mail.cl")

    def test_02_capacidad_invalida_rechazada(self) -> None:
        for capacidad in (0, -5, "abc", "4.5"):
            with self.assertRaises(ErrorValidacion):
                buses.registrar_bus("ZZZZ99", capacidad)

    def test_02_asiento_invalido_rechazado(self) -> None:
        for asiento in (0, 41, -1, "abc"):
            with self.assertRaises(ErrorValidacion):
                pasajes.vender_pasaje(1, 1, CONCE, SANTIAGO, asiento)

    def test_viaje_solo_entre_extremos(self) -> None:
        with self.assertRaises(ErrorValidacion):
            viajes.programar_viaje(1, FECHA, "20:00", CHILLAN, SANTIAGO, 10000)

    def test_bus_ya_asignado_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            viajes.programar_viaje(1, FECHA, "10:00", CONCE, SANTIAGO, 10000)


class TestTarifas(BaseRutaSur):
    def test_03_concepcion_santiago_100(self) -> None:
        pasaje = pasajes.vender_pasaje(1, 1, CONCE, SANTIAGO, 1)
        self.assertEqual(int(pasaje["valor"]), 10000)

    def test_04_chillan_santiago_90(self) -> None:
        pasaje = pasajes.vender_pasaje(1, 1, CHILLAN, SANTIAGO, 2)
        self.assertEqual(int(pasaje["valor"]), 9000)

    def test_05_santiago_rancagua_60(self) -> None:
        pasaje = pasajes.vender_pasaje(1, 2, SANTIAGO, RANCAGUA, 3)
        self.assertEqual(int(pasaje["valor"]), 6000)

    def test_tabla_de_la_pauta(self) -> None:
        casos = [(0, 5, 10000), (1, 5, 9000), (5, 4, 6000), (0, 3, 8000), (1, 3, 7000), (3, 2, 6000)]
        for origen, destino, esperado in casos:
            self.assertEqual(tramos.calcular_tarifa(10000, origen, destino), esperado)

    def test_tarifa_base_configurable(self) -> None:
        self.assertEqual(tramos.calcular_tarifa(12000, 1, 5), 10800)

    def test_06_origen_igual_destino_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            pasajes.vender_pasaje(1, 1, TALCA, TALCA, 4)

    def test_tramo_contra_sentido_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            pasajes.vender_pasaje(1, 1, TALCA, CHILLAN, 4)   # viaje 1 va al norte


class TestAsientos(BaseRutaSur):
    def test_07_asiento_superpuesto_rechazado(self) -> None:
        pasajes.vender_pasaje(1, 1, CHILLAN, TALCA, 12)
        with self.assertRaises(ErrorValidacion):
            pasajes.vender_pasaje(2, 1, LINARES, RANCAGUA, 12)

    def test_08_asiento_reutilizado_consecutivo(self) -> None:
        pasajes.vender_pasaje(1, 1, CONCE, CHILLAN, 12)
        pasajes.vender_pasaje(2, 1, CHILLAN, TALCA, 12)
        pasajes.vender_pasaje(3, 1, TALCA, SANTIAGO, 12)
        self.assertEqual(len(pasajes.pasajes_de_viaje(1, solo_vigentes=True)), 3)

    def test_08_reutilizacion_en_sentido_norte_sur(self) -> None:
        pasajes.vender_pasaje(1, 2, SANTIAGO, RANCAGUA, 5)
        pasajes.vender_pasaje(2, 2, RANCAGUA, CONCE, 5)
        with self.assertRaises(ErrorValidacion):
            pasajes.vender_pasaje(3, 2, TALCA, LINARES, 5)

    def test_09_anulacion_libera_solo_ese_tramo(self) -> None:
        p1 = pasajes.vender_pasaje(1, 1, CONCE, CHILLAN, 12)
        pasajes.vender_pasaje(2, 1, CHILLAN, SANTIAGO, 12)
        pasajes.anular_pasaje(int(p1["id_pasaje"]))
        nuevo = pasajes.vender_pasaje(3, 1, CONCE, CHILLAN, 12)      # tramo liberado
        self.assertEqual(nuevo["estado"], pasajes.ESTADO_VIGENTE)
        with self.assertRaises(ErrorValidacion):
            pasajes.vender_pasaje(4, 1, TALCA, RANCAGUA, 12)       # sigue ocupado por el pasaje 2
        self.assertEqual(pasajes.buscar_por_id(2)["estado"], pasajes.ESTADO_VIGENTE)

    def test_10_anulacion_repetida_rechazada(self) -> None:
        p1 = pasajes.vender_pasaje(1, 1, CONCE, SANTIAGO, 1)
        pasajes.anular_pasaje(int(p1["id_pasaje"]))
        with self.assertRaises(ErrorValidacion):
            pasajes.anular_pasaje(int(p1["id_pasaje"]))

    def test_anular_inexistente_rechazado(self) -> None:
        with self.assertRaises(ErrorValidacion):
            pasajes.anular_pasaje(999)


class TestNominaYReportes(BaseRutaSur):
    def _vender_escenario(self) -> None:
        pasajes.vender_pasaje(1, 1, CONCE, CHILLAN, 12)      # Soto Muñoz Valentina
        pasajes.vender_pasaje(2, 1, CHILLAN, SANTIAGO, 12)   # Rojas Pérez Matías
        pasajes.vender_pasaje(3, 1, LINARES, RANCAGUA, 3)    # Soto Araya Camila
        pasajes.vender_pasaje(4, 1, CONCE, SANTIAGO, 7)      # Álvarez Contreras José

    def test_11_nomina_por_apellido(self) -> None:
        self._vender_escenario()
        nomina = reportes.ordenar_nomina(reportes.construir_nomina(1), "a")
        apellidos = [(f["apellido_paterno"], f["apellido_materno"]) for f in nomina]
        self.assertEqual(apellidos, [("Álvarez", "Contreras"), ("Rojas", "Pérez"), ("Soto", "Araya"), ("Soto", "Muñoz")])

    def test_11_nomina_por_nombre(self) -> None:
        self._vender_escenario()
        nomina = reportes.ordenar_nomina(reportes.construir_nomina(1), "b")
        self.assertEqual([f["nombres"] for f in nomina], ["Camila", "José", "Matías", "Valentina"])

    def test_11_nomina_por_asiento_y_destino_visible(self) -> None:
        self._vender_escenario()
        nomina = reportes.ordenar_nomina(reportes.construir_nomina(1), "c")
        self.assertEqual([f["asiento"] for f in nomina], [3, 7, 12, 12])
        self.assertEqual(nomina[0]["embarque"], "Linares")      # sube en ciudad intermedia
        self.assertEqual(nomina[0]["destino"], "Rancagua")

    def test_12_asiento_repetido_diferenciado(self) -> None:
        self._vender_escenario()
        nomina = reportes.ordenar_nomina(reportes.construir_nomina(1), "c")
        asiento_12 = [f for f in nomina if f["asiento"] == 12]
        self.assertEqual(len(asiento_12), 2)
        self.assertEqual([(f["embarque"], f["destino"]) for f in asiento_12],
                         [("Concepción", "Chillán"), ("Chillán", "Santiago")])
        self.assertNotEqual(asiento_12[0]["nombres"], asiento_12[1]["nombres"])

    def test_ordenar_no_altera_archivo(self) -> None:
        self._vender_escenario()
        antes = (self.carpeta / "pasajes.csv").read_text(encoding="utf-8")
        reportes.ordenar_nomina(reportes.construir_nomina(1), "a")
        self.assertEqual(antes, (self.carpeta / "pasajes.csv").read_text(encoding="utf-8"))

    def test_nomina_excluye_anulados(self) -> None:
        self._vender_escenario()
        pasajes.anular_pasaje(4)
        self.assertEqual(len(reportes.construir_nomina(1)), 3)

    def test_13_recaudacion_excluye_anulados(self) -> None:
        self._vender_escenario()          # 6.000 + 9.000 + 7.000 + 10.000 = 32.000
        self.assertEqual(reportes.recaudacion(1)[0], 32000)
        pasajes.anular_pasaje(4)          # anula el de 10.000
        monto, vigentes, monto_anulado, anulados = reportes.recaudacion(1)
        self.assertEqual((monto, vigentes, monto_anulado, anulados), (22000, 3, 10000, 1))

    def test_ocupacion_por_tramo(self) -> None:
        self._vender_escenario()
        viaje = viajes.buscar_por_id(1)
        ocupacion = pasajes.ocupacion_tramo(viaje, 0, 1)    # Concepción -> Chillán
        self.assertIsNotNone(ocupacion[12])
        self.assertIsNone(ocupacion[3])                     # Camila sube recién en Linares
        self.assertIsNotNone(ocupacion[7])


class TestPersistencia(BaseRutaSur):
    def test_14_reinicio_conserva_datos_y_estados(self) -> None:
        p1 = pasajes.vender_pasaje(1, 1, CHILLAN, TALCA, 12)
        pasajes.vender_pasaje(2, 1, CONCE, SANTIAGO, 1)
        pasajes.anular_pasaje(int(p1["id_pasaje"]))
        pasajes.vender_pasaje(3, 1, CHILLAN, TALCA, 15)
        # Se lanza un proceso de Python NUEVO (equivalente a reiniciar la aplicación)
        codigo = (
            "import sys; sys.path.insert(0, sys.argv[1]);"
            "from rutasur import persistencia as db, pasajes, reportes;"
            "from rutasur.validaciones import ErrorValidacion;"
            "db.configurar_directorio(sys.argv[2]);"
            "print(pasajes.buscar_por_id(1)['estado'], pasajes.buscar_por_id(2)['estado']);"
            "print(reportes.recaudacion(1)[0]);"
            "\ntry:\n    pasajes.vender_pasaje(4, 1, 3, 5, 15)\n    print('VENDIDO')\n"
            "except ErrorValidacion:\n    print('RECHAZADO')\n"
        )
        salida = subprocess.run(
            [sys.executable, "-c", codigo, str(RAIZ), str(self.carpeta)],
            capture_output=True, text=True, check=True,
        ).stdout.split()
        self.assertEqual(salida, ["anulado", "vigente", "17000", "RECHAZADO"])

    def test_archivos_inexistentes_o_vacios(self) -> None:
        vacia = Path(tempfile.mkdtemp(prefix="rutasur_vacia_"))
        try:
            db.configurar_directorio(vacia)
            self.assertEqual(clientes.listar_clientes(), [])
            (vacia / "pasajes.csv").write_text("", encoding="utf-8")
            self.assertEqual(pasajes.listar_pasajes(), [])
        finally:
            shutil.rmtree(vacia, ignore_errors=True)

    def test_filas_corruptas_se_omiten(self) -> None:
        with open(self.carpeta / "clientes.csv", "a", encoding="utf-8") as archivo:
            archivo.write("abc,1-9,Sin,Id,Valido,x@x.cl\n5,incompleto\n")
        self.assertEqual(len(clientes.listar_clientes()), 4)
        self.assertEqual(db.filas_omitidas("clientes"), 2)


class TestAlgoritmos(unittest.TestCase):
    def test_merge_sort_ordena_y_es_estable(self) -> None:
        datos = [(3, "a"), (1, "b"), (3, "c"), (2, "d"), (1, "e")]

        def primera(par: tuple[int, str]) -> int:
            return par[0]

        self.assertEqual(algoritmos.merge_sort(datos, primera), [(1, "b"), (1, "e"), (2, "d"), (3, "a"), (3, "c")])
        self.assertEqual(datos[0], (3, "a"))  # la lista original no cambia

    def test_busqueda_binaria(self) -> None:
        numeros = [1, 4, 7, 9, 15, 22]

        def identidad(n: int) -> int:
            return n

        self.assertEqual(algoritmos.busqueda_binaria(numeros, 9, identidad), 3)
        self.assertEqual(algoritmos.busqueda_binaria(numeros, 8, identidad), -1)
        self.assertEqual(algoritmos.busqueda_binaria([], 8, identidad), -1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
