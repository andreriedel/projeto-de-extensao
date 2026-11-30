# Benchmark das CONSULTAS TOPOLÓGICAS (operações complexas) das 5 estruturas.
#
# Enquanto o `--benchmark` de cada estrutura mede o CRUD do primitivo, este script
# mede as consultas de adjacência (faces de uma aresta, faces/arestas de um
# vértice, faces vizinhas de uma face e adjacência de arestas), para confrontar
# na prática $\Theta(F)$ (lista de faces, vértices-faces) com $\mathcal{O}(g)$
# (adjacência, winged-edge, half-edge).
#
# Cada consulta é cronometrada varrendo TODOS os elementos aplicáveis da malha
# (todas as arestas / vértices / faces), e o tempo é a média por chamada. Grava
# em `results/<obj>/topologia.csv` (colunas run, estrutura, consulta, ...).
#
#     python bench_topologia.py                 # todos os .obj, 10 execuções
#     python bench_topologia.py house.obj 5     # só a casa, 5 execuções

import os
import sys
import time

_DIR = os.path.dirname(os.path.abspath(__file__))       # results/
_DS = os.path.normpath(os.path.join(_DIR, "..", "data-structures"))
if _DS not in sys.path:
    sys.path.insert(0, _DS)  # as estruturas vivem em data-structures/

from obj_loader import load_obj, resolver_obj, listar_objs
from comum.entrada import conferir_malha
from comum.medicao import configurar_saida, format_duration, caminho_csv, anexar_csv
from face_list import FaceList
from vertex_face_list import VertexFaceList
from adjacency_list import AdjacencyList
from winged_edge import WingedEdge
from half_edge import HalfEdge

_CSV_NAME = "topologia.csv"
_ALVO = 2000  # nº-alvo de chamadas por consulta (define quantas varreduras fazer)

# Nomes das consultas (rótulo curto -> descrição), na ordem de exibição.
CONSULTAS = [
    ("faces_aresta",    "Faces de uma aresta"),
    ("faces_vertice",   "Faces de um vértice"),
    ("arestas_vertice", "Arestas de um vértice"),
    ("faces_vizinhas",  "Faces vizinhas de uma face"),
    ("adj_arestas",     "Adjacência de arestas"),
]


def _tarefas(obj_path):
    # Monta a lista (estrutura, consulta, função, argumentos) para cada malha.
    vertices, _faces = load_obj(obj_path)
    fl = FaceList.from_obj(obj_path)
    vfl = VertexFaceList.from_obj(obj_path)
    al = AdjacencyList.from_obj(obj_path)
    we = WingedEdge.from_obj(obj_path)
    he = HalfEdge.from_obj(obj_path)

    V = len(vertices)
    arestas = we.edge_list()                       # [(a, b), ...] índices
    E = len(arestas)
    F = len(vfl.faces)

    edges_coord = [(vertices[a], vertices[b]) for a, b in arestas]
    verts_coord = [vertices[i] for i in range(V)]
    vert_idx = list(range(V))
    face_idx = list(range(F))
    faces_coord = [[vertices[i] for i in vfl.faces[f]] for f in range(F)]

    tarefas = [
        # Lista de Faces - tudo Θ(F), comparação de coordenadas.
        ("face_list", "faces_aresta",    fl.faces_of_edge,    edges_coord),
        ("face_list", "faces_vertice",   fl.faces_of_vertex,  verts_coord),
        ("face_list", "arestas_vertice", fl.edges_of_vertex,  verts_coord),
        ("face_list", "faces_vizinhas",  fl.adjacent_faces,   faces_coord),
        ("face_list", "adj_arestas",     fl.adjacent_edges,   edges_coord),
        # Vértices-Faces - O(V+F), comparação de índices.
        ("vertex_face_list", "faces_aresta",    vfl.faces_of_edge,   edges_coord),
        ("vertex_face_list", "faces_vertice",   vfl.faces_of_vertex, verts_coord),
        ("vertex_face_list", "arestas_vertice", vfl.edges_of_vertex, verts_coord),
        ("vertex_face_list", "faces_vizinhas",  vfl.adjacent_faces,  faces_coord),
        ("vertex_face_list", "adj_arestas",     vfl.adjacent_edges,  edges_coord),
        # Adjacência - só vértice/aresta, O(V+g); faces não representáveis.
        ("adjacency_list", "arestas_vertice", al.incident_edges,  verts_coord),
        ("adjacency_list", "adj_arestas",     al.adjacent_edges,  edges_coord),
        # Winged-edge - asas: O(1)/O(g).
        ("winged_edge", "faces_aresta",    we.faces_of_edge,      edges_coord),
        ("winged_edge", "faces_vertice",   we.faces_do_vertice,   vert_idx),
        ("winged_edge", "arestas_vertice", we.arestas_do_vertice, vert_idx),
        ("winged_edge", "faces_vizinhas",  we.faces_vizinhas,     face_idx),
        ("winged_edge", "adj_arestas",     we.arestas_adjacentes, edges_coord),
        # Half-edge - twin/next: O(1)/O(g).
        ("half_edge", "faces_aresta",    he.faces_of_edge,      edges_coord),
        ("half_edge", "faces_vertice",   he.faces_do_vertice,   vert_idx),
        ("half_edge", "arestas_vertice", he.arestas_do_vertice, vert_idx),
        ("half_edge", "faces_vizinhas",  he.faces_vizinhas,     face_idx),
        ("half_edge", "adj_arestas",     he.arestas_adjacentes, edges_coord),
    ]
    return V, E, F, tarefas


def _medir(fn, args, alvo):
    # Tempo médio (ns) por chamada, varrendo `args` repetidas vezes até ~`alvo` chamadas.
    passes = max(1, round(alvo / len(args)))
    inicio = time.perf_counter_ns()
    for _ in range(passes):
        for a in args:
            fn(a)
    dt = time.perf_counter_ns() - inicio
    return dt / (passes * len(args)), passes * len(args)


def _amostrar(args, n):
    # No máximo n elementos, espaçados por toda a lista (malhas grandes).
    if n is None or len(args) <= n:
        return args
    return [args[i * len(args) // n] for i in range(n)]


def medir(obj_path, alvo=_ALVO, amostra=None):
    # Só a medição, sem gravar nada: devolve (V, E, F, linhas), com
    # linhas = [(estrutura, consulta, chamadas, tempo_medio_ns), ...].
    # `amostra` limita quantos elementos distintos cada consulta varre.
    V, E, F, tarefas = _tarefas(obj_path)
    linhas = []
    for estrutura, consulta, fn, args in tarefas:
        t, chamadas = _medir(fn, _amostrar(args, amostra), alvo)
        linhas.append((estrutura, consulta, chamadas, t))
    return V, E, F, linhas


def run_benchmark(obj_path, run_id, verbose=True):
    V, E, F, linhas = medir(obj_path)
    caminho = caminho_csv(obj_path, _CSV_NAME)
    registros = []
    for estrutura, consulta, chamadas, t in linhas:
        registros.append([run_id, estrutura, consulta, V, E, F, chamadas, f"{t:.1f}"])
    anexar_csv(caminho, ["run", "estrutura", "consulta", "vertices", "arestas",
                          "faces", "chamadas", "tempo_medio_ns"], registros)
    if verbose:
        print(f"[topologia] {os.path.basename(obj_path)} run {run_id}: V={V}, E={E}, F={F} "
              f"-> {os.path.relpath(caminho)}")
        for estrutura, consulta, _chamadas, t in linhas:
            print(f"  {estrutura:17s} {consulta:16s} {format_duration(round(t))}")
    return caminho


def main():
    configurar_saida()

    args = sys.argv[1:]
    runs = 10
    objs = None
    for a in args:
        if a.isdigit():
            runs = int(a)
        else:
            objs = (objs or []) + [a]
    if objs is None:
        objs = listar_objs()

    for nome in objs:
        obj_path = resolver_obj(nome)
        if not conferir_malha(obj_path):
            continue
        # Começa um CSV novo: anexar a uma sessão anterior misturaria execuções
        # com cargas de máquina diferentes e distorceria médias e desvios.
        open(caminho_csv(obj_path, _CSV_NAME), "w").close()
        for r in range(1, runs + 1):
            run_benchmark(obj_path, r, verbose=(r == 1))


if __name__ == "__main__":
    main()
