# Apoio aos testes: coloca o núcleo no sys.path e reúne as malhas de teste, os
# casos-limite que o projeto precisa aguentar (malhas válidas, com o tamanho
# esperado) e arquivos que precisam ser recusados (com um trecho da mensagem).
#
# Os testes rodam a partir de nucleo/:
#     python -m unittest discover -s testes -v

import math
import os
import sys
import tempfile

_NUCLEO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_STRUCTURES = os.path.join(_NUCLEO, "data-structures")
for _pasta in (DATA_STRUCTURES, os.path.join(_NUCLEO, "results")):
    if _pasta not in sys.path:
        sys.path.insert(0, _pasta)

OBJ_DIR = os.path.join(DATA_STRUCTURES, "obj")


def arquivo(texto, pasta=None):
    # Grava o texto num .obj temporário e devolve o caminho.
    pasta = pasta or tempfile.mkdtemp(prefix="teste_malha_")
    caminho = os.path.join(pasta, "malha.obj")
    with open(caminho, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)
    return caminho


def _grade_com_buraco(n=6):
    # Grade n×n de quadrados, sem os 4 do meio: borda externa e interna.
    linhas = []
    for j in range(n + 1):
        for i in range(n + 1):
            linhas.append(f"v {i} {j} 0")
    for j in range(n):
        for i in range(n):
            if 2 <= i <= 3 and 2 <= j <= 3:
                continue
            a = j * (n + 1) + i + 1
            linhas.append(f"f {a} {a + 1} {a + n + 2} {a + n + 1}")
    return "\n".join(linhas) + "\n"


def _mobius(m=12):
    # Faixa de Möbius: cada aresta em até 2 faces, mas não orientável.
    linhas = []
    for i in range(m):
        t = 2 * math.pi * i / m
        for s in (-0.3, 0.3):
            r = 1 + s * math.cos(t / 2)
            linhas.append(f"v {r * math.cos(t)!r} {r * math.sin(t)!r} {s * math.sin(t / 2)!r}")
    for i in range(m):
        a, b = 2 * i + 1, 2 * i + 2
        c, d = (2 * i + 3, 2 * i + 4) if i < m - 1 else (2, 1)   # a torção
        linhas += [f"f {a} {c} {d}", f"f {a} {d} {b}"]
    return "\n".join(linhas) + "\n"


_TETRAEDRO = "v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n"

# nome -> (texto, tamanho esperado depois da limpeza, ajustes não nulos esperados)
# tamanho = (V, A, F, componentes, arestas de borda)
VALIDAS = {
    "triangulo_solto": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n", (3, 3, 1, 1, 3), {}),
    "dois_triangulos": ("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3\nf 1 3 4\n", (4, 5, 2, 1, 4), {}),
    "tetraedro": (_TETRAEDRO, (4, 6, 4, 1, 0), {}),
    "dois_tetraedros": (_TETRAEDRO + "v 5 0 0\nv 6 0 0\nv 5 1 0\nv 5 0 1\n"
                        "f 5 7 6\nf 5 6 8\nf 6 7 8\nf 7 5 8\n", (8, 12, 8, 2, 0), {}),
    "octaedro": ("v 1 0 0\nv -1 0 0\nv 0 1 0\nv 0 -1 0\nv 0 0 1\nv 0 0 -1\n"
                 "f 1 3 5\nf 3 2 5\nf 2 4 5\nf 4 1 5\nf 3 1 6\nf 2 3 6\nf 4 2 6\nf 1 4 6\n",
                 (6, 12, 8, 1, 0), {}),
    # 2 triângulos que só se tocam num vértice (vértice não-variedade)
    "gravata": ("v 0 0 0\nv 1 1 0\nv 1 -1 0\nv -1 1 0\nv -1 -1 0\nf 1 2 3\nf 1 5 4\n",
                (5, 6, 2, 1, 6), {}),
    # formato de exportação: o/g/s/usemtl, v/vt/vn, índices negativos, tabs, CRLF, 'l'
    "piramide_blender": (
        "# exportado\r\nmtllib x.mtl\r\no Piramide\r\n"
        "v -1 -1 0\r\nv 1 -1 0\r\nv 1 1 0\r\nv -1 1 0\r\nv 0 0 1.5e0\r\n"
        "vt 0 0\r\nvt 1 0\r\nvt 0.5 1\r\nvn 0 0 1\r\ng base\r\nusemtl pedra\r\ns off\r\n"
        "f 4/1/1 3/2/1 2/3/1 1/1/1\r\ng lados\r\ns 1\r\n"
        "f\t1//1\t2//1\t5//1\r\nf -4/1 -3/2 -1/3\r\nf 3 4 5 # fim\r\nf 4 1 5\r\nl 1 5\r\n",
        (5, 9, 6, 1, 0), {"poligonos_triangulados": 1}),
    "grade_com_buraco": (_grade_com_buraco(), (48, 112, 64, 1, 32),
                         {"vertices_isolados": 1, "poligonos_triangulados": 32}),
    # lixo de exportação: vértice duplicado, face repetida (winding oposto),
    # face degenerada, vértice isolado, pentágono
    "sujeira": ("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nv 0 0 0\nv 9 9 9\nv 0.5 2 0\n"
                "f 1 2 3\nf 3 2 1\nf 5 3 4\nf 1 1 2\nf 2 3 7 4 1\n", (5, 9, 5, 1, 3),
                {"vertices_unidos": 1, "faces_degeneradas": 1, "faces_repetidas": 1,
                 "vertices_isolados": 1, "poligonos_triangulados": 1}),
    # quadrado exportado com a costura duplicada (mesmas coordenadas, outros índices)
    "costura": ("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 1 1 0\nv 0 1 0\nv 0 0 0\nf 1 2 3\nf 4 5 6\n",
                (4, 5, 2, 1, 4), {"vertices_unidos": 2}),
    # orientação inconsistente no arquivo (as estruturas reorientam)
    "winding_misturado": ("v 0 0 0\nv 1 0 0\nv 2 0 0\nv 0 1 0\nv 1 1 0\nv 2 1 0\n"
                          "f 1 2 5\nf 1 4 5\nf 2 3 6\nf 6 5 2\n", (6, 9, 4, 1, 6), {}),
}

# nome -> (texto, trecho esperado na mensagem de recusa)
RECUSADAS = {
    "vertice_com_2_coords": ("v 0 0 0\nv 1 0\nv 0 1 0\nf 1 2 3\n", "linha 2 do arquivo: um vértice precisa de 3"),
    "coordenada_texto": ("v 0 0 0\nv 1 x 0\nv 0 1 0\nf 1 2 3\n", "coordenada que não é número"),
    "coordenada_nan": ("v 0 0 0\nv nan 0 0\nv 0 1 0\nf 1 2 3\n", "inf/nan"),
    "coordenada_inf": ("v 0 0 0\nv 1 0 0\nv 0 1 -inf\nf 1 2 3\n", "linha 3 do arquivo"),
    "face_com_2_vertices": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2\n", "pelo menos 3 vértices"),
    "indice_zero": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 0 1 2\n", "índice de vértice 0"),
    "indice_texto": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 a 3\n", "não é número inteiro"),
    "indice_fora": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 9\n", "cita o vértice 9"),
    "sem_faces": ("v 0 0 0\nv 1 0 0\n", "nenhuma face"),
    "vazio": ("", "nenhuma face"),
    "lixo_binario": ("\x00\x01PK\x03\x04 lixo", "nenhuma face"),
    "so_degeneradas": ("v 0 0 0\nv 1 0 0\nf 1 1 2\n", "degeneradas"),
    "nao_variedade": ("v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 -1 0\nv 0 0 1\nf 1 2 3\nf 1 2 4\nf 1 2 5\n",
                      "3 ou mais faces"),
    "mobius": (_mobius(), "não é orientável"),
}
