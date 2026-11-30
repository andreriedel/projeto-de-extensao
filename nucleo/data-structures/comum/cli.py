# Programa interativo (menu no terminal), comum às 5 estruturas.
#
# Padrão de projeto Template Method: `CLIEstrutura.executar` fixa o roteiro
# (modo benchmark, escolha do .obj, carga, laço do menu) e as operações de busca,
# inserção e remoção cronometradas. Cada estrutura define, numa subclasse, só o
# que é dela: como construir, como listar, as mensagens de resultado, as
# estatísticas e as consultas topológicas.

import os

from comum.geometria import indice_vertice, SEM
from comum.entrada import ler_face, ler_aresta, ler_vertice, imprimir_legenda, escolher_obj
from comum.medicao import configurar_saida, format_duration, cronometrar
from comum import benchmark


def imprimir_tempo(dt):
    print(f"  Tempo de execução: {format_duration(dt)}")


class CLIEstrutura:
    TITULO = ""          # cabeçalho do menu
    DESCRICAO = ""       # texto impresso ao carregar a malha
    PRIMITIVO = "face"   # o que busca/insere/remove: "face" ou "aresta"
    ROTULO_LISTAR = ""   # texto da opção 4 do menu
    TOPO_MENU = ""       # submenu das consultas topológicas
    BENCHMARK = None     # subclasse de BenchmarkCRUD (modo --benchmark)

    def __init__(self):
        self.estrutura = None

    # --- passos que cada estrutura define ---

    def carregar(self, obj_path):
        # Constrói e devolve a estrutura a partir do .obj.
        raise NotImplementedError

    def resumo(self):
        # Tamanho da malha carregada, ex.: "10 vértices, 16 faces".
        raise NotImplementedError

    def listar(self):
        raise NotImplementedError

    def estatisticas(self):
        raise NotImplementedError

    def consulta(self, q):
        # Executa a consulta topológica `q` (letra do submenu) e devolve a duração
        # em ns, ou None se a letra não for uma opção.
        raise NotImplementedError

    def msg_busca(self, r):
        raise NotImplementedError

    def msg_insercao(self, r, novos):
        # `novos` = quantos vértices a inserção criou na tabela.
        raise NotImplementedError

    def msg_remocao(self, r):
        raise NotImplementedError

    def vertices(self):
        # Tabela VIVA de vértices: os rótulos Vk são resolvidos contra ela, para
        # que vértices criados por inserção também possam ser usados.
        return self.estrutura.vertices

    def opcoes(self):
        # Opções do menu: [(tecla, rótulo, método), ...].
        p = self.PRIMITIVO
        return [
            ("1", f"Buscar {p}", self.op_busca),
            ("2", f"Inserir {p}", self.op_insercao),
            ("3", f"Remover {p}", self.op_remocao),
            ("4", self.ROTULO_LISTAR, self.listar),
            ("5", "Legenda de vértices", self.op_legenda),
            ("6", "Estatísticas (memória)", self.estatisticas),
            ("7", "Consultas topológicas", self.op_topologicas),
        ]

    # --- roteiro fixo ---

    def executar(self):
        configurar_saida()

        # Modo benchmark: python <estrutura>.py --benchmark <arquivo.obj> [run_id] [repeticoes]
        args = benchmark.ler_argumentos(self.BENCHMARK.REPETICOES)
        if args is not None:
            if args:
                self.BENCHMARK().executar(*args)
            return

        obj_path = escolher_obj()
        if obj_path is None:
            return
        self.estrutura = self.carregar(obj_path)

        print(f"\nCarregado: {os.path.basename(obj_path)} - {self.resumo()}.")
        print(self.DESCRICAO)
        self.op_legenda()
        self.listar()

        while True:
            print(self.menu())
            try:
                op = input("Escolha uma operação: ").strip()
            except EOFError:
                print("\nEncerrando.")
                break
            if op == "0":
                print("Encerrando.")
                break
            acao = None
            for tecla, _rotulo, metodo in self.opcoes():
                if tecla == op:
                    acao = metodo
            if acao is None:
                print("  Opção inválida.")
            else:
                acao()

    def menu(self):
        linhas = [f"\n========== {self.TITULO} =========="]
        for tecla, rotulo, _metodo in self.opcoes():
            linhas.append(f"  {tecla}) {rotulo}")
        linhas.append("  0) Sair\n")
        return "\n".join(linhas)

    # --- operações comuns ---

    def op_busca(self):
        alvo = self._ler_alvo("a buscar")
        if alvo is None:
            return
        r, dt = cronometrar(self.estrutura.search, alvo)
        print("  -> " + self.msg_busca(r))
        imprimir_tempo(dt)

    def op_insercao(self):
        alvo = self._ler_alvo("a inserir")
        if alvo is None:
            return
        nv_antes = len(self.vertices())
        r, dt = cronometrar(self.estrutura.insert, alvo)
        print("  -> " + self.msg_insercao(r, len(self.vertices()) - nv_antes))
        imprimir_tempo(dt)

    def op_remocao(self):
        alvo = self._ler_alvo("a remover")
        if alvo is None:
            return
        r, dt = cronometrar(self.estrutura.remove, alvo)
        print("  -> " + self.msg_remocao(r))
        imprimir_tempo(dt)

    def op_legenda(self):
        imprimir_legenda(self.vertices())

    def op_topologicas(self):
        print(self.TOPO_MENU)
        try:
            q = input("Consulta: ").strip().lower()
            dt = self.consulta(q)
        except ValueError as e:
            print(f"  Entrada inválida: {e}")
            return
        if dt is None:
            print("  Opção inválida.")
            return
        imprimir_tempo(dt)

    # --- leitura de entradas (contra a tabela viva de vértices) ---

    def _ler_alvo(self, acao):
        # Lê o primitivo (face ou aresta); None se a entrada for inválida.
        prompt = f"{self.PRIMITIVO.capitalize()} {acao}: "
        try:
            if self.PRIMITIVO == "face":
                return ler_face(prompt, self.vertices())
            return ler_aresta(prompt, self.vertices())
        except ValueError as e:
            print(f"  Entrada inválida: {e}")
            return None

    def ler_face(self, prompt):
        return ler_face(prompt, self.vertices())

    def ler_aresta(self, prompt):
        return ler_aresta(prompt, self.vertices())

    def ler_vertice(self, prompt):
        return ler_vertice(prompt, self.vertices())

    def ler_indice_vertice(self, prompt):
        # Lê 1 vértice e devolve o índice na tabela (ValueError se não existir).
        v = indice_vertice(self.vertices(), self.ler_vertice(prompt))
        if v == SEM:
            raise ValueError("vértice não encontrado na malha")
        return v
