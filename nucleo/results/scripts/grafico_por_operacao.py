# Gráfico por OPERAÇÃO (um por operação, para cada .obj testado).
#
# Compara os tempos médios de uma mesma operação entre as diferentes ESTRUTURAS.
# Eixo x: casos (melhor/médio/pior); barras: estruturas (paleta categórica).
# Salva em results/<obj>/imgs/operacao_<op>.png.
#
# Uso:  python grafico_por_operacao.py [obj ...]   (sem argumentos: todos os .obj)

import sys

import matplotlib.pyplot as plt

from _dados import (
    STRUCTURES, OPERACOES, CASOS, COR_ESTRUTURA,
    carregar, aplicar_estilo, barras_agrupadas, salvar, objs_disponiveis,
)


def gerar(objs=None):
    if not objs:
        objs = objs_disponiveis()
    aplicar_estilo()
    caminhos = []
    for obj in objs:
        dados_por = {key: carregar(obj, key) for key, _ in STRUCTURES}
        for op_key, op_lbl in OPERACOES:
            grupos = [lbl for _, lbl in CASOS]
            series = [lbl for _, lbl in STRUCTURES]
            valores, erros, cores = [], [], []
            for key, _ in STRUCTURES:
                vals = [dados_por[key][(op_key, caso_key)][0] for caso_key, _ in CASOS]
                errs = [dados_por[key][(op_key, caso_key)][1] for caso_key, _ in CASOS]
                valores.append(vals)
                erros.append(errs)
                cores.append(COR_ESTRUTURA[key])

            fig, ax = plt.subplots(figsize=(10, 5))
            barras_agrupadas(ax, grupos, series, valores, erros, cores)
            ax.set_ylabel("Tempo médio (µs)")
            ax.set_title(f"Operação de {op_lbl.lower()} - {obj} - comparação entre estruturas",
                         fontsize=13, fontweight="semibold", loc="left", pad=12)
            leg = ax.legend(title="Estrutura", frameon=False, loc="upper left",
                            ncol=2, title_fontsize=9, fontsize=9)
            leg.get_title().set_color("#52514e")

            caminhos.append(salvar(fig, obj, f"operacao_{op_key}"))
    return caminhos


if __name__ == "__main__":
    for c in gerar(sys.argv[1:]):
        print("salvo:", c)
