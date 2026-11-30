# Gráfico das CONSULTAS TOPOLÓGICAS (operações complexas), por objeto .obj.
#
# Um gráfico por objeto: barras agrupadas por consulta, uma barra por estrutura,
# em escala linear (a altura da barra é proporcional ao tempo). Deixa visível o
# contraste Θ(F) (lista de faces / vértices-faces) × O(g) (winged / half) e as
# consultas que a Lista de Adjacência não representa (faces).
#
# Lê results/<obj>/topologia.csv (gerado por results/bench_topologia.py) e
# salva em results/<obj>/imgs/topologia.png. Requer matplotlib.
#
#     python grafico_topologia.py            # todos os objetos com topologia.csv

import csv
import os
import statistics as st
from collections import defaultdict

from _dados import RESULTS_DIR, INK2, MUTED, BASELINE, aplicar_estilo, salvar
import matplotlib.pyplot as plt

# Estrutura -> (rótulo, cor). Paleta validada (dataviz): as 3 primeiras iguais aos
# outros gráficos; magenta/violet para winged/half. Cor segue a ENTIDADE.
ESTRUTURAS = [
    ("face_list",        "Lista de Faces",  "#2a78d6"),
    ("vertex_face_list", "Vértices-Faces",  "#1baf7a"),
    ("adjacency_list",   "Adjacência",      "#eda100"),
    ("winged_edge",      "Winged-edge",     "#e87ba4"),
    ("half_edge",        "Half-edge",       "#4a3aa7"),
]
CONSULTAS = [
    ("faces_aresta",    "Faces de\numa aresta"),
    ("faces_vertice",   "Faces de\num vértice"),
    ("arestas_vertice", "Arestas de\num vértice"),
    ("faces_vizinhas",  "Faces viz.\nde uma face"),
    ("adj_arestas",     "Adjacência\nde arestas"),
]


def objs_com_topologia():
    nomes = []
    for nome in sorted(os.listdir(RESULTS_DIR)):
        pasta = os.path.join(RESULTS_DIR, nome)
        if os.path.isdir(pasta) and os.path.exists(os.path.join(pasta, "topologia.csv")):
            nomes.append(nome)
    return nomes


def carregar(obj):
    # dict[(estrutura, consulta)] -> (media_us, desvio_us).
    path = os.path.join(RESULTS_DIR, obj, "topologia.csv")
    bruto = defaultdict(list)
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            bruto[(row["estrutura"], row["consulta"])].append(float(row["tempo_medio_ns"]))
    dados = {}
    for chave, vals in bruto.items():
        media = st.mean(vals) / 1000.0
        desvio = st.pstdev(vals) / 1000.0 if len(vals) > 1 else 0.0
        dados[chave] = (media, desvio)
    return dados


def plot(obj):
    dados = carregar(obj)
    aplicar_estilo()
    fig, ax = plt.subplots(figsize=(10.5, 4.8))

    n_series = len(ESTRUTURAS)
    largura_total = 0.84
    largura = largura_total / n_series
    x = list(range(len(CONSULTAS)))

    topo = 0.0
    for s, (key, rot, cor) in enumerate(ESTRUTURAS):
        for gi, (ckey, _) in enumerate(CONSULTAS):
            v = dados.get((key, ckey))
            if v is None:
                continue  # consulta não representável nesta estrutura
            media, desvio = v
            topo = max(topo, media + desvio)
            xo = gi - largura_total / 2 + largura * (s + 0.5)
            ax.bar(xo, media, largura * 0.9, color=cor, zorder=3,
                   yerr=desvio, capsize=1.5,
                   error_kw={"elinewidth": 0.7, "ecolor": BASELINE})
            rotulo = f"{media:.1f}" if media < 10 else f"{media:.0f}"
            ax.annotate(rotulo, (xo, media + desvio), textcoords="offset points",
                        xytext=(0, 2.5), ha="center", va="bottom", fontsize=6.3,
                        color=INK2, rotation=90)

    ax.set_ylim(0, topo * 1.15)  # folga para os rótulos verticais
    ax.set_ylabel("tempo médio por chamada (µs)")
    ax.set_xticks(x)
    ax.set_xticklabels([r for _, r in CONSULTAS], fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", visible=True)
    ax.tick_params(length=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)

    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in ESTRUTURAS]
    ax.legend(handles, [r for _, r, _ in ESTRUTURAS], ncol=5, frameon=False,
              fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.01),
              borderaxespad=0, handlelength=1.1, columnspacing=1.4)

    ax.set_title(f"Consultas topológicas - {obj}", pad=30, fontsize=12, loc="left")
    ax.annotate("Adjacência não representa faces (sem barra nas 3 consultas de face).",
                (0, 0), (0, -46), xycoords="axes fraction", textcoords="offset points",
                fontsize=7.5, color=MUTED)

    return salvar(fig, obj, "topologia")


def gerar(objs=None):
    # Gera o gráfico de topologia para os objetos dados (ou todos com topologia.csv).
    if not objs:
        objs = objs_com_topologia()
    caminhos = []
    for obj in objs:
        if os.path.exists(os.path.join(RESULTS_DIR, obj, "topologia.csv")):
            caminhos.append(plot(obj))
    return caminhos


def main():
    objs = objs_com_topologia()
    if not objs:
        print("Nenhum results/<obj>/topologia.csv encontrado. "
              "Rode antes (de results/scripts/): python ../bench_topologia.py")
        return
    for caminho in gerar(objs):
        print(f"[grafico] -> {os.path.relpath(caminho)}")


if __name__ == "__main__":
    main()
