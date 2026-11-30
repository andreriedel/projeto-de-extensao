_DESCRICAO = """
A malha é guardada em duas listas: uma tabela de vértices (cada coordenada uma
única vez) e uma lista de faces, onde cada face guarda apenas os 3 índices dos
seus vértices na tabela. Isso elimina a repetição de coordenadas da Lista de
Faces. Ainda não há informação de vizinhança.
"""

from obj_loader import load_obj, DEFAULT_OBJ
from comum.geometria import indice_vertice, fmt_ponto, fmt_aresta_idx
from comum.medicao import cronometrar
from comum.cli import CLIEstrutura
from comum.benchmark import BenchmarkCRUD, face_distante, face_pior


class VertexFaceList:
    def __init__(self):
        self.vertices = []  # tabela de coordenadas: [(x, y, z), ...]
        self.faces = []     # cada face = (i, j, k), índices em self.vertices

    @classmethod
    def from_obj(cls, path=DEFAULT_OBJ):
        # Cria a lista de vértices-faces a partir de um arquivo .obj.
        vertices, faces = load_obj(path)
        vfl = cls()
        vfl.vertices = list(vertices)
        vfl.faces = list(faces)
        return vfl

    def _vertex_index(self, p):
        # Índice do vértice p na tabela, ou -1 se não existir. O(V).
        return indice_vertice(self.vertices, p)

    def _add_vertex(self, p):
        # Índice de p, criando-o na tabela se ainda não existir. O(V).
        i = self._vertex_index(p)
        if i != -1:
            return i
        self.vertices.append(tuple(p))
        return len(self.vertices) - 1

    def search(self, face):
        # Posição da face (dada por 3 coordenadas), ou -1. O(V + F).
        idxs = [self._vertex_index(p) for p in face]
        if -1 in idxs:
            return -1  # algum vértice não existe, então a face não existe
        alvo = tuple(sorted(idxs))
        for i, f in enumerate(self.faces):
            if tuple(sorted(f)) == alvo:
                return i
        return -1

    def insert(self, face):
        # Insere uma face nova (cria os vértices que faltarem). Posição ou -1. O(V + F).
        idxs = [self._add_vertex(p) for p in face]
        alvo = tuple(sorted(idxs))
        for f in self.faces:
            if tuple(sorted(f)) == alvo:
                return -1
        self.faces.append(tuple(idxs))
        return len(self.faces) - 1

    def remove(self, face):
        # Remove a face. Devolve a posição removida, ou -1. O(V + F).
        #
        # Os vértices são mantidos (podem ficar sem nenhuma face).
        idxs = [self._vertex_index(p) for p in face]
        if -1 in idxs:
            return -1
        alvo = tuple(sorted(idxs))
        for i, f in enumerate(self.faces):
            if tuple(sorted(f)) == alvo:
                # troca com a última e descarta o fim (a ordem não importa)
                self.faces[i] = self.faces[-1]
                self.faces.pop()
                return i
        return -1

    def memory_stats(self):
        # Devolve (indices_guardados, vertices_na_tabela, orfaos).
        indices = 3 * len(self.faces)
        usados = set()
        for f in self.faces:
            for i in f:
                usados.add(i)
        orfaos = len(self.vertices) - len(usados)
        return indices, len(self.vertices), orfaos

    # --- consultas topológicas (operações complexas) ---
    # Há identidade de vértice (índices inteiros), mas sem índice reverso: cada
    # consulta resolve os vértices (O(V)) e varre as faces (Θ(F)). Faces são
    # devolvidas pela posição; arestas, como par de índices (menor, maior).

    def _face_edges(self, f):
        # As 3 arestas (pares de índices) da face f.
        return ((min(f[0], f[1]), max(f[0], f[1])),
                (min(f[1], f[2]), max(f[1], f[2])),
                (min(f[2], f[0]), max(f[2], f[0])))

    def faces_of_edge(self, edge):
        # Posições das faces que contêm a aresta. O(V + F).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        alvo = (min(a, b), max(a, b))
        achadas = []
        for i, f in enumerate(self.faces):
            if alvo in self._face_edges(f):
                achadas.append(i)
        return achadas

    def faces_of_vertex(self, p):
        # Posições das faces que contêm o vértice. O(V + F).
        v = self._vertex_index(p)
        if v == -1:
            return []
        achadas = []
        for i, f in enumerate(self.faces):
            if v in f:
                achadas.append(i)
        return achadas

    def edges_of_vertex(self, p):
        # Arestas (par de índices) incidentes ao vértice. O(V + F).
        v = self._vertex_index(p)
        if v == -1:
            return []
        vistos = set()
        arestas = []
        for f in self.faces:
            if v not in f:
                continue
            for a, b in self._face_edges(f):
                if (a == v or b == v) and (a, b) not in vistos:
                    vistos.add((a, b))
                    arestas.append((a, b))
        return arestas

    def adjacent_faces(self, face):
        # Posições das faces que compartilham uma aresta com a face dada. O(V + F).
        idxs = [self._vertex_index(p) for p in face]
        if -1 in idxs:
            return []
        alvo = tuple(sorted(idxs))
        arestas_alvo = self._face_edges(idxs)
        vizinhas = []
        for i, f in enumerate(self.faces):
            if tuple(sorted(f)) == alvo:
                continue
            for aresta in self._face_edges(f):
                if aresta in arestas_alvo:
                    vizinhas.append(i)
                    break
        return vizinhas

    def adjacent_edges(self, edge):
        # Arestas que compartilham um vértice com a aresta dada. O(V + F).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        alvo = (min(a, b), max(a, b))
        vistos = set()
        arestas = []
        for f in self.faces:
            for x, y in self._face_edges(f):
                if (x, y) == alvo or (x, y) in vistos:
                    continue
                if a in (x, y) or b in (x, y):
                    vistos.add((x, y))
                    arestas.append((x, y))
        return arestas


# --- benchmark (busca/inserção/remoção de face nos casos melhor, médio e pior) ---

class VertexFaceListBenchmark(BenchmarkCRUD):
    CSV = "vertex_face_list.csv"

    def criar(self, obj_path):
        return VertexFaceList.from_obj(obj_path)

    def dimensoes(self, vfl):
        return [("vertices", "V", len(vfl.vertices)), ("faces", "F", len(vfl.faces))]

    def casos(self, vfl):
        # Cada face escrita por coordenadas (a API pública recebe coordenadas).
        existentes = []
        for f in vfl.faces:
            existentes.append([vfl.vertices[f[0]], vfl.vertices[f[1]], vfl.vertices[f[2]]])
        ausente = face_pior(vfl.vertices, vfl.faces)   # vértices existentes, não é face
        nova = face_distante(vfl.vertices, 0.0)        # vértices inéditos (insere e cria)
        return existentes, ausente, nova

    def copiar(self, vfl):
        return (list(vfl.vertices), list(vfl.faces))

    def restaurar(self, vfl, copia):
        vfl.vertices = list(copia[0])
        vfl.faces = list(copia[1])


# --- programa interativo ---

class VertexFaceListCLI(CLIEstrutura):
    TITULO = "LISTA DE VÉRTICES-FACES"
    DESCRICAO = _DESCRICAO
    PRIMITIVO = "face"
    ROTULO_LISTAR = "Listar tabela de vértices e faces"
    BENCHMARK = VertexFaceListBenchmark
    TOPO_MENU = """
  --- Consultas topológicas (varredura das faces, O(V+F)) ---
  a) Faces de uma aresta
  b) Faces de um vértice
  c) Arestas de um vértice
  d) Faces vizinhas de uma face
  e) Adjacência de arestas (vizinhas de uma aresta)
"""

    def carregar(self, obj_path):
        return VertexFaceList.from_obj(obj_path)

    def resumo(self):
        vfl = self.estrutura
        return f"{len(vfl.vertices)} vértices, {len(vfl.faces)} faces"

    def listar(self):
        vfl = self.estrutura
        print(f"\nTabela de vértices - {len(vfl.vertices)} vértice(s):")
        for i, v in enumerate(vfl.vertices):
            print(f"  ({i:2d})  {fmt_ponto(v)}")
        print(f"\nLista de faces - {len(vfl.faces)} face(s) (índices na tabela):")
        for i, f in enumerate(vfl.faces):
            rotulos = ", ".join([f"V{j}" for j in f])
            print(f"  [{i:2d}]  {tuple(f)}   = {rotulos}")

    def msg_busca(self, idx):
        if idx >= 0:
            return f"Face encontrada na posição [{idx}] = {tuple(self.estrutura.faces[idx])}."
        return "Face não encontrada."

    def msg_insercao(self, idx, novos):
        if idx < 0:
            return "Face já existe (duplicada); nada inserido."
        face = tuple(self.estrutura.faces[idx])
        if novos > 0:
            return (f"Face inserida na posição [{idx}] = {face} "
                    f"({novos} novo(s) vértice(s) na tabela).")
        return f"Face inserida na posição [{idx}] = {face}."

    def msg_remocao(self, idx):
        if idx >= 0:
            return f"Face removida da posição [{idx}]."
        return "Face não encontrada; nada removido."

    def estatisticas(self):
        vfl = self.estrutura
        indices, nverts, orfaos = vfl.memory_stats()
        copias_face_list = 3 * len(vfl.faces)
        print(f"\n  Vértices na tabela : {nverts}")
        print(f"  Faces              : {len(vfl.faces)}")
        print(f"  Índices guardados  : {indices}  (3 por face)")
        if orfaos:
            print(f"  Vértices órfãos    : {orfaos}  (sem face após remoções)")
        print(f"  Coordenadas únicas : {nverts}  "
              f"(vs {copias_face_list} cópias de ponto na Lista de Faces)")
        if nverts:
            print(f"  Economia           : {copias_face_list / nverts:.2f}x menos "
                  f"coordenadas armazenadas")

    def consulta(self, q):
        vfl = self.estrutura
        if q == "a":
            res, dt = cronometrar(vfl.faces_of_edge, self.ler_aresta("Aresta: "))
            print(f"  -> Faces com a aresta: {['[%d]' % i for i in res]}")
        elif q == "b":
            res, dt = cronometrar(vfl.faces_of_vertex, self.ler_vertice("Vértice: "))
            print(f"  -> Faces com o vértice: {['[%d]' % i for i in res]}")
        elif q == "c":
            res, dt = cronometrar(vfl.edges_of_vertex, self.ler_vertice("Vértice: "))
            print(f"  -> Arestas incidentes ({len(res)}): {[fmt_aresta_idx(e) for e in res]}")
        elif q == "d":
            res, dt = cronometrar(vfl.adjacent_faces, self.ler_face("Face: "))
            print(f"  -> Faces vizinhas: {['[%d]' % i for i in res]}")
        elif q == "e":
            res, dt = cronometrar(vfl.adjacent_edges, self.ler_aresta("Aresta: "))
            print(f"  -> Arestas adjacentes ({len(res)}): {[fmt_aresta_idx(e) for e in res]}")
        else:
            return None
        return dt


if __name__ == "__main__":
    VertexFaceListCLI().executar()
