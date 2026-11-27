# RutaSur Transportes · Sistema de Gestión de Pasajes Interurbanos

Aplicación de consola en Python para administrar clientes, buses, viajes y pasajes
entre Concepción y Santiago (con paradas intermedias), con **reutilización de asientos
por tramo**, cálculo automático de tarifas, anulaciones, nóminas ordenadas y reportes.
Los datos se guardan en archivos CSV relacionados por IDs, sin motor de base de datos.

**Asignatura:** Estructuras de Datos · UTFSM
**Evaluación:** Evaluación integradora

## Integrantes

| Nombre | GitHub |
|---|---|
| Benjamín Durán Silva | [@benja777YT](https://github.com/benja777YT) |

## Requisitos

- Python 3.10 o superior
- Biblioteca `colorama` (incluida en `requirements.txt`)

## Instalación

```bash
git clone https://github.com/benja777YT/RUTAsur.git
cd RUTAsur
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
python main.py
```

En cualquier pregunta se puede escribir `x` para cancelar la operación en curso.
El menú se repite hasta elegir **0 · Salir**.

Otros comandos útiles:

```bash
python -m unittest -v                  # ejecuta las pruebas de aceptación
python scripts/generar_datos_prueba.py # restablece datos/ con el escenario de prueba
```

## Organización del proyecto

```
RUTAsur/
├── main.py                     # Menú principal (punto de entrada)
├── requirements.txt            # colorama
├── rutasur/
│   ├── persistencia.py         # Lectura/escritura CSV, IDs autoincrementales, escritura atómica
│   ├── validaciones.py         # RUT (módulo 11), nombres, contacto, patente, fecha, hora, enteros
│   ├── ui.py                   # Interfaz de consola con colorama (títulos, tablas, mensajes, entradas)
│   ├── algoritmos.py           # Merge Sort, búsqueda binaria y búsqueda secuencial
│   ├── tramos.py               # Reglas de tarifa, sentido del viaje y superposición de tramos
│   ├── ciudades.py             # RF03 · Catálogo de ciudades
│   ├── clientes.py             # RF01 · Clientes
│   ├── buses.py                # RF02 · Buses
│   ├── viajes.py               # RF04 · Viajes
│   ├── pasajes.py              # RF05, RF06, RF07 · Venta, reutilización de asientos, anulación
│   └── reportes.py             # RF08, RF09 · Nómina ordenada, recaudación, ocupación, listados
├── datos/                      # Archivos CSV persistentes (con registros de prueba)
├── tests/test_aceptacion.py    # Pruebas de aceptación (unittest)
├── scripts/generar_datos_prueba.py
└── evidencia/                  # Resultados de pruebas y sesión de consola
```

Cada módulo de entidad separa la **lógica de negocio** (funciones que validan y guardan,
y que lanzan `ErrorValidacion` si algo no se cumple) de las **funciones de consola**
(las que piden datos y muestran tablas). Así las reglas se prueban sin teclado.

## Persistencia y relaciones entre archivos

| Archivo | Campos | Relaciones |
|---|---|---|
| `clientes.csv` | id_cliente, rut, nombres, apellido_paterno, apellido_materno, contacto | — |
| `buses.csv` | id_bus, patente, capacidad, estado | — |
| `ciudades.csv` | id_ciudad, nombre, posicion | — |
| `viajes.csv` | id_viaje, id_bus, fecha, hora, id_origen, id_destino, tarifa_base | id_bus → buses, id_origen/id_destino → ciudades |
| `pasajes.csv` | id_pasaje, id_viaje, id_cliente, id_origen, id_destino, asiento, valor, estado | id_viaje → viajes, id_cliente → clientes, id_origen/id_destino → ciudades |

- Ningún archivo copia datos de otro: la nómina se arma **cruzando** pasajes y clientes por ID.
- Si un archivo no existe o está vacío, se trata como tabla vacía (sin errores).
- Filas incompletas o con números inválidos se omiten y se avisa al iniciar.
- La escritura es **atómica** (archivo temporal + reemplazo), para no dañar el CSV si el programa se corta.
- El estado de los pasajes (`vigente` / `anulado`) se conserva tras reiniciar.

## Reglas de negocio principales

**Tarifa.** `valor = base − 10% de la base × segmentos no usados` (descuento acumulativo).
Se calcula con las posiciones de las ciudades, sin tabla de combinaciones, y no depende del sentido.
Ej.: con base $10.000, Chillán–Santiago usa 4 de 5 segmentos → $9.000.

**Sentido.** Los viajes solo se programan Concepción→Santiago o Santiago→Concepción. Un pasaje
debe ir en el mismo sentido del viaje (en un viaje al norte no se vende Talca→Chillán).

**Reutilización de asientos (RF06).** Cada tramo se trata como el intervalo `[menor, mayor)`
de posiciones. Dos tramos se superponen si `inicioA < finB` y `inicioB < finA`.
Por eso quien baja en Chillán (`[0,1)`) libera el asiento para quien sube en Chillán (`[1,3)`).
Solo se comparan pasajes **vigentes** del mismo viaje y asiento, leídos desde el archivo.

**Anulación (RF07).** Cambia el estado a `anulado` (no borra el registro). Ese pasaje deja de
contar en ocupación, nómina y recaudación; las demás ventas no se tocan. Anular dos veces se rechaza.

**Otras validaciones.** RUT con dígito verificador, RUT y patente únicos, capacidad 1–80,
fecha AAAA-MM-DD no pasada, hora HH:MM, bus disponible y sin otra salida a menos de 6 horas el
mismo día, tarifa base entera positiva, asiento dentro de la capacidad del bus.

## Estructuras de datos y algoritmos utilizados

Implementados a mano en `rutasur/algoritmos.py` (no se usa `sort()`, `sorted()` ni `bisect`).

### 1. Merge Sort (ordenamiento)
- **Dónde:** ordenamiento de la nómina (RF08) por apellido, nombre o asiento, y creación del
  índice de clientes por RUT.
- **Por qué:** es **O(n log n)** incluso en el peor caso, y es **estable**: ante claves iguales
  respeta el orden original. Combinado con claves compuestas (tuplas) permite desempates claros.
  Devuelve una lista nueva, por lo que **no altera el orden persistido** de los archivos.
- **Desempates definidos por el grupo:**
  - (a) Apellido paterno → apellido materno → nombres → asiento → orden de embarque.
  - (b) Nombres → apellido paterno → apellido materno → asiento → orden de embarque.
  - (c) Asiento → orden de embarque en el recorrido → apellido paterno → nombres.
    Así, un asiento reutilizado aparece en el orden en que los pasajeros lo usan.
  - La comparación ignora mayúsculas y tildes (Álvarez queda antes que Rojas).

### 2. Búsqueda binaria
- **Dónde:** búsqueda de clientes, buses, viajes y pasajes por ID; búsqueda de cliente por RUT
  (sobre el índice ordenado con Merge Sort) y detección de RUT duplicado.
- **Por qué:** los IDs son autoincrementales, así que cada archivo queda ordenado por ID y se puede
  buscar en **O(log n)** en vez de recorrer todo. Se usa constantemente: al vender, al armar la
  nómina (un cruce por cada pasaje), al mostrar tablas con datos relacionados, etc.

### 3. Búsqueda secuencial
- **Dónde:** búsqueda de clientes por coincidencia parcial de nombre/apellido, patentes duplicadas,
  pasajes de un viaje y choques de horario de buses.
- **Por qué:** en esos casos no existe un orden útil por el criterio buscado, o se necesitan
  **todas** las coincidencias, así que el recorrido completo es la opción correcta.

También se usan listas y diccionarios como soporte (por ejemplo, el mapa de ocupación
`asiento → pasaje`), y un `TypedDict` para tipar las filas de la nómina.

## Usabilidad con colorama

| Color | Uso |
|---|---|
| Cian | Títulos y menús |
| Amarillo | Encabezados de tablas y reportes |
| Verde | Confirmaciones `[OK]`, asientos libres, pasajes vigentes |
| Rojo | Errores `[ERROR]`, asientos ocupados, pasajes anulados |
| Magenta | Advertencias `[AVISO]` |
| Azul | Información `[INFO]` |

Al vender, se muestra un **mapa de asientos** del tramo elegido (verde libre / rojo ocupado).

## Pruebas de aceptación

Se ejecutan con `python -m unittest -v` (33 pruebas). Resultado guardado en
[`evidencia/resultados_pruebas.txt`](evidencia/resultados_pruebas.txt) y una sesión real del menú en
[`evidencia/ejecucion_consola.txt`](evidencia/ejecucion_consola.txt).

| Escenario de la pauta | Prueba | Resultado |
|---|---|---|
| Cliente o patente duplicados | `test_01_cliente_duplicado_rechazado`, `test_01_patente_duplicada_rechazada` | Rechazado ✔ |
| Capacidad / asiento inválido | `test_02_capacidad_invalida_rechazada`, `test_02_asiento_invalido_rechazado` | Rechazado ✔ |
| Concepción → Santiago | `test_03_concepcion_santiago_100` | $10.000 (100%) ✔ |
| Chillán → Santiago | `test_04_chillan_santiago_90` | $9.000 (90%) ✔ |
| Santiago → Rancagua | `test_05_santiago_rancagua_60` | $6.000 (60%) ✔ |
| Origen igual al destino | `test_06_origen_igual_destino_rechazado` | Rechazado ✔ |
| Asiento ocupado en tramo superpuesto | `test_07_asiento_superpuesto_rechazado` | Rechazado ✔ |
| Asiento reutilizado en tramo consecutivo | `test_08_asiento_reutilizado_consecutivo` | Permitido ✔ |
| Anulación de pasaje vigente | `test_09_anulacion_libera_solo_ese_tramo` | Libera solo ese tramo ✔ |
| Anulación repetida | `test_10_anulacion_repetida_rechazada` | Rechazado ✔ |
| Nómina por apellido, nombre y asiento | `test_11_*` | Orden correcto, destino visible ✔ |
| Asiento repetido en nómina | `test_12_asiento_repetido_diferenciado` | Pasajeros y tramos diferenciados ✔ |
| Recaudación luego de anular | `test_13_recaudacion_excluye_anulados` | Excluye anulado ✔ |
| Reinicio de la aplicación | `test_14_reinicio_conserva_datos_y_estados` (lanza un proceso nuevo) | Datos y estados conservados ✔ |

## Datos de prueba incluidos (`datos/`)

- 8 clientes, 3 buses (uno no disponible) y 3 viajes (dos al norte, uno al sur).
- **Viaje 1:** asiento 12 reutilizado en Concepción–Chillán, Chillán–Talca y Talca–Santiago;
  pasajero que sube en Linares; pasaje 6 **anulado** (asiento 7, Chillán–Santiago) y luego el
  asiento 7 vendido de nuevo en Concepción–Linares, algo posible solo porque el anterior se anuló.
- **Viaje 2 (Santiago → Concepción):** asiento 3 reutilizado en Santiago–Rancagua y Rancagua–Concepción,
  con tarifa base de $12.000.

## Trabajo con Git

El desarrollo se hizo en ramas por funcionalidad (`feature/...`) integradas a `main` mediante
`merge --no-ff`, para que cada integración quede visible en el historial:

```bash
git log --oneline --graph --all
```
