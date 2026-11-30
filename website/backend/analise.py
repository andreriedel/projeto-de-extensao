# Roda, sobre uma malha já preparada, as mesmas medições do núcleo e devolve
# tudo num dicionário pronto para virar JSON:
#
#   - CRUD (busca/inserção/remoção × melhor/médio/pior) das 5 estruturas, via o
#     registro `estruturas.ESTRUTURAS` e `BenchmarkCRUD.medir`;
#   - consultas topológicas, via `bench_topologia.medir`;
#   - memória (modelo compacto), via `bench_memoria.calcular`.
#
# Tempos em nanossegundos: média e desvio-padrão entre as execuções, como nos
# gráficos do núcleo (results/scripts/_dados.py).

import statistics as st
from collections import defaultdict

import nucleo  # noqa: F401  (coloca o núcleo no sys.path)
from estruturas import ESTRUTURAS, criar_benchmark
import bench_topologia
import bench_memoria
from malha import preparar, MalhaInvalida

ORCAMENTO = 50_000         # repetições × faces por execução (~5–10 s)


def parametros(faces):
    # Repetições do CRUD e chamadas por consulta. Cada repetição restaura a
    # estrutura e as operações custam até Θ(F), então o tempo de uma execução
    # cresce com repetições × faces: fixa-se esse produto. A casa fica com 2000
    # (como no núcleo); o carro, com ~350; malhas grandes, com no mínimo 10.
    # Nas consultas, varre no máximo n elementos distintos: senão uma malha grande
    # faria uma volta completa (milhares de chamadas Θ(F)) mesmo pedindo poucas.
    n = max(10, min(2000, ORCAMENTO // faces))
    return {"repeticoes": n, "chamadas": n, "amostra": n}


def _resumir(valores):
    media = st.mean(valores)
    desvio = st.pstdev(valores) if len(valores) > 1 else 0.0
    return {"media_ns": round(media, 1), "desvio_ns": round(desvio, 1)}


def total_etapas(execucoes):
    # Memória + (5 estruturas + topologia) por execução.
    return 1 + execucoes * (len(ESTRUTURAS) + 1)


def analisar(obj_path, faces, execucoes, avisar=None):
    # `avisar(etapa_concluida, descricao_da_proxima)` é chamado a cada etapa,
    # para a API mostrar o progresso.
    if avisar is None:
        def avisar(_feitas, _descricao):
            pass
    par = parametros(faces)
    feitas = 0

    avisar(feitas, "Memória (modelo compacto)")
    _V, _E, _F, linhas = bench_memoria.calcular(obj_path)
    memoria = []
    for lin in linhas:
        memoria.append({
            "estrutura": lin["estrutura"],
            "bytes_coord": lin["bytes_coord"],
            "bytes_ref": lin["bytes_ref"],
            "bytes_total": lin["bytes_total"],
            "coordenadas": lin["coordenadas"],
            "referencias": lin["referencias"],
        })
    feitas += 1

    crud = defaultdict(list)        # (estrutura, operacao, caso) -> [ns, ...]
    topo = defaultdict(list)        # (estrutura, consulta) -> [ns, ...]
    for r in range(1, execucoes + 1):
        for reg in ESTRUTURAS:
            avisar(feitas, f"Execução {r} de {execucoes} - {reg.nome}: busca, inserção e remoção")
            _dims, medidas = criar_benchmark(reg.chave).medir(obj_path, par["repeticoes"])
            for operacao, caso, t in medidas:
                crud[(reg.chave, operacao, caso)].append(t)
            feitas += 1
        avisar(feitas, f"Execução {r} de {execucoes} - consultas topológicas")
        _V, _E, _F, medidas = bench_topologia.medir(obj_path, par["chamadas"], par["amostra"])
        for estrutura, consulta, _chamadas, t in medidas:
            topo[(estrutura, consulta)].append(t)
        feitas += 1
    avisar(feitas, "Concluído")

    resultado_crud = []
    for (estrutura, operacao, caso), valores in crud.items():
        item = {"estrutura": estrutura, "operacao": operacao, "caso": caso}
        item.update(_resumir(valores))
        resultado_crud.append(item)
    resultado_topo = []
    for (estrutura, consulta), valores in topo.items():
        item = {"estrutura": estrutura, "consulta": consulta}
        item.update(_resumir(valores))
        resultado_topo.append(item)

    return {
        "parametros": dict(par, execucoes=execucoes),
        "memoria": memoria,
        "crud": resultado_crud,
        "topologia": resultado_topo,
    }


def analisar_em_processo(nome, obj_path, execucoes, fila):
    # Ponto de entrada do processo de análise (ver app.py): confere a malha e
    # mede. Num processo próprio o cronômetro não disputa o interpretador com o
    # servidor (numa thread, os tempos saíam até 2× maiores que os do núcleo no
    # terminal), e cancelar é só encerrar o processo, em qualquer etapa.
    # Conversa com o servidor pela `fila`: ("malha", resumo), ("progresso",
    # feitas, etapa), ("fim", resultado), ("recusada", mensagem) se a malha não
    # serve, ou ("erro", mensagem) se a medição falhar.
    def avisar(feitas, etapa):
        fila.put(("progresso", feitas, etapa))

    try:
        resumo = preparar(nome, obj_path)
    except MalhaInvalida as erro:
        fila.put(("recusada", str(erro)))
        return
    fila.put(("malha", resumo))
    try:
        fila.put(("fim", analisar(obj_path, resumo["faces"], execucoes, avisar)))
    except Exception as erro:
        fila.put(("erro", str(erro)))
