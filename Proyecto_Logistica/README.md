# Optimizador de Red Logística — Módulo 1
**Núcleo de grafos, conectividad y red troncal** · Estructura de Datos y Algoritmos II (ICCD442)

Aplicación en Python que carga una red de bodegas, centros y puntos de entrega desde
archivos `.csv` / `.json`, la representa con **estructuras propias** (lista y matriz de
adyacencia) y ejecuta **BFS, DFS y MST (Prim y Kruskal)** con interfaz gráfica.

> Ningún algoritmo usa librerías externas (no NetworkX). Solo se usan `csv`/`json`
> para leer archivos, `tkinter` para la interfaz y `pytest` para las pruebas.

## Requisitos
- Python 3.10 o superior (Tkinter viene incluido en Windows y macOS;
  en Linux: `sudo apt install python3-tk`)
- Pruebas: `pip install -r requirements.txt`

## Cómo ejecutar
```bash
python app.py                                    # interfaz gráfica (usar «Cargar»)
python app.py data/nodos.csv data/aristas.csv    # interfaz con la red ya cargada
python app.py data/red_ejemplo.json

python main.py                                   # versión consola
python -m pytest -v                              # pruebas unitarias
```

## Funciones de la interfaz
| Botón | Qué hace | Complejidad |
|---|---|---|
| **Cargar** | Lee `nodos.csv` + `aristas.csv` o un `.json` y dibuja el grafo | O(V+E) |
| **Recorrer BFS / DFS** | Animación del recorrido con el orden de visita numerado | O(V+E) |
| **Ruta con menos paradas** | Ruta BFS de origen a destino (ignora pesos) | O(V+E) |
| **Analizar conectividad** | Nodos no alcanzables, nodos aislados y componentes | O(V+E) |
| **Detectar ciclo** | DFS de 3 colores (blanco/gris/negro) | O(V+E) |
| **MST Prim (matriz)** | Red troncal animada, tabla paso a paso con Σ acumulada y Σ MST | O(V²) |
| **MST Kruskal** | Igual que Prim + aristas descartadas por formar ciclo (Union-Find) | O(E log E) |
| Pestañas | Lista y matriz de adyacencia (0 = sin tramo), grados de salida/entrada y Σ grados = 2|E| | O(V+E) vs O(V²) |

![Recorrido DFS](docs/capturas/recorrido_dfs.png)
![MST Prim](docs/capturas/mst_prim.png)

## Estructura del proyecto (capas separadas)
```
├── app.py              ← entrada de la interfaz gráfica
├── main.py             ← entrada en consola
├── src/
│   ├── grafo.py        ← clase Grafo: lista (principal) + matriz (contraste)
│   ├── cargador.py     ← lectura de CSV / JSON con validación
│   ├── recorridos.py   ← BFS, DFS, conectividad, componentes, ciclos
│   ├── mst.py          ← Prim (matriz) y Kruskal (Union-Find)
│   └── interfaz.py     ← capa de presentación (Tkinter), sin algoritmos
├── data/               ← redes de ejemplo (normal, desconexa, JSON)
├── tests/              ← pruebas unitarias (18)
└── docs/capturas/
```

## Formato de entrada
`nodos.csv`
```
id_nodo,nombre,tipo            # tipo: bodega | centro | punto_entrega
B01,Bodega_Central_Norte,bodega
```
`aristas.csv`
```
origen,destino,costo_distancia,capacidad_max,activa
B01,C01,8.0,500,true
```
`.json`: `{"nodos": [{id_nodo, nombre, tipo}], "aristas": [{origen, destino, costo_distancia, capacidad_max, activa}]}`

## Decisiones de diseño
- **Grafo dirigido y ponderado** (costo + capacidad). El campo `activa` permite cerrar
  tramos; las aristas cerradas se dibujan punteadas y los algoritmos las ignoran.
- **DFS iterativo** (con pila propia) para evitar el límite de recursión de Python en redes grandes.
- **MST** solo con bodegas y centros (red troncal) y tratando la red como **no dirigida**.
  Si la red troncal no es conexa se obtiene un **bosque** y se informa.
- **Casos borde**: nodos aislados, grafos desconexos, destinos sin ruta, aristas hacia
  nodos inexistentes y archivos mal formados se reportan sin que el programa se cierre.

## Integrantes
- Estefano Chavez
- Vanessa Paucar
- Ronald Pilataxi
- Melany Pullas
- Emily Vargas

## Uso de IA
Se utilizó un asistente de IA como apoyo para estructurar el código y depurar; todo el
código fue revisado y comprendido por el equipo (declarado también en el informe).
