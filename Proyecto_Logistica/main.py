"""Demo del Módulo 1 (consola).

Uso:
    python main.py                                   # red de ejemplo
    python main.py data/nodos_desconexo.csv data/aristas_desconexo.csv
"""
import sys

from src.cargador import cargar_csv
from src.recorridos import (bfs_ruta, verificar_conectividad, nodos_aislados,
                            componentes_conexas, detectar_ciclo)
from src.mst import kruskal


def main():
    ruta_nodos = sys.argv[1] if len(sys.argv) > 1 else "data/nodos.csv"
    ruta_aristas = sys.argv[2] if len(sys.argv) > 2 else "data/aristas.csv"

    g, advertencias = cargar_csv(ruta_nodos, ruta_aristas)
    print(f"=== Red cargada: {g} ===")
    for a in advertencias:
        print("  [!]", a)

    # --- Lista vs matriz ---
    print("\n--- Lista de adyacencia ---")
    for n, lista in g.adyacencia.items():
        destinos = [f"{a.destino}({a.costo})" + ("" if a.activa else "[X]") for a in lista]
        print(f"  {n}: {destinos}")
    g.construir_matriz()
    print(f"\nMatriz construida: {g.num_nodos()}x{g.num_nodos()} celdas")

    origen = next((n for n, i in g.nodos.items() if i["tipo"] == "bodega"), None)
    if origen is None:
        print("No hay bodegas en la red.")
        return

    # --- BFS ---
    print(f"\n--- BFS: menos paradas desde {origen} ---")
    for destino, info in g.nodos.items():
        if info["tipo"] == "punto_entrega":
            ruta = bfs_ruta(g, origen, destino)
            if ruta:
                print(f"  {destino}: {' -> '.join(ruta)}  ({len(ruta) - 1} tramos)")
            else:
                print(f"  {destino}: SIN RUTA")

    # --- DFS ---
    print("\n--- DFS: conectividad ---")
    conexo, faltan = verificar_conectividad(g, origen)
    print(f"  ¿Se llega a toda la red desde {origen}? {'Sí' if conexo else 'No'}")
    if faltan:
        print(f"  No alcanzables: {sorted(faltan)}")
    print(f"  Nodos aislados: {nodos_aislados(g) or 'ninguno'}")
    comps = componentes_conexas(g)
    print(f"  Componentes: {len(comps)} -> {comps}")
    ciclo = detectar_ciclo(g)
    print(f"  Ciclo: {' -> '.join(ciclo) if ciclo else 'no hay'}")

    # --- MST ---
    print("\n--- MST (Kruskal) red troncal bodegas + centros ---")
    r = kruskal(g)
    for u, v, c in r["aristas"]:
        print(f"  {u} — {v}  ({c})")
    print(f"  Costo total: {r['costo_total']}")
    if r["es_bosque"]:
        print(f"  [!] Red troncal desconectada: bosque con {r['num_componentes']} árboles")


if __name__ == "__main__":
    main()
