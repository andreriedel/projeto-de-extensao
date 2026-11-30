# Testes do backend do site: preparo da malha (resumo, sem limite de tamanho),
# análise completa e a API de ponta a ponta (servidor de verdade numa thread),
# inclusive o cancelamento.
#
#     python -m unittest discover -s testes -v      (a partir de website/)
#
# A limpeza e a validação das malhas são do núcleo e têm os testes dele
# (nucleo/testes).

import json
import math
import os
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid

_BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

import malha
from analise import analisar

TETRAEDRO = "v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n"
# quadrado exportado com a costura duplicada: a limpeza do núcleo une 2 vértices
COSTURA = "v 0 0 0\nv 1 0 0\nv 1 1 0\nv 1 1 0\nv 0 1 0\nv 0 0 0\nf 1 2 3\nf 4 5 6\n"


def toro(n, m):
    # Toro fechado com n × m × 2 triângulos.
    linhas = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m):
            b = 2 * math.pi * j / m
            r = 2 + 0.6 * math.cos(b)
            linhas.append(f"v {r * math.cos(a)!r} {r * math.sin(a)!r} {0.6 * math.sin(b)!r}")
    for i in range(n):
        for j in range(m):
            p, q = i * m + j + 1, ((i + 1) % n) * m + j + 1
            p2, q2 = i * m + (j + 1) % m + 1, ((i + 1) % n) * m + (j + 1) % m + 1
            linhas += [f"f {p} {q} {q2}", f"f {p} {q2} {p2}"]
    return "\n".join(linhas) + "\n"


class TestPreparar(unittest.TestCase):

    def test_resumo(self):
        caminho = malha.gravar(COSTURA, tempfile.mkdtemp())
        r = malha.preparar("costura.obj", caminho)
        self.assertEqual(r["nome"], "costura.obj")
        self.assertEqual((r["vertices"], r["arestas"], r["faces"]), (4, 5, 2))
        self.assertFalse(r["fechada"])
        self.assertEqual(r["ajustes"]["vertices_unidos"], 2)

    def test_sem_limite_de_triangulos(self):
        # 60.000 triângulos: uma malha grande é aceita, porque não há limite de triângulos.
        caminho = malha.gravar(toro(300, 100), tempfile.mkdtemp())
        self.assertEqual(malha.preparar("toro.obj", caminho)["faces"], 60_000)


class TestAnalise(unittest.TestCase):

    def test_tetraedro(self):
        caminho = malha.gravar(TETRAEDRO, tempfile.mkdtemp())
        r = malha.preparar("t.obj", caminho)
        res = analisar(caminho, r["faces"], 1)
        self.assertEqual(len(res["crud"]), 45)        # 5 estruturas × 3 operações × 3 casos
        self.assertEqual(len(res["topologia"]), 22)
        self.assertEqual(len(res["memoria"]), 5)
        tempos = [i["media_ns"] for i in res["crud"] + res["topologia"]]
        self.assertTrue(all(t > 0 for t in tempos))


class TestAPI(unittest.TestCase):
    # Sobe o servidor (uvicorn) numa thread, numa porta livre, e conversa com ele
    # por HTTP, como o navegador.

    @classmethod
    def setUpClass(cls):
        import uvicorn
        import app as modulo_app
        cls.modulo_app = modulo_app
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            porta = s.getsockname()[1]
        cls.base = f"http://127.0.0.1:{porta}"
        cls.servidor = uvicorn.Server(uvicorn.Config(modulo_app.app, host="127.0.0.1", port=porta,
                                                     log_level="warning"))
        cls.thread = threading.Thread(target=cls.servidor.run, daemon=True)
        cls.thread.start()
        for _ in range(100):
            if cls.servidor.started:
                break
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.should_exit = True
        cls.thread.join(timeout=10)

    def pedir(self, caminho, corpo=None, metodo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(self.base + caminho, data=dados, method=metodo,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def esperar(self, id_, condicao, limite=300):
        # Consulta a análise até `condicao(analise)` valer (ou estourar o tempo).
        inicio = time.time()
        while time.time() - inicio < limite:
            _st, a = self.pedir(f"/api/analises/{id_}")
            if condicao(a):
                return a
            time.sleep(0.3)
        self.fail(f"a análise {id_} não chegou ao estado esperado: {a}")

    def test_exemplos(self):
        st, corpo = self.pedir("/api/exemplos")
        self.assertEqual(st, 200)
        self.assertIn({"nome": "house.obj"}, corpo)

    def test_malha_recusada(self):
        # A malha é conferida no processo da análise: a recusa chega pela consulta.
        st, r = self.pedir("/api/analises", {"nome": "x.obj", "conteudo": "v 0 0 0\nv 1 0\nf 1 2 3\n"})
        self.assertEqual(st, 200)
        a = self.esperar(r["id"], lambda a: a["estado"] in ("concluida", "erro"))
        self.assertEqual(a["estado"], "erro")
        self.assertIn("linha 2 do arquivo", a["erro"])

    def test_analise_completa(self):
        # Mede num processo separado, como no uso normal.
        st, r = self.pedir("/api/analises", {"nome": "t.obj", "conteudo": TETRAEDRO, "execucoes": 1})
        self.assertEqual(st, 200)
        a = self.esperar(r["id"], lambda a: a["estado"] in ("concluida", "erro"))
        self.assertEqual(a["estado"], "concluida", a["erro"])
        self.assertEqual(a["malha"]["faces"], 4)
        self.assertEqual(len(a["resultado"]["crud"]), 45)

    def test_cancelar_na_fila_e_medindo(self):
        # Uma análise longa (carro, 10 execuções) e outra atrás dela, na fila.
        _st, longa = self.pedir("/api/analises", {"exemplo": "car.obj", "execucoes": 10})
        _st, na_fila = self.pedir("/api/analises", {"nome": "t.obj", "conteudo": TETRAEDRO, "execucoes": 1})
        self.esperar(longa["id"], lambda a: a["malha"] is not None and a["progresso"] > 0)
        processo = self.modulo_app._processos[longa["id"]]

        # Cancelar a da fila: ela nem começa.
        st, r = self.pedir(f"/api/analises/{na_fila['id']}", metodo="DELETE")
        self.assertEqual((st, r["estado"]), (200, "cancelada"))
        # Cancelar a que está medindo: o processo dela é encerrado.
        st, r = self.pedir(f"/api/analises/{longa['id']}", metodo="DELETE")
        self.assertEqual((st, r["estado"]), (200, "cancelada"))
        processo.join(timeout=10)
        self.assertFalse(processo.is_alive())

        for id_ in (longa["id"], na_fila["id"]):
            a = self.esperar(id_, lambda a: True)
            self.assertEqual(a["estado"], "cancelada")
            self.assertIsNone(a["resultado"])

        # A fila ficou livre: uma análise nova termina normalmente.
        _st, nova = self.pedir("/api/analises", {"nome": "t.obj", "conteudo": TETRAEDRO, "execucoes": 1})
        a = self.esperar(nova["id"], lambda a: a["estado"] in ("concluida", "erro"), limite=120)
        self.assertEqual(a["estado"], "concluida", a["erro"])

    def test_cem_execucoes(self):
        # 100 execuções são aceitas (e a análise começa com esse total); 101 não.
        st, _r = self.pedir("/api/analises", {"nome": "t.obj", "conteudo": TETRAEDRO, "execucoes": 101})
        self.assertEqual(st, 422)
        st, r = self.pedir("/api/analises", {"nome": "t.obj", "conteudo": TETRAEDRO, "execucoes": 100})
        self.assertEqual(st, 200)
        a = self.esperar(r["id"], lambda a: "de 100" in a["etapa"])
        self.assertEqual(a["estado"], "executando")
        # Não precisa medir as 100: cancela e confere que o processo foi encerrado.
        processo = self.modulo_app._processos[r["id"]]
        self.pedir(f"/api/analises/{r['id']}", metodo="DELETE")
        processo.join(timeout=10)
        self.assertFalse(processo.is_alive())

    def test_cancelar_antes_do_envio_chegar(self):
        # O navegador cancela antes de o servidor receber o arquivo: quando ele
        # chega, é descartado sem criar a análise.
        id_ = uuid.uuid4().hex
        st, r = self.pedir(f"/api/analises/{id_}", metodo="DELETE")
        self.assertEqual((st, r["estado"]), (200, "cancelada"))
        st, r = self.pedir("/api/analises", {"id": id_, "nome": "t.obj", "conteudo": TETRAEDRO})
        self.assertEqual((st, r["estado"]), (200, "cancelada"))
        st, _r = self.pedir(f"/api/analises/{id_}")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()
