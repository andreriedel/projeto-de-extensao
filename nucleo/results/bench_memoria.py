# Análise de MEMÓRIA por estrutura de dados.
#
# Diferente dos outros benchmarks (que medem tempo), aqui a memória é
# determinística: depende só de V, E, F da malha e do desenho da estrutura.
# Usa-se um modelo de representação compacta (o que uma implementação enxuta,
# em estilo C, gastaria), contando dois tipos de célula:
#
#   - coordenada : um ponto (x, y, z) = 3 floats de 64 bits = 24 bytes;
#   - referência : um índice/ponteiro de 64 bits = 8 bytes.
#
# (Medir `sys.getsizeof` em Python seria enganoso: inteiros pequenos são
# internados (os índices 0..255 viram objetos únicos compartilhados) e o overhead
# por objeto/lista domina. O modelo compacto é o que compara as estruturas de forma
# justa, e é o mesmo das seções "Memória" das análises assintóticas.)
#
# Grava `results/<obj>/memoria.csv`.
#
#     python bench_memoria.py            # todos os .obj
#     python bench_memoria.py house.obj  # só a casa

import csv
import os
import sys

_DIR = os.path.dirname(os.path.abspath(__file__))       # results/
_DS = os.path.normpath(os.path.join(_DIR, "..", "data-structures"))
if _DS not in sys.path:
    sys.path.insert(0, _DS)  # as estruturas vivem em data-structures/

from obj_loader import load_obj, edges, resolver_obj, listar_objs
from comum.entrada import conferir_malha
from comum.medicao import configurar_saida, caminho_csv

_CSV_NAME = "memoria.csv"

COORD_BYTES = 24   # 3 x float64
REF_BYTES = 8      # índice/ponteiro de 64 bits

# Rótulo de exibição de cada estrutura.
ESTRUTURAS = [
    ("face_list",        "Lista de Faces"),
    ("vertex_face_list", "Lista de Vértices-Faces"),
    ("adjacency_list",   "Lista de Adjacência"),
    ("winged_edge",      "Winged-edge"),
    ("half_edge",        "Half-edge"),
]


def modelo(nome, V, E, F):
    # Devolve (coordenadas, referências, referências_cache) do modelo compacto.
    #
    # `referências_cache` é o custo EXTRA da nossa implementação em Python (uma
    # lista de arestas/meias-arestas incidentes por vértice, ~2E, para simplificar
    # o CRUD); a winged-/half-edge "pura" derivaria isso das asas/gêmeas.
    if nome == "face_list":
        return (3 * F, 0, 0)                 # coords repetidas por face; sem índices
    if nome == "vertex_face_list":
        return (V, 3 * F, 0)                 # tabela de vértices + 3 índices/face
    if nome == "adjacency_list":
        return (V, 2 * E, 0)                 # cada aresta 2x nas listas de vizinhos
    if nome == "winged_edge":
        return (V, V + 8 * E + F, 2 * E)     # 8 ponteiros/aresta + incidências
    if nome == "half_edge":
        return (V, V + 10 * E + F, 2 * E)    # H=2E meias-arestas x 5 ponteiros + incid.
    raise ValueError(nome)


def _dims(obj_path):
    # (V, E, F) da malha carregada.
    vertices, faces = load_obj(obj_path)
    return len(vertices), len(edges(faces)), len(faces)


def calcular(obj_path):
    # (V, E, F, linhas) do modelo compacto, sem gravar nada.
    V, E, F = _dims(obj_path)
    linhas = []
    for nome, _lbl in ESTRUTURAS:
        coord, ref, cache = modelo(nome, V, E, F)
        b_coord = coord * COORD_BYTES
        b_ref = ref * REF_BYTES
        linhas.append({
            "estrutura": nome, "vertices": V, "arestas": E, "faces": F,
            "coordenadas": coord, "referencias": ref, "referencias_cache": cache,
            "bytes_coord": b_coord, "bytes_ref": b_ref, "bytes_total": b_coord + b_ref,
        })
    return V, E, F, linhas


COLUNAS = ["estrutura", "vertices", "arestas", "faces", "coordenadas",
           "referencias", "referencias_cache", "bytes_coord", "bytes_ref", "bytes_total"]


def gerar_csv(obj_path, verbose=True):
    V, E, F, linhas = calcular(obj_path)
    caminho = caminho_csv(obj_path, _CSV_NAME)
    with open(caminho, "w", newline="", encoding="utf-8") as fh:
        escritor = csv.DictWriter(fh, fieldnames=COLUNAS)
        escritor.writeheader()
        for lin in linhas:
            escritor.writerow(lin)
    if verbose:
        print(f"[memoria] {os.path.basename(obj_path)}: V={V}, E={E}, F={F} "
              f"-> {os.path.relpath(caminho)}")
        print(f"  {'estrutura':22s} {'coords':>7} {'refs':>7} {'bytes':>9}  composição")
        for lin in linhas:
            b = lin["bytes_total"]
            pc = 100 * lin["bytes_coord"] / b if b else 0
            print(f"  {lin['estrutura']:22s} {lin['coordenadas']:7d} {lin['referencias']:7d} "
                  f"{b:9d}  ({pc:.0f}% coord / {100 - pc:.0f}% ref)")
    return caminho


def main():
    configurar_saida()
    nomes = sys.argv[1:] or listar_objs()
    for nome in nomes:
        obj_path = resolver_obj(nome)
        if not conferir_malha(obj_path):
            continue
        gerar_csv(obj_path)


if __name__ == "__main__":
    main()
