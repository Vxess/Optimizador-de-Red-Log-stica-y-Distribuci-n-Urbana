"""Carga de la red desde archivos externos (CSV o JSON).

Aquí sí se permiten librerías (csv, json): son solo para leer archivos.

Política de errores (casos borde):
- Problemas que impiden armar la red (archivo vacío, columnas que faltan,
  JSON mal escrito)  -> se lanza ErrorCarga con un mensaje claro.
- Problemas en una fila (nodo repetido, arista hacia un nodo que no existe,
  costo con letras) -> se salta esa fila y se agrega una advertencia.
El programa nunca se cierra por un archivo mal hecho.
"""
import csv
import json

from src.grafo import Grafo

TIPOS_VALIDOS = {"bodega", "centro", "punto_entrega"}
COLUMNAS_NODOS = ["id_nodo", "nombre", "tipo"]
COLUMNAS_ARISTAS = ["origen", "destino", "costo_distancia", "capacidad_max"]  # "activa" es opcional


class ErrorCarga(ValueError):
    """El archivo no se puede usar para armar la red (vacío, columnas que faltan, JSON inválido)."""


def _a_bool(texto):
    return str(texto).strip().lower() in {"true", "1", "si", "sí", "yes"}


def _texto(valor):
    """Valor de una celda sin espacios ('' si la celda no existe)."""
    return (valor or "").strip()


def _mensaje(e):
    """Texto limpio de una excepción (KeyError lo muestra entre comillas)."""
    return e.args[0] if e.args else str(e)


def _leer_csv(ruta, columnas, que):
    """Lee un CSV y devuelve sus filas. Lanza ErrorCarga si está vacío o le faltan columnas."""
    with open(ruta, newline="", encoding="utf-8-sig") as f:   # -sig: tolera el BOM de Excel
        lector = csv.DictReader(f, skipinitialspace=True)
        if not lector.fieldnames:
            raise ErrorCarga(f"El archivo de {que} está vacío.")
        encontradas = [c.strip() for c in lector.fieldnames]
        faltan = [c for c in columnas if c not in encontradas]
        if faltan:
            raise ErrorCarga(f"Al archivo de {que} le faltan columnas: {', '.join(faltan)}.\n"
                             f"Se esperan: {', '.join(columnas)}.")
        lector.fieldnames = encontradas
        return list(lector)


def _agregar_nodos(g, filas, advertencias):
    for i, fila in enumerate(filas, start=2):          # la fila 1 es la cabecera
        id_nodo, nombre, tipo = _texto(fila.get("id_nodo")), _texto(fila.get("nombre")), _texto(fila.get("tipo"))
        if not id_nodo:
            advertencias.append(f"Nodo ignorado (fila {i}): no tiene id_nodo")
            continue
        if tipo not in TIPOS_VALIDOS:
            advertencias.append(f"Tipo desconocido '{tipo}' en {id_nodo}")
        try:
            g.agregar_nodo(id_nodo, nombre or id_nodo, tipo)
        except ValueError as e:
            advertencias.append(_mensaje(e))


def _agregar_aristas(g, filas, advertencias):
    for fila in filas:
        try:
            g.agregar_arista(
                _texto(fila.get("origen")),
                _texto(fila.get("destino")),
                float(fila["costo_distancia"]),
                float(fila["capacidad_max"]),
                _a_bool(fila.get("activa", "true")),
            )
        except (KeyError, ValueError, TypeError) as e:
            advertencias.append(f"Arista ignorada: {_mensaje(e)}")


def _revisar_red(g, advertencias):
    if g.num_nodos() == 0:
        advertencias.append("La red no tiene nodos.")
    elif g.num_aristas() == 0:
        advertencias.append("La red no tiene aristas: todos los nodos quedan aislados.")


def cargar_csv(ruta_nodos, ruta_aristas):
    g = Grafo()
    advertencias = []
    _agregar_nodos(g, _leer_csv(ruta_nodos, COLUMNAS_NODOS, "nodos"), advertencias)
    try:
        filas_aristas = _leer_csv(ruta_aristas, COLUMNAS_ARISTAS, "aristas")
    except ErrorCarga as e:
        if "vacío" not in str(e):
            raise
        filas_aristas = []          # aristas vacío: la red queda solo con nodos
    _agregar_aristas(g, filas_aristas, advertencias)
    _revisar_red(g, advertencias)
    return g, advertencias


def cargar_json(ruta):
    """Formato: {"nodos": [{id_nodo, nombre, tipo}], "aristas": [{origen, destino, ...}]}"""
    with open(ruta, encoding="utf-8-sig") as f:
        texto = f.read()
    if not texto.strip():
        raise ErrorCarga("El archivo JSON está vacío.")
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ErrorCarga(f"El archivo no es un JSON válido (línea {e.lineno}, columna {e.colno}).")
    if not isinstance(datos, dict):
        raise ErrorCarga('El JSON debe tener la forma {"nodos": [...], "aristas": [...]}.')

    g = Grafo()
    advertencias = []
    filas_nodos = [{k: str(v) for k, v in n.items()} for n in datos.get("nodos", []) if isinstance(n, dict)]
    _agregar_nodos(g, filas_nodos, advertencias)
    _agregar_aristas(g, [a for a in datos.get("aristas", []) if isinstance(a, dict)], advertencias)
    _revisar_red(g, advertencias)
    return g, advertencias
