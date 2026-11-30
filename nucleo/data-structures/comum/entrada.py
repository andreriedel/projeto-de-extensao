# Leitura do que o usuário digita no terminal: vértices (rótulo Vk ou
# coordenadas), arestas e faces, além da escolha do arquivo .obj.

import os

from obj_loader import (vertex_labels, resolver_obj, listar_objs, carregar_malha,
                        descrever_ajustes, MalhaInvalida)
from comum.geometria import chave_ponto, fmt_ponto


def parse_vertice(tok, vertices):
    # Converte um token ('V2' ou '0,0,0') na coordenada (x, y, z).
    tok = tok.strip()
    if not tok:
        raise ValueError("vértice vazio")
    if tok[0] in "vV":
        try:
            idx = int(tok[1:])
        except ValueError:
            raise ValueError(f"rótulo de vértice inválido: '{tok}'")
        if idx < 0 or idx >= len(vertices):
            raise ValueError(f"vértice fora do intervalo 0..{len(vertices) - 1}: '{tok}'")
        return vertices[idx]
    partes = tok.replace(",", " ").split()
    if len(partes) != 3:
        raise ValueError(f"coordenada precisa de 3 números (x y z): '{tok}'")
    try:
        return (float(partes[0]), float(partes[1]), float(partes[2]))
    except ValueError:
        raise ValueError(f"coordenada não numérica: '{tok}'")


def parse_face(linha, vertices):
    # Lê uma face escrita como 'v; v; v' e devolve os 3 pontos.
    tokens = []
    for t in linha.split(";"):
        if t.strip():
            tokens.append(t)
    if len(tokens) != 3:
        raise ValueError("informe exatamente 3 vértices separados por ';'")
    face = [parse_vertice(t, vertices) for t in tokens]
    chaves = [chave_ponto(p) for p in face]
    if len(set(chaves)) != 3:
        raise ValueError("os 3 vértices devem ser distintos")
    return face


def ler_face(prompt, vertices):
    print("  (3 vértices separados por ';'. Ex.: V0;V2;V1  ou  0,0,0; 4,4,0; 4,0,0)")
    linha = input(prompt).strip()
    return parse_face(linha, vertices)


def ler_vertice(prompt, vertices):
    print("  (1 vértice. Ex.: V0  ou  0,0,0)")
    return parse_vertice(input(prompt).strip(), vertices)


def ler_aresta(prompt, vertices):
    # Lê 2 vértices separados por ';'.
    print("  (2 vértices separados por ';'. Ex.: V0;V1  ou  0,0,0; 4,0,0)")
    tokens = [t for t in input(prompt).split(";") if t.strip()]
    if len(tokens) != 2:
        raise ValueError("informe 2 vértices separados por ';'")
    a = parse_vertice(tokens[0], vertices)
    b = parse_vertice(tokens[1], vertices)
    if chave_ponto(a) == chave_ponto(b):
        raise ValueError("os 2 vértices devem ser distintos")
    return (a, b)


def imprimir_legenda(vertices):
    labels = vertex_labels(len(vertices))
    print("\nLegenda dos vértices (use o rótulo Vk OU as coordenadas):")
    for i, p in enumerate(vertices):
        print(f"   {labels[i]:>4} = {fmt_ponto(p)}")


def escolher_obj():
    # Pergunta o arquivo .obj ao usuário e devolve o caminho (ou None se não achar).
    print("Arquivos .obj disponíveis:", ", ".join(listar_objs()))
    try:
        nome = input("Arquivo .obj a carregar [house.obj]: ").strip()
    except EOFError:
        nome = ""
    obj_path = resolver_obj(nome)
    if not conferir_malha(obj_path):
        return None
    return obj_path


def conferir_malha(obj_path):
    # Confere se o arquivo existe e se as 5 estruturas conseguem representar a
    # malha (obj_loader.carregar_malha); mostra os ajustes feitos na limpeza ou o
    # motivo da recusa. Devolve True se dá para seguir.
    nome = os.path.basename(obj_path)
    if not os.path.exists(obj_path):
        print(f"Arquivo não encontrado: {obj_path}")
        return False
    try:
        _vertices, _faces, ajustes = carregar_malha(obj_path)
    except MalhaInvalida as erro:
        print(f"Malha recusada ({nome}): {erro}.")
        return False
    frases = descrever_ajustes(ajustes)
    if frases:
        print(f"Ajustes ao carregar {nome}: {'; '.join(frases)}.")
    return True
