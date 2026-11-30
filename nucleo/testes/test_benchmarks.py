# Os benchmarks rodam em qualquer malha válida (inclusive as que não têm um
# "pior caso" feito de vértices existentes, como o tetraedro) e o modelo de
# memória dá os números das análises.

import os
import unittest

from malhas_teste import VALIDAS, OBJ_DIR, arquivo

import bench_memoria
import bench_topologia
from estruturas import ESTRUTURAS, criar_benchmark

CASOS = {(op, caso) for op in ("busca", "insercao", "remocao") for caso in ("melhor", "medio", "pior")}


def _malhas():
    caminhos = {nome: os.path.join(OBJ_DIR, nome) for nome in ("house.obj", "car.obj")}
    for nome, (texto, _tam, _aj) in VALIDAS.items():
        caminhos[nome] = arquivo(texto)
    return caminhos


class TestBenchmarks(unittest.TestCase):

    def test_crud_das_5_estruturas(self):
        for nome, caminho in _malhas().items():
            for reg in ESTRUTURAS:
                with self.subTest(malha=nome, estrutura=reg.chave):
                    _dims, linhas = criar_benchmark(reg.chave).medir(caminho, 3)
                    self.assertEqual({(op, caso) for op, caso, _t in linhas}, CASOS)
                    self.assertTrue(all(t > 0 for _op, _caso, t in linhas))

    def test_consultas_topologicas(self):
        for nome, caminho in _malhas().items():
            with self.subTest(nome):
                _V, _E, _F, linhas = bench_topologia.medir(caminho, alvo=5, amostra=5)
                self.assertEqual(len(linhas), 22)   # 5 consultas × 5 estruturas, menos 3 da adjacência
                self.assertTrue(all(t > 0 for _e, _c, _n, t in linhas))

    def test_memoria_da_casa(self):
        # V=10, E=24, F=16: os mesmos bytes das análises e do gráfico de memória.
        _V, _E, _F, linhas = bench_memoria.calcular(os.path.join(OBJ_DIR, "house.obj"))
        total = {lin["estrutura"]: lin["bytes_total"] for lin in linhas}
        self.assertEqual(total, {"face_list": 1152, "vertex_face_list": 624, "adjacency_list": 624,
                                 "winged_edge": 1984, "half_edge": 2368})


if __name__ == "__main__":
    unittest.main()
