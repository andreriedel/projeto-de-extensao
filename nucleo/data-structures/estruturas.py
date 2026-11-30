# Registro das 5 estruturas, na ordem do projeto.
#
# É o único ponto do código que conhece todas elas (padrão de projeto Fábrica):
# quem precisa de "uma estrutura qualquer" (o menu principal, main.py, ou o
# rodar_testes.py) pede aqui pela chave e recebe a CLI ou o benchmark certo,
# sem importar nem citar as classes concretas. Para acrescentar uma 6ª
# estrutura, basta registrá-la nesta lista.

from face_list import FaceListCLI, FaceListBenchmark
from vertex_face_list import VertexFaceListCLI, VertexFaceListBenchmark
from adjacency_list import AdjacencyListCLI, AdjacencyListBenchmark
from winged_edge import WingedEdgeCLI, WingedEdgeBenchmark
from half_edge import HalfEdgeCLI, HalfEdgeBenchmark


class Registro:
    def __init__(self, chave, nome, cli, benchmark):
        self.chave = chave            # nome do arquivo/CSV, ex.: "face_list"
        self.nome = nome              # nome para exibição
        self.cli = cli                # subclasse de CLIEstrutura
        self.benchmark = benchmark    # subclasse de BenchmarkCRUD


ESTRUTURAS = [
    Registro("face_list", "Lista de Faces", FaceListCLI, FaceListBenchmark),
    Registro("vertex_face_list", "Lista de Vértices-Faces", VertexFaceListCLI, VertexFaceListBenchmark),
    Registro("adjacency_list", "Lista de Adjacência", AdjacencyListCLI, AdjacencyListBenchmark),
    Registro("winged_edge", "Winged-edge", WingedEdgeCLI, WingedEdgeBenchmark),
    Registro("half_edge", "Half-edge", HalfEdgeCLI, HalfEdgeBenchmark),
]


def _registro(chave):
    for r in ESTRUTURAS:
        if r.chave == chave:
            return r
    raise ValueError(f"estrutura desconhecida: '{chave}'")


def criar_cli(chave):
    # Programa interativo da estrutura `chave`.
    return _registro(chave).cli()


def criar_benchmark(chave):
    # Benchmark de busca/inserção/remoção da estrutura `chave`.
    return _registro(chave).benchmark()
