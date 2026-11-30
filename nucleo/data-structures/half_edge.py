_DESCRICAO = """
Half-edge (meia-aresta, também DCEL). Cada aresta vira DUAS meias-arestas gêmeas,
orientadas em sentidos opostos, cada uma pertencente a UMA só face. Cada
meia-aresta guarda 5 ponteiros: origin (vértice de onde parte), twin (a gêmea, na
face vizinha), next e prev (na fronteira da mesma face) e face. Isso elimina o
teste "esquerda/direita" da winged-edge: percorrer a face é sempre `next`, e o
vizinho por uma aresta é sempre `twin.face`, em O(1).

O primitivo das operações é a FACE (dada por 3 vértices), como na Lista de
Vértices-Faces. A busca varre a tabela de faces por conjunto de vértices
(O(V + F)). A consulta topológica (faces em torno de um vértice) usa o giro
`twin.next` (e `prev.twin`, no sentido contrário, ao chegar numa borda), O(grau).
Inserir/remover faces preservando a invariante 2-variedade é tarefa dos
operadores de Euler; aqui uma face inserida avulsa (vértices inéditos) entra com
gêmeos ausentes (twin = -1, fronteira).
"""

from obj_loader import load_obj, DEFAULT_OBJ, orient_faces
from comum.geometria import indice_vertice, fmt_ponto, fmt_aresta_idx, fmt_ref, SEM
from comum.medicao import cronometrar
from comum.cli import CLIEstrutura
from comum.benchmark import BenchmarkCRUD, face_distante, face_pior


def _nova_meia(origin, face, nxt, prv):
    # Registro de meia-aresta com os 5 ponteiros; começa sem gêmea.
    return {"origin": origin, "twin": SEM, "next": nxt, "prev": prv, "face": face}


class HalfEdge:
    def __init__(self):
        self.vertices = []      # tabela de coordenadas: [(x, y, z), ...]
        self.half_edges = []    # tabela de meias-arestas: [dict] (None = removida)
        self.faces_he = []      # faces_he[f] = uma meia-aresta da fronteira de f (-1 = removida)
        self.incident = []      # incident[v] = uma meia-aresta que PARTE de v (estilo half-edge)
        self.vertex_hes = []    # vertex_hes[v] = lista das meias-arestas que partem de v (para o CRUD)

    @classmethod
    def from_obj(cls, path=DEFAULT_OBJ):
        # Constrói a half-edge a partir de um .obj (faces trianguladas e reorientadas).
        vertices, faces = load_obj(path)
        faces = orient_faces(faces, len(vertices))  # winding consistente (exigido pela half-edge)
        he = cls()
        he.vertices = list(vertices)
        he.incident = [SEM] * len(vertices)
        he.vertex_hes = []
        for _ in vertices:
            he.vertex_hes.append([])

        # (1) cria 3 meias-arestas por face, encadeadas por next/prev.
        dir_he = {}   # (u, v) -> índice da meia-aresta que vai de u para v
        for f, (v0, v1, v2) in enumerate(faces):
            base = len(he.half_edges)
            tri = (v0, v1, v2)
            for i in range(3):
                he.half_edges.append(_nova_meia(tri[i], f, base + (i + 1) % 3, base + (i + 2) % 3))
            he.faces_he.append(base)
            for i in range(3):
                dir_he[(tri[i], tri[(i + 1) % 3])] = base + i

        # (2) emparelha as gêmeas: a gêmea de (u->v) é a meia-aresta (v->u).
        for (u, v), h in dir_he.items():
            he.half_edges[h]["twin"] = dir_he.get((v, u), SEM)

        # (3) incidência dos vértices (uma meia-aresta de saída + lista para o CRUD).
        for h, rec in enumerate(he.half_edges):
            u = rec["origin"]
            he.vertex_hes[u].append(h)
            if he.incident[u] == SEM:
                he.incident[u] = h
        return he

    # --- utilidades internas ---

    def _vertex_index(self, p):
        # Índice do vértice p na tabela, ou -1 se não existir. O(V).
        return indice_vertice(self.vertices, p)

    def _add_vertex(self, p):
        # Índice de p, criando-o (isolado) se não existir. O(V).
        i = self._vertex_index(p)
        if i != -1:
            return i
        self.vertices.append(tuple(p))
        self.incident.append(SEM)
        self.vertex_hes.append([])
        return len(self.vertices) - 1

    def _dest(self, h):
        # Vértice de destino da meia-aresta h (origem da sua sucessora).
        return self.half_edges[self.half_edges[h]["next"]]["origin"]

    def _he_dir(self, a, b):
        # Meia-aresta que vai de a para b, ou -1. O(grau).
        for h in self.vertex_hes[a]:
            if self.half_edges[h] is not None and self._dest(h) == b:
                return h
        return SEM

    def _face_half_edges(self, f):
        # As meias-arestas da fronteira de f, seguindo next. O(k).
        h0 = self.faces_he[f]
        if h0 == SEM:
            return []
        seq = []
        h = h0
        while True:
            seq.append(h)
            h = self.half_edges[h]["next"]
            if h == h0 or len(seq) > len(self.half_edges):
                break
        return seq

    def face_vertices(self, f):
        # Os índices de vértice da face f (na ordem da fronteira).
        return [self.half_edges[h]["origin"] for h in self._face_half_edges(f)]

    # --- consultas topológicas (a vantagem da estrutura) ---

    def _leque(self, v):
        # Meias-arestas que PARTEM de v, girando em torno do vértice (O(grau)):
        # para a frente por `twin.next` e, se esbarrar numa borda (twin = -1),
        # também para trás por `prev.twin`. Começa um giro em cada meia-aresta de
        # saída ainda não visitada, cobrindo bordas abertas por remoções.
        saidas = []
        visto = set()
        for inicio in self.vertex_hes[v]:
            if inicio in visto or self.half_edges[inicio] is None:
                continue
            h = inicio
            while h != SEM and h not in visto:
                visto.add(h)
                saidas.append(h)
                tw = self.half_edges[h]["twin"]
                if tw == SEM:
                    break
                h = self.half_edges[tw]["next"]  # twin.next: a próxima que parte de v
            h = self.half_edges[self.half_edges[inicio]["prev"]]["twin"]
            while h != SEM and h not in visto:
                visto.add(h)
                saidas.append(h)
                h = self.half_edges[self.half_edges[h]["prev"]]["twin"]  # prev.twin: a anterior
        return saidas

    def faces_do_vertice(self, v):
        # Faces em torno de v (o one-ring), pelo giro do leque. O(grau).
        faces = []
        for h in self._leque(v):
            f = self.half_edges[h]["face"]
            if f not in faces:
                faces.append(f)
        return faces

    def faces_vizinhas(self, f):
        # As faces adjacentes a f (twin.face de cada meia-aresta da fronteira). O(k).
        vizinhas = []
        for h in self._face_half_edges(f):
            tw = self.half_edges[h]["twin"]
            if tw != SEM and self.half_edges[tw] is not None:
                vizinhas.append(self.half_edges[tw]["face"])
        return vizinhas

    def _aresta_meia(self, a, b):
        # Uma meia-aresta entre a e b (em qualquer sentido), ou -1. O(grau).
        h = self._he_dir(a, b)
        if h != SEM:
            return h
        return self._he_dir(b, a)

    def faces_of_edge(self, edge):
        # As 2 faces da aresta (`he.face` e `twin.face`). O(V + grau).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        h = self._aresta_meia(a, b)
        if h == SEM:
            return []
        faces = [self.half_edges[h]["face"]]
        tw = self.half_edges[h]["twin"]
        if tw != SEM and self.half_edges[tw] is not None:
            faces.append(self.half_edges[tw]["face"])
        return faces

    def arestas_do_vertice(self, v):
        # Arestas (par de índices) incidentes a v, pelo giro do leque. O(grau).
        # Cada meia-aresta que sai de v dá uma aresta (v, destino). Numa borda há
        # ainda uma aresta que só CHEGA em v (a `prev` sem gêmea), contada à parte.
        out = []
        vistos = set()
        saidas = self._leque(v)
        for h in saidas:
            w = self._dest(h)
            chave = (min(v, w), max(v, w))
            if chave not in vistos:
                vistos.add(chave)
                out.append(chave)
        for h in saidas:
            p = self.half_edges[h]["prev"]
            if self.half_edges[p]["twin"] == SEM:
                u = self.half_edges[p]["origin"]
                chave = (min(u, v), max(u, v))
                if chave not in vistos:
                    vistos.add(chave)
                    out.append(chave)
        return out

    def arestas_adjacentes(self, edge):
        # Arestas que tocam um extremo da aresta dada (one-ring dos 2 extremos). O(V + grau).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        alvo = (min(a, b), max(a, b))
        vistos = {alvo}
        out = []
        for extremo in (a, b):
            for key in self.arestas_do_vertice(extremo):
                if key not in vistos:
                    vistos.add(key)
                    out.append(key)
        return out

    # --- operações do primitivo (face) ---

    def search(self, face):
        # Posição da face (dada por 3 coordenadas), ou -1. O(V + F).
        idxs = [self._vertex_index(p) for p in face]
        if SEM in idxs:
            return SEM
        alvo = tuple(sorted(idxs))
        for f, h0 in enumerate(self.faces_he):
            if h0 == SEM:
                continue
            if tuple(sorted(self.face_vertices(f))) == alvo:
                return f
        return SEM

    def insert(self, face):
        # Insere uma face nova (cria vértices que faltarem). Posição ou -1. O(V + F).
        # Emparelha gêmeos com meias-arestas opostas existentes; onde não houver,
        # a meia-aresta fica de fronteira (twin = -1).
        idxs = [self._add_vertex(p) for p in face]
        alvo = tuple(sorted(idxs))
        for f, h0 in enumerate(self.faces_he):
            if h0 == SEM:
                continue
            if tuple(sorted(self.face_vertices(f))) == alvo:
                return SEM  # já existe
        f = len(self.faces_he)
        base = len(self.half_edges)
        for i in range(3):
            self.half_edges.append(_nova_meia(idxs[i], f, base + (i + 1) % 3, base + (i + 2) % 3))
        self.faces_he.append(base)
        for i in range(3):
            h = base + i
            u = idxs[i]
            self.vertex_hes[u].append(h)
            if self.incident[u] == SEM:
                self.incident[u] = h
        # emparelha gêmeos: h vai idxs[i] -> idxs[i+1]; a gêmea é (idxs[i+1] -> idxs[i])
        for i in range(3):
            h = base + i
            oposta = self._he_dir(idxs[(i + 1) % 3], idxs[i])
            if oposta != SEM and oposta != h and self.half_edges[oposta]["twin"] == SEM:
                self.half_edges[h]["twin"] = oposta
                self.half_edges[oposta]["twin"] = h
        return f

    def remove(self, face):
        # Remove a face. Devolve a posição removida, ou -1. O(V + F).
        # Os vértices são preservados (podem ficar sem face).
        idxs = [self._vertex_index(p) for p in face]
        if SEM in idxs:
            return SEM
        alvo = tuple(sorted(idxs))
        for f, h0 in enumerate(self.faces_he):
            if h0 == SEM:
                continue
            if tuple(sorted(self.face_vertices(f))) != alvo:
                continue
            hs = self._face_half_edges(f)
            for h in hs:
                tw = self.half_edges[h]["twin"]
                if tw != SEM and self.half_edges[tw] is not None:
                    self.half_edges[tw]["twin"] = SEM  # a aresta vira fronteira da face vizinha
                u = self.half_edges[h]["origin"]
                if h in self.vertex_hes[u]:
                    self.vertex_hes[u].remove(h)
                if self.incident[u] == h:
                    self.incident[u] = self.vertex_hes[u][0] if self.vertex_hes[u] else SEM
            for h in hs:
                self.half_edges[h] = None
            self.faces_he[f] = SEM
            return f
        return SEM

    # --- contagens ---

    def num_faces(self):
        return sum(1 for h0 in self.faces_he if h0 != SEM)

    def num_half_edges(self):
        return sum(1 for rec in self.half_edges if rec is not None)

    def memory_stats(self):
        # Devolve (V, H, F, ponteiros_de_meia_aresta).
        H = self.num_half_edges()
        return len(self.vertices), H, self.num_faces(), 5 * H


# --- benchmark (busca/inserção/remoção de face nos casos melhor, médio e pior) ---

class HalfEdgeBenchmark(BenchmarkCRUD):
    CSV = "half_edge.csv"

    def criar(self, obj_path):
        return HalfEdge.from_obj(obj_path)

    def dimensoes(self, he):
        return [("vertices", "V", len(he.vertices)), ("meias_arestas", "H", he.num_half_edges()),
                ("faces", "F", he.num_faces())]

    def casos(self, he):
        faces_idx = []
        for f in range(len(he.faces_he)):
            if he.faces_he[f] != SEM:
                faces_idx.append(tuple(he.face_vertices(f)))
        existentes = [[he.vertices[i] for i in ftup] for ftup in faces_idx]
        ausente = face_pior(he.vertices, faces_idx)   # vértices existentes, não é face
        nova = face_distante(he.vertices, 0.0)        # vértices inéditos (insere e cria)
        return existentes, ausente, nova

    def copiar(self, he):
        # As meias-arestas são mutadas in-place na remoção, então os dicts são copiados.
        return (
            list(he.vertices),
            [dict(r) if r is not None else None for r in he.half_edges],
            list(he.faces_he),
            list(he.incident),
            [list(x) for x in he.vertex_hes],
        )

    def restaurar(self, he, copia):
        he.vertices = list(copia[0])
        he.half_edges = [dict(r) if r is not None else None for r in copia[1]]
        he.faces_he = list(copia[2])
        he.incident = list(copia[3])
        he.vertex_hes = [list(x) for x in copia[4]]


# --- programa interativo ---

class HalfEdgeCLI(CLIEstrutura):
    TITULO = "HALF-EDGE (MEIA-ARESTA)"
    DESCRICAO = _DESCRICAO
    PRIMITIVO = "face"
    ROTULO_LISTAR = "Listar vértices, meias-arestas e faces"
    BENCHMARK = HalfEdgeBenchmark
    TOPO_MENU = """
  --- Consultas topológicas (locais por twin/next) ---
  a) Faces de uma aresta                       O(1)
  b) Faces de um vértice (one-ring)            O(grau)
  c) Arestas de um vértice (one-ring)          O(grau)
  d) Faces vizinhas de uma face (por índice)   O(1)
  e) Adjacência de arestas (vizinhas)          O(grau)
"""

    def opcoes(self):
        # As consultas topológicas são o destaque desta estrutura: vêm logo após a listagem.
        return [
            ("1", "Buscar face", self.op_busca),
            ("2", "Inserir face", self.op_insercao),
            ("3", "Remover face", self.op_remocao),
            ("4", self.ROTULO_LISTAR, self.listar),
            ("5", "Consultas topológicas", self.op_topologicas),
            ("6", "Legenda de vértices", self.op_legenda),
            ("7", "Estatísticas (memória)", self.estatisticas),
        ]

    def carregar(self, obj_path):
        return HalfEdge.from_obj(obj_path)

    def resumo(self):
        he = self.estrutura
        return (f"{len(he.vertices)} vértices, {he.num_half_edges()} meias-arestas, "
                f"{he.num_faces()} faces")

    def listar(self):
        he = self.estrutura
        print(f"\nTabela de vértices - {len(he.vertices)} vértice(s):")
        for i, v in enumerate(he.vertices):
            inc = he.incident[i]
            print(f"  ({i:2d})  {fmt_ponto(v)}   meia-aresta de saída: "
                  f"{('h' + str(inc)) if inc != SEM else '-'}")
        print(f"\nTabela de meias-arestas - {he.num_half_edges()} (origin→dest | twin | next/prev | face):")
        for h, rec in enumerate(he.half_edges):
            if rec is None:
                continue
            print(f"  h{h:<2d}  V{rec['origin']}→V{he._dest(h)} | "
                  f"twin h{fmt_ref(rec['twin'])} | next h{rec['next']} prev h{rec['prev']} | f{rec['face']}")
        print(f"\nTabela de faces - {he.num_faces()} face(s):")
        for f, h0 in enumerate(he.faces_he):
            if h0 == SEM:
                continue
            verts = ", ".join(f"V{v}" for v in he.face_vertices(f))
            viz = ", ".join(f"f{x}" for x in he.faces_vizinhas(f))
            print(f"  f{f:<2d}  vértices: [{verts}] | vizinhas: [{viz}]")

    def msg_busca(self, f):
        if f != SEM:
            return f"Face encontrada [f{f}] = {self.estrutura.face_vertices(f)}."
        return "Face não encontrada."

    def msg_insercao(self, f, novos):
        if f == SEM:
            return "Face já existe (duplicada); nada inserido."
        extra = f" ({novos} novo(s) vértice(s))" if novos else ""
        return f"Face inserida [f{f}]{extra}."

    def msg_remocao(self, f):
        return f"Face removida [f{f}]." if f != SEM else "Face não encontrada; nada removido."

    def estatisticas(self):
        he = self.estrutura
        V, H, F, ponteiros = he.memory_stats()
        graus = [len(x) for x in he.vertex_hes]
        E = H // 2
        print(f"\n  Vértices             : {V}")
        print(f"  Meias-arestas (H)    : {H}   (= 2E, com E={E})")
        print(f"  Faces                : {F}")
        print(f"  Ponteiros de meia-aresta: {ponteiros}  (5 por meia-aresta)")
        if graus:
            media = sum(graus) / len(graus)
            print(f"  Grau (mín/méd/máx)   : {min(graus)} / {media:.1f} / {max(graus)}")
        print(f"  Euler V - E + F      : {V - E + F}")

    def consulta(self, q):
        he = self.estrutura
        if q == "a":
            res, dt = cronometrar(he.faces_of_edge, self.ler_aresta("Aresta: "))
            print(f"  -> Faces da aresta: {['f%d' % f for f in res]}")
        elif q == "b":
            res, dt = cronometrar(he.faces_do_vertice, self.ler_indice_vertice("Vértice: "))
            print(f"  -> Grau {len(res)}. Faces incidentes: {['f%d' % f for f in res]}")
        elif q == "c":
            res, dt = cronometrar(he.arestas_do_vertice, self.ler_indice_vertice("Vértice: "))
            print(f"  -> Grau {len(res)}. Arestas incidentes: {[fmt_aresta_idx(e) for e in res]}")
        elif q == "d":
            f = int(input(f"Face (0..{len(he.faces_he) - 1}): ").strip())
            if f < 0 or f >= len(he.faces_he) or he.faces_he[f] == SEM:
                raise ValueError("face inexistente")
            res, dt = cronometrar(he.faces_vizinhas, f)
            print(f"  -> Faces vizinhas: {['f%d' % x for x in res]}")
        elif q == "e":
            res, dt = cronometrar(he.arestas_adjacentes, self.ler_aresta("Aresta: "))
            print(f"  -> Arestas adjacentes ({len(res)}): {[fmt_aresta_idx(e) for e in res]}")
        else:
            return None
        return dt


if __name__ == "__main__":
    HalfEdgeCLI().executar()
