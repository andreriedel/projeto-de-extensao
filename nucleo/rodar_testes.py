# Executa os casos de teste (benchmark) das 5 estruturas de dados + as consultas
# topológicas, para todos os arquivos .obj (ou apenas os indicados), gravando os
# resultados em results/<obj>/ e, ao final, gerando todos os gráficos (por
# estrutura, por operação e o comparativo de topologia).
#
#     python rodar_testes.py                 # todos os .obj de data-structures/obj/
#     python rodar_testes.py house           # só a casa
#     python rodar_testes.py --runs 5 car    # 5 execuções, só o carro

import csv
import importlib
import os
import statistics as st
import sys
import traceback
from collections import defaultdict

_RAIZ = os.path.dirname(os.path.abspath(__file__))
_DS = os.path.join(_RAIZ, "data-structures")
_RESULTS = os.path.join(_RAIZ, "results")
_SCRIPTS = os.path.join(_RESULTS, "scripts")
sys.path.insert(0, _DS)
sys.path.insert(0, _RESULTS)  # bench_topologia.py e bench_memoria.py vivem em results/

import obj_loader
from estruturas import ESTRUTURAS, criar_benchmark
from comum.entrada import conferir_malha
from comum.medicao import configurar_saida, caminho_csv
import bench_topologia
import bench_memoria

OPERACOES = ["busca", "insercao", "remocao"]
CASOS = ["melhor", "medio", "pior"]


def _resumo(csv_path):
    # Lê o CSV e devolve dict[(operacao, caso)] -> média em µs.
    bruto = defaultdict(list)
    with open(csv_path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            bruto[(row["operacao"], row["caso"])].append(float(row["tempo_medio_ns"]))
    medias = {}
    for chave, vals in bruto.items():
        medias[chave] = st.mean(vals) / 1000.0
    return medias


def rodar_obj(obj_path, runs, reps):
    nome = os.path.basename(obj_path)
    print(f"\n===== {nome} =====")
    for registro in ESTRUTURAS:
        bench = criar_benchmark(registro.chave)
        csv_path = caminho_csv(obj_path, bench.CSV)  # cria a pasta
        open(csv_path, "w").close()                  # limpa antes das execuções
        print(f"  {registro.nome}: rodando {runs}x ...", end="", flush=True)
        for r in range(1, runs + 1):
            bench.executar(obj_path, r, reps, verbose=False)
        print(" ok")
        medias = _resumo(csv_path)
        for op in OPERACOES:
            valores = "  ".join(f"{caso}={medias[(op, caso)]:.1f}us" for caso in CASOS)
            print(f"      {op:9s} {valores}")
    rodar_topologia(obj_path, runs)
    bench_memoria.gerar_csv(obj_path, verbose=False)
    print("  Memória: modelo compacto  -> memoria.csv")
    stem = os.path.splitext(nome)[0]
    print(f"  -> CSVs em results/{stem}/")


def rodar_topologia(obj_path, runs):
    # Benchmark das consultas topológicas (todas as estruturas, num único CSV).
    csv_path = caminho_csv(obj_path, bench_topologia._CSV_NAME)
    open(csv_path, "w").close()  # limpa antes das execuções
    print(f"  Consultas topológicas: rodando {runs}x ...", end="", flush=True)
    for r in range(1, runs + 1):
        bench_topologia.run_benchmark(obj_path, r, verbose=False)
    print(" ok  -> topologia.csv")


GRAFICOS = [
    ("grafico_por_estrutura", "por estrutura"),
    ("grafico_por_operacao", "por operação"),
    ("grafico_topologia", "topologia"),
    ("grafico_memoria", "memória"),
]


def gerar_graficos(stems):
    # Gera os gráficos (requer matplotlib). Cada gerador roda isolado: a falha de
    # um não impede os demais, e o erro aparece com o traceback completo.
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        print("\n(gráficos não gerados: matplotlib não está instalado)")
        return
    sys.path.insert(0, _SCRIPTS)
    falhas = 0
    for nome_modulo, titulo in GRAFICOS:
        try:
            modulo = importlib.import_module(nome_modulo)
            modulo.gerar(stems)
        except Exception:
            falhas += 1
            print(f"\n[erro] gráficos {titulo} ({nome_modulo}.py):")
            traceback.print_exc()
    if falhas:
        print(f"\nGráficos gerados com {falhas} falha(s); veja os erros acima.")
    else:
        print("\nGráficos gerados em results/<obj>/imgs/.")


def main():
    configurar_saida()

    args = sys.argv[1:]
    runs, reps = 10, 2000
    nomes = []
    i = 0
    while i < len(args):
        if args[i] == "--runs":
            i += 1
            runs = int(args[i])
        elif args[i] == "--reps":
            i += 1
            reps = int(args[i])
        else:
            nomes.append(args[i])
        i += 1

    if not nomes:
        nomes = obj_loader.listar_objs()

    stems = []
    for nome in nomes:
        obj_path = obj_loader.resolver_obj(nome)
        if not conferir_malha(obj_path):
            continue
        rodar_obj(obj_path, runs, reps)
        stems.append(os.path.splitext(os.path.basename(obj_path))[0])

    if stems:
        gerar_graficos(stems)


if __name__ == "__main__":
    main()
