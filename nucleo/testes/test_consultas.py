# As RESPOSTAS das consultas topológicas das 5 estruturas, conferidas por força
# bruta (calculada direto da lista de triângulos), com as mesmas chamadas do
# benchmark (bench_topologia._tarefas).

import os
import unittest

from malhas_teste import VALIDAS, OBJ_DIR, arquivo

import bench_topologia
from obj_loader import load_obj
from comum.geometria import chave_ponto, SEM
from face_list import FaceList
from vertex_face_list import VertexFaceList
from winged_edge import WingedEdge
from half_edge import HalfEdge


def _pares(F):
    a, b, c = tuple(F)
    return (frozenset((a, b)), frozenset((b, c)), frozenset((a, c)))


def _chave_face(est, x):
    # Face devolvida (índice na tabela da estrutura ou 3 pontos) -> conjunto de coordenadas.
    if not isinstance(x, int):
        return frozenset(chave_ponto(p) for p in x)
    if x == SEM:
        return None
    if isinstance(est, FaceList):
        pontos = est.faces[x]
    elif isinstance(est, VertexFaceList):
        pontos = [est.vertices[i] for i in est.faces[x]]
    elif isinstance(est, WingedEdge):
        indices = set()
        for ei in est.arestas_da_face(x):
            indices.add(est.edges[ei]["ini"])
            indices.add(est.edges[ei]["fim"])
        pontos = [est.vertices[i] for i in indices]
    else:
        pontos = [est.vertices[i] for i in est.face_vertices(x)]
    return frozenset(chave_ponto(p) for p in pontos)


def _chave_aresta(est, x):
    # Aresta devolvida (índice de aresta da winged, par de índices ou de pontos).
    if isinstance(x, int):
        x = (est.edges[x]["ini"], est.edges[x]["fim"])
    a, b = x
    if isinstance(a, int):
        a, b = est.vertices[a], est.vertices[b]
    return frozenset((chave_ponto(a), chave_ponto(b)))


def divergencias(caminho):
    # Quantas chamadas das 5 estruturas responderam diferente da força bruta.
    vertices, faces = load_obj(caminho)
    K = [chave_ponto(p) for p in vertices]
    FS = [frozenset((K[a], K[b], K[c])) for a, b, c in faces]
    faces_de = {}
    for F in FS:
        for k in F:
            faces_de.setdefault(k, set()).add(F)

    def esperado(consulta, x):
        if consulta == "faces_aresta":
            a, b = tuple(x)
            return faces_de[a] & faces_de[b]
        if consulta == "faces_vertice":
            return faces_de[x]
        if consulta == "arestas_vertice":
            return {E for F in faces_de[x] for E in _pares(F) if x in E}
        if consulta == "faces_vizinhas":
            perto = set()
            for k in x:
                perto |= faces_de[k]
            return {F for F in perto if F != x and len(F & x) == 2}
        res = set()                                  # adj_arestas
        for k in x:
            for F in faces_de[k]:
                for E in _pares(F):
                    if E != x and E & x:
                        res.add(E)
        return res

    def elemento(consulta, arg):
        if consulta in ("faces_aresta", "adj_arestas"):
            return frozenset((chave_ponto(arg[0]), chave_ponto(arg[1])))
        if consulta in ("faces_vertice", "arestas_vertice"):
            return K[arg] if isinstance(arg, int) else chave_ponto(arg)
        return FS[arg] if isinstance(arg, int) else frozenset(chave_ponto(p) for p in arg)

    erros = 0
    _V, _E, _F, tarefas = bench_topologia._tarefas(caminho)
    for _estrutura, consulta, fn, args in tarefas:
        est = fn.__self__
        for arg in args:
            resposta = fn(arg)
            if consulta.startswith("faces"):
                obtido = {_chave_face(est, x) for x in resposta} - {None}
            else:
                obtido = {_chave_aresta(est, x) for x in resposta}
            if obtido != esperado(consulta, elemento(consulta, arg)):
                erros += 1
    return erros


class TestConsultas(unittest.TestCase):

    def test_malhas_do_projeto(self):
        for nome in ("house.obj", "car.obj"):
            with self.subTest(nome):
                self.assertEqual(divergencias(os.path.join(OBJ_DIR, nome)), 0)

    def test_malhas_incomuns(self):
        for nome, (texto, _tam, _aj) in VALIDAS.items():
            with self.subTest(nome):
                self.assertEqual(divergencias(arquivo(texto)), 0)


if __name__ == "__main__":
    unittest.main()
