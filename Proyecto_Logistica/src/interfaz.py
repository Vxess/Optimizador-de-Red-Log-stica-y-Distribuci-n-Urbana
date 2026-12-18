"""Interfaz gráfica (Tkinter) del Módulo 1 — tema oscuro moderno.

Capa de PRESENTACIÓN: aquí no hay algoritmos, solo se llama a src/ y se dibuja.
Tkinter viene incluido con Python (no hay que instalar nada).
"""
import math
import os
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox

from src.cargador import cargar_csv, cargar_json, ErrorCarga
from src.recorridos import (bfs_ruta, bfs_orden, bfs_niveles, dfs_orden, verificar_conectividad,
                            nodos_aislados, componentes_conexas, detectar_ciclo)
from src.mst import kruskal, prim
from src.benchmark import comparar, comparar_escalado

# =====================================================================
#  Paleta (tema oscuro "midnight")
# =====================================================================
BG = "#0b1020"        # fondo general
PANEL = "#111830"     # tarjetas
CARD = "#18213d"      # campos / botones secundarios
BORDE = "#26314f"
TEXTO = "#e6e9f5"
TENUE = "#8a94b8"
ACENTO = "#7c5cff"    # violeta
ACENTO_H = "#9277ff"
CANVAS_BG = "#0d1326"
PUNTO_GRID = "#18203a"

COLOR_TIPO = {"bodega": "#818cf8", "centro": "#fb923c", "punto_entrega": "#2dd4bf"}
NOMBRE_TIPO = {"bodega": "Bodega", "centro": "Centro", "punto_entrega": "Punto de entrega"}
COLOR_ARISTA = "#3a4669"
COLOR_VISITA = "#f472b6"   # rosa
COLOR_RUTA = "#facc15"     # amarillo
COLOR_MST = "#a3e635"      # lima
COLOR_CICLO = "#fb7185"    # coral
COLOR_OK = "#34d399"
COLOR_WARN = "#fb7185"


def mezclar(c1, c2, t):
    """Mezcla dos colores hex: t=0 -> c1, t=1 -> c2 (para simular transparencias)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def rect_redondo(cv, x1, y1, x2, y2, r, **kw):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    p = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
         x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(p, smooth=True, **kw)


# =====================================================================
#  Widgets personalizados
# =====================================================================
class Boton(tk.Canvas):
    """Botón plano con esquinas redondeadas y efecto hover."""

    def __init__(self, padre, texto, comando, color=ACENTO, hover=ACENTO_H, fg="white",
                 borde=None, alto=36, ancho=None, icono="", fondo=PANEL, fuente=None):
        super().__init__(padre, height=alto, bg=fondo, highlightthickness=0, bd=0, cursor="hand2")
        if ancho:
            self.configure(width=ancho)
        self.texto, self.comando, self.icono = texto, comando, icono
        self.color, self.hover, self.fg, self.borde = color, hover, fg, borde
        self.alto, self.fuente = alto, fuente
        self._actual = color
        self.bind("<Configure>", lambda e: self._dibujar())
        self.bind("<Enter>", lambda e: self._set(self.hover))
        self.bind("<Leave>", lambda e: self._set(self.color))
        self.bind("<ButtonRelease-1>", lambda e: self.comando())

    def _set(self, c):
        self._actual = c
        self._dibujar()

    def _dibujar(self):
        self.delete("all")
        w = self.winfo_width()
        rect_redondo(self, 1, 1, w - 1, self.alto - 1, 10, fill=self._actual,
                     outline=self.borde or self._actual)
        if self.icono:
            self.create_text(16, self.alto / 2, text=self.icono, fill=self.fg, font=self.fuente, anchor="w")
            self.create_text(38, self.alto / 2, text=self.texto, fill=self.fg, font=self.fuente, anchor="w")
        else:
            self.create_text(w / 2, self.alto / 2, text=self.texto, fill=self.fg, font=self.fuente)


def boton_secundario(padre, texto, comando, fondo=PANEL, **kw):
    return Boton(padre, texto, comando, color=CARD, hover=mezclar(CARD, ACENTO, 0.25),
                 fg=TEXTO, borde=BORDE, fondo=fondo, **kw)


class App(tk.Tk):
    def __init__(self, ruta_inicial=None):
        super().__init__()
        self.title("Red Logística · Módulo 1")
        self.geometry("1360x840")
        self.minsize(1100, 700)
        self.configure(bg=BG)

        self._fuentes()
        self._estilos()

        self.g = None
        self.pos_rel, self.pos = {}, {}
        self.item_nodo = {}     # id -> (círculo, halo)
        self.item_arista = {}   # (u, v) -> (línea, texto peso)
        self.anim_id = None
        self.radio = 20

        self._construir_ui()
        if ruta_inicial:
            self.var_nodos.set(ruta_inicial[0])
            self.var_aristas.set(ruta_inicial[1] if len(ruta_inicial) > 1 else "")
            self.after(150, self.cargar)

    # ================================================================
    #  Fuentes y estilos ttk
    # ================================================================
    def _fuentes(self):
        disp = set(tkfont.families())

        def elegir(opciones):
            return next((f for f in opciones if f in disp), "TkDefaultFont")

        sans = elegir(["Segoe UI Variable", "Segoe UI", "Inter", "SF Pro Display",
                       "Helvetica Neue", "Noto Sans", "DejaVu Sans"])
        mono = elegir(["Cascadia Code", "JetBrains Mono", "Consolas", "Menlo", "DejaVu Sans Mono"])
        self.f_titulo = (sans, 18, "bold")
        self.f_sub = (sans, 10)
        self.f_normal = (sans, 10)
        self.f_bold = (sans, 10, "bold")
        self.f_seccion = (sans, 8, "bold")
        self.f_chico = (sans, 8)
        self.f_nodo = (sans, 8, "bold")
        self.f_mono = (mono, 10)
        self.f_mono_b = (mono, 11, "bold")

    def _estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=PANEL, foreground=TEXTO, font=self.f_normal,
                    bordercolor=BORDE, lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL)
        # Combobox
        s.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXTO,
                    arrowcolor=TENUE, bordercolor=BORDE, lightcolor=CARD, darkcolor=CARD, padding=6)
        s.map("TCombobox", fieldbackground=[("readonly", CARD)], foreground=[("readonly", TEXTO)],
              selectbackground=[("readonly", CARD)], selectforeground=[("readonly", TEXTO)],
              bordercolor=[("focus", ACENTO)])
        self.option_add("*TCombobox*Listbox.background", CARD)
        self.option_add("*TCombobox*Listbox.foreground", TEXTO)
        self.option_add("*TCombobox*Listbox.selectBackground", ACENTO)
        self.option_add("*TCombobox*Listbox.font", self.f_normal)
        # Notebook
        s.configure("TNotebook", background=PANEL, borderwidth=0, tabmargins=(12, 8, 12, 0))
        s.configure("TNotebook.Tab", background=PANEL, foreground=TENUE, padding=(16, 7),
                    borderwidth=0, font=self.f_bold)
        s.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", TEXTO)],
              lightcolor=[("selected", CARD)], bordercolor=[("selected", CARD)],
              expand=[("selected", (0, 0, 0, 0))], padding=[("selected", (16, 7))])
        # Treeview (matriz)
        s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXTO,
                    rowheight=26, borderwidth=0, font=self.f_mono)
        s.configure("Treeview.Heading", background=PANEL, foreground=ACENTO_H, relief="flat",
                    font=self.f_bold, borderwidth=0)
        s.map("Treeview.Heading", background=[("active", CARD)])
        s.map("Treeview", background=[("selected", mezclar(CARD, ACENTO, 0.4))])
        s.map(".", background=[("disabled", PANEL), ("active", CARD)])
        # Slider
        s.configure("Horizontal.TScale", background=ACENTO, troughcolor=CARD, bordercolor=PANEL,
                    lightcolor=ACENTO, darkcolor=ACENTO, sliderlength=18)
        s.map("Horizontal.TScale", background=[("active", ACENTO_H)])
        # Scrollbars finas
        for o in ("Vertical", "Horizontal"):
            s.configure(f"{o}.TScrollbar", background=BORDE, troughcolor=CARD, bordercolor=CARD,
                        arrowcolor=TENUE, lightcolor=BORDE, darkcolor=BORDE, gripcount=0)
            s.map(f"{o}.TScrollbar", background=[("disabled", CARD), ("active", ACENTO)],
                  troughcolor=[("disabled", CARD)], arrowcolor=[("disabled", BORDE)])

    # ================================================================
    #  Construcción de la ventana
    # ================================================================
    def _construir_ui(self):
        raiz = tk.Frame(self, bg=BG)
        raiz.pack(fill=tk.BOTH, expand=True, padx=16, pady=14)
        raiz.columnconfigure(1, weight=1)
        raiz.rowconfigure(2, weight=3)
        raiz.rowconfigure(3, weight=2)

        self._encabezado(raiz)
        self._barra_carga(raiz)

        lateral = tk.Frame(raiz, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        lateral.grid(row=2, column=0, rowspan=2, sticky="nsew", padx=(0, 12), pady=(12, 0))
        self._panel_controles(lateral)

        # tarjeta del grafo
        tarjeta = tk.Frame(raiz, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        tarjeta.grid(row=2, column=1, sticky="nsew", pady=(12, 0))
        self.canvas = tk.Canvas(tarjeta, bg=CANVAS_BG, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        self.canvas.bind("<Configure>", lambda e: self.dibujar())

        # tarjeta de resultados
        abajo = tk.Frame(raiz, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        abajo.grid(row=3, column=1, sticky="nsew", pady=(12, 0))
        self.tabs = ttk.Notebook(abajo)
        self.tabs.pack(fill=tk.BOTH, expand=True)
        self.txt_res = self._tab_texto("Resultados")
        self.txt_lista = self._tab_texto("Lista de adyacencia")
        marco_m = tk.Frame(self.tabs, bg=CARD)
        self.tabs.add(marco_m, text="Matriz de adyacencia")
        self.tree_matriz = ttk.Treeview(marco_m, show="headings", height=6)
        sx = ttk.Scrollbar(marco_m, orient=tk.HORIZONTAL, command=self.tree_matriz.xview)
        sy = ttk.Scrollbar(marco_m, orient=tk.VERTICAL, command=self.tree_matriz.yview)
        self.tree_matriz.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        self.tree_matriz.tag_configure("par", background=mezclar(CARD, BG, 0.35))
        self.tree_matriz.tag_configure("total", foreground=ACENTO_H, font=self.f_mono,
                                       background=mezclar(CARD, ACENTO, 0.12))
        self.tree_matriz.tag_configure("tenue", foreground=TENUE)
        self.lbl_grados = tk.Label(marco_m, text="", bg=PANEL, fg=TEXTO, font=self.f_mono,
                                   anchor="w", padx=14, pady=8)
        self.lbl_grados.pack(side=tk.BOTTOM, fill=tk.X)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        sx.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree_matriz.pack(fill=tk.BOTH, expand=True)

        # barra de estado
        self.lbl_estado = tk.Label(raiz, text="●  Listo — carga una red para comenzar", bg=BG,
                                   fg=TENUE, font=self.f_chico, anchor="w")
        self.lbl_estado.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

    def _encabezado(self, raiz):
        head = tk.Frame(raiz, bg=BG)
        head.grid(row=0, column=0, columnspan=2, sticky="ew")
        logo = tk.Canvas(head, width=44, height=44, bg=BG, highlightthickness=0)
        logo.pack(side=tk.LEFT, padx=(0, 12))
        rect_redondo(logo, 2, 2, 42, 42, 12, fill=ACENTO, outline="")
        for (x1, y1, x2, y2) in [(14, 15, 30, 15), (14, 15, 22, 30), (30, 15, 22, 30)]:
            logo.create_line(x1, y1, x2, y2, fill="white", width=2)
        for (x, y) in [(14, 15), (30, 15), (22, 30)]:
            logo.create_oval(x - 4, y - 4, x + 4, y + 4, fill="white", outline="")

        tit = tk.Frame(head, bg=BG)
        tit.pack(side=tk.LEFT)
        tk.Label(tit, text="Optimizador de Red Logística", bg=BG, fg=TEXTO, font=self.f_titulo).pack(anchor="w")
        tk.Label(tit, text="Módulo 1  ·  Grafos, conectividad y red troncal", bg=BG, fg=TENUE,
                 font=self.f_sub).pack(anchor="w")

        chips = tk.Frame(head, bg=BG)
        chips.pack(side=tk.RIGHT)
        self.chip_v = self._chip(chips, "NODOS", "—")
        self.chip_e = self._chip(chips, "ARISTAS", "—")
        self.chip_c = self._chip(chips, "COMPONENTES", "—")
        self.chip_mst = self._chip(chips, "Σ MST", "—")

    def _chip(self, padre, titulo, valor):
        f = tk.Frame(padre, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        f.pack(side=tk.LEFT, padx=(8, 0), ipadx=12, ipady=4)
        tk.Label(f, text=titulo, bg=PANEL, fg=TENUE, font=self.f_seccion).pack(anchor="w", padx=10, pady=(4, 0))
        lbl = tk.Label(f, text=valor, bg=PANEL, fg=TEXTO, font=(self.f_titulo[0], 15, "bold"))
        lbl.pack(anchor="w", padx=10)
        return lbl

    def _entrada(self, padre, var):
        return tk.Entry(padre, textvariable=var, bg=CARD, fg=TEXTO, insertbackground=TEXTO,
                        relief="flat", font=self.f_normal, highlightthickness=1,
                        highlightbackground=BORDE, highlightcolor=ACENTO)

    def _barra_carga(self, raiz):
        barra = tk.Frame(raiz, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        barra.columnconfigure(1, weight=1)
        barra.columnconfigure(4, weight=1)
        self.var_nodos, self.var_aristas = tk.StringVar(), tk.StringVar()

        tk.Label(barra, text="NODOS  ·  .csv / .json", bg=PANEL, fg=TENUE,
                 font=self.f_seccion).grid(row=0, column=0, sticky="w", padx=(14, 8), pady=12)
        self._entrada(barra, self.var_nodos).grid(row=0, column=1, sticky="ew", ipady=7)
        boton_secundario(barra, "Examinar", self._buscar_nodos, ancho=96, alto=34,
                         fuente=self.f_normal).grid(row=0, column=2, padx=(8, 18))

        tk.Label(barra, text="ARISTAS  ·  .csv", bg=PANEL, fg=TENUE,
                 font=self.f_seccion).grid(row=0, column=3, sticky="w", padx=(0, 8))
        self._entrada(barra, self.var_aristas).grid(row=0, column=4, sticky="ew", ipady=7)
        boton_secundario(barra, "Examinar", self._buscar_aristas, ancho=96, alto=34,
                         fuente=self.f_normal).grid(row=0, column=5, padx=(8, 12))

        Boton(barra, "Cargar red", self.cargar, icono="⤓", ancho=140, alto=34,
              fuente=self.f_bold).grid(row=0, column=6, padx=(0, 14))

    def _tab_texto(self, titulo):
        marco = tk.Frame(self.tabs, bg=CARD)
        self.tabs.add(marco, text=titulo)
        txt = tk.Text(marco, wrap="none", height=8, font=self.f_mono, bg=CARD, fg=TEXTO, relief="flat",
                      insertbackground=TEXTO, padx=16, pady=12, highlightthickness=0,
                      selectbackground=mezclar(CARD, ACENTO, 0.5), spacing1=2, spacing3=2)
        sy = ttk.Scrollbar(marco, command=txt.yview)
        txt.configure(yscrollcommand=sy.set)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.tag_configure("h", foreground=ACENTO_H, font=self.f_mono_b, spacing3=6)
        txt.tag_configure("ok", foreground=COLOR_OK)
        txt.tag_configure("warn", foreground=COLOR_WARN)
        txt.tag_configure("tenue", foreground=TENUE)
        txt.tag_configure("ruta", foreground=COLOR_RUTA)
        txt.tag_configure("visita", foreground=COLOR_VISITA)
        txt.tag_configure("mst", foreground=COLOR_MST)
        txt.tag_configure("total", foreground=COLOR_MST, font=self.f_mono_b,
                          background=mezclar(CARD, COLOR_MST, 0.12), lmargin1=4, spacing1=4, spacing3=4)
        return txt

    def _panel_controles(self, p):
        cont = tk.Frame(p, bg=PANEL)
        cont.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        def seccion(t, primero=False):
            tk.Label(cont, text=t, bg=PANEL, fg=TENUE, font=self.f_seccion).pack(
                anchor="w", pady=(0 if primero else 10, 4))

        def boton(texto, icono, cmd):
            boton_secundario(cont, texto, cmd, icono=icono, alto=32, ancho=236,
                             fuente=self.f_normal).pack(fill=tk.X, pady=2)

        seccion("PUNTOS DE LA RED", primero=True)
        fila = tk.Frame(cont, bg=PANEL)
        fila.pack(fill=tk.X)
        for col, (txt, attr) in enumerate([("Origen", "cb_origen"), ("Destino", "cb_destino")]):
            f = tk.Frame(fila, bg=PANEL)
            f.grid(row=0, column=col, sticky="ew", padx=(0, 6) if col == 0 else (6, 0))
            fila.columnconfigure(col, weight=1)
            tk.Label(f, text=txt, bg=PANEL, fg=TEXTO, font=self.f_chico).pack(anchor="w")
            cb = ttk.Combobox(f, state="readonly", width=10, font=self.f_normal)
            cb.pack(fill=tk.X, pady=(2, 0))
            setattr(self, attr, cb)

        seccion("RECORRIDOS")
        boton("Recorrer BFS", "◉", lambda: self.recorrer("BFS"))
        boton("Recorrer DFS", "◎", lambda: self.recorrer("DFS"))
        boton("Ruta con menos paradas", "➜", self.ruta_bfs)

        seccion("CONECTIVIDAD  ·  DFS")
        boton("Analizar conectividad", "◈", self.conectividad)
        boton("Detectar ciclo", "↻", self.ciclo)

        seccion("RED TRONCAL  ·  MST")
        boton("Prim  (matriz)", "✦", lambda: self.mst("Prim"))
        boton("Kruskal  (Union-Find)", "✧", lambda: self.mst("Kruskal"))
        self.var_solo_troncal = tk.BooleanVar(value=True)
        tk.Checkbutton(cont, text="Solo bodegas y centros", variable=self.var_solo_troncal,
                       bg=PANEL, fg=TEXTO, selectcolor=CARD, activebackground=PANEL,
                       activeforeground=TEXTO, font=self.f_chico, highlightthickness=0,
                       bd=0).pack(anchor="w", pady=(4, 0))

        seccion("ESTRUCTURAS")
        boton("Comparar lista vs matriz", "⚖", self.comparar_estructuras)

        seccion("VELOCIDAD DE ANIMACIÓN")
        self.var_vel = tk.IntVar(value=600)
        self.var_lento = tk.DoubleVar(value=600)
        ttk.Scale(cont, from_=1500, to=100, variable=self.var_lento,
                  command=lambda v: self.var_vel.set(int(float(v)))).pack(fill=tk.X, pady=(2, 2))
        lbl = tk.Frame(cont, bg=PANEL)
        lbl.pack(fill=tk.X)
        tk.Label(lbl, text="lenta", bg=PANEL, fg=TENUE, font=self.f_chico).pack(side=tk.LEFT)
        tk.Label(lbl, text="rápida", bg=PANEL, fg=TENUE, font=self.f_chico).pack(side=tk.RIGHT)

        Boton(cont, "Limpiar resaltado", self.dibujar, color=PANEL, hover=CARD, fg=TENUE,
              borde=BORDE, alto=30, fuente=self.f_chico).pack(fill=tk.X, pady=(10, 0))

    # ================================================================
    #  Carga
    # ================================================================
    def _buscar_nodos(self):
        r = filedialog.askopenfilename(filetypes=[("CSV o JSON", "*.csv *.json"), ("Todos", "*.*")])
        if r:
            self.var_nodos.set(r)
            if r.lower().endswith(".csv") and not self.var_aristas.get():
                cand = os.path.join(os.path.dirname(r), os.path.basename(r).replace("nodos", "aristas"))
                if cand != r and os.path.exists(cand):
                    self.var_aristas.set(cand)

    def _buscar_aristas(self):
        r = filedialog.askopenfilename(filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if r:
            self.var_aristas.set(r)

    def cargar(self):
        ruta = self.var_nodos.get().strip()
        try:
            if ruta.lower().endswith(".json"):
                g, adv = cargar_json(ruta)
            else:
                g, adv = cargar_csv(ruta, self.var_aristas.get().strip())
        except FileNotFoundError as e:
            messagebox.showerror("Archivo no encontrado", f"No existe el archivo:\n{e.filename}")
            return
        except ErrorCarga as e:  # vacío, columnas que faltan, JSON inválido
            messagebox.showerror("No se pudo cargar la red", str(e))
            return
        except Exception as e:  # cualquier otro problema inesperado: avisar sin cerrar
            messagebox.showerror("Error al cargar", f"{type(e).__name__}: {e}")
            return

        self.g = g
        ids = list(g.nodos)
        self.cb_origen["values"] = ids
        self.cb_destino["values"] = ids
        bodegas = [n for n in ids if g.nodos[n]["tipo"] == "bodega"]
        if ids:
            self.cb_origen.set(bodegas[0] if bodegas else ids[0])
            entregas = [n for n in ids if g.nodos[n]["tipo"] == "punto_entrega"]
            self.cb_destino.set(entregas[0] if entregas else ids[-1])

        self.chip_v.config(text=str(g.num_nodos()))
        self.chip_e.config(text=str(g.num_aristas()))
        self.chip_c.config(text=str(len(componentes_conexas(g))))
        self.chip_mst.config(text="—")

        self._grados = g.grados()            # para la tarjeta de información de cada nodo
        self._calcular_posiciones()
        self.dibujar()
        self._llenar_lista()
        self._llenar_matriz()
        self._limpiar_res()
        self._linea("Red cargada", "h")
        self._linea(f"|V| = {g.num_nodos()}    |E| = {g.num_aristas()}    archivo: {os.path.basename(ruta)}")
        if not adv:
            self._linea("✓ Sin errores en los archivos", "ok")
        for a in adv:
            self._linea(f"⚠ {a}", "warn")
        self._estado(f"Red cargada desde {os.path.basename(ruta)}")

    # ================================================================
    #  Dibujo del grafo
    # ================================================================
    def _calcular_posiciones(self):
        """Layout por capas (bodegas / centros / entregas) + heurística del baricentro."""
        self.pos_rel = {}
        if not self.g:
            return
        n = self.g.num_nodos()
        if n > 120:  # redes grandes: círculo
            for i, nodo in enumerate(self.g.nodos):
                ang = 2 * math.pi * i / n
                self.pos_rel[nodo] = (0.5 + 0.45 * math.cos(ang), 0.5 + 0.45 * math.sin(ang))
            return
        capas = {"bodega": [], "centro": [], "punto_entrega": []}
        otros = []
        for nodo, info in self.g.nodos.items():
            capas.get(info["tipo"], otros).append(nodo)
        filas = [c for c in (capas["bodega"], capas["centro"], capas["punto_entrega"], otros) if c]

        vecinos = {v: set() for v in self.g.nodos}
        for a in self.g.aristas(solo_activas=False):
            vecinos[a.origen].add(a.destino)
            vecinos[a.destino].add(a.origen)
        x_prev = {}
        for fi, fila in enumerate(filas):
            if fi > 0:
                def bary(v, fila=fila):
                    xs = [x_prev[u] for u in vecinos[v] if u in x_prev]
                    return sum(xs) / len(xs) if xs else 2.0
                fila.sort(key=bary)
            for ci, nodo in enumerate(fila):
                x_prev[nodo] = (ci + 0.5) / len(fila)
        for fi, fila in enumerate(filas):
            y = fi / (len(filas) - 1) if len(filas) > 1 else 0.5
            for ci, nodo in enumerate(fila):
                x = (ci + 0.5) / len(fila)
                desfase = 0.07 if ci % 2 and len(fila) > 5 and fi < len(filas) - 1 else 0
                self.pos_rel[nodo] = (x, y + desfase)

    def _fondo_grid(self, W, H):
        c = self.canvas
        for x in range(14, W, 28):
            for y in range(14, H, 28):
                c.create_rectangle(x, y, x + 1, y + 1, fill=PUNTO_GRID, outline="")

    def dibujar(self):
        if self.anim_id:
            self.after_cancel(self.anim_id)
            self.anim_id = None
        c = self.canvas
        c.delete("all")
        self.item_nodo.clear()
        self.item_arista.clear()
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 200)
        self._fondo_grid(W, H)
        self._leyenda(W)
        if self.g is not None and self.g.num_nodos() == 0:
            c.create_text(W / 2, H / 2 - 18, text="∅", fill=BORDE, font=(self.f_titulo[0], 40))
            c.create_text(W / 2, H / 2 + 30, text="La red cargada no tiene nodos: revisa el archivo de nodos",
                          fill=COLOR_WARN, font=self.f_sub)
            return
        if not self.g:
            c.create_text(W / 2, H / 2 - 18, text="◎", fill=BORDE, font=(self.f_titulo[0], 40))
            c.create_text(W / 2, H / 2 + 30, text="Carga un archivo .csv o .json para visualizar la red",
                          fill=TENUE, font=self.f_sub)
            return

        mx, arriba, abajo = 60, 78, 50   # franja superior libre para la insignia Σ MST
        self.pos = {k: (mx + x * (W - 2 * mx), arriba + y * (H - arriba - abajo))
                    for k, (x, y) in self.pos_rel.items()}
        grande = self.g.num_nodos() > 120
        self.radio = 4 if grande else 20

        for a in self.g.aristas(solo_activas=False):
            hay_inversa = any(b.destino == a.origen for b in self.g.adyacencia[a.destino])
            self.item_arista[(a.origen, a.destino)] = self._dibujar_arista(a, hay_inversa, grande)

        for nodo, (x, y) in self.pos.items():
            r = self.radio
            col = COLOR_TIPO.get(self.g.nodos[nodo]["tipo"], "#94a3b8")
            etiqueta = f"n::{nodo}"          # etiqueta común a todo lo que dibuja este nodo
            halo = c.create_oval(x - r - 7, y - r - 7, x + r + 7, y + r + 7,
                                 fill=mezclar(col, CANVAS_BG, 0.82), outline="", tags=(etiqueta,))
            circ = c.create_oval(x - r, y - r, x + r, y + r, fill=col,
                                 outline=mezclar(col, "#ffffff", 0.35), width=2, tags=(etiqueta,))
            self.item_nodo[nodo] = (circ, halo, col)
            # pasar el mouse sobre el nodo muestra su información
            c.tag_bind(etiqueta, "<Enter>", lambda e, n=nodo: self._mostrar_info(n))
            c.tag_bind(etiqueta, "<Leave>", lambda e: self._ocultar_info())
            if not grande:
                c.create_text(x, y, text=nodo, fill=BG, font=self.f_nodo, tags=(etiqueta,))
                nombre = self.g.nodos[nodo]["nombre"].replace("_", " ")
                nombre = nombre if len(nombre) <= 18 else nombre[:17] + "…"
                c.create_text(x, y + r + 14, text=nombre, fill=TENUE, font=self.f_chico)

    def _dibujar_arista(self, a, curvar, grande):
        c = self.canvas
        (x1, y1), (x2, y2) = self.pos[a.origen], self.pos[a.destino]
        d = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        r = self.radio + (3 if not grande else 0)
        sx, sy = x1 + ux * r, y1 + uy * r
        ex, ey = x2 - ux * (r + 3), y2 - uy * (r + 3)
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        rodea = False
        if curvar:  # ida y vuelta (u -> v y v -> u): cada una hacia un lado
            mx, my = mx - uy * 22, my + ux * 22
        elif not grande and self._tapa_otro_nodo(a.origen, a.destino):
            # la línea recta pasaría por encima de otro nodo (p. ej. P03 -> P01 sobre P02):
            # se curva hacia arriba para que no parezca que sale de ese nodo
            px, py = -uy, ux
            if py > 0 or (abs(py) < 1e-6 and px > 0):
                px, py = -px, -py
            mx, my = mx + px * 60, my + py * 60
            rodea = True
        estilo = dict(fill=COLOR_ARISTA, width=1 if grande else 2, capstyle=tk.ROUND,
                      arrow=None if grande else tk.LAST, arrowshape=(11, 13, 5))
        if not a.activa:
            estilo.update(dash=(4, 4), fill=mezclar(TENUE, CANVAS_BG, 0.4))
        linea = c.create_line(sx, sy, mx, my, ex, ey, smooth=True, **estilo)
        texto = None
        if not grande:
            # si la arista rodea un nodo, la etiqueta va sobre la curva (su punto medio)
            lx, ly = ((sx + 2 * mx + ex) / 4, (sy + 2 * my + ey) / 4) if rodea else (mx, my)
            etiqueta = f"{a.costo:g}"
            w = 7 * len(etiqueta) + 12
            rect_redondo(c, lx - w / 2, ly - 10, lx + w / 2, ly + 10, 9,
                         fill=PANEL, outline=BORDE)
            texto = c.create_text(lx, ly, text=etiqueta, fill=TENUE if a.activa else BORDE,
                                  font=self.f_chico)
        return linea, texto

    def _tapa_otro_nodo(self, u, v):
        """¿El segmento recto u -> v pasa por encima de algún otro nodo?"""
        (x1, y1), (x2, y2) = self.pos[u], self.pos[v]
        dx, dy = x2 - x1, y2 - y1
        largo2 = dx * dx + dy * dy or 1
        for n, (x, y) in self.pos.items():
            if n in (u, v):
                continue
            t = ((x - x1) * dx + (y - y1) * dy) / largo2
            if 0 < t < 1:
                cx, cy = x1 + t * dx, y1 + t * dy
                if math.hypot(x - cx, y - cy) < self.radio + 10:
                    return True
        return False

    # ---------- leyenda e información del nodo ----------
    def _leyenda(self, W):
        """Leyenda en una fila, arriba a la derecha del grafo."""
        c = self.canvas
        x = W - 16
        elementos = [("Tramo cerrado", None), ("Entrega", "punto_entrega"), ("Centro", "centro"),
                     ("Bodega", "bodega")]
        for texto, tipo in elementos:          # se dibuja de derecha a izquierda
            t = c.create_text(x, 29, text=texto, anchor="e", fill=TENUE, font=self.f_chico)
            x1 = c.bbox(t)[0]
            if tipo:
                col = COLOR_TIPO[tipo]
                c.create_oval(x1 - 18, 23, x1 - 6, 35, fill=col, outline="")
                x = x1 - 30
            else:
                c.create_line(x1 - 26, 29, x1 - 6, 29, dash=(3, 3), fill=TENUE, width=2)
                x = x1 - 40

    def _mostrar_info(self, nodo):
        """Tarjeta con nombre, tipo y grados del nodo bajo el mouse."""
        self._ocultar_info()
        if nodo not in self.pos:
            return
        c = self.canvas
        info = self.g.nodos[nodo]
        g_sal, g_ent = self._grados[0][nodo], self._grados[1][nodo]
        lineas = [
            (f"{nodo}  ·  {info['nombre'].replace('_', ' ')}", TEXTO, self.f_bold),
            (f"Tipo: {NOMBRE_TIPO.get(info['tipo'], info['tipo'])}", COLOR_TIPO.get(info['tipo'], TENUE), self.f_normal),
            (f"Grado de salida:   {g_sal}", TEXTO, self.f_normal),
            (f"Grado de entrada:  {g_ent}", TEXTO, self.f_normal),
            (f"Grado total:       {g_sal + g_ent}", TEXTO, self.f_normal),
        ]
        x, y = self.pos[nodo]
        r = self.radio + 12
        ids = [c.create_text(0, 0, text=t, anchor="nw", fill=col, font=f, tags=("info",))
               for t, col, f in lineas]
        ancho = max(c.bbox(i)[2] - c.bbox(i)[0] for i in ids) + 28
        alto = 22 * len(lineas) + 18
        # a la derecha del nodo; si no cabe, a la izquierda. Que no se salga por arriba/abajo
        W, H = c.winfo_width(), c.winfo_height()
        x0 = x + r if x + r + ancho < W - 8 else x - r - ancho
        y0 = min(max(8, y - alto / 2), H - alto - 8)
        fondo = rect_redondo(c, x0, y0, x0 + ancho, y0 + alto, 12, fill=PANEL,
                             outline=COLOR_TIPO.get(info["tipo"], BORDE), width=1.5, tags=("info",))
        for k, i in enumerate(ids):
            c.coords(i, x0 + 14, y0 + 10 + 22 * k)
        c.tag_lower(fondo, ids[0])
        c.tag_raise("info")

    def _ocultar_info(self):
        self.canvas.delete("info")

    # ---------- helpers de resaltado ----------
    def _pintar_nodo(self, nodo, color):
        if nodo in self.item_nodo:
            circ, halo, _ = self.item_nodo[nodo]
            self.canvas.itemconfig(halo, fill=mezclar(color, CANVAS_BG, 0.55))
            self.canvas.itemconfig(circ, outline=color, width=3)

    def _pintar_arista(self, u, v, color, no_dirigida=False, costo=None):
        """Resalta la arista u -> v. Con no_dirigida=True (MST) acepta también v -> u,
        pero pinta SOLO UNA: la del tramo que el algoritmo eligió (mismo costo).
        Así, si existe ida y vuelta (B02 -> C04 y C04 -> B02), no se pintan las dos."""
        claves = [(u, v)]
        if no_dirigida:
            def costo_de(k):
                return next((a.costo for a in self.g.adyacencia.get(k[0], [])
                             if a.destino == k[1] and a.activa), None)
            candidatas = [k for k in ((u, v), (v, u)) if k in self.item_arista and costo_de(k) is not None]
            exactas = [k for k in candidatas if costo is None or costo_de(k) == costo]
            claves = (exactas or candidatas)[:1]
        for k in claves:
            if k in self.item_arista:
                linea, texto = self.item_arista[k]
                self.canvas.itemconfig(linea, fill=color, width=4)
                if texto:
                    self.canvas.itemconfig(texto, fill=color)
                return

    def _etiqueta_orden(self, nodo, i, color):
        x, y = self.pos[nodo]
        r = self.radio
        cx, cy = x + r * 0.8, y - r * 0.8
        self.canvas.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, fill=color, outline=CANVAS_BG, width=2)
        self.canvas.create_text(cx, cy, text=str(i), fill=BG, font=self.f_nodo)

    # ================================================================
    #  Acciones (llaman a la capa de algoritmos)
    # ================================================================
    def _requiere_red(self):
        if not self.g or self.g.num_nodos() == 0:
            messagebox.showinfo("Sin red", "Primero carga una red.")
            return False
        return True

    def recorrer(self, tipo):
        if not self._requiere_red():
            return
        origen = self.cb_origen.get()
        orden, arbol = (bfs_orden if tipo == "BFS" else dfs_orden)(self.g, origen)
        self.dibujar()
        padre_de = {v: u for u, v in arbol}
        self._limpiar_res()
        self._linea(f"Recorrido {tipo} desde {origen}", "h")
        self._linea("  " + "  →  ".join(orden), "visita")
        if tipo == "BFS":
            # niveles = a cuántas paradas está cada nodo del origen
            niveles = bfs_niveles(self.g, origen)
            por_nivel = {}
            for nodo, k in niveles.items():
                por_nivel.setdefault(k, []).append(nodo)
            for k in sorted(por_nivel):
                self._linea(f"  Nivel {k}  ({k} parada{'s' if k != 1 else ''}):  " + ", ".join(por_nivel[k]))
        faltan = [n for n in self.g.nodos if n not in set(orden)]
        if faltan:
            self._linea(f"⚠ No alcanzados desde {origen}: {', '.join(faltan)}", "warn")
        else:
            self._linea("✓ Se visitaron todos los nodos", "ok")
        self._linea(f"Complejidad: O(|V| + |E|)   ·   {'cola (FIFO)' if tipo == 'BFS' else 'pila (LIFO)'}", "tenue")
        self._estado(f"Animando {tipo}…")

        def paso(i=0):
            if i >= len(orden):
                self.anim_id = None
                self._estado(f"{tipo} terminado · {len(orden)} nodos visitados")
                return
            nodo = orden[i]
            if nodo in padre_de:
                self._pintar_arista(padre_de[nodo], nodo, COLOR_VISITA)
            self._pintar_nodo(nodo, COLOR_VISITA)
            self._etiqueta_orden(nodo, i + 1, COLOR_VISITA)
            self.anim_id = self.after(int(self.var_vel.get()), paso, i + 1)
        paso()

    def ruta_bfs(self):
        if not self._requiere_red():
            return
        o, d = self.cb_origen.get(), self.cb_destino.get()
        ruta = bfs_ruta(self.g, o, d)
        self.dibujar()
        self._limpiar_res()
        self._linea(f"Ruta con menos paradas  {o} → {d}", "h")
        if ruta is None:
            self._linea(f"⚠ No existe ruta de {o} a {d}.", "warn")
            self._estado("Sin ruta")
            return
        for u, v in zip(ruta, ruta[1:]):
            self._pintar_arista(u, v, COLOR_RUTA)
        for n in ruta:
            self._pintar_nodo(n, COLOR_RUTA)
        self._linea("  " + "  →  ".join(ruta), "ruta")
        self._linea(f"Tramos: {len(ruta) - 1}   ·   BFS ignora los pesos (cuenta paradas)", "tenue")
        self._estado(f"Ruta encontrada · {len(ruta) - 1} tramos")

    def conectividad(self):
        if not self._requiere_red():
            return
        o = self.cb_origen.get()
        conexo, faltan = verificar_conectividad(self.g, o)
        aislados = nodos_aislados(self.g)
        comps = componentes_conexas(self.g)
        self.dibujar()
        for n in faltan:
            self._pintar_nodo(n, COLOR_WARN)
        self._limpiar_res()
        self._linea(f"Conectividad desde {o}  (DFS)", "h")
        if conexo:
            self._linea("✓ Desde el origen se llega a toda la red", "ok")
        else:
            self._linea(f"⚠ No alcanzables (marcados en coral): {', '.join(sorted(faltan))}", "warn")
        self._linea(f"Nodos aislados: {', '.join(aislados) if aislados else 'ninguno'}",
                    "warn" if aislados else "ok")
        self._linea(f"Componentes conexas (sin dirección): {len(comps)}")
        for i, comp in enumerate(comps, 1):
            self._linea(f"   {i}.  {', '.join(comp)}", "tenue")
        self._estado("Análisis de conectividad listo")

    def ciclo(self):
        if not self._requiere_red():
            return
        cic = detectar_ciclo(self.g)
        self.dibujar()
        self._limpiar_res()
        self._linea("Detección de ciclos  (DFS · blanco / gris / negro)", "h")
        if not cic:
            self._linea("✓ No hay ciclos dirigidos en la red", "ok")
            self._estado("Sin ciclos")
            return
        for u, v in zip(cic, cic[1:]):
            self._pintar_arista(u, v, COLOR_CICLO)
            self._pintar_nodo(u, COLOR_CICLO)
        self._linea("  " + "  →  ".join(cic), "warn")
        self._linea("Se encontró una arista de retroceso hacia un nodo GRIS", "tenue")
        self._estado("Ciclo encontrado")

    def mst(self, algoritmo):
        if not self._requiere_red():
            return
        tipos = ("bodega", "centro") if self.var_solo_troncal.get() else None
        r = prim(self.g, tipos, inicio=self.cb_origen.get()) if algoritmo == "Prim" else kruskal(self.g, tipos)
        self.dibujar()
        aristas = r["aristas"]
        n_incl = sum(1 for i in self.g.nodos.values() if tipos is None or i["tipo"] in tipos)

        # ---------- resultados: tabla paso a paso con sumatoria acumulada ----------
        self._limpiar_res()
        self._linea(f"MST · {algoritmo}   ({'bodegas + centros' if tipos else 'toda la red'}, no dirigido)", "h")
        self._linea("   Paso   Arista            Costo     Σ acumulada", "tenue")
        acumulado = 0.0
        if algoritmo == "Kruskal":
            # Kruskal: aristas en orden de costo; se descartan las que formarían ciclo
            paso = 0
            for u, v, c, ok in r["pasos"]:
                if ok:
                    paso += 1
                    acumulado += c
                    self._linea(f"   {paso:>3}    {u} — {v}".ljust(28) + f"{c:>6g}     {acumulado:>8g}", "mst")
                else:
                    self._linea(f"     ✗    {u} — {v}".ljust(28) + f"{c:>6g}     descartada (ciclo)", "tenue")
        else:
            # Prim: aristas en el orden en que se agregan al árbol
            for paso, (u, v, c) in enumerate(aristas, 1):
                acumulado += c
                self._linea(f"   {paso:>3}    {u} — {v}".ljust(28) + f"{c:>6g}     {acumulado:>8g}", "mst")

        suma = " + ".join(f"{c:g}" for _, _, c in aristas) or "0"
        self._linea("")
        self._linea(f"Σ MST = {suma} = {r['costo_total']:g}", "total")
        self._linea(f"Aristas en el MST: {len(aristas)}    (|V| − 1 = {max(n_incl - 1, 0)})")
        if r["es_bosque"]:
            self._linea(f"⚠ Red troncal NO conexa → bosque de {r['num_componentes']} árboles", "warn")
        self._linea("Complejidad: " + ("O(|V|²) recorriendo la matriz" if algoritmo == "Prim"
                                       else "O(|E| log |E|) por el ordenamiento"), "tenue")
        self.chip_mst.config(text=f"{r['costo_total']:g}")

        # ---------- animación: se agrega una arista por paso y se actualiza Σ ----------
        insignia = self._insignia_mst(algoritmo, 0, 0, len(aristas))

        def paso_anim(i=0, total=0.0):
            if i >= len(aristas):
                self.anim_id = None
                self._estado(f"MST con {algoritmo} · Σ MST = {r['costo_total']:g}")
                return
            u, v, c = aristas[i]
            self._pintar_arista(u, v, COLOR_MST, no_dirigida=True, costo=c)
            self._pintar_nodo(u, COLOR_MST)
            self._pintar_nodo(v, COLOR_MST)
            total += c
            self._actualizar_insignia(insignia, algoritmo, total, i + 1, len(aristas))
            self.anim_id = self.after(int(self.var_vel.get()), paso_anim, i + 1, total)
        self._estado(f"Construyendo MST con {algoritmo}…")
        paso_anim()

    def _insignia_mst(self, algoritmo, total, k, n):
        """Tarjeta en la esquina del grafo con la sumatoria del MST."""
        c = self.canvas
        fondo = rect_redondo(c, 14, 12, 330, 46, 14, fill=PANEL, outline=COLOR_MST, width=1.5)
        t1 = c.create_text(30, 29, anchor="w", fill=TENUE, font=self.f_seccion, text="")
        t2 = c.create_text(314, 29, anchor="e", fill=COLOR_MST, font=(self.f_titulo[0], 14, "bold"), text="")
        ins = (fondo, t1, t2)
        self._actualizar_insignia(ins, algoritmo, total, k, n)
        return ins

    def _actualizar_insignia(self, ins, algoritmo, total, k, n):
        _, t1, t2 = ins
        self.canvas.itemconfig(t1, text=f"Σ MST  ·  {algoritmo.upper()}  ·  ARISTA {k}/{n}")
        self.canvas.itemconfig(t2, text=f"= {total:g}")

    def comparar_estructuras(self):
        """Mide memoria y tiempo de consulta de la lista y la matriz (src/benchmark.py)."""
        if not self._requiere_red():
            return
        self._estado("Midiendo lista vs matriz…")
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            actual = comparar(self.g)
            escalado = comparar_escalado()
        finally:
            self.config(cursor="")

        kb = lambda b: f"{b / 1024:,.1f} KB"
        ms = lambda t: f"{t * 1000:.2f} ms"
        self._limpiar_res()
        self._linea("Lista vs matriz de adyacencia", "h")
        self._linea(f"Red cargada: |V| = {actual['nodos']}, |E| = {actual['aristas']}   ·   "
                    f"{actual['consultas']:,} consultas \"¿existe u → v?\" con pares al azar".replace(",", " "))
        self._linea(f"   Memoria   lista {kb(actual['mem_lista']):>10}   matriz {kb(actual['mem_matriz']):>10}")
        self._linea(f"   Consultas lista {ms(actual['t_lista']):>10}   matriz {ms(actual['t_matriz']):>10}")
        self._linea("")
        self._linea("Redes generadas al azar (3 tramos de salida por nodo)", "h")
        self._linea("     |V|     |E|    Lista (KB)    Matriz (KB)   Matriz/Lista    Consulta lista   Consulta matriz", "tenue")
        for r in escalado:
            veces = r["mem_matriz"] / r["mem_lista"]
            self._linea(f"   {r['nodos']:>5}  {r['aristas']:>6}  {r['mem_lista'] / 1024:>12,.1f}  {r['mem_matriz'] / 1024:>13,.1f}"
                        f"  {veces:>11,.0f}×  {ms(r['t_lista']):>16}  {ms(r['t_matriz']):>16}", "mst")
        ultimo = escalado[-1]
        self._linea("")
        self._linea(f"Memoria: la lista crece como O(|V| + |E|) y la matriz como O(|V|²). Con {ultimo['nodos']} nodos "
                    f"la matriz ocupa {ultimo['mem_matriz'] / ultimo['mem_lista']:,.0f} veces más.")
        self._linea("Consulta: la matriz responde en O(1) (una celda); la lista en O(grado de u), "
                    "rápida aquí porque cada nodo tiene pocos tramos.")
        self._linea("Se mide la estructura (contenedores y referencias) con sys.getsizeof y el tiempo con "
                    "time.perf_counter.", "tenue")
        self._estado("Comparación lista vs matriz lista")

    # ================================================================
    #  Pestañas de lista y matriz
    # ================================================================
    def _llenar_lista(self):
        t = self.txt_lista
        t.delete("1.0", tk.END)
        for nodo, lista in self.g.adyacencia.items():
            t.insert(tk.END, f"{nodo:>6}  →  ", "h")
            if not lista:
                t.insert(tk.END, "∅\n", "tenue")
                continue
            for i, a in enumerate(lista):
                t.insert(tk.END, a.destino, "ok" if a.activa else "warn")
                t.insert(tk.END, f" (c={a.costo:g}, cap={a.capacidad:g}{'' if a.activa else ', cerrada'})", "tenue")
                t.insert(tk.END, ",  " if i < len(lista) - 1 else "\n")
        v, e = self.g.num_nodos(), self.g.num_aristas()
        salida, entrada = self.g.grados()
        t.insert(tk.END, f"\nΣ grados de salida = {sum(salida.values())}   ·   "
                         f"Σ grados de entrada = {sum(entrada.values())}   ·   "
                         f"Σ grados = {sum(salida.values()) + sum(entrada.values())} = 2|E|\n", "h")
        t.insert(tk.END, f"Entradas almacenadas: |V| + |E| = {v} + {e} = {v + e}   →   O(|V| + |E|)\n", "tenue")

    def _llenar_matriz(self):
        t = self.tree_matriz
        t.delete(*t.get_children())
        v = self.g.num_nodos()
        if v > 60:
            t["columns"] = ("info",)
            t.heading("info", text="Matriz")
            t.column("info", width=700, anchor="w")
            t.insert("", tk.END, values=(f"Matriz de {v}×{v} = {v * v} celdas (demasiado grande para mostrar).",))
            salida, entrada = self.g.grados()
            self.lbl_grados.config(text=f"Σ grados = {sum(salida.values()) + sum(entrada.values())} = 2|E|")
            self.g.construir_matriz()
            return
        matriz = self.g.construir_matriz()
        ids = list(self.g.nodos)
        salida, entrada = self.g.grados()
        t["columns"] = ["_"] + ids + ["g_sal", "g_tot"]
        t.heading("_", text="")
        ancho = max(44, min(58, (self.tree_matriz.winfo_width() - 290) // max(v, 1)))
        t.column("_", width=108, anchor="center", stretch=False)
        for n in ids:
            t.heading(n, text=n)
            t.column(n, width=ancho, anchor="center", stretch=False)
        t.heading("g_sal", text="G. salida")
        t.column("g_sal", width=82, anchor="center", stretch=False)
        t.heading("g_tot", text="G. total")
        t.column("g_tot", width=82, anchor="center", stretch=False)

        # filas: costos de la matriz (0 = no hay tramo) + grado de salida y grado total
        for i, fila in enumerate(matriz):
            n = ids[i]
            celdas = [f"{c[0]:g}" if c else "0" for c in fila]
            t.insert("", tk.END, values=[n] + celdas + [salida[n], salida[n] + entrada[n]],
                     tags=("par",) if i % 2 else ())

        # fila final: grado de entrada de cada columna
        e = self.g.num_aristas()
        s_sal, s_ent = sum(salida.values()), sum(entrada.values())
        t.insert("", tk.END, values=["Grado ent."] + [entrada[n] for n in ids] + [s_sal, s_sal + s_ent],
                 tags=("total",))
        self.lbl_grados.config(
            text=f"Σ salida = {s_sal}  ·  Σ entrada = {s_ent}  ·  "
                 f"Σ grados = {s_sal} + {s_ent} = {s_sal + s_ent} = 2|E|    │   "
                 f"matriz {v * v} celdas  vs  lista {v + e}")

    # ---------- salida de texto ----------
    def _limpiar_res(self):
        self.txt_res.delete("1.0", tk.END)
        self.tabs.select(0)

    def _linea(self, texto, tag=None):
        self.txt_res.insert(tk.END, texto + "\n", tag or ())

    def _estado(self, texto):
        self.lbl_estado.config(text=f"●  {texto}")


def ejecutar(rutas=None):
    App(rutas).mainloop()
