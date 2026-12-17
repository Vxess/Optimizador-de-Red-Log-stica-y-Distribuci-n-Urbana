"""BFS y DFS implementados a mano (sin NetworkX).

Ambos son O(V + E) sobre lista de adyacencia.
DFS se hace iterativo (con pila) para no chocar con el límite de recursión
de Python cuando la red tenga 1000+ nodos en el benchmarking.
"""
from collections import deque  # deque es solo la cola; el algoritmo es propio


# ======================= BFS =======================
def bfs_ruta(g, origen, destino):
    """Ruta con MENOS paradas (ignora pesos). Devuelve lista de nodos o None."""
    if origen not in g.nodos or destino not in g.nodos:
        return None
    if origen == destino:
        return [origen]

    padre = {origen: None}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for a in g.vecinos(u):
            v = a.destino
            if v not in padre:
                padre[v] = u
                if v == destino:
                    return _reconstruir(padre, destino)
                cola.append(v)
    return None  # no hay ruta


def bfs_niveles(g, origen):
    """Número de paradas desde el origen a cada nodo alcanzable."""
    dist = {origen: 0}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for a in g.vecinos(u):
            if a.destino not in dist:
                dist[a.destino] = dist[u] + 1
                cola.append(a.destino)
    return dist


def _reconstruir(padre, destino):
    ruta = []
    actual = destino
    while actual is not None:
        ruta.append(actual)
        actual = padre[actual]
    return ruta[::-1]


# ======================= DFS =======================
def dfs_alcanzables(g, origen):
    """Conjunto de nodos alcanzables desde origen (siguiendo la dirección)."""
    visitados = set()
    pila = [origen]
    while pila:
        u = pila.pop()
        if u in visitados:
            continue
        visitados.add(u)
        for a in g.vecinos(u):
            if a.destino not in visitados:
                pila.append(a.destino)
    return visitados


def verificar_conectividad(g, origen):
    """¿Se llega a toda la red desde el origen? Devuelve (bool, no_alcanzables)."""
    alcanzables = dfs_alcanzables(g, origen)
    no_alcanzables = set(g.nodos) - alcanzables
    return len(no_alcanzables) == 0, no_alcanzables


def nodos_aislados(g):
    """Nodos sin ninguna arista activa (ni de entrada ni de salida)."""
    con_arista = set()
    for a in g.aristas():
        con_arista.add(a.origen)
        con_arista.add(a.destino)
    return [n for n in g.nodos if n not in con_arista]


def componentes_conexas(g):
    """Componentes débilmente conexas (se ignora la dirección). Lista de listas."""
    vecinos_nd = {n: [] for n in g.nodos}
    for a in g.aristas():
        vecinos_nd[a.origen].append(a.destino)
        vecinos_nd[a.destino].append(a.origen)

    visitados = set()
    componentes = []
    for inicio in g.nodos:
        if inicio in visitados:
            continue
        comp = []
        pila = [inicio]
        while pila:
            u = pila.pop()
            if u in visitados:
                continue
            visitados.add(u)
            comp.append(u)
            pila.extend(v for v in vecinos_nd[u] if v not in visitados)
        componentes.append(comp)
    return componentes


BLANCO, GRIS, NEGRO = 0, 1, 2


def detectar_ciclo(g):
    """Ciclo dirigido con DFS de 3 colores.

    BLANCO = no visitado, GRIS = en la pila actual, NEGRO = terminado.
    Una arista hacia un nodo GRIS es una 'arista de retroceso' => hay ciclo.
    Devuelve la lista de nodos del ciclo o None.
    """
    color = {n: BLANCO for n in g.nodos}
    padre = {}

    for inicio in g.nodos:
        if color[inicio] != BLANCO:
            continue
        color[inicio] = GRIS
        pila = [(inicio, iter(g.vecinos(inicio)))]
        while pila:
            u, it = pila[-1]
            arista = next(it, None)
            if arista is None:          # terminé con u
                color[u] = NEGRO
                pila.pop()
                continue
            v = arista.destino
            if color[v] == GRIS:        # arista de retroceso
                ciclo = [v]
                actual = u
                while actual != v:
                    ciclo.append(actual)
                    actual = padre[actual]
                ciclo.append(v)
                return ciclo[::-1]
            if color[v] == BLANCO:
                padre[v] = u
                color[v] = GRIS
                pila.append((v, iter(g.vecinos(v))))
    return None


# ============ Órdenes de visita (para animar en la interfaz) ============
def bfs_orden(g, origen):
    """Orden en que BFS visita los nodos + aristas del árbol BFS."""
    if origen not in g.nodos:
        return [], []
    visitados = {origen}
    orden, arbol = [origen], []
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for a in g.vecinos(u):
            if a.destino not in visitados:
                visitados.add(a.destino)
                orden.append(a.destino)
                arbol.append((u, a.destino))
                cola.append(a.destino)
    return orden, arbol


def dfs_orden(g, origen):
    """Orden en que DFS visita los nodos + aristas del árbol DFS (iterativo)."""
    if origen not in g.nodos:
        return [], []
    visitados = set()
    orden, arbol = [], []
    pila = [(origen, None)]
    while pila:
        u, desde = pila.pop()
        if u in visitados:
            continue
        visitados.add(u)
        orden.append(u)
        if desde is not None:
            arbol.append((desde, u))
        # se apilan al revés para visitar en el orden de la lista
        for a in reversed(g.vecinos(u)):
            if a.destino not in visitados:
                pila.append((a.destino, u))
    return orden, arbol
