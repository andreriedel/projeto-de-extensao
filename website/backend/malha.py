# Preparação do .obj enviado pelo usuário.
#
# A leitura, a limpeza (vértices repetidos unidos, faces degeneradas/repetidas
# e vértices soltos descartados) e a validação (cada aresta em até 2 faces,
# orientação consistente, linhas bem formadas) são as do núcleo
# (obj_loader.carregar_malha), as mesmas dos programas de terminal. Aqui só se
# grava o texto num arquivo e se monta o resumo mostrado na página. Não há limite
# de triângulos: malhas grandes só demoram mais, e a análise pode ser cancelada.

import os

import nucleo  # noqa: F401  (coloca o núcleo no sys.path)
from obj_loader import carregar_malha, resumir, MalhaInvalida


def gravar(texto, pasta):
    # Grava o .obj enviado em `pasta`/malha.obj e devolve o caminho.
    caminho = os.path.join(pasta, "malha.obj")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(texto)
    return caminho


def preparar(nome, caminho):
    # Valida a malha do arquivo e devolve o resumo mostrado na página. Levanta
    # MalhaInvalida com a mensagem para o usuário. As estruturas leem esse mesmo
    # arquivo e o limpam do mesmo jeito ao carregar (load_obj).
    vertices, faces, ajustes = carregar_malha(caminho)
    resumo = {"nome": nome}
    resumo.update(resumir(vertices, faces))
    resumo["ajustes"] = ajustes
    return resumo
