"""Interfaz gráfica del Módulo 1.

Uso:
    python app.py                                   # abre vacía, usar «Cargar»
    python app.py data/nodos.csv data/aristas.csv   # abre con una red cargada
    python app.py data/red_ejemplo.json
"""
import sys

from src.interfaz import ejecutar

if __name__ == "__main__":
    ejecutar(sys.argv[1:] or None)
