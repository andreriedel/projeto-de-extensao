# Utilidades compartilhadas pelos scripts de gráficos.
#
# Os resultados ficam divididos por tipo de entrada .obj:
#     results/<obj>/<estrutura>.csv      (uma por estrutura, ver STRUCTURES)
#     results/<obj>/imgs/*.png            (gráficos gerados)
#
# Este módulo carrega e agrega esses CSVs e define a paleta/estilo (paleta
# validada da skill dataviz, modo claro). Requer matplotlib, que é ferramenta de
# análise: as ESTRUTURAS em si continuam em biblioteca padrão pura.

import csv
import os
import statistics as st
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")  # backend sem janela (salva em arquivo)
import matplotlib.pyplot as plt

_DIR = os.path.dirname(os.path.abspath(__file__))     # results/scripts
RESULTS_DIR = os.path.dirname(_DIR)                    # results

STRUCTURES = [
    ("face_list", "Lista de Faces"),
    ("vertex_face_list", "Lista de Vértices-Faces"),
    ("adjacency_list", "Lista de Adjacência"),
    ("winged_edge", "Winged-edge"),
    ("half_edge", "Half-edge"),
]
OPERACOES = [("busca", "Busca"), ("insercao", "Inserção"), ("remocao", "Remoção")]
CASOS = [("melhor", "Melhor"), ("medio", "Médio"), ("pior", "Pior")]

# Paleta validada (dataviz, modo claro; ordem categórica → validador ALL PASS).
COR_ESTRUTURA = {
    "face_list": "#2a78d6",         # azul
    "vertex_face_list": "#1baf7a",  # aqua
    "adjacency_list": "#eda100",    # amarelo
    "winged_edge": "#e87ba4",       # magenta
    "half_edge": "#4a3aa7",         # violeta
}
COR_CASO = {  # rampa azul ordinal (claro->escuro = melhor->pior)
    "melhor": "#86b6ef",
    "medio": "#3987e5",
    "pior": "#184f95",
}

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"


def objs_disponiveis():
    # Nomes das pastas de resultado (um por .obj testado) que têm os CSVs de todas as estruturas.
    nomes = []
    for nome in sorted(os.listdir(RESULTS_DIR)):
        pasta = os.path.join(RESULTS_DIR, nome)
        if not os.path.isdir(pasta) or nome in ("scripts", "imgs"):
            continue
        tem_todos = True
        for key, _ in STRUCTURES:
            if not os.path.exists(os.path.join(pasta, key + ".csv")):
                tem_todos = False
        if tem_todos:
            nomes.append(nome)
    return nomes


def carregar(obj, key):
    # dict[(operacao, caso)] -> (media_us, desvio_us) do CSV results/<obj>/<key>.csv.
    path = os.path.join(RESULTS_DIR, obj, key + ".csv")
    bruto = defaultdict(list)
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            bruto[(row["operacao"], row["caso"])].append(float(row["tempo_medio_ns"]))
    dados = {}
    for chave, vals in bruto.items():
        media = st.mean(vals) / 1000.0                       # ns -> µs
        desvio = st.pstdev(vals) / 1000.0 if len(vals) > 1 else 0.0
        dados[chave] = (media, desvio)
    return dados


def aplicar_estilo():
    # Configura o estilo global (cromia, fontes, grade recessiva).
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
        "text.color": INK,
        "axes.edgecolor": BASELINE,
        "axes.labelcolor": INK2,
        "axes.titlecolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
    })


def _estilizar_eixos(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", visible=False)
    ax.tick_params(length=0)


def barras_agrupadas(ax, grupos_labels, series_labels, valores, erros, cores):
    # Desenha barras agrupadas com barras de erro e rótulos diretos.
    n_series = len(series_labels)
    n_grupos = len(grupos_labels)
    largura_total = 0.8
    largura = largura_total / n_series
    x = list(range(n_grupos))

    topo = 0.0
    for s_idx, rotulo in enumerate(series_labels):
        offs = [xi - largura_total / 2 + largura * (s_idx + 0.5) for xi in x]
        vals = valores[s_idx]
        errs = erros[s_idx]
        ax.bar(offs, vals, largura * 0.9, yerr=errs, color=cores[s_idx],
               label=rotulo, capsize=2.5,
               error_kw={"elinewidth": 0.8, "ecolor": BASELINE})
        for xo, v, e in zip(offs, vals, errs):
            topo = max(topo, v + e)
            ax.annotate(f"{v:.1f}", (xo, v + e), textcoords="offset points",
                        xytext=(0, 3), ha="center", va="bottom",
                        fontsize=7, color=INK2)

    ax.set_xticks(x)
    ax.set_xticklabels(grupos_labels)
    ax.set_ylim(0, topo * 1.20)
    _estilizar_eixos(ax)


def salvar(fig, obj, nome):
    # Salva a figura em results/<obj>/imgs/<nome>.png.
    imgs = os.path.join(RESULTS_DIR, obj, "imgs")
    os.makedirs(imgs, exist_ok=True)
    caminho = os.path.join(imgs, nome + ".png")
    fig.savefig(caminho, bbox_inches="tight", dpi=150)
    plt.close(fig)
    return caminho
