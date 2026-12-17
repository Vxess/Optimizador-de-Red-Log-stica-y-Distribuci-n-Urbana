import pytest

from src.grafo import Grafo
from src.cargador import cargar_csv
from src.recorridos import (bfs_ruta, verificar_conectividad, nodos_aislados,
                            componentes_conexas, detectar_ciclo)
from src.mst import kruskal


def grafo_basico():
    g = Grafo()
    for n, t in [("B", "bodega"), ("C1", "centro"), ("C2", "centro"), ("P", "punto_entrega")]:
        g.agregar_nodo(n, n, t)
    g.agregar_arista("B", "C1", 1, 10)
    g.agregar_arista("C1", "C2", 1, 10)
    g.agregar_arista("C2", "P", 1, 10)
    g.agregar_arista("B", "C2", 5, 10)
    return g


# ---------- Grafo ----------
def test_lista_y_matriz_coinciden():
    g = grafo_basico()
    g.construir_matriz()
    for u in g.nodos:
        for v in g.nodos:
            assert g.existe_arista_lista(u, v) == g.existe_arista_matriz(u, v)


def test_arista_a_nodo_inexistente():
    g = grafo_basico()
    with pytest.raises(KeyError):
        g.agregar_arista("B", "NOEXISTE", 1, 1)


def test_grafo_vacio():
    g = Grafo()
    assert g.num_nodos() == 0
    assert componentes_conexas(g) == []
    assert detectar_ciclo(g) is None
    assert kruskal(g)["aristas"] == []


# ---------- BFS ----------
def test_bfs_menos_paradas_ignora_pesos():
    # B->C2 cuesta 5 (caro) pero es menos paradas que B->C1->C2
    assert bfs_ruta(grafo_basico(), "B", "P") == ["B", "C2", "P"]


def test_bfs_sin_ruta():
    g = grafo_basico()
    assert bfs_ruta(g, "P", "B") is None  # dirigido: no se puede volver


def test_bfs_nodo_inexistente():
    assert bfs_ruta(grafo_basico(), "B", "ZZZ") is None


def test_bfs_respeta_aristas_inactivas():
    g = grafo_basico()
    g.adyacencia["B"][1].activa = False   # cierro B->C2
    assert bfs_ruta(g, "B", "P") == ["B", "C1", "C2", "P"]


# ---------- DFS ----------
def test_nodo_aislado():
    g = grafo_basico()
    g.agregar_nodo("X", "X", "punto_entrega")
    assert nodos_aislados(g) == ["X"]
    conexo, faltan = verificar_conectividad(g, "B")
    assert not conexo and faltan == {"X"}


def test_sin_ciclo_y_con_ciclo():
    g = grafo_basico()
    assert detectar_ciclo(g) is None
    g.agregar_arista("P", "B", 1, 1)
    ciclo = detectar_ciclo(g)
    assert ciclo is not None and ciclo[0] == ciclo[-1]


def test_componentes():
    g = grafo_basico()
    g.agregar_nodo("Y", "Y", "centro")
    assert len(componentes_conexas(g)) == 2


# ---------- MST ----------
def test_mst_ignora_puntos_entrega():
    r = kruskal(grafo_basico())
    nodos_usados = {n for u, v, _ in r["aristas"] for n in (u, v)}
    assert "P" not in nodos_usados
    assert r["costo_total"] == 2  # B-C1 + C1-C2
    assert not r["es_bosque"]


def test_mst_bosque_en_red_desconexa():
    g, adv = cargar_csv("data/nodos_desconexo.csv", "data/aristas_desconexo.csv")
    assert any("X99" in a for a in adv)   # arista inválida reportada, no crashea
    r = kruskal(g)
    assert r["es_bosque"] and r["num_componentes"] == 2


def test_carga_csv_ejemplo():
    g, adv = cargar_csv("data/nodos.csv", "data/aristas.csv")
    assert g.num_nodos() == 13
    assert g.num_aristas() == 17
    assert adv == []


# ---------- Prim (matriz) ----------
from src.mst import prim
from src.recorridos import bfs_orden, dfs_orden


def test_prim_igual_costo_que_kruskal():
    g, _ = cargar_csv("data/nodos.csv", "data/aristas.csv")
    assert prim(g)["costo_total"] == kruskal(g)["costo_total"]
    g2, _ = cargar_csv("data/nodos_desconexo.csv", "data/aristas_desconexo.csv")
    assert prim(g2)["costo_total"] == kruskal(g2)["costo_total"]


def test_prim_tiene_v_menos_1_aristas():
    r = prim(grafo_basico())
    assert len(r["aristas"]) == 3 - 1   # B, C1, C2


def test_prim_bosque():
    g, _ = cargar_csv("data/nodos_desconexo.csv", "data/aristas_desconexo.csv")
    r = prim(g)
    assert r["es_bosque"] and r["num_componentes"] == 2


def test_ordenes_bfs_dfs():
    g = grafo_basico()
    assert bfs_orden(g, "B")[0] == ["B", "C1", "C2", "P"]
    assert dfs_orden(g, "B")[0] == ["B", "C1", "C2", "P"]
    assert bfs_orden(g, "NOEXISTE") == ([], [])


def test_carga_json():
    from src.cargador import cargar_json
    g, adv = cargar_json("data/red_ejemplo.json")
    assert g.num_nodos() == 8 and adv == []


def test_suma_de_grados_es_2E():
    g, _ = cargar_csv("data/nodos.csv", "data/aristas.csv")
    salida, entrada = g.grados()
    assert sum(salida.values()) == sum(entrada.values()) == g.num_aristas()
    assert sum(salida.values()) + sum(entrada.values()) == 2 * g.num_aristas()
    assert salida["B01"] == 3 and entrada["P03"] == 2


def test_kruskal_pasos_y_sumatoria():
    g, _ = cargar_csv("data/nodos.csv", "data/aristas.csv")
    r = kruskal(g)
    aceptadas = [p for p in r["pasos"] if p[3]]
    assert len(aceptadas) == len(r["aristas"])
    assert sum(p[2] for p in aceptadas) == r["costo_total"] == 35.5
    assert any(not p[3] for p in r["pasos"])   # en esta red se descarta al menos una por ciclo
