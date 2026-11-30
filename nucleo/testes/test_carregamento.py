# Leitura, limpeza e validação das malhas (obj_loader).

import unittest

from malhas_teste import VALIDAS, RECUSADAS, OBJ_DIR, arquivo

import os
from obj_loader import (load_obj, carregar_malha, limpar_malha, resumir, _ler_obj,
                        MalhaInvalida)


class TestMalhasDoProjeto(unittest.TestCase):
    # A casa e o carro já são limpos: a limpeza não pode mudar nada neles.

    def test_tamanhos(self):
        esperado = {"house.obj": (10, 24, 16, 1), "car.obj": (80, 210, 140, 5)}
        for nome, (v, a, f, c) in esperado.items():
            with self.subTest(nome):
                vertices, faces, _ajustes = carregar_malha(os.path.join(OBJ_DIR, nome))
                r = resumir(vertices, faces)
                self.assertEqual((r["vertices"], r["arestas"], r["faces"], r["componentes"]), (v, a, f, c))
                self.assertTrue(r["fechada"])
                self.assertEqual(r["euler"], 2 * c)

    def test_limpeza_nao_muda_nada(self):
        for nome in ("house.obj", "car.obj"):
            with self.subTest(nome):
                caminho = os.path.join(OBJ_DIR, nome)
                vertices, faces, _poligonos = _ler_obj(caminho)
                self.assertEqual(load_obj(caminho), (vertices, faces))
                _v, _f, ajustes = carregar_malha(caminho)
                self.assertFalse(any(ajustes.values()), ajustes)


class TestMalhasIncomuns(unittest.TestCase):

    def test_validas(self):
        for nome, (texto, (v, a, f, c, borda), ajustes_esperados) in VALIDAS.items():
            with self.subTest(nome):
                vertices, faces, ajustes = carregar_malha(arquivo(texto))
                r = resumir(vertices, faces)
                self.assertEqual((r["vertices"], r["arestas"], r["faces"], r["componentes"],
                                  r["arestas_borda"]), (v, a, f, c, borda))
                nao_nulos = {k: n for k, n in ajustes.items() if n}
                self.assertEqual(nao_nulos, ajustes_esperados)

    def test_limpeza_idempotente(self):
        # Limpar de novo uma malha já limpa não muda nada.
        for nome, (texto, _tam, _aj) in VALIDAS.items():
            with self.subTest(nome):
                vertices, faces = load_obj(arquivo(texto))
                v2, f2, ajustes = limpar_malha(vertices, faces)
                self.assertEqual((v2, f2), (vertices, faces))
                self.assertFalse(any(ajustes.values()))

    def test_recusadas(self):
        for nome, (texto, trecho) in RECUSADAS.items():
            with self.subTest(nome):
                with self.assertRaises(MalhaInvalida) as ctx:
                    carregar_malha(arquivo(texto))
                self.assertIn(trecho, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
