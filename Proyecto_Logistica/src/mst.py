"""Árbol de Expansión Mínimo con Kruskal + Union-Find propio.

- La red se trata como NO dirigida.
- Por defecto solo se incluyen bodegas y centros (la red troncal).
- Si la red troncal está desconectada, el resultado es un BOSQUE.

Complejidad: O(E log E) por el ordenamiento; Union-Find casi O(1) amortizado.
"""


class UnionFind:
    def __init__(self, elementos):
        self.padre = {e: e for e in elementos}
        self.rango = {e: 0 for e in elementos}

    def find(self, x):
        # compresión de caminos
        raiz = x
        while self.padre[raiz] != raiz:
            raiz = self.padre[raiz]
        while self.padre[x] != raiz:
            self.padre[x], x = raiz, self.padre[x]
        return raiz

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False  # ya estaban unidos -> formaría ciclo
        if self.rango[ra] < self.rango[rb]:
            ra, rb = rb, ra
        self.padre[rb] = ra
        if self.rango[ra] == self.rango[rb]:
            self.rango[ra] += 1
        return True


def kruskal(g, tipos=("bodega", "centro")):
    """Devuelve dict con: aristas (u, v, costo), costo_total, es_bosque, num_componentes."""
    nodos = [n for n, info in g.nodos.items() if tipos is None or info["tipo"] in tipos]
    incluidos = set(nodos)

    if not nodos:
        return {"aristas": [], "pasos": [], "costo_total": 0.0, "es_bosque": False, "num_componentes": 0}

    # Vista no dirigida: u->v y v->u cuentan como el mismo tramo
    candidatas = [
        (a.costo, a.origen, a.destino)
        for a in g.aristas()
        if a.origen in incluidos and a.destino in incluidos and a.origen != a.destino
    ]
    candidatas.sort()  # O(E log E)

    uf = UnionFind(nodos)
    elegidas = []
    pasos = []     # (u, v, costo, aceptada) -> para explicar el algoritmo paso a paso
    total = 0.0
    for costo, u, v in candidatas:
        if uf.union(u, v):
            elegidas.append((u, v, costo))
            pasos.append((u, v, costo, True))
            total += costo
            if len(elegidas) == len(nodos) - 1:
                break
        else:
            pasos.append((u, v, costo, False))   # formaría ciclo -> se descarta

    num_componentes = len(nodos) - len(elegidas)
    return {
        "aristas": elegidas,
        "pasos": pasos,
        "costo_total": total,
        "es_bosque": num_componentes > 1,
        "num_componentes": num_componentes,
    }


# =====================================================================
#  PRIM sobre MATRIZ DE ADYACENCIA  -> O(V^2)
#  (versión que se trabajó en clase: matriz de pesos, se elige siempre
#   la arista más barata que sale del árbol; el MST tiene |V|-1 aristas
#   y su costo es la suma de esas aristas)
# =====================================================================
INF = float("inf")


def matriz_pesos_no_dirigida(g, tipos=("bodega", "centro")):
    """Matriz simétrica V x V con el menor costo entre u y v (INF si no hay tramo)."""
    ids = [n for n, info in g.nodos.items() if tipos is None or info["tipo"] in tipos]
    idx = {n: i for i, n in enumerate(ids)}
    n = len(ids)
    W = [[INF] * n for _ in range(n)]
    for a in g.aristas():  # solo activas
        if a.origen in idx and a.destino in idx and a.origen != a.destino:
            i, j = idx[a.origen], idx[a.destino]
            if a.costo < W[i][j]:
                W[i][j] = W[j][i] = a.costo
    return ids, W


def prim(g, tipos=("bodega", "centro"), inicio=None):
    """Prim O(V^2) sobre matriz. Si la red está desconectada arma un bosque."""
    ids, W = matriz_pesos_no_dirigida(g, tipos)
    n = len(ids)
    if n == 0:
        return {"aristas": [], "costo_total": 0.0, "es_bosque": False,
                "num_componentes": 0, "ids": ids, "matriz": W}

    en_arbol = [False] * n
    clave = [INF] * n      # costo más barato para unir cada nodo al árbol
    padre = [-1] * n
    elegidas, total, componentes = [], 0.0, 0

    orden_inicio = list(range(n))
    if inicio in ids:  # permitir elegir el nodo de arranque
        k = ids.index(inicio)
        orden_inicio.remove(k)
        orden_inicio.insert(0, k)

    for raiz in orden_inicio:
        if en_arbol[raiz]:
            continue
        componentes += 1           # nuevo árbol del bosque
        clave[raiz] = 0
        while True:
            # 1) elegir el nodo fuera del árbol con menor clave  -> O(V)
            u, mejor = -1, INF
            for v in range(n):
                if not en_arbol[v] and clave[v] < mejor:
                    u, mejor = v, clave[v]
            if u == -1:
                break              # no quedan nodos alcanzables en este árbol
            en_arbol[u] = True
            if padre[u] != -1:
                elegidas.append((ids[padre[u]], ids[u], W[padre[u]][u]))
                total += W[padre[u]][u]
            # 2) actualizar claves recorriendo la FILA u de la matriz -> O(V)
            for v in range(n):
                if not en_arbol[v] and W[u][v] < clave[v]:
                    clave[v] = W[u][v]
                    padre[v] = u

    return {"aristas": elegidas, "costo_total": total,
            "es_bosque": componentes > 1, "num_componentes": componentes,
            "ids": ids, "matriz": W}
