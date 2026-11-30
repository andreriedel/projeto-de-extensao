_DESCRICAO = """
Winged-edge ("aresta alada"). A informação é concentrada na tabela de arestas:
cada aresta guarda 8 ponteiros: os 2 vértices (ini/fim), as 2 faces (esquerda/
direita) e as 4 arestas vizinhas (predecessora/sucessora em cada face, as "asas").
Com isso, consultas topológicas viram caminhadas locais: a face vizinha por uma
aresta é O(1) e as arestas/faces em torno de um vértice saem girando pelas asas,
em O(grau), sem varrer a malha inteira.

O primitivo das operações é a ARESTA. A busca usa a incidência do vértice
(O(V + grau)). A inserção cria uma aresta avulsa, "sem face" (esq/dir = -1); a
remoção desliga a aresta das asas das vizinhas, deixando abertas as faces que ela
fechava. Manter a invariante (cada aresta em 2 faces) é tarefa dos operadores de
Euler, fora do escopo deste exercício.
"""

from obj_loader import load_obj, DEFAULT_OBJ, orient_faces
from comum.geometria import indice_vertice, fmt_ponto, fmt_ref, SEM
from comum.medicao import cronometrar
from comum.cli import CLIEstrutura
from comum.benchmark import BenchmarkCRUD, ponto_distante

# Campos de uma aresta (8 ponteiros). Índices -1 (SEM) significam "ausente".
_ASAS = ("pre_esq", "suc_esq", "pre_dir", "suc_dir")  # os 4 campos de asa


def _nova_aresta(ini, fim):
    # Registro de aresta com os 8 ponteiros; começa sem faces/asas.
    return {"ini": ini, "fim": fim, "esq": SEM, "dir": SEM,
            "pre_esq": SEM, "suc_esq": SEM, "pre_dir": SEM, "suc_dir": SEM}


class WingedEdge:
    def __init__(self):
        self.vertices = []        # tabela de coordenadas: [(x, y, z), ...]
        self.edges = []           # tabela de arestas: [dict com 8 ponteiros] (None = removida)
        self.faces = []           # faces[f] = índice de uma aresta da fronteira de f
        self.incident = []        # incident[v] = índice de uma aresta que incide em v (estilo winged-edge)
        self.vertex_edges = []    # vertex_edges[v] = lista dos índices de arestas incidentes (para o CRUD)

    @classmethod
    def from_obj(cls, path=DEFAULT_OBJ):
        # Constrói a winged-edge a partir de um .obj (faces trianguladas e orientadas).
        vertices, faces = load_obj(path)
        faces = orient_faces(faces, len(vertices))  # winding consistente (exigido pela winged-edge)
        we = cls()
        we.vertices = list(vertices)
        we.faces = [SEM] * len(faces)
        we.incident = [SEM] * len(vertices)
        we.vertex_edges = []
        for _ in vertices:
            we.vertex_edges.append([])

        # (1) numera as arestas não orientadas e registra, para cada aresta
        # dirigida (u->v) da malha, a face e suas vizinhas na fronteira (sucessora
        # e predecessora no ciclo da face).
        edge_id = {}          # (min, max) -> índice da aresta
        dirigida = {}         # (u, v) -> {"face", "suc": (v,w), "pre": (t,u)}
        for f, (v0, v1, v2) in enumerate(faces):
            ciclo = [(v0, v1), (v1, v2), (v2, v0)]
            for i in range(3):
                u, v = ciclo[i]
                dirigida[(u, v)] = {"face": f, "suc": ciclo[(i + 1) % 3], "pre": ciclo[(i - 1) % 3]}
                chave = (min(u, v), max(u, v))
                if chave not in edge_id:
                    edge_id[chave] = len(we.edges)
                    we.edges.append(_nova_aresta(u, v))

        def uid(par):
            u, v = par
            return edge_id[(min(u, v), max(u, v))]

        # (2) preenche cada aresta: orientação ini->fim = direção na face ESQUERDA;
        # face direita = a outra; asas = sucessora/predecessora em cada face.
        for (a, b), ei in edge_id.items():
            rec = we.edges[ei]
            rec["ini"], rec["fim"] = a, b
            de = dirigida.get((a, b))   # direção a->b (face esquerda)
            dd = dirigida.get((b, a))   # direção b->a (face direita)
            if de is not None:
                rec["esq"] = de["face"]
                rec["suc_esq"] = uid(de["suc"])
                rec["pre_esq"] = uid(de["pre"])
                we.faces[de["face"]] = ei
            if dd is not None:
                rec["dir"] = dd["face"]
                rec["suc_dir"] = uid(dd["suc"])
                rec["pre_dir"] = uid(dd["pre"])
                we.faces[dd["face"]] = ei

        # (3) incidência dos vértices (uma aresta por vértice + lista para o CRUD).
        for ei, rec in enumerate(we.edges):
            for v in (rec["ini"], rec["fim"]):
                we.vertex_edges[v].append(ei)
                if we.incident[v] == SEM:
                    we.incident[v] = ei
        return we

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
        self.vertex_edges.append([])
        return len(self.vertices) - 1

    def _outro_extremo(self, ei, v):
        # Dado o índice de uma aresta e um de seus vértices, devolve o outro.
        rec = self.edges[ei]
        return rec["fim"] if rec["ini"] == v else rec["ini"]

    def _aresta_entre(self, a, b):
        # Índice da aresta entre os vértices a e b, ou -1. O(grau).
        for ei in self.vertex_edges[a]:
            if self.edges[ei] is not None and self._outro_extremo(ei, a) == b:
                return ei
        return SEM

    # --- consultas topológicas (a vantagem da estrutura; usam as asas) ---

    def _proxima_no_anel(self, ei, v):
        # Próxima aresta ao girar em torno de v pelas asas: a sucessora na face
        # onde a aresta CHEGA em v. Devolve -1 se essa face não existe.
        rec = self.edges[ei]
        return rec["suc_esq"] if rec["fim"] == v else rec["suc_dir"]

    def _anterior_no_anel(self, ei, v):
        # Giro no sentido contrário: a predecessora na face onde a aresta SAI de v.
        rec = self.edges[ei]
        return rec["pre_esq"] if rec["ini"] == v else rec["pre_dir"]

    def _viva(self, ei):
        # A aresta existe (índice válido e não removida)?
        return ei != SEM and self.edges[ei] is not None

    def arestas_do_vertice(self, v):
        # Arestas incidentes a v, girando pelas ASAS (O(grau)). Gira para a
        # frente e, se esbarrar numa borda (asa -1), também para trás. Começa um
        # giro a partir de cada aresta incidente ainda não visitada, cobrindo
        # leques separados por remoções e arestas avulsas (sem asas).
        anel = []
        visto = set()
        for inicio in self.vertex_edges[v]:
            if inicio in visto or not self._viva(inicio):
                continue
            ei = inicio
            while self._viva(ei) and ei not in visto:
                visto.add(ei)
                anel.append(ei)
                ei = self._proxima_no_anel(ei, v)
            ei = self._anterior_no_anel(inicio, v)
            while self._viva(ei) and ei not in visto:
                visto.add(ei)
                anel.append(ei)
                ei = self._anterior_no_anel(ei, v)
        return anel

    def arestas_da_face(self, f):
        # Arestas da fronteira de f, seguindo as asas (O(k)). Se a face estiver
        # aberta (uma aresta removida), percorre também para trás a partir do início.
        inicio = self.faces[f]
        if not self._viva(inicio):
            return []
        frente = []
        visto = set()
        ei = inicio
        while self._viva(ei) and ei not in visto:
            visto.add(ei)
            frente.append(ei)
            rec = self.edges[ei]
            ei = rec["suc_esq"] if rec["esq"] == f else rec["suc_dir"]
        tras = []
        rec = self.edges[inicio]
        ei = rec["pre_esq"] if rec["esq"] == f else rec["pre_dir"]
        while self._viva(ei) and ei not in visto:
            visto.add(ei)
            tras.append(ei)
            rec = self.edges[ei]
            ei = rec["pre_esq"] if rec["esq"] == f else rec["pre_dir"]
        tras.reverse()
        return tras + frente

    def faces_vizinhas(self, f):
        # As faces adjacentes a f (a outra face de cada aresta da fronteira). O(k).
        vizinhas = []
        for ei in self.arestas_da_face(f):
            rec = self.edges[ei]
            outra = rec["dir"] if rec["esq"] == f else rec["esq"]
            if outra != SEM:
                vizinhas.append(outra)
        return vizinhas

    def faces_of_edge(self, edge):
        # As 2 faces (esq/dir) da aresta {a, b}. O(V + grau) para localizar.
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        ei = self._aresta_entre(a, b)
        if ei == SEM:
            return []
        rec = self.edges[ei]
        return [f for f in (rec["esq"], rec["dir"]) if f != SEM]

    def faces_do_vertice(self, v):
        # Faces incidentes ao vértice v (índice), girando as asas. O(grau).
        faces = []
        for ei in self.arestas_do_vertice(v):
            rec = self.edges[ei]
            for f in (rec["esq"], rec["dir"]):
                if f != SEM and f not in faces:
                    faces.append(f)
        return faces

    def asas(self, edge):
        # As 4 arestas vizinhas nas 2 faces (as asas). O(V + grau) p/ localizar, O(1) leitura.
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        ei = self._aresta_entre(a, b)
        if ei == SEM:
            return []
        rec = self.edges[ei]
        asas = (rec["pre_esq"], rec["suc_esq"], rec["pre_dir"], rec["suc_dir"])
        return [w for w in asas if w != SEM]

    def arestas_adjacentes(self, edge):
        # Arestas que tocam um extremo da aresta dada (one-ring dos 2 extremos). O(V + grau).
        a = self._vertex_index(edge[0])
        b = self._vertex_index(edge[1])
        if a == -1 or b == -1:
            return []
        ei = self._aresta_entre(a, b)
        if ei == SEM:
            return []
        vistos = {ei}
        out = []
        for extremo in (a, b):
            for e2 in self.arestas_do_vertice(extremo):
                if e2 not in vistos:
                    vistos.add(e2)
                    out.append(e2)
        return out

    # --- operações do primitivo (aresta) ---

    def search(self, edge):
        # A aresta {a, b} (por 2 coordenadas) existe? O(V + grau).
        pa, pb = edge
        a = self._vertex_index(pa)
        b = self._vertex_index(pb)
        if a == -1 or b == -1:
            return False
        return self._aresta_entre(a, b) != SEM

    def insert(self, edge):
        # Insere a aresta (cria vértices que faltarem). True, ou False se já existia.
        # A aresta nova entra 'sem face' (esq/dir = -1). O(V + grau).
        pa, pb = edge
        a = self._add_vertex(pa)
        b = self._add_vertex(pb)
        if self._aresta_entre(a, b) != SEM:
            return False
        ei = len(self.edges)
        self.edges.append(_nova_aresta(a, b))
        self.vertex_edges[a].append(ei)
        self.vertex_edges[b].append(ei)
        if self.incident[a] == SEM:
            self.incident[a] = ei
        if self.incident[b] == SEM:
            self.incident[b] = ei
        return True

    def _outra_incidente(self, v):
        # Uma aresta incidente a v para servir de entrada; prefere uma que tenha
        # face (as avulsas não estão ligadas às asas).
        for ei in self.vertex_edges[v]:
            rec = self.edges[ei]
            if rec["esq"] != SEM or rec["dir"] != SEM:
                return ei
        return self.vertex_edges[v][0] if self.vertex_edges[v] else SEM

    def remove(self, edge):
        # Remove a aresta. True, ou False se não existia. O(V + grau).
        # Desliga a aresta das asas das 4 vizinhas (as faces que ela fechava ficam
        # abertas) e reaponta faces/vértices que a usavam como entrada. Os
        # vértices são preservados (podem ficar isolados).
        pa, pb = edge
        a = self._vertex_index(pa)
        b = self._vertex_index(pb)
        if a == -1 or b == -1:
            return False
        ei = self._aresta_entre(a, b)
        if ei == SEM:
            return False
        rec = self.edges[ei]
        # as vizinhas que tinham a aresta como asa passam a apontar para "ausente"
        for vizinha in (rec["pre_esq"], rec["suc_esq"], rec["pre_dir"], rec["suc_dir"]):
            if self._viva(vizinha):
                viz = self.edges[vizinha]
                for campo in _ASAS:
                    if viz[campo] == ei:
                        viz[campo] = SEM
        # faces que entravam pela aresta passam a entrar por outra da fronteira
        for f, pre, suc in ((rec["esq"], rec["pre_esq"], rec["suc_esq"]),
                            (rec["dir"], rec["pre_dir"], rec["suc_dir"])):
            if f != SEM and self.faces[f] == ei:
                self.faces[f] = suc if suc != SEM else pre
        self.vertex_edges[a].remove(ei)
        self.vertex_edges[b].remove(ei)
        self.edges[ei] = None  # marca como removida (evita reindexar a tabela)
        for v in (a, b):
            if self.incident[v] == ei:
                self.incident[v] = self._outra_incidente(v)
        return True

    # --- contagens ---

    def edge_list(self):
        # Arestas únicas (menor, maior) presentes (ignora removidas).
        arestas = []
        for rec in self.edges:
            if rec is not None:
                a, b = rec["ini"], rec["fim"]
                arestas.append((min(a, b), max(a, b)))
        return sorted(arestas)

    def num_edges(self):
        n = 0
        for rec in self.edges:
            if rec is not None:
                n += 1
        return n

    def memory_stats(self):
        # Devolve (V, E, F, ponteiros_de_aresta).
        E = self.num_edges()
        return len(self.vertices), E, len(self.faces), 8 * E


# --- benchmark (busca/inserção/remoção de aresta nos casos melhor, médio e pior) ---

def _aresta_pior(we):
    # 2 vértices existentes de índice alto que NÃO formam aresta (pior caso real).
    n = len(we.vertices)
    for a in range(n - 1, 0, -1):
        for b in range(a - 1, -1, -1):
            if we._aresta_entre(a, b) == SEM:
                return (we.vertices[a], we.vertices[b])
    # Todo par de vértices já é aresta (um triângulo solto, um tetraedro): usa-se
    # uma aresta fora da malha.
    return (ponto_distante(we.vertices, 20.0), ponto_distante(we.vertices, 30.0))


class WingedEdgeBenchmark(BenchmarkCRUD):
    CSV = "winged_edge.csv"

    def criar(self, obj_path):
        return WingedEdge.from_obj(obj_path)

    def dimensoes(self, we):
        return [("vertices", "V", len(we.vertices)), ("arestas", "E", len(we.edge_list())),
                ("faces", "F", len(we.faces))]

    def casos(self, we):
        existentes = [(we.vertices[a], we.vertices[b]) for a, b in we.edge_list()]
        ausente = _aresta_pior(we)   # vértices existentes, sem aresta
        nova = (ponto_distante(we.vertices, 0.0), ponto_distante(we.vertices, 10.0))
        return existentes, ausente, nova

    def copiar(self, we):
        # Os dicts das arestas são copiados porque a remoção altera as asas das
        # vizinhas no próprio registro; a tabela de faces também muda na remoção.
        return (
            list(we.vertices),
            [dict(r) if r is not None else None for r in we.edges],
            list(we.faces),
            list(we.incident),
            [list(viz) for viz in we.vertex_edges],
        )

    def restaurar(self, we, copia):
        we.vertices = list(copia[0])
        we.edges = [dict(r) if r is not None else None for r in copia[1]]
        we.faces = list(copia[2])
        we.incident = list(copia[3])
        we.vertex_edges = [list(x) for x in copia[4]]


# --- programa interativo ---

class WingedEdgeCLI(CLIEstrutura):
    TITULO = "WINGED-EDGE (ARESTA ALADA)"
    DESCRICAO = _DESCRICAO
    PRIMITIVO = "aresta"
    ROTULO_LISTAR = "Listar vértices, arestas e faces"
    BENCHMARK = WingedEdgeBenchmark
    TOPO_MENU = """
  --- Consultas topológicas (locais pelas asas) ---
  a) Faces de uma aresta                       O(1)
  b) Faces de um vértice                       O(grau)
  c) Arestas de um vértice (one-ring)          O(grau)
  d) Faces vizinhas de uma face (por índice)   O(1)
  e) Adjacência de arestas (vizinhas)          O(grau)
  f) As 4 asas de uma aresta                   O(1)
"""

    def opcoes(self):
        # As consultas topológicas são o destaque desta estrutura: vêm logo após a listagem.
        return [
            ("1", "Buscar aresta", self.op_busca),
            ("2", "Inserir aresta", self.op_insercao),
            ("3", "Remover aresta", self.op_remocao),
            ("4", self.ROTULO_LISTAR, self.listar),
            ("5", "Consultas topológicas", self.op_topologicas),
            ("6", "Legenda de vértices", self.op_legenda),
            ("7", "Estatísticas (memória)", self.estatisticas),
        ]

    def carregar(self, obj_path):
        return WingedEdge.from_obj(obj_path)

    def resumo(self):
        we = self.estrutura
        return f"{len(we.vertices)} vértices, {we.num_edges()} arestas, {len(we.faces)} faces"

    def listar(self):
        we = self.estrutura
        print(f"\nTabela de vértices - {len(we.vertices)} vértice(s):")
        for i, v in enumerate(we.vertices):
            inc = we.incident[i]
            print(f"  ({i:2d})  {fmt_ponto(v)}   aresta incidente: "
                  f"{('e' + str(inc)) if inc != SEM else '-'}")
        print(f"\nTabela de arestas - {we.num_edges()} aresta(s) "
              f"(ini→fim | esq/dir | asas pre/suc esq · pre/suc dir):")
        for ei, rec in enumerate(we.edges):
            if rec is None:
                continue
            print(f"  e{ei:<2d}  V{rec['ini']}→V{rec['fim']} | "
                  f"f{fmt_ref(rec['esq'])}/f{fmt_ref(rec['dir'])} | "
                  f"e{fmt_ref(rec['pre_esq'])} e{fmt_ref(rec['suc_esq'])} · "
                  f"e{fmt_ref(rec['pre_dir'])} e{fmt_ref(rec['suc_dir'])}")
        print(f"\nTabela de faces - {len(we.faces)} face(s):")
        for f, ei in enumerate(we.faces):
            arestas = ", ".join(f"e{e}" for e in we.arestas_da_face(f))
            viz = ", ".join(f"f{x}" for x in we.faces_vizinhas(f))
            print(f"  f{f:<2d}  aresta incidente: e{fmt_ref(ei)} | fronteira: [{arestas}] | vizinhas: [{viz}]")

    def msg_busca(self, achou):
        return "Aresta encontrada." if achou else "Aresta não encontrada."

    def msg_insercao(self, ok, novos):
        if not ok:
            return "Aresta já existe (duplicada); nada inserido."
        extra = f" ({novos} novo(s) vértice(s))" if novos else ""
        return f"Aresta inserida{extra}; entrou sem face (avulsa)."

    def msg_remocao(self, ok):
        return "Aresta removida." if ok else "Aresta não encontrada; nada removido."

    def estatisticas(self):
        we = self.estrutura
        V, E, F, ponteiros = we.memory_stats()
        graus = [len(viz) for viz in we.vertex_edges]
        print(f"\n  Vértices          : {V}")
        print(f"  Arestas           : {E}")
        print(f"  Faces             : {F}")
        print(f"  Ponteiros de aresta: {ponteiros}  (8 por aresta)")
        if graus:
            media = sum(graus) / len(graus)
            print(f"  Grau (mín/méd/máx): {min(graus)} / {media:.1f} / {max(graus)}")
        print(f"  Euler V - E + F   : {V - E + F}")

    def consulta(self, q):
        we = self.estrutura
        if q == "a":
            res, dt = cronometrar(we.faces_of_edge, self.ler_aresta("Aresta: "))
            print(f"  -> Faces da aresta: {['f%d' % f for f in res]}")
        elif q == "b":
            res, dt = cronometrar(we.faces_do_vertice, self.ler_indice_vertice("Vértice: "))
            print(f"  -> Grau {len(res)}. Faces incidentes: {['f%d' % f for f in res]}")
        elif q == "c":
            res, dt = cronometrar(we.arestas_do_vertice, self.ler_indice_vertice("Vértice: "))
            print(f"  -> Grau {len(res)}. Arestas incidentes: {['e%d' % e for e in res]}")
        elif q == "d":
            f = int(input(f"Face (0..{len(we.faces) - 1}): ").strip())
            if f < 0 or f >= len(we.faces):
                raise ValueError("face fora do intervalo")
            res, dt = cronometrar(we.faces_vizinhas, f)
            print(f"  -> Faces vizinhas: {['f%d' % x for x in res]}")
        elif q == "e":
            res, dt = cronometrar(we.arestas_adjacentes, self.ler_aresta("Aresta: "))
            print(f"  -> Arestas adjacentes ({len(res)}): {['e%d' % e for e in res]}")
        elif q == "f":
            res, dt = cronometrar(we.asas, self.ler_aresta("Aresta: "))
            print(f"  -> Asas (arestas vizinhas nas 2 faces): {['e%d' % e for e in res]}")
        else:
            return None
        return dt


if __name__ == "__main__":
    WingedEdgeCLI().executar()
