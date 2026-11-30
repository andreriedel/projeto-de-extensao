# Gráfico por ESTRUTURA (um por estrutura, para cada .obj testado).
#
# Compara os tempos médios entre as diferentes OPERAÇÕES de uma mesma estrutura.
# Eixo x: operações; barras: casos (melhor/médio/pior), na rampa azul ordinal.
# Salva em results/<obj>/imgs/estrutura_<key>.png.

import sys

import matplotlib.pyplot as plt

from _dados import (
    STRUCTURES, OPERACOES, CASOS, COR_CASO,
    carregar, aplicar_estilo, barras_agrupadas, salvar, objs_disponiveis,
)


def gerar(objs=None):
    if not objs:
        objs = objs_disponiveis()
    aplicar_estilo()
    caminhos = []
    for obj in objs:
        for key, titulo in STRUCTURES:
            dados = carregar(obj, key)
            grupos = [lbl for _, lbl in OPERACOES]
            series = [lbl for _, lbl in CASOS]
            valores, erros, cores = [], [], []
            for caso_key, _ in CASOS:
                vals = [dados[(op_key, caso_key)][0] for op_key, _ in OPERACOES]
                errs = [dados[(op_key, caso_key)][1] for op_key, _ in OPERACOES]
                valores.append(vals)
                erros.append(errs)
                cores.append(COR_CASO[caso_key])

            fig, ax = plt.subplots(figsize=(8, 5))
            barras_agrupadas(ax, grupos, series, valores, erros, cores)
            ax.set_ylabel("Tempo médio (µs)")
            ax.set_title(f"{titulo} - {obj} - tempo médio por operação",
                         fontsize=13, fontweight="semibold", loc="left", pad=12)
            leg = ax.legend(title="Caso", frameon=False, loc="upper left",
                            title_fontsize=9, fontsize=9)
            leg.get_title().set_color("#52514e")

            caminhos.append(salvar(fig, obj, f"estrutura_{key}"))
    return caminhos


if __name__ == "__main__":
    for c in gerar(sys.argv[1:]):
        print("salvo:", c)
