# Benchmark de busca/inserção/remoção, comum às 5 estruturas.
#
# Padrão de projeto Template Method: `BenchmarkCRUD.executar` fixa o roteiro
# (construir a estrutura, montar os casos de teste, medir as 9 combinações
# operação × caso, gravar o CSV), e cada estrutura define, numa subclasse, só os
# passos que mudam: como construí-la, como copiar/restaurar o seu estado e quais
# elementos usar como casos de teste.

import os
import sys
import time

from obj_loader import resolver_obj
from comum.entrada import conferir_malha
from comum.medicao import format_duration, caminho_csv, anexar_csv


class BenchmarkCRUD:
    CSV = ""            # nome do arquivo de saída em results/<obj>/
    REPETICOES = 2000   # repetições por caso (reduz o ruído do relógio)

    # --- passos que cada estrutura define ---

    def criar(self, obj_path):
        # Constrói a estrutura a partir do .obj.
        raise NotImplementedError

    def dimensoes(self, estrutura):
        # Tamanho da malha, como [(coluna_do_csv, sigla, valor), ...].
        raise NotImplementedError

    def casos(self, estrutura):
        # (existentes, ausente, nova): elementos da malha (o 1º é o melhor caso),
        # um elemento que não existe (pior caso de busca/remoção) e um elemento
        # novo (pior caso de inserção).
        raise NotImplementedError

    def copiar(self, estrutura):
        # Cópia do estado mutável, para desfazer cada operação medida.
        raise NotImplementedError

    def restaurar(self, estrutura, copia):
        raise NotImplementedError

    # --- roteiro fixo ---

    def executar(self, obj_path, run_id, repeticoes=None, verbose=True):
        # Mede as operações sobre `obj_path` e anexa o resultado ao CSV.
        if repeticoes is None:
            repeticoes = self.REPETICOES
        dims, linhas = self.medir(obj_path, repeticoes)

        caminho = caminho_csv(obj_path, self.CSV)
        valores = [valor for _coluna, _sigla, valor in dims]
        registros = []
        for operacao, caso, t in linhas:
            registros.append([run_id, operacao, caso] + valores + [repeticoes, f"{t:.1f}"])
        cabecalho = (["run", "operacao", "caso"] + [coluna for coluna, _s, _v in dims]
                     + ["repeticoes", "tempo_medio_ns"])
        anexar_csv(caminho, cabecalho, registros)

        if verbose:
            tamanho = ", ".join(f"{sigla}={valor}" for _c, sigla, valor in dims)
            print(f"[benchmark] {os.path.basename(obj_path)} run {run_id}: {tamanho} "
                  f"-> {os.path.relpath(caminho)}")
            for operacao, caso, t in linhas:
                print(f"  {operacao:9s} {caso:6s} {format_duration(round(t))}")
        return caminho

    def medir(self, obj_path, repeticoes):
        # Só a medição, sem gravar nada: devolve (dimensoes, linhas), com
        # linhas = [(operacao, caso, tempo_medio_ns), ...] nas 9 combinações.
        estrutura = self.criar(obj_path)
        dims = self.dimensoes(estrutura)
        existentes, ausente, nova = self.casos(estrutura)
        copia = self.copiar(estrutura)

        # Melhor: o 1º elemento. Médio: percorre todos. Pior: ausente (ou novo).
        operacoes = [
            ("busca", estrutura.search, ausente),
            ("insercao", estrutura.insert, nova),
            ("remocao", estrutura.remove, ausente),
        ]
        linhas = []
        for operacao, metodo, pior in operacoes:
            for caso, argumentos in (("melhor", [existentes[0]]),
                                     ("medio", existentes),
                                     ("pior", [pior])):
                t = self._medir(estrutura, metodo, argumentos, copia, repeticoes)
                linhas.append((operacao, caso, t))
        self.restaurar(estrutura, copia)
        return dims, linhas

    def _medir(self, estrutura, metodo, argumentos, copia, repeticoes):
        # Tempo médio (ns) de `metodo`. Antes de cada chamada, restaura o estado
        # (fora da cronometragem) e escolhe o próximo argumento de teste.
        n = len(argumentos)
        total = 0
        for i in range(repeticoes):
            self.restaurar(estrutura, copia)
            if n > repeticoes:
                # Mais elementos que repetições (malha grande): amostra espaçada
                # por toda a malha, senão o caso médio só veria o começo dela.
                argumento = argumentos[i * n // repeticoes]
            else:
                argumento = argumentos[i % n]
            inicio = time.perf_counter_ns()
            metodo(argumento)
            total += time.perf_counter_ns() - inicio
        return total / repeticoes


def ler_argumentos(reps_padrao):
    # Lê `--benchmark <arquivo.obj> [run_id] [repeticoes]` da linha de comando.
    # Devolve None se não for o modo benchmark; () se faltar o .obj ou ele não
    # servir (depois de mostrar o motivo); ou a tupla (obj_path, run_id, repeticoes).
    if len(sys.argv) < 2 or sys.argv[1] not in ("--benchmark", "--bench", "-b"):
        return None
    if len(sys.argv) < 3:
        script = os.path.basename(sys.argv[0])
        print(f"uso: python {script} --benchmark <arquivo.obj> [run_id] [repeticoes]")
        return ()
    obj_path = resolver_obj(sys.argv[2])
    if not conferir_malha(obj_path):
        return ()
    run_id = 1
    if len(sys.argv) > 3:
        run_id = int(sys.argv[3])
    reps = reps_padrao
    if len(sys.argv) > 4:
        reps = int(sys.argv[4])
    return (obj_path, run_id, reps)


# --- geradores de casos de teste (a partir da própria malha) ---

def ponto_distante(pontos, desloc):
    # Um ponto claramente fora da malha (bem além da maior coordenada).
    maxc = 1.0
    for p in pontos:
        for c in p:
            if abs(c) > maxc:
                maxc = abs(c)
    base = maxc + 1000.0
    return (base + desloc, base, base)


def face_distante(pontos, offset=0.0):
    # Uma face com 3 pontos fora da malha (não existe nela).
    return [ponto_distante(pontos, offset), ponto_distante(pontos, offset + 1.0),
            ponto_distante(pontos, offset + 2.0)]


def face_pior(vertices, faces):
    # 3 vértices existentes de índice alto que NÃO formam face (pior caso real):
    # a resolução dos vértices e a varredura das faces vão quase até o fim.
    chaves = set()
    for f in faces:
        chaves.add(tuple(sorted(f)))
    n = len(vertices)
    for a in range(n - 1, 1, -1):
        for b in range(a - 1, 0, -1):
            for c in range(b - 1, -1, -1):
                if (c, b, a) not in chaves:  # c < b < a, já em ordem
                    return [vertices[a], vertices[b], vertices[c]]
    # Malha em que todo trio de vértices é face (um triângulo solto, um
    # tetraedro): não há pior caso com vértices existentes, então usa-se uma face
    # fora da malha (a busca para já na resolução do 1º vértice).
    return face_distante(vertices, 20.0)
