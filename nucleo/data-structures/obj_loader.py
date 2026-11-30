# CARREGADOR DE MALHAS NO FORMATO WAVEFRONT OBJ
# =============================================
#
# Parser mínimo (apenas biblioteca padrão) usado por TODAS as estruturas do
# projeto para ler a malha de um arquivo `.obj`. Manter a geometria num arquivo
# `.obj` desacopla o dado do código e usa um formato padrão de computação gráfica.
#
# Suporta o subconjunto do OBJ necessário aqui:
# - índices 1-based (padrão OBJ) e índices negativos (relativos)
# - polígonos com >3 vértices são triangulados em leque
# - comentários (`#`), grupos (`g`), texturas/normais (`vt`, `vn`) e demais tags
#   são ignorados
#
# `load_obj(path)` devolve `(vertices, faces)` JÁ LIMPOS (ver `limpar_malha`):
# vertices : lista de tuplas (x, y, z) em float, cada ponto uma única vez
# faces    : lista de tuplas (a, b, c) com índices 0-based em `vertices`
#
# Arquivos .obj reais (exportados do Blender, por exemplo) repetem vértices nas
# costuras de textura e às vezes trazem faces degeneradas ou repetidas; as
# estruturas supõem uma malha sem isso. `carregar_malha(path)` faz a mesma
# leitura e ainda confere se as 5 estruturas conseguem representar a malha
# (cada aresta em até 2 faces, orientação consistente); os programas (terminal,
# benchmarks e site) a chamam uma vez antes de começar.

import math
import os
from collections import Counter, defaultdict, deque

from comum.geometria import chave_ponto

# Pasta deste módulo e subpasta onde ficam os arquivos .obj.
_DIR = os.path.dirname(os.path.abspath(__file__))
_OBJ_DIR = os.path.join(_DIR, "obj")
DEFAULT_OBJ = os.path.join(_OBJ_DIR, "house.obj")


class MalhaInvalida(ValueError):
    # Arquivo que não é um .obj válido, ou malha que as estruturas não
    # representam. A mensagem já vem pronta para mostrar ao usuário.
    pass


def resolver_obj(nome, padrao="house.obj"):
    # Converte um nome digitado ('car', 'car.obj', caminho) num caminho de arquivo.
    #
    # Sem extensão, acrescenta '.obj'. Nome relativo é procurado na subpasta obj/.
    nome = (nome or "").strip()
    if not nome:
        nome = padrao
    if not nome.lower().endswith(".obj"):
        nome = nome + ".obj"
    if os.path.isabs(nome):
        return nome
    return os.path.join(_OBJ_DIR, nome)


def listar_objs():
    # Nomes dos arquivos .obj disponíveis na subpasta obj/ (ordenados).
    nomes = []
    if os.path.isdir(_OBJ_DIR):
        for nome in os.listdir(_OBJ_DIR):
            if nome.lower().endswith(".obj"):
                nomes.append(nome)
    nomes.sort()
    return nomes


def _indice_vertice(token, n_vertices):
    # Converte um token de face OBJ ('v', 'v/t', 'v//n', 'v/t/n') em índice 0-based.
    i = int(token.split("/")[0])
    if i < 0:
        return n_vertices + i      # índice relativo (a partir do fim)
    return i - 1                   # OBJ é 1-based


def _motivo(tag, valores):
    # Por que uma linha 'v' ou 'f' não serve (ou None se serve).
    if tag == "v":
        if len(valores) < 3:
            return "um vértice precisa de 3 coordenadas (x y z)"
        try:
            coords = [float(c) for c in valores[:3]]
        except ValueError:
            return "coordenada que não é número"
        if not all(math.isfinite(c) for c in coords):
            return "coordenada infinita ou indefinida (inf/nan)"
    if tag == "f":
        if len(valores) < 3:
            return "uma face precisa de pelo menos 3 vértices"
        for token in valores:
            try:
                indice = int(token.split("/")[0])
            except ValueError:
                return f"índice de vértice que não é número inteiro: '{token}'"
            if indice == 0:
                return "índice de vértice 0 (no .obj eles começam em 1)"
    return None


def _ler_obj(path):
    # Lê o arquivo como está: (vertices, faces, poligonos), onde `poligonos`
    # conta as faces de mais de 3 vértices (trianguladas em leque).
    vertices = []
    faces = []
    poligonos = 0
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for numero, raw in enumerate(fh, start=1):
            # remove comentário de fim de linha e espaços
            linha = raw.split("#", 1)[0].strip()
            if not linha:
                continue
            partes = linha.split()
            tag = partes[0]
            if tag not in ("v", "f"):
                continue
            motivo = _motivo(tag, partes[1:])
            if motivo:
                raise MalhaInvalida(f'linha {numero} do arquivo: {motivo} ("{raw.strip()[:60]}")')
            if tag == "v":
                x, y, z = (float(c) for c in partes[1:4])
                vertices.append((x, y, z))
            else:
                idx = [_indice_vertice(t, len(vertices)) for t in partes[1:]]
                if len(idx) > 3:
                    poligonos += 1
                for k in range(1, len(idx) - 1):
                    faces.append((idx[0], idx[k], idx[k + 1]))
    for face in faces:
        for i in face:
            if i < 0 or i >= len(vertices):
                raise MalhaInvalida(f"uma face cita o vértice {i + 1}, mas o arquivo só tem "
                                    f"{len(vertices)} vértices")
    return vertices, faces, poligonos


def limpar_malha(vertices, faces):
    # Une vértices de mesma coordenada (com a tolerância de chave_ponto), descarta
    # faces degeneradas (vértice repetido) e repetidas (mesmos 3 vértices, em
    # qualquer ordem) e os vértices que nenhuma face usa, mantendo a ordem do
    # arquivo. Devolve (vertices, faces, ajustes); numa malha já limpa (como a
    # casa e o carro) devolve exatamente o que recebeu.
    indice_de = {}    # coordenada arredondada -> índice novo
    unicos = []
    mapa = []         # índice antigo -> índice novo
    for p in vertices:
        k = chave_ponto(p)
        if k not in indice_de:
            indice_de[k] = len(unicos)
            unicos.append(p)
        mapa.append(indice_de[k])

    degeneradas = 0
    repetidas = 0
    vistas = set()
    limpas = []
    for a, b, c in faces:
        a, b, c = mapa[a], mapa[b], mapa[c]
        if a == b or b == c or a == c:
            degeneradas += 1
            continue
        k = tuple(sorted((a, b, c)))
        if k in vistas:
            repetidas += 1
            continue
        vistas.add(k)
        limpas.append((a, b, c))

    # Reindexa só os vértices usados.
    usado = [False] * len(unicos)
    for f in limpas:
        for i in f:
            usado[i] = True
    novo = {}
    finais = []
    for i, p in enumerate(unicos):
        if usado[i]:
            novo[i] = len(finais)
            finais.append(p)
    limpas = [(novo[a], novo[b], novo[c]) for a, b, c in limpas]

    ajustes = {
        "vertices_unidos": len(vertices) - len(unicos),
        "faces_degeneradas": degeneradas,
        "faces_repetidas": repetidas,
        "vertices_isolados": len(unicos) - len(finais),
    }
    return finais, limpas, ajustes


def load_obj(path=DEFAULT_OBJ):
    # Lê um arquivo OBJ e devolve (vertices, faces), já limpos.
    vertices, faces, _poligonos = _ler_obj(path)
    vertices, faces, _ajustes = limpar_malha(vertices, faces)
    return vertices, faces


def validar_malha(vertices, faces):
    # Confere se a winged-edge e a half-edge conseguem representar a malha:
    # cada aresta em no máximo 2 faces e faces com orientação consistente.
    # Levanta MalhaInvalida com o motivo; as outras 3 estruturas não exigem isso,
    # mas o projeto compara as 5 sobre a mesma malha.
    por_aresta = Counter()
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            por_aresta[(min(u, v), max(u, v))] += 1
    excedentes = 0
    for k in por_aresta.values():
        if k > 2:
            excedentes += 1
    if excedentes:
        raise MalhaInvalida(f"{excedentes} aresta(s) estão em 3 ou mais faces (malha "
                            "não-variedade); a winged-edge e a half-edge só representam "
                            "arestas com até 2 faces")
    dirigidas = Counter()
    for a, b, c in orient_faces(faces, len(vertices)):
        for u, v in ((a, b), (b, c), (c, a)):
            dirigidas[(u, v)] += 1
    for k in dirigidas.values():
        if k > 1:
            raise MalhaInvalida("a malha não é orientável (como uma faixa de Möbius); a "
                                "winged-edge e a half-edge exigem faces com orientação consistente")


def carregar_malha(path):
    # Lê, limpa e valida: devolve (vertices, faces, ajustes), com `ajustes` =
    # quantos vértices foram unidos, faces descartadas etc. (ver limpar_malha e
    # descrever_ajustes). Levanta MalhaInvalida se o arquivo for malformado ou a
    # malha não puder ser representada pelas 5 estruturas.
    vertices, faces, poligonos = _ler_obj(path)
    if not faces:
        raise MalhaInvalida("o arquivo não tem nenhuma face ('f')")
    vertices, faces, ajustes = limpar_malha(vertices, faces)
    ajustes["poligonos_triangulados"] = poligonos
    if not faces:
        raise MalhaInvalida("todas as faces do arquivo são degeneradas")
    validar_malha(vertices, faces)
    return vertices, faces, ajustes


def descrever_ajustes(ajustes):
    # Os ajustes não nulos, em frases curtas: ["16 vértice(s) repetido(s) unido(s)", ...].
    textos = [
        ("vertices_unidos", "vértice(s) repetido(s) unido(s)"),
        ("poligonos_triangulados", "polígono(s) dividido(s) em triângulos"),
        ("faces_degeneradas", "face(s) degenerada(s) descartada(s)"),
        ("faces_repetidas", "face(s) repetida(s) descartada(s)"),
        ("vertices_isolados", "vértice(s) sem face descartado(s)"),
    ]
    frases = []
    for chave, texto in textos:
        if ajustes.get(chave):
            frases.append(f"{ajustes[chave]} {texto}")
    return frases


def vertex_labels(n):
    # Rótulos V0, V1, ... para exibição na interface.
    return [f"V{i}" for i in range(n)]


def edges(faces):
    # Lista ordenada das arestas (menor_idx, maior_idx) a partir das faces.
    es = set()
    for (a, b, c) in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            es.add((min(u, v), max(u, v)))
    return sorted(es)


def orient_faces(faces, n_vertices=None):
    # Reorienta as faces para um winding CONSISTENTE (cada aresta compartilhada
    # percorrida em direções opostas pelas suas 2 faces), propagando por BFS em
    # cada componente. Requer malha orientável; devolve uma nova lista de faces.
    #
    # Necessário para a winged-edge e a half-edge: `house.obj` já vem consistente,
    # mas `car.obj` (gerado) não. As estruturas 1–3 não usam esta função.
    face_de_aresta = defaultdict(list)  # aresta não-dirigida -> índices de face
    for fi, (a, b, c) in enumerate(faces):
        for u, v in ((a, b), (b, c), (c, a)):
            face_de_aresta[(min(u, v), max(u, v))].append(fi)

    orient = [list(f) for f in faces]
    visto = [False] * len(faces)
    for seed in range(len(faces)):
        if visto[seed]:
            continue
        visto[seed] = True
        fila = deque([seed])
        while fila:
            f = fila.popleft()
            fa, fb, fc = orient[f]
            for u, v in ((fa, fb), (fb, fc), (fc, fa)):
                for g in face_de_aresta[(min(u, v), max(u, v))]:
                    if g == f or visto[g]:
                        continue
                    ga, gb, gc = orient[g]
                    # g deve ter a aresta na direção OPOSTA (v, u); se estiver na
                    # mesma direção (u, v), inverte g.
                    if (u, v) in ((ga, gb), (gb, gc), (gc, ga)):
                        orient[g] = [gc, gb, ga]
                    visto[g] = True
                    fila.append(g)
    return [tuple(f) for f in orient]


def _componentes(n_vertices, faces):
    # Número de componentes conexos da malha (union-find sobre as arestas).
    pai = list(range(n_vertices))

    def raiz(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    usados = set()
    for (a, b, c) in faces:
        usados.update((a, b, c))
        for u, w in ((a, b), (b, c), (c, a)):
            ru, rw = raiz(u), raiz(w)
            if ru != rw:
                pai[ru] = rw

    raizes = set()
    for i in usados:
        raizes.add(raiz(i))
    return len(raizes)


def resumir(vertices, faces):
    # Tamanho e forma da malha: V, A (arestas), F, componentes, Euler e borda.
    por_aresta = Counter()
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            por_aresta[(min(u, v), max(u, v))] += 1
    borda = 0
    for k in por_aresta.values():
        if k == 1:
            borda += 1
    V, E, F = len(vertices), len(por_aresta), len(faces)
    return {
        "vertices": V,
        "arestas": E,
        "faces": F,
        "componentes": _componentes(V, faces),
        "euler": V - E + F,
        "arestas_borda": borda,
        "fechada": borda == 0,
    }


def _self_check(path=DEFAULT_OBJ):
    # Verifica o modelo carregado: limpeza, validação, Euler e malha fechada.
    print(f"Arquivo: {path}")
    try:
        vertices, faces, ajustes = carregar_malha(path)
    except MalhaInvalida as erro:
        print(f"Malha recusada: {erro}.")
        return
    r = resumir(vertices, faces)
    print(f"Malha: {r['vertices']} vertices, {r['arestas']} arestas, {r['faces']} faces, "
          f"{r['componentes']} componente(s).")
    print(f"Euler  V - E + F = {r['euler']}  (esperado numa malha fechada: {2 * r['componentes']})")
    if r["fechada"]:
        print("Malha fechada (cada aresta em 2 faces): OK")
    else:
        print(f"Malha fechada (cada aresta em 2 faces): não ({r['arestas_borda']} aresta(s) de borda)")
    frases = descrever_ajustes(ajustes)
    print("Ajustes ao carregar:", "; ".join(frases) if frases else "nenhum")


if __name__ == "__main__":
    import sys
    caminho = resolver_obj(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OBJ
    _self_check(caminho)
