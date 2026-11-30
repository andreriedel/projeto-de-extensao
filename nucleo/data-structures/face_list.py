_DESCRICAO = """
Cada face guarda diretamente as coordenadas dos seus 3 vértices. É a forma mais
simples de representar a malha, mas repete as coordenadas dos vértices
compartilhados e não guarda nenhuma informação de vizinhança.
"""

from obj_loader import load_obj, DEFAULT_OBJ
from comum.geometria import chave_ponto, fmt_ponto, fmt_aresta_coord
from comum.medicao import cronometrar
from comum.cli import CLIEstrutura
from comum.benchmark import BenchmarkCRUD, face_distante


def _face_key(face):
    # Chave que identifica a face ignorando a ordem dos 3 vértices.
    pontos = [chave_ponto(p) for p in face]
    pontos.sort()
    return tuple(pontos)


def _edge_key(pa, pb):
    # Chave de aresta (par de coordenadas), ignorando a ordem dos 2 vértices.
    return frozenset((chave_ponto(pa), chave_ponto(pb)))


class FaceList:
    def __init__(self):
        self.faces = []  # cada face = [p0, p1, p2], com pi = (x, y, z)

    @classmethod
    def from_obj(cls, path=DEFAULT_OBJ):
        # Cria a lista de faces a partir de um arquivo .obj.
        vertices, faces = load_obj(path)
        fl = cls()
        for a, b, c in faces:
            fl.faces.append([vertices[a], vertices[b], vertices[c]])
        return fl

    def search(self, face):
        # Posição da face na lista, ou -1 se não existir.
        alvo = _face_key(face)
        for i, f in enumerate(self.faces):
            if _face_key(f) == alvo:
                return i
        return -1

    def insert(self, face):
        # Insere uma face nova. Devolve a posição, ou -1 se já existir.
        if self.search(face) != -1:
            return -1
        self.faces.append(list(face))
        return len(self.faces) - 1

    def remove(self, face):
        # Remove a face. Devolve a posição removida, ou -1 se não existir.
        alvo = _face_key(face)
        for i, f in enumerate(self.faces):
            if _face_key(f) == alvo:
                # troca com a última e descarta o fim (rápido; a ordem não importa)
                self.faces[i] = self.faces[-1]
                self.faces.pop()
                return i
        return -1

    def memory_stats(self):
        # Devolve (pontos_guardados, vertices_distintos).
        guardados = 3 * len(self.faces)
        distintos = set()
        for f in self.faces:
            for p in f:
                distintos.add(chave_ponto(p))
        return guardados, len(distintos)

    # --- consultas topológicas (operações complexas) ---
    # Sem tabela de vértices/arestas nem vizinhança: toda consulta varre as F
    # faces comparando coordenadas. Faces são devolvidas pela posição; arestas,
    # como par de pontos.

    def _face_edge_keys(self, f):
        # As 3 chaves de aresta da face f (lista de 3 pontos).
        k = [chave_ponto(p) for p in f]
        return (frozenset((k[0], k[1])), frozenset((k[1], k[2])), frozenset((k[2], k[0])))

    def faces_of_edge(self, edge):
        # Posições das faces que contêm a aresta (2 na malha fechada). Θ(F).
        alvo = _edge_key(edge[0], edge[1])
        achadas = []
        for i, f in enumerate(self.faces):
            if alvo in self._face_edge_keys(f):
                achadas.append(i)
        return achadas

    def faces_of_vertex(self, p):
        # Posições das faces que contêm o vértice. Θ(F).
        alvo = chave_ponto(p)
        achadas = []
        for i, f in enumerate(self.faces):
            if alvo in [chave_ponto(q) for q in f]:
                achadas.append(i)
        return achadas

    def edges_of_vertex(self, p):
        # Arestas (par de pontos) incidentes ao vértice. Θ(F).
        alvo = chave_ponto(p)
        vistos = set()
        arestas = []
        for f in self.faces:
            k = [chave_ponto(q) for q in f]
            if alvo not in k:
                continue
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if k[a] == alvo or k[b] == alvo:
                    chave = frozenset((k[a], k[b]))
                    if chave not in vistos:
                        vistos.add(chave)
                        arestas.append((f[a], f[b]))
        return arestas

    def adjacent_faces(self, face):
        # Posições das faces que compartilham uma aresta com a face dada. Θ(F).
        alvo_face = _face_key(face)
        arestas_alvo = self._face_edge_keys(face)
        vizinhas = []
        for i, f in enumerate(self.faces):
            if _face_key(f) == alvo_face:
                continue  # a própria
            for chave in self._face_edge_keys(f):
                if chave in arestas_alvo:
                    vizinhas.append(i)
                    break
        return vizinhas

    def adjacent_edges(self, edge):
        # Arestas que compartilham um vértice com a aresta dada. Θ(F).
        ka, kb = chave_ponto(edge[0]), chave_ponto(edge[1])
        alvo = frozenset((ka, kb))
        vistos = set()
        arestas = []
        for f in self.faces:
            k = [chave_ponto(q) for q in f]
            for a, b in ((0, 1), (1, 2), (2, 0)):
                chave = frozenset((k[a], k[b]))
                if chave == alvo or chave in vistos:
                    continue
                if ka in chave or kb in chave:
                    vistos.add(chave)
                    arestas.append((f[a], f[b]))
        return arestas


# --- benchmark (busca/inserção/remoção de face nos casos melhor, médio e pior) ---

class FaceListBenchmark(BenchmarkCRUD):
    CSV = "face_list.csv"

    def criar(self, obj_path):
        return FaceList.from_obj(obj_path)

    def dimensoes(self, fl):
        return [("faces", "F", len(fl.faces))]

    def casos(self, fl):
        existentes = [list(f) for f in fl.faces]
        todos_pontos = []
        for f in existentes:
            for p in f:
                todos_pontos.append(p)
        ausente = face_distante(todos_pontos, 0.0)   # nunca encontrada
        nova = face_distante(todos_pontos, 10.0)     # inserção de face nova
        return existentes, ausente, nova

    def copiar(self, fl):
        return [list(f) for f in fl.faces]

    def restaurar(self, fl, copia):
        fl.faces = [list(f) for f in copia]


# --- programa interativo ---

class FaceListCLI(CLIEstrutura):
    TITULO = "LISTA DE FACES"
    DESCRICAO = _DESCRICAO
    PRIMITIVO = "face"
    ROTULO_LISTAR = "Listar faces"
    BENCHMARK = FaceListBenchmark
    TOPO_MENU = """
  --- Consultas topológicas (varredura das faces, Θ(F)) ---
  a) Faces de uma aresta
  b) Faces de um vértice
  c) Arestas de um vértice
  d) Faces vizinhas de uma face
  e) Adjacência de arestas (vizinhas de uma aresta)
"""

    def carregar(self, obj_path):
        # A lista de faces não tem tabela de vértices: os rótulos Vk usam os
        # vértices lidos do .obj.
        self.vertices_obj, _faces = load_obj(obj_path)
        return FaceList.from_obj(obj_path)

    def vertices(self):
        return self.vertices_obj

    def resumo(self):
        return f"{len(self.vertices_obj)} vértices, {len(self.estrutura.faces)} faces"

    def listar(self):
        fl = self.estrutura
        print(f"\nLista de faces - {len(fl.faces)} face(s):")
        for i, f in enumerate(fl.faces):
            pontos = "   ".join([fmt_ponto(p) for p in f])
            print(f"  [{i:2d}]  {pontos}")

    def msg_busca(self, idx):
        if idx >= 0:
            return f"Face encontrada na posição [{idx}]."
        return "Face não encontrada."

    def msg_insercao(self, idx, novos):
        if idx >= 0:
            return f"Face inserida na posição [{idx}]."
        return "Face já existe (duplicada); nada inserido."

    def msg_remocao(self, idx):
        if idx >= 0:
            return f"Face removida da posição [{idx}]."
        return "Face não encontrada; nada removido."

    def estatisticas(self):
        guardados, distintos = self.estrutura.memory_stats()
        print(f"\n  Faces            : {len(self.estrutura.faces)}")
        print(f"  Pontos guardados : {guardados}  (3 por face)")
        print(f"  Vértices distintos: {distintos}")
        if distintos:
            print(f"  Redundância      : {guardados / distintos:.2f}x "
                  f"(cada vértice é repetido, em média, esse número de vezes)")

    def consulta(self, q):
        fl = self.estrutura
        if q == "a":
            res, dt = cronometrar(fl.faces_of_edge, self.ler_aresta("Aresta: "))
            print(f"  -> Faces com a aresta: {['[%d]' % i for i in res]}")
        elif q == "b":
            res, dt = cronometrar(fl.faces_of_vertex, self.ler_vertice("Vértice: "))
            print(f"  -> Faces com o vértice: {['[%d]' % i for i in res]}")
        elif q == "c":
            res, dt = cronometrar(fl.edges_of_vertex, self.ler_vertice("Vértice: "))
            print(f"  -> Arestas incidentes ({len(res)}): {[fmt_aresta_coord(e) for e in res]}")
        elif q == "d":
            res, dt = cronometrar(fl.adjacent_faces, self.ler_face("Face: "))
            print(f"  -> Faces vizinhas: {['[%d]' % i for i in res]}")
        elif q == "e":
            res, dt = cronometrar(fl.adjacent_edges, self.ler_aresta("Aresta: "))
            print(f"  -> Arestas adjacentes ({len(res)}): {[fmt_aresta_coord(e) for e in res]}")
        else:
            return None
        return dt


if __name__ == "__main__":
    FaceListCLI().executar()
