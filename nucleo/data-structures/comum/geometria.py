# Utilidades geométricas compartilhadas: comparar pontos com tolerância, achar um
# vértice numa tabela e formatar pontos, arestas e referências para exibição.

TOL_DECIMALS = 6  # casas decimais ao comparar coordenadas (evita ruído de float)
SEM = -1          # referência ausente (ponteiro nulo) nas tabelas por índice


def chave_ponto(p):
    # Coordenada arredondada, para comparar pontos sem ruído de float.
    return (round(p[0], TOL_DECIMALS), round(p[1], TOL_DECIMALS), round(p[2], TOL_DECIMALS))


def indice_vertice(vertices, p):
    # Índice do ponto p na tabela `vertices`, ou -1 se não existir. O(V).
    alvo = chave_ponto(p)
    for i, v in enumerate(vertices):
        if chave_ponto(v) == alvo:
            return i
    return SEM


def fmt_ponto(p):
    return f"({p[0]:g}, {p[1]:g}, {p[2]:g})"


def fmt_aresta_coord(e):
    # Aresta dada por 2 pontos, como '(x, y, z)–(x, y, z)'.
    return f"{fmt_ponto(e[0])}–{fmt_ponto(e[1])}"


def fmt_aresta_idx(e):
    # Aresta dada por 2 índices de vértice, como 'Va–Vb'.
    return f"V{e[0]}–V{e[1]}"


def fmt_ref(i):
    # Um índice de referência, ou '-' quando ausente.
    return "-" if i == SEM else str(i)
