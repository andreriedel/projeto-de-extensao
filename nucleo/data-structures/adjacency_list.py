_DESCRICAO = """
A malha vira um grafo: uma tabela de vértices e, para cada vértice, a lista dos
vértices ligados a ele por uma aresta. A aresta {a, b} aparece duas vezes (b na
lista de a e a na lista de b). A vantagem é ver os vizinhos de um vértice de
forma direta; a desvantagem é que esta estrutura não guarda faces.
"""

from obj_loader import load_obj, DEFAULT_OBJ, edges
from comum.geometria import indice_vertice, fmt_ponto, fmt_aresta_idx
from comum.medicao import cronometrar
from comum.cli import CLIEstrutura
from comum.benchmark import BenchmarkCRUD, ponto_distante


class AdjacencyList:
    def __init__(self):
        self.vertices = []   # tabela de coordenadas: [(x, y, z), ...]
        self.adjacency = []  # adjacency[i] = lista dos índices vizinhos de i

    @classmethod
    def from_obj(cls, path=DEFAULT_OBJ):
        # Cria a lista de adjacência a partir de um arquivo .obj.
        vertices, faces = load_obj(path)
        al = cls()
        al.vertices = list(vertices)
        al.adjacency = []
        for _ in vertices:
            al.adjacency.append([])
        for a, b in edges(faces):
            al.adjacency[a].append(b)
            al.adjacency[b].append(a)
        return al

    def _vertex_index(self, p):
        # Índice do vértice p na tabela, ou -1 se não existir. O(V).
        return indice_vertice(self.vertices, p)

    def _add_vertex(self, p):
        # Índice de p, criando-o na tabela (com lista vazia) se não existir. O(V).
        i = self._vertex_index(p)
        if i != -1:
            return i
        self.vertices.append(tuple(p))
        self.adjacency.append([])
        return len(self.vertices) - 1

    def search(self, edge):
        # A aresta {a, b} (dada por 2 coordenadas) existe? O(V + grau).
        pa, pb = edge
        a = self._vertex_index(pa)
        b = self._vertex_index(pb)
        if a == -1 or b == -1:
            return False
        return b in self.adjacency[a]

    def insert(self, edge):
        # Liga os dois vértices (cria os que faltarem). True, ou False se já existia. O(V + grau).
        pa, pb = edge
        a = self._add_vertex(pa)
        b = self._add_vertex(pb)
        if b in self.adjacency[a]:
            return False
        self.adjacency[a].append(b)
        self.adjacency[b].append(a)
        return True

    def remove(self, edge):
        # Desliga os dois vértices. True, ou False se a aresta não existia. O(V + grau).
        #
        # Os vértices são mantidos (podem ficar isolados).
        pa, pb = edge
        a = self._vertex_index(pa)
        b = self._vertex_index(pb)
        if a == -1 or b == -1:
            return False
        if b not in self.adjacency[a]:
            return False
        self.adjacency[a].remove(b)
        self.adjacency[b].remove(a)
        return True

    def edge_list(self):
        # Lista das arestas únicas (menor, maior) a partir das adjacências.
        arestas = set()
        for i, viz in enumerate(self.adjacency):
            for j in viz:
                arestas.add((min(i, j), max(i, j)))
        return sorted(arestas)

    def memory_stats(self):
        # Devolve (arestas, referencias_guardadas, vertices).
        referencias = 0
        for viz in self.adjacency:
            referencias += len(viz)
        return referencias // 2, referencias, len(self.vertices)

    # --- consultas topológicas (operações complexas) ---
    # A vizinhança está pré-computada: consultas de vértice/aresta são locais,
    # O(V + grau). Faces NÃO são representáveis (a estrutura é só o grafo).
    # Arestas são devolvidas como par de índices (menor, maior).

    def incident_edges(self, p):
        # Arestas incidentes ao vértice (o one-ring de arestas). O(V + grau).
        v = self._vertex_index(p)
        if v == -1:
            return []
        arestas = []
        for w in self.adjacency[v]:
            arestas.append((min(v, w), max(v, w)))
        return arestas

    def adjacent_edges(self, edge):
        # Arestas que compartilham um vértice com {a, b}. O(V + grau).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        alvo = (min(a, b), max(a, b))
        vistos = set()
        arestas = []
        for extremo in (a, b):
            for w in self.adjacency[extremo]:
                chave = (min(extremo, w), max(extremo, w))
                if chave == alvo or chave in vistos:
                    continue
                vistos.add(chave)
                arestas.append(chave)
        return arestas

    def are_edges_adjacent(self, e1, e2):
        # As arestas e1, e2 (pares de coordenadas) compartilham um vértice? O(V).
        a = self._vertex_index(e1[0])
        b = self._vertex_index(e1[1])
        c = self._vertex_index(e2[0])
        d = self._vertex_index(e2[1])
        if -1 in (a, b, c, d):
            return False
        return len({a, b} & {c, d}) > 0


# --- benchmark (busca/inserção/remoção de aresta nos casos melhor, médio e pior) ---

def _aresta_pior(vertices, adjacency):
    # 2 vértices existentes de índice alto que NÃO são vizinhos (pior caso real).
    n = len(vertices)
    for a in range(n - 1, 0, -1):
        for b in range(a - 1, -1, -1):
            if b not in adjacency[a]:
                return (vertices[a], vertices[b])
    # Todo par de vértices já é aresta (um triângulo solto, um tetraedro): usa-se
    # uma aresta fora da malha.
    return (ponto_distante(vertices, 20.0), ponto_distante(vertices, 30.0))


class AdjacencyListBenchmark(BenchmarkCRUD):
    CSV = "adjacency_list.csv"

    def criar(self, obj_path):
        return AdjacencyList.from_obj(obj_path)

    def dimensoes(self, al):
        return [("vertices", "V", len(al.vertices)), ("arestas", "E", len(al.edge_list()))]

    def casos(self, al):
        # Cada aresta escrita por coordenadas (a API pública recebe coordenadas).
        existentes = [(al.vertices[a], al.vertices[b]) for a, b in al.edge_list()]
        ausente = _aresta_pior(al.vertices, al.adjacency)   # vértices existentes, sem aresta
        nova = (ponto_distante(al.vertices, 0.0), ponto_distante(al.vertices, 10.0))
        return existentes, ausente, nova

    def copiar(self, al):
        return (list(al.vertices), [list(viz) for viz in al.adjacency])

    def restaurar(self, al, copia):
        al.vertices = list(copia[0])
        al.adjacency = [list(viz) for viz in copia[1]]  # copia também as listas internas


# --- programa interativo ---

class AdjacencyListCLI(CLIEstrutura):
    TITULO = "LISTA DE ADJACÊNCIA"
    DESCRICAO = _DESCRICAO
    PRIMITIVO = "aresta"
    ROTULO_LISTAR = "Listar vértices e adjacências"
    BENCHMARK = AdjacencyListBenchmark
    TOPO_MENU = """
  --- Consultas topológicas (locais, O(V+grau)) ---
  a) Arestas de um vértice (one-ring)
  b) Adjacência de arestas (vizinhas de uma aresta)
  c) Duas arestas são adjacentes?
  (faces não são representáveis nesta estrutura)
"""

    def carregar(self, obj_path):
        return AdjacencyList.from_obj(obj_path)

    def resumo(self):
        al = self.estrutura
        return f"{len(al.vertices)} vértices, {len(al.edge_list())} arestas"

    def listar(self):
        al = self.estrutura
        print(f"\nTabela de vértices - {len(al.vertices)} vértice(s):")
        for i, v in enumerate(al.vertices):
            print(f"  ({i:2d})  {fmt_ponto(v)}")
        print("\nListas de adjacência (vizinhos de cada vértice):")
        for i, viz in enumerate(al.adjacency):
            if viz:
                rotulos = ", ".join([f"V{j}" for j in sorted(viz)])
            else:
                rotulos = "(isolado)"
            print(f"  V{i}  ->  {rotulos}")
        print(f"\nArestas únicas: {len(al.edge_list())}")

    def msg_busca(self, achou):
        return "Aresta encontrada." if achou else "Aresta não encontrada."

    def msg_insercao(self, ok, novos):
        if not ok:
            return "Aresta já existe (duplicada); nada inserido."
        if novos > 0:
            return f"Aresta inserida ({novos} novo(s) vértice(s) na tabela)."
        return "Aresta inserida."

    def msg_remocao(self, ok):
        return "Aresta removida." if ok else "Aresta não encontrada; nada removido."

    def estatisticas(self):
        al = self.estrutura
        E, referencias, nverts = al.memory_stats()
        graus = [len(viz) for viz in al.adjacency]
        isolados = graus.count(0)
        print(f"\n  Vértices na tabela : {nverts}")
        print(f"  Arestas (únicas)   : {E}")
        print(f"  Referências guardadas: {referencias}  (cada aresta aparece 2x)")
        if graus:
            media = sum(graus) / len(graus)
            print(f"  Grau (mín/méd/máx) : {min(graus)} / {media:.1f} / {max(graus)}")
        if isolados:
            print(f"  Vértices isolados  : {isolados}  (sem aresta)")

    def consulta(self, q):
        al = self.estrutura
        if q == "a":
            res, dt = cronometrar(al.incident_edges, self.ler_vertice("Vértice: "))
            print(f"  -> Arestas incidentes ({len(res)}): {[fmt_aresta_idx(e) for e in res]}")
        elif q == "b":
            res, dt = cronometrar(al.adjacent_edges, self.ler_aresta("Aresta: "))
            print(f"  -> Arestas adjacentes ({len(res)}): {[fmt_aresta_idx(e) for e in res]}")
        elif q == "c":
            print("  Primeira aresta:")
            e1 = self.ler_aresta("  Aresta 1: ")
            print("  Segunda aresta:")
            e2 = self.ler_aresta("  Aresta 2: ")
            res, dt = cronometrar(al.are_edges_adjacent, e1, e2)
            print(f"  -> São adjacentes? {'sim' if res else 'não'}")
        else:
            return None
        return dt


if __name__ == "__main__":
    AdjacencyListCLI().executar()
