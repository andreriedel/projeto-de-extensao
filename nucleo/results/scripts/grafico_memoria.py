# Gráficos da análise de MEMÓRIA (modelo de representação compacta).
#
# Lê results/<obj>/memoria.csv (de results/bench_memoria.py) e gera:
#   - results/<obj>/imgs/memoria_<obj>.png : barras empilhadas por estrutura,
#     separando os bytes de GEOMETRIA (coordenadas) e de CONECTIVIDADE (referências);
#   - results/imgs/memoria_escala.png      : total de bytes por estrutura em cada
#     malha (da menor para a maior), mostrando o escalonamento (linear com a malha).
#
# Requer matplotlib.
#     python grafico_memoria.py

import csv
import os

from _dados import RESULTS_DIR, INK2, aplicar_estilo, salvar
import matplotlib.pyplot as plt

LABELS = {
    "face_list": "Lista de\nFaces",
    "vertex_face_list": "Vértices-\nFaces",
    "adjacency_list": "Lista de\nAdjacência",
    "winged_edge": "Winged-edge",
    "half_edge": "Half-edge",
}
ORDEM = ["face_list", "vertex_face_list", "adjacency_list", "winged_edge", "half_edge"]

COR_COORD = "#1baf7a"   # geometria (coordenadas)
COR_REF = "#eb6834"     # conectividade (referências/ponteiros)
# Rampa ordinal azul (malha menor -> maior): extremos da rampa validada do projeto.
_RAMPA_CLARO = (0x86, 0xB6, 0xEF)
_RAMPA_ESCURO = (0x18, 0x4F, 0x95)


def _rampa(n):
    # n cores do claro ao escuro, interpoladas (n=2 dá exatamente os dois extremos).
    cores = []
    for i in range(n):
        t = i / (n - 1) if n > 1 else 1.0
        rgb = []
        for c0, c1 in zip(_RAMPA_CLARO, _RAMPA_ESCURO):
            rgb.append(round(c0 + (c1 - c0) * t))
        cores.append("#%02x%02x%02x" % tuple(rgb))
    return cores


def carregar(obj):
    # dict[estrutura] -> {'coord':bytes, 'ref':bytes, 'total':bytes, 'cache':refs}.
    path = os.path.join(RESULTS_DIR, obj, "memoria.csv")
    dados = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            dados[r["estrutura"]] = {
                "coord": int(r["bytes_coord"]),
                "ref": int(r["bytes_ref"]),
                "total": int(r["bytes_total"]),
                "cache": int(r["referencias_cache"]),
                "vertices": int(r["vertices"]),
                "arestas": int(r["arestas"]),
                "faces": int(r["faces"]),
            }
    return dados


def _fmt_bytes(v):
    return f"{v:,}".replace(",", ".")


def _fmt_malha(obj, dados):
    # "house (10 V; 24 A; 16 F)" - tamanho da malha (igual em todas as estruturas).
    d = dados[ORDEM[0]]
    return f"{obj} ({d['vertices']} V; {d['arestas']} A; {d['faces']} F)"


def plot_composicao(obj):
    dados = carregar(obj)
    aplicar_estilo()
    fig, ax = plt.subplots(figsize=(8.5, 4.8))

    x = list(range(len(ORDEM)))
    coord = [dados[k]["coord"] for k in ORDEM]
    ref = [dados[k]["ref"] for k in ORDEM]

    ax.bar(x, coord, 0.62, color=COR_COORD, label="Geometria (coordenadas)", zorder=3)
    ax.bar(x, ref, 0.62, bottom=coord, color=COR_REF, label="Conectividade (referências)", zorder=3)

    topo = 0
    for xi, k in enumerate(ORDEM):
        t = dados[k]["total"]
        topo = max(topo, t)
        ax.annotate(_fmt_bytes(t) + " B", (xi, t), textcoords="offset points",
                    xytext=(0, 3), ha="center", va="bottom", fontsize=8, color=INK2)

    ax.set_ylabel("bytes")
    ax.set_ylim(0, topo * 1.16)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[k] for k in ORDEM], fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="x", visible=False)
    ax.tick_params(length=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.set_title(f"Memória por estrutura - {_fmt_malha(obj, dados)}", fontsize=13, fontweight="semibold",
                 loc="left", pad=12)
    return salvar(fig, obj, f"memoria_{obj}")


def plot_escala(objs):
    aplicar_estilo()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    dados = {obj: carregar(obj) for obj in objs}

    # Da menor para a maior malha (nº de vértices), para a rampa clara->escura
    # acompanhar o tamanho.
    por_tamanho = sorted((dados[obj][ORDEM[0]]["vertices"], obj) for obj in objs)
    objs = [obj for _tam, obj in por_tamanho]
    cores = _rampa(len(objs))

    n_obj = len(objs)
    largura_total = 0.7
    largura = largura_total / n_obj
    x = list(range(len(ORDEM)))
    topo = 0
    for oi, obj in enumerate(objs):
        offs = [xi - largura_total / 2 + largura * (oi + 0.5) for xi in x]
        vals = [dados[obj][k]["total"] for k in ORDEM]
        ax.bar(offs, vals, largura * 0.9, color=cores[oi],
               label=_fmt_malha(obj, dados[obj]), zorder=3)
        for xo, v in zip(offs, vals):
            topo = max(topo, v)
            ax.annotate(_fmt_bytes(v), (xo, v), textcoords="offset points",
                        xytext=(0, 3), ha="center", va="bottom", fontsize=7, color=INK2)

    ax.set_ylabel("bytes")
    ax.set_ylim(0, topo * 1.16)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[k] for k in ORDEM], fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="x", visible=False)
    ax.tick_params(length=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(title="Malha", frameon=False, fontsize=9, title_fontsize=9, loc="upper left")
    ax.set_title("Memória por estrutura - escalonamento entre malhas",
                 fontsize=13, fontweight="semibold", loc="left", pad=12)

    imgs = os.path.join(RESULTS_DIR, "imgs")
    os.makedirs(imgs, exist_ok=True)
    caminho = os.path.join(imgs, "memoria_escala.png")
    fig.savefig(caminho, bbox_inches="tight", dpi=150)
    plt.close(fig)
    return caminho


def objs_com_memoria():
    nomes = []
    for nome in sorted(os.listdir(RESULTS_DIR)):
        pasta = os.path.join(RESULTS_DIR, nome)
        if os.path.isdir(pasta) and os.path.exists(os.path.join(pasta, "memoria.csv")):
            nomes.append(nome)
    return nomes


def gerar(objs=None):
    if not objs:
        objs = objs_com_memoria()
    validos = []
    for obj in objs:
        if os.path.exists(os.path.join(RESULTS_DIR, obj, "memoria.csv")):
            validos.append(obj)
    caminhos = []
    for obj in validos:
        caminhos.append(plot_composicao(obj))
    if len(validos) >= 2:
        caminhos.append(plot_escala(validos))
    return caminhos


def main():
    objs = objs_com_memoria()
    if not objs:
        print("Nenhum results/<obj>/memoria.csv. Rode antes (de results/scripts/): "
              "python ../bench_memoria.py")
        return
    for c in gerar(objs):
        print(f"[grafico] -> {os.path.relpath(c)}")


if __name__ == "__main__":
    main()
