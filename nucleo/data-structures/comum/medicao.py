# Medição de tempo e registro dos resultados: cronômetro, formatação da duração
# e gravação dos CSVs em results/<obj>/.

import csv
import os
import sys
import time

_AQUI = os.path.dirname(os.path.abspath(__file__))                   # data-structures/comum
RESULTS_DIR = os.path.normpath(os.path.join(_AQUI, "..", "..", "results"))


def configurar_saida():
    # Garante acentos e o símbolo µ no terminal do Windows.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def format_duration(ns):
    # Formata uma duração em nanossegundos numa unidade legível.
    if ns < 1_000:
        return f"{ns} ns"
    if ns < 1_000_000:
        return f"{ns / 1_000:.3f} µs"
    if ns < 1_000_000_000:
        return f"{ns / 1_000_000:.3f} ms"
    return f"{ns / 1_000_000_000:.3f} s"


def cronometrar(fn, *args):
    # Executa fn(*args) medindo o tempo; devolve (resultado, duracao_ns).
    inicio = time.perf_counter_ns()
    r = fn(*args)
    return r, time.perf_counter_ns() - inicio


def caminho_csv(obj_path, nome_csv):
    # Caminho do CSV de resultados: results/<nome do .obj>/<nome_csv> (cria a pasta).
    stem = os.path.splitext(os.path.basename(obj_path))[0]
    pasta = os.path.join(RESULTS_DIR, stem)
    os.makedirs(pasta, exist_ok=True)
    return os.path.join(pasta, nome_csv)


def anexar_csv(path, cabecalho, linhas):
    # Anexa as linhas ao CSV, escrevendo o cabeçalho se o arquivo estiver vazio.
    novo = (not os.path.exists(path)) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as fh:
        escritor = csv.writer(fh)
        if novo:
            escritor.writerow(cabecalho)
        for linha in linhas:
            escritor.writerow(linha)
