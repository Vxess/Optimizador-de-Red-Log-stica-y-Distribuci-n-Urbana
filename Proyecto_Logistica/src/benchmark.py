"""Comparación real entre lista y matriz de adyacencia (memoria y tiempo de consulta).

El enunciado pide la matriz como estructura de contraste "para medir la diferencia
real de consumo de memoria (O(V^2) vs O(V + E)) y tiempo de consulta de aristas".

Qué se mide:
- Memoria de la ESTRUCTURA: los contenedores y sus referencias (dict + listas en la
  lista de adyacencia; lista de filas en la matriz), con sys.getsizeof. No se cuentan
  los datos de cada tramo (costo, capacidad), que son los mismos en las dos.
- Tiempo: lo que tardan N consultas "¿existe u -> v?" con pares al azar, con
  time.perf_counter. La matriz se construye ANTES de medir, así el tiempo es solo
  de consulta.
"""
import random
import sys
import time

from src.grafo import Grafo


def memoria_lista(g):
    """Bytes de la lista de adyacencia: el diccionario + una lista por nodo."""
    return sys.getsizeof(g.adyacencia) + sum(sys.getsizeof(l) for l in g.adyacencia.values())


def memoria_matriz(g):
    """Bytes de la matriz V x V: la lista de filas + cada fila de V celdas."""
    matriz = g.construir_matriz()
    return sys.getsizeof(matriz) + sum(sys.getsizeof(fila) for fila in matriz)


def tiempo_consultas(g, consultas=10_000, semilla=7):
    """Segundos que tardan `consultas` preguntas "¿existe u -> v?" en cada estructura."""
    ids = list(g.nodos)
    if not ids:
        return 0.0, 0.0
    azar = random.Random(semilla)               # misma semilla = mismos pares en las dos
    pares = [(azar.choice(ids), azar.choice(ids)) for _ in range(consultas)]
    g.construir_matriz()                        # se construye fuera de la medición

    inicio = time.perf_counter()
    for u, v in pares:
        g.existe_arista_lista(u, v)             # O(grado de u)
    t_lista = time.perf_counter() - inicio

    inicio = time.perf_counter()
    for u, v in pares:
        g.existe_arista_matriz(u, v)            # O(1)
    t_matriz = time.perf_counter() - inicio
    return t_lista, t_matriz


def comparar(g, consultas=10_000):
    """Mide memoria y tiempo de consulta de la red g. Devuelve un diccionario."""
    t_lista, t_matriz = tiempo_consultas(g, consultas)
    return {
        "nodos": g.num_nodos(),
        "aristas": g.num_aristas(),
        "mem_lista": memoria_lista(g),
        "mem_matriz": memoria_matriz(g),
        "t_lista": t_lista,
        "t_matriz": t_matriz,
        "consultas": consultas,
    }


def generar_red(n, grado_medio=3, semilla=42):
    """Red dispersa al azar de n nodos, cada uno con ~grado_medio tramos de salida.
    Sirve para ver cómo crece cada estructura (y para el benchmarking del Módulo 3)."""
    azar = random.Random(semilla)
    g = Grafo()
    for i in range(n):
        tipo = "bodega" if i < max(1, n // 20) else "centro" if i < n // 4 else "punto_entrega"
        g.agregar_nodo(f"N{i}", f"Nodo {i}", tipo)
    ids = list(g.nodos)
    if n < 2:
        return g
    for u in ids:
        destinos = set()
        while len(destinos) < min(grado_medio, n - 1):
            v = azar.choice(ids)
            if v != u:
                destinos.add(v)
        for v in destinos:
            g.agregar_arista(u, v, round(azar.uniform(1, 50), 1), azar.randint(10, 500))
    return g


def comparar_escalado(tamanos=(100, 500, 1000, 2000), consultas=10_000):
    """Compara lista y matriz en redes generadas de distintos tamaños."""
    return [comparar(generar_red(n), consultas) for n in tamanos]
