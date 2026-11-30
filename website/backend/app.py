# API do site: recebe um .obj, roda as medições do núcleo e devolve os
# resultados em JSON para o frontend desenhar os gráficos.
#
#     uvicorn app:app --reload --port 8000      (a partir de website/backend)
#
# Rotas:
#   GET    /api/exemplos          malhas de exemplo do núcleo (house, car)
#   POST   /api/analises          envia um .obj (ou escolhe um exemplo) -> {id, estado}
#   GET    /api/analises/{id}     estado, progresso, resumo da malha e, ao terminar, o resultado
#   DELETE /api/analises/{id}     cancela a análise (na fila, conferindo a malha ou medindo)
#
# As análises entram numa fila de UM trabalhador: medir duas ao mesmo tempo
# faria uma atrapalhar o cronômetro da outra. Cada uma roda num processo
# próprio, longe do servidor, pelo mesmo motivo; e é esse processo que confere
# a malha e mede, então cancelar é só encerrá-lo. O identificador da análise
# vem do navegador, para que dê para cancelar até durante o envio do arquivo.
# Se existir website/frontend/dist (gerado por `npm run build`), o próprio
# backend serve o site.

import multiprocessing
import os
import queue
import re
import shutil
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import nucleo
from obj_loader import listar_objs, resolver_obj
from malha import gravar
from analise import analisar_em_processo, total_etapas

MAX_BYTES = 20 * 1024 * 1024   # tamanho máximo do .obj enviado (não há limite de triângulos)
MAX_EXECUCOES = 100            # execuções completas por análise (o formulário oferece 1, 3, 5, 10 e 100)
MAX_GUARDADAS = 30             # análises mantidas na memória do servidor
FORMATO_ID = r"[0-9a-zA-Z-]{8,64}"
TERMINADAS = ("concluida", "erro", "cancelada")

app = FastAPI(title="Estruturas de dados para malhas poligonais")
_fila = ThreadPoolExecutor(max_workers=1)
_trava = threading.Lock()
_analises = {}             # id -> dict com estado, progresso, etapa, malha, resultado, erro
_processos = {}            # id -> processo da análise em andamento (para cancelar)
_canceladas_antes = set()  # ids cancelados antes de o envio chegar ao servidor


class PedidoAnalise(BaseModel):
    id: str | None = Field(None, pattern=f"^{FORMATO_ID}$")   # gerado pelo navegador
    nome: str = Field("malha.obj", max_length=200)
    conteudo: str | None = None     # texto do .obj enviado
    exemplo: str | None = None      # ou o nome de um exemplo do núcleo
    execucoes: int = Field(3, ge=1, le=MAX_EXECUCOES)


def _atualizar(id_, **campos):
    # Muda o estado da análise, a não ser que ela já tenha sido cancelada.
    with _trava:
        analise = _analises[id_]
        if analise["estado"] != "cancelada":
            analise.update(campos)


def _cancelada(id_):
    with _trava:
        return _analises[id_]["estado"] == "cancelada"


def _rodar(id_, nome, pasta, caminho, execucoes):
    # Confere a malha e mede num processo separado (ver
    # analise.analisar_em_processo), repassando as mensagens dele para o estado
    # da análise. Se a análise foi cancelada ainda na fila, nem começa.
    processo = None
    try:
        if _cancelada(id_):
            return
        contexto = multiprocessing.get_context("spawn")
        fila = contexto.Queue()
        processo = contexto.Process(target=analisar_em_processo,
                                    args=(nome, caminho, execucoes, fila), daemon=True)
        _atualizar(id_, estado="executando", etapa="Lendo e conferindo a malha")
        processo.start()
        with _trava:
            _processos[id_] = processo
        _acompanhar(id_, processo, fila, total_etapas(execucoes))
    finally:
        with _trava:
            _processos.pop(id_, None)
        if processo is not None:
            processo.join(timeout=5)
        shutil.rmtree(pasta, ignore_errors=True)


def _acompanhar(id_, processo, fila, total):
    while True:
        if _cancelada(id_):
            processo.terminate()     # cancelada enquanto o processo subia ou trabalhava
            return
        try:
            msg = fila.get(timeout=0.5)
        except queue.Empty:
            if not processo.is_alive():
                _atualizar(id_, estado="erro", erro="o processo de medição terminou sem resposta")
                return
            continue
        if msg[0] == "malha":
            _atualizar(id_, malha=msg[1])
        elif msg[0] == "progresso":
            _atualizar(id_, progresso=msg[1] / total, etapa=msg[2])
        elif msg[0] == "fim":
            _atualizar(id_, estado="concluida", progresso=1.0, resultado=msg[1])
            return
        elif msg[0] == "recusada":
            _atualizar(id_, estado="erro", erro=msg[1])
            return
        else:
            _atualizar(id_, estado="erro", erro=f"falha durante a medição: {msg[1]}")
            return


def _esquecer_antigas():
    with _trava:
        if len(_analises) <= MAX_GUARDADAS:
            return
        prontas = []   # (criada, id) das análises já terminadas
        for a in _analises.values():
            if a["estado"] in TERMINADAS:
                prontas.append((a["criada"], a["id"]))
        prontas.sort()
        for _criada, id_ in prontas[:len(_analises) - MAX_GUARDADAS]:
            del _analises[id_]


@app.get("/api/exemplos")
def exemplos():
    return [{"nome": nome} for nome in listar_objs()]


@app.post("/api/analises")
def criar_analise(pedido: PedidoAnalise):
    if pedido.exemplo:
        if pedido.exemplo not in listar_objs():
            raise HTTPException(404, f"exemplo desconhecido: {pedido.exemplo}")
        with open(resolver_obj(pedido.exemplo), encoding="utf-8") as fh:
            texto = fh.read()
        nome = pedido.exemplo
    elif pedido.conteudo:
        if len(pedido.conteudo.encode("utf-8")) > MAX_BYTES:
            raise HTTPException(413, "arquivo maior que 20 MB")
        texto = pedido.conteudo
        nome = os.path.basename(pedido.nome) or "malha.obj"
    else:
        raise HTTPException(422, "envie o conteúdo de um .obj ou escolha um exemplo")

    id_ = pedido.id or uuid.uuid4().hex
    pasta = tempfile.mkdtemp(prefix="malha_")
    caminho = gravar(texto, pasta)
    with _trava:
        if id_ in _canceladas_antes:
            # O usuário cancelou enquanto o arquivo ainda estava a caminho.
            _canceladas_antes.discard(id_)
            shutil.rmtree(pasta, ignore_errors=True)
            return {"id": id_, "estado": "cancelada"}
        if id_ in _analises:
            shutil.rmtree(pasta, ignore_errors=True)
            raise HTTPException(409, "já existe uma análise com este identificador")
        _analises[id_] = {
            "id": id_, "estado": "na_fila", "progresso": 0.0, "etapa": "Na fila",
            "malha": None, "resultado": None, "erro": None, "criada": time.time(),
        }
    _esquecer_antigas()
    _fila.submit(_rodar, id_, nome, pasta, caminho, pedido.execucoes)
    return {"id": id_, "estado": "na_fila"}


@app.get("/api/analises/{id_}")
def consultar_analise(id_: str):
    with _trava:
        analise = _analises.get(id_)
        if analise is None:
            raise HTTPException(404, "análise não encontrada (o servidor pode ter reiniciado)")
        return {k: v for k, v in analise.items() if k != "criada"}


@app.delete("/api/analises/{id_}")
def cancelar_analise(id_: str):
    # Cancela a análise: tira da fila ou encerra o processo que confere a malha
    # e mede. Se o envio ainda não chegou, guarda o id para recusá-lo quando chegar.
    if not re.fullmatch(FORMATO_ID, id_):
        raise HTTPException(404, "identificador inválido")
    with _trava:
        analise = _analises.get(id_)
        if analise is None:
            if len(_canceladas_antes) > 1000:
                _canceladas_antes.clear()
            _canceladas_antes.add(id_)
            return {"id": id_, "estado": "cancelada"}
        if analise["estado"] not in TERMINADAS:
            analise.update(estado="cancelada", etapa="Cancelada")
        estado = analise["estado"]
        processo = _processos.get(id_)
    if processo is not None and estado == "cancelada":
        processo.terminate()
    return {"id": id_, "estado": estado}


# Site já compilado (npm run build), servido na raiz. No executável gerado por
# website/gerar_executavel.py, ele vai embutido na pasta "site" do pacote.
if getattr(sys, "frozen", False):
    _DIST = os.path.join(sys._MEIPASS, "site")
else:
    _DIST = os.path.join(os.path.dirname(nucleo._AQUI), "frontend", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="site")
