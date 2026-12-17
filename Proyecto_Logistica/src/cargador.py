"""Carga de la red desde archivos externos (CSV o JSON).

Aquí sí se permiten librerías (csv, json): son solo para leer archivos.
"""
import csv
import json

from src.grafo import Grafo

TIPOS_VALIDOS = {"bodega", "centro", "punto_entrega"}


def _a_bool(texto):
    return str(texto).strip().lower() in {"true", "1", "si", "sí", "yes"}


def cargar_csv(ruta_nodos, ruta_aristas):
    g = Grafo()
    advertencias = []

    with open(ruta_nodos, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f, skipinitialspace=True):
            tipo = fila["tipo"].strip()
            if tipo not in TIPOS_VALIDOS:
                advertencias.append(f"Tipo desconocido '{tipo}' en {fila['id_nodo']}")
            try:
                g.agregar_nodo(fila["id_nodo"].strip(), fila["nombre"].strip(), tipo)
            except ValueError as e:
                advertencias.append(str(e))

    with open(ruta_aristas, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f, skipinitialspace=True):
            try:
                g.agregar_arista(
                    fila["origen"].strip(),
                    fila["destino"].strip(),
                    float(fila["costo_distancia"]),
                    float(fila["capacidad_max"]),
                    _a_bool(fila.get("activa", "true")),
                )
            except (KeyError, ValueError) as e:
                advertencias.append(f"Arista ignorada: {e}")

    return g, advertencias


def cargar_json(ruta):
    """Formato: {"nodos": [{id_nodo, nombre, tipo}], "aristas": [{origen, destino, ...}]}"""
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    g = Grafo()
    advertencias = []
    for n in datos.get("nodos", []):
        try:
            g.agregar_nodo(n["id_nodo"], n["nombre"], n["tipo"])
        except ValueError as e:
            advertencias.append(str(e))
    for a in datos.get("aristas", []):
        try:
            g.agregar_arista(a["origen"], a["destino"], float(a["costo_distancia"]),
                             float(a["capacidad_max"]), _a_bool(a.get("activa", True)))
        except (KeyError, ValueError) as e:
            advertencias.append(f"Arista ignorada: {e}")
    return g, advertencias
