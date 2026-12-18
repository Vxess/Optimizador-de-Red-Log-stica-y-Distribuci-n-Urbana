"""Clase Grafo propia: dirigido y ponderado (costo + capacidad).

Estructura principal : lista de adyacencia  -> memoria O(V + E)
Estructura secundaria: matriz de adyacencia -> memoria O(V^2) (solo para contraste)
"""
from dataclasses import dataclass


@dataclass
class Arista:
    origen: str
    destino: str
    costo: float
    capacidad: float
    activa: bool = True


class Grafo:
    def __init__(self):
        self.nodos = {}        # id -> {"nombre": ..., "tipo": ...}
        self.adyacencia = {}   # id -> [Arista, Arista, ...]
        self._indice = None    # id -> fila/columna en la matriz
        self._matriz = None

    # ---------------- construcción ----------------
    def agregar_nodo(self, id_nodo, nombre, tipo):
        if id_nodo in self.nodos:
            raise ValueError(f"Nodo duplicado: {id_nodo}")
        self.nodos[id_nodo] = {"nombre": nombre, "tipo": tipo}
        self.adyacencia[id_nodo] = []
        self._matriz = None  # la matriz queda desactualizada

    def agregar_arista(self, origen, destino, costo, capacidad, activa=True):
        if origen not in self.nodos or destino not in self.nodos:
            raise KeyError(f"Arista {origen}->{destino} usa un nodo inexistente")
        if origen == destino:
            raise ValueError(f"Arista {origen}->{destino}: un nodo no puede conectarse consigo mismo")
        if costo < 0 or capacidad < 0:
            raise ValueError(f"Costo/capacidad negativos en {origen}->{destino}")
        if any(a.destino == destino for a in self.adyacencia[origen]):
            # en la matriz solo cabe un tramo por par: se rechaza para que lista y matriz coincidan
            raise ValueError(f"Arista duplicada {origen}->{destino}")
        self.adyacencia[origen].append(Arista(origen, destino, costo, capacidad, activa))
        self._matriz = None

    # ---------------- consultas (lista) ----------------
    def vecinos(self, id_nodo, solo_activas=True):
        """Aristas salientes de un nodo. O(grado(v))."""
        return [a for a in self.adyacencia[id_nodo] if a.activa or not solo_activas]

    def aristas(self, solo_activas=True):
        for lista in self.adyacencia.values():
            for a in lista:
                if a.activa or not solo_activas:
                    yield a

    def existe_arista_lista(self, u, v):
        """Consulta en lista: O(grado(u))."""
        return any(a.destino == v for a in self.adyacencia.get(u, []))

    def grados(self, solo_activas=False):
        """Grado de salida (g+) y de entrada (g-) de cada nodo. O(V + E).
        En un grafo dirigido: Σ g+ = Σ g- = |E|  y  Σ (g+ + g-) = 2|E|."""
        salida = {n: 0 for n in self.nodos}
        entrada = {n: 0 for n in self.nodos}
        for a in self.aristas(solo_activas):
            salida[a.origen] += 1
            entrada[a.destino] += 1
        return salida, entrada

    def num_nodos(self):
        return len(self.nodos)

    def num_aristas(self):
        return sum(len(l) for l in self.adyacencia.values())

    # ---------------- matriz de adyacencia ----------------
    def construir_matriz(self):
        """Matriz V x V. Celda = (costo, capacidad) o None. O(V^2) tiempo y memoria."""
        ids = list(self.nodos)
        self._indice = {id_nodo: i for i, id_nodo in enumerate(ids)}
        n = len(ids)
        self._matriz = [[None] * n for _ in range(n)]
        for a in self.aristas(solo_activas=False):
            self._matriz[self._indice[a.origen]][self._indice[a.destino]] = (a.costo, a.capacidad)
        return self._matriz

    def existe_arista_matriz(self, u, v):
        """Consulta en matriz: O(1)."""
        if self._matriz is None:
            self.construir_matriz()
        if u not in self._indice or v not in self._indice:
            return False
        return self._matriz[self._indice[u]][self._indice[v]] is not None

    def __repr__(self):
        return f"Grafo(V={self.num_nodos()}, E={self.num_aristas()})"
